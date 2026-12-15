"""Group-chat coordinator & auto-delegation orchestrator for Codex × Antigravity."""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable

from .account_pool import AccountPoolManager, is_quota_error_text
from .agy_adapter import AntigravityAdapter
from .codex_adapter import CodexAdapter
from .extra_engines import EXTRA_SPECS, ExtraEngineManager
from .store import Store

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]

MENTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "codex": re.compile(r"@(?:codex|gpt)\b", re.IGNORECASE),
    "antigravity": re.compile(r"@(?:antigravity|agy|gemini)\b", re.IGNORECASE),
    "claude": re.compile(r"@(?:claude|claude\s*code)\b", re.IGNORECASE),
    "deepseek": re.compile(r"@(?:deepseek|ds|深度求索)\b", re.IGNORECASE),
    "doubao": re.compile(r"@(?:doubao|豆包)", re.IGNORECASE),
}
MENTION_CODEX_RE = MENTION_PATTERNS["codex"]
MENTION_AGY_RE = MENTION_PATTERNS["antigravity"]
MENTION_ALL_RE = re.compile(r"@(?:全体|all|everyone|both)\b", re.IGNORECASE)

ENGINE_LABELS: dict[str, str] = {
    "codex": "Codex",
    "antigravity": "Antigravity",
    "claude": "Claude Code",
    "deepseek": "DeepSeek Harness",
    "doubao": "豆包",
}


class Coordinator:
    def __init__(
        self,
        store: Store,
        codex: CodexAdapter,
        agy: AntigravityAdapter,
        broadcast: BroadcastFn,
        extra: ExtraEngineManager | None = None,
        account_pool: AccountPoolManager | None = None,
    ) -> None:
        self.store = store
        self.codex = codex
        self.agy = agy
        self.extra = extra
        self.account_pool = account_pool
        self.broadcast = broadcast
        self._room_tasks: dict[str, asyncio.Task[None]] = {}
        self._pending_approvals: dict[str, asyncio.Future[str]] = {}
        self._pending_approval_meta: dict[str, dict[str, Any]] = {}
        self._active_engines: dict[str, set[str]] = {}

        self.codex.set_callbacks(self._request_approval, self.broadcast)
        self.agy.set_callbacks(self._request_approval, self.broadcast)

    async def _request_approval(self, req: dict[str, Any]) -> str:
        aid = req["id"]
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[str] = loop.create_future()
        self._pending_approvals[aid] = fut
        self._pending_approval_meta[aid] = req
        await self.broadcast({"type": "approval_request", "approval": req})
        await self.broadcast(
            {
                "type": "desktop_notify",
                "title": req.get("title", "需要权限审批"),
                "body": req.get("detail", "")[:140],
                "engine": req.get("engine", "system"),
                "urgent": True,
                "room_id": req.get("room_id", ""),
            }
        )
        try:
            return await asyncio.wait_for(fut, timeout=300.0)
        except asyncio.TimeoutError:
            return "decline"
        finally:
            self._pending_approvals.pop(aid, None)
            self._pending_approval_meta.pop(aid, None)
            await self.broadcast({"type": "approval_resolved", "id": aid})

    def resolve_approval(self, approval_id: str, decision: str) -> bool:
        fut = self._pending_approvals.get(approval_id)
        if fut and not fut.done():
            fut.set_result(decision)
            return True
        return False

    def list_pending_approvals(self) -> list[dict[str, Any]]:
        return list(self._pending_approval_meta.values())

    def parse_mentions(self, text: str, members: list[str]) -> list[str]:
        has_all = bool(MENTION_ALL_RE.search(text))
        if has_all:
            return list(members)
        mentioned: list[str] = []
        for m in members:
            pat = MENTION_PATTERNS.get(m)
            if pat and pat.search(text):
                mentioned.append(m)
        return mentioned

    async def handle_user_message(
        self,
        room_id: str,
        text: str,
        attachments: list[dict[str, Any]],
        forced_targets: list[str] | None = None,
        live_mode: bool = False,
    ) -> dict[str, Any]:
        room = self.store.get_room(room_id)
        if not room:
            raise ValueError("Room not found")

        user_msg = self.store.add_message(
            room_id=room_id,
            sender="user",
            kind="chat",
            content=text,
            attachments=attachments,
            meta={"live": True} if live_mode else {},
            status="done",
        )
        await self.broadcast({"type": "message_created", "message": user_msg})

        # If a room task is already running and user sends a follow-up, steer Codex if active
        running_task = self._room_tasks.get(room_id)
        if running_task and not running_task.done():
            if not live_mode and room.get("codex_thread_id") and "codex" in self._active_engines.get(room_id, set()):
                steered = await self.codex.steer_thread(room["codex_thread_id"], text)
                if steered:
                    div = self.store.add_message(
                        room_id=room_id,
                        sender="system",
                        kind="divider",
                        content="已将你的插话实时注入正在执行的 Codex 轮次。",
                    )
                    await self.broadcast({"type": "message_created", "message": div})
                    return user_msg
            # Otherwise interrupt and re-dispatch with fresh context
            await self.stop_room(room_id)

        task = asyncio.create_task(
            self._dispatch_room_turn(room_id, user_msg, forced_targets, live_mode=live_mode)
        )
        self._room_tasks[room_id] = task
        return user_msg

    async def stop_room(self, room_id: str) -> None:
        room = self.store.get_room(room_id)
        if room:
            if room.get("codex_thread_id"):
                await self.codex.interrupt_thread(room["codex_thread_id"])
            if room.get("agy_session_id"):
                await self.agy.cancel_session(room["agy_session_id"])
        t = self._room_tasks.pop(room_id, None)
        if t and not t.done():
            t.cancel()
        self._active_engines.pop(room_id, None)
        await self.broadcast({"type": "room_busy", "room_id": room_id, "engines": []})

    async def _set_engine_busy(self, room_id: str, engine: str, busy: bool) -> None:
        s = self._active_engines.setdefault(room_id, set())
        if busy:
            s.add(engine)
        else:
            s.discard(engine)
        await self.broadcast(
            {"type": "room_busy", "room_id": room_id, "engines": sorted(s)}
        )

    def _build_incremental_prompt(
        self,
        room: dict[str, Any],
        engine: str,
        role_directive: str,
        extra_attachments: list[dict[str, Any]] | None = None,
    ) -> tuple[str, list[dict[str, Any]], int]:
        """Collect ONLY messages added since this engine last saw the room.
        Stateless extra engines & restarted ephemeral Codex threads automatically receive recent room history from SQLite."""
        if engine == "codex":
            last_seq = int(room["codex_last_seen_seq"])
            need_full_intro = last_seq == 0
            using_gw = bool(self.account_pool and self.account_pool.get_active_gateway_config("codex"))
            if using_gw or not self.codex.is_thread_loaded(room.get("codex_thread_id")):
                last_seq = 0
                need_full_intro = True
        elif engine == "antigravity":
            last_seq = int(room["agy_last_seen_seq"])
            need_full_intro = last_seq == 0
            using_gw = bool(self.account_pool and self.account_pool.get_active_gateway_config("antigravity"))
            if using_gw or not self.agy.is_session_loaded(room.get("agy_session_id")):
                last_seq = 0
                need_full_intro = True
        else:
            last_seq = 0
            need_full_intro = True

        msgs = self.store.list_messages(room["id"], after_seq=last_seq)
        if last_seq == 0 and len(msgs) > 40:
            msgs = msgs[-40:]
        latest_seq = msgs[-1]["seq"] if msgs else last_seq

        my_name = ENGINE_LABELS.get(engine, engine)
        peers = [ENGINE_LABELS.get(m, m) for m in room["members"] if m != engine]
        peer_name = "、".join(peers) if peers else "其他伙伴"

        lines: list[str] = []
        if need_full_intro:
            lines.append(
                f"你现在身处多智能体协作群聊「{room['title']}」，你的身份是 **{my_name}**，"
                f"群里还有用户以及 AI 伙伴 **{peer_name}**。当前工作区目录：`{room['workspace_dir']}`。\n"
                f"协作原则：\n"
                f"1. **普通闲聊、问答或简单请求**：像正常群友一样自然简洁作答即可，不要刻意走流程，也不要无故 @ 对方。\n"
                f"2. **复杂任务（开发、改文档、仿真、多文件工程等）**：请根据内容自主决定如何配合，发挥你的长处直接推进或给出清晰分工；严禁与伙伴同时覆盖同一个文件。\n"
                f"3. **自主接力**：如果确实需要某位伙伴接棒执行、对齐方案或交叉核验，在回复中明确 `@对方名称` 即可，系统会自动把接力交给对方。"
            )

        collected_atts: list[dict[str, Any]] = []
        transcript_lines: list[str] = []
        for m in msgs:
            if m["kind"] == "divider":
                txt = (m.get("content") or "").strip()
                if txt and ("加入当前对话" in txt or "移出当前对话" in txt):
                    transcript_lines.append(f"[系统通知]: {txt}")
                continue
            if m["sender"] == engine and not need_full_intro:
                continue
            who = "用户" if m["sender"] == "user" else ENGINE_LABELS.get(m["sender"], "系统")
            body = (m.get("content") or "").strip()
            if body:
                transcript_lines.append(f"[{who}]: {body}")
            if m.get("attachments"):
                collected_atts.extend(m["attachments"])

        if transcript_lines:
            lines.append("### 群聊最新消息记录")
            lines.extend(transcript_lines)
        if role_directive:
            lines.append("### 本轮协作指令")
            lines.append(role_directive)
        if extra_attachments:
            collected_atts.extend(extra_attachments)

        # Deduplicate attachments by path
        seen_paths: set[str] = set()
        unique_atts: list[dict[str, Any]] = []
        for a in collected_atts:
            p = a.get("path", "")
            if p and p not in seen_paths:
                seen_paths.add(p)
                unique_atts.append(a)

        return "\n\n".join(lines), unique_atts, latest_seq

    async def _run_engine_turn(
        self,
        room_id: str,
        engine: str,
        role_directive: str,
        *,
        override_readonly: bool = False,
        extra_attachments: list[dict[str, Any]] | None = None,
        phase_label: str = "",
        fast_live: bool = False,
    ) -> dict[str, Any]:
        room = self.store.get_room(room_id)
        if not room:
            raise ValueError("Room deleted")

        active_model = (
            room["codex_model"] if engine == "codex" else (room["agy_model"] if engine == "antigravity" else "")
        )

        # Proactive threshold-based seamless account switch BEFORE starting the turn
        if self.account_pool and engine in ("antigravity", "codex"):
            try:
                pre_sw = await self.account_pool.ensure_healthy_before_turn(engine, active_model)
                if pre_sw and pre_sw.get("switched"):
                    if engine == "antigravity":
                        self.store.update_room(room_id, agy_session_id=None, agy_last_seen_seq=0)
                    else:
                        self.store.update_room(room_id, codex_thread_id=None, codex_last_seen_seq=0)
                    room = self.store.get_room(room_id) or room
                    eng_name = ENGINE_LABELS.get(engine, engine)
                    detail_s = pre_sw.get("detail") or "额度低于设定下限"
                    to_sum = f"（{pre_sw['to_summary']}）" if pre_sw.get("to_summary") else (
                        f"（余 {pre_sw['to_pct']}%）" if pre_sw.get("to_pct") is not None else ""
                    )
                    if pre_sw.get("reason") == "primary_prefer":
                        div_txt = f"★ {eng_name} {detail_s}，已自动优先切回主账号「{pre_sw['to_label']}」{to_sum}，上下文已自动衔接"
                    else:
                        div_txt = (
                            f"⚡ {eng_name} 账号「{pre_sw['from_label']}」触发切换（{detail_s}），"
                            f"已无缝切换至余量最高的「{pre_sw['to_label']}」{to_sum}，上下文已自动衔接"
                        )
                    div = self.store.add_message(
                        room_id=room_id,
                        sender="system",
                        kind="divider",
                        content=div_txt,
                    )
                    await self.broadcast({"type": "message_created", "message": div})
            except Exception:
                pass

        prompt_text, attachments, latest_seq = self._build_incremental_prompt(
            room, engine, role_directive, extra_attachments
        )

        if engine == "codex":
            eff = "low" if fast_live else room["codex_effort"]
            badge = f"{room['codex_model']} · {eff}"
        elif engine == "antigravity":
            eff = "low" if fast_live else room["agy_effort"]
            badge = f"{room['agy_model']} · {eff}"
        else:
            ecfg = self.extra.get_config(engine) if self.extra else {}
            badge = ecfg.get("model") or engine
        if phase_label:
            badge = f"{badge} · {phase_label}"

        msg_holder: dict[str, Any] = {"msg": None}
        msg_lock = asyncio.Lock()

        async def ensure_msg_created() -> dict[str, Any]:
            if msg_holder["msg"] is not None:
                return msg_holder["msg"]
            async with msg_lock:
                if msg_holder["msg"] is None:
                    created = self.store.add_message(
                        room_id=room_id,
                        sender=engine,
                        kind="chat",
                        content="",
                        thinking="",
                        tool_calls=[],
                        model_badge=badge,
                        status="streaming",
                    )
                    msg_holder["msg"] = created
                    await self.broadcast({"type": "message_created", "message": created})
                return msg_holder["msg"]

        await self._set_engine_busy(room_id, engine, True)

        thinking_buf: list[str] = []
        text_buf: list[str] = []
        tools_map: dict[str, dict[str, Any]] = {}
        tools_order: list[str] = []
        usage_info: dict[str, Any] = {}
        diff_holder: list[str] = []

        async def on_thinking(delta: str) -> None:
            m = await ensure_msg_created()
            thinking_buf.append(delta)
            await self.broadcast(
                {
                    "type": "message_delta",
                    "room_id": room_id,
                    "msg_id": m["id"],
                    "field": "thinking",
                    "delta": delta,
                }
            )

        async def on_text(delta: str) -> None:
            m = await ensure_msg_created()
            text_buf.append(delta)
            await self.broadcast(
                {
                    "type": "message_delta",
                    "room_id": room_id,
                    "msg_id": m["id"],
                    "field": "content",
                    "delta": delta,
                }
            )

        async def on_tool(tc: dict[str, Any]) -> None:
            m = await ensure_msg_created()
            tid = tc.get("id") or uuid.uuid4().hex[:8]
            if tid not in tools_map:
                tools_order.append(tid)
            tools_map[tid] = tc
            ordered = [tools_map[i] for i in tools_order]
            await self.broadcast(
                {
                    "type": "message_tools",
                    "room_id": room_id,
                    "msg_id": m["id"],
                    "tool_calls": ordered,
                }
            )

        async def on_usage(u: dict[str, Any]) -> None:
            usage_info.update(u)

        async def on_diff(d: str) -> None:
            if d:
                diff_holder.append(d)
                await self.broadcast({"type": "workspace_diff", "room_id": room_id, "diff": d})

        status = "done"
        final_text = ""
        final_thinking = ""
        tried_profiles: set[str] = set()
        if self.account_pool and engine in ("antigravity", "codex"):
            tried_profiles.add(self.account_pool.get_pool_view(engine)["active_id"])

        try:
            for _attempt in range(4):
                try:
                    gw_active = (
                        self.account_pool.get_active_gateway_config(engine)
                        if (self.account_pool and engine in ("codex", "antigravity"))
                        else None
                    )
                    if gw_active is not None:
                        res = await self.account_pool.send_gateway_turn(
                            engine,
                            prompt_text=prompt_text,
                            attachments=attachments,
                            model=active_model,
                            effort="low" if fast_live else (room["codex_effort"] if engine == "codex" else room["agy_effort"]),
                            on_thinking=on_thinking,
                            on_text=on_text,
                        )
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                        if engine == "codex":
                            self.store.update_room(room_id, codex_last_seen_seq=latest_seq)
                        else:
                            self.store.update_room(room_id, agy_last_seen_seq=latest_seq)
                    elif engine == "codex":
                        res = await self.codex.send_turn(
                            room_id=room_id,
                            thread_id=room.get("codex_thread_id"),
                            cwd=room["workspace_dir"],
                            prompt_text=prompt_text,
                            attachments=attachments,
                            model=room["codex_model"],
                            effort="low" if fast_live else room["codex_effort"],
                            approval_policy=room["codex_approval"],
                            sandbox="read-only" if override_readonly else room["codex_sandbox"],
                            on_thinking=on_thinking,
                            on_text=on_text,
                            on_tool=on_tool,
                            on_usage=on_usage,
                            on_diff=on_diff,
                        )
                        err_obj = res.get("error")
                        err_str = json.dumps(err_obj, ensure_ascii=False) if isinstance(err_obj, dict) else str(err_obj or "")
                        if (res.get("status") == "failed" or err_str) and is_quota_error_text(err_str):
                            raise RuntimeError(err_str or "Codex quota limit reached")
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                        self.store.update_room(
                            room_id,
                            codex_thread_id=res.get("thread_id"),
                            codex_last_seen_seq=latest_seq,
                        )
                    elif engine == "antigravity":
                        res = await self.agy.send_turn(
                            room_id=room_id,
                            session_id=room.get("agy_session_id"),
                            cwd=room["workspace_dir"],
                            prompt_text=prompt_text,
                            attachments=attachments,
                            model=room["agy_model"],
                            effort="low" if fast_live else room["agy_effort"],
                            mode="plan" if override_readonly else room["agy_mode"],
                            auto_approve=(room["agy_mode"] == "full-auto"),
                            on_thinking=on_thinking,
                            on_text=on_text,
                            on_tool=on_tool,
                            on_usage=on_usage,
                        )
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                        self.store.update_room(
                            room_id,
                            agy_session_id=res.get("session_id"),
                            agy_last_seen_seq=latest_seq,
                        )
                    elif self.extra and engine in EXTRA_SPECS:
                        res = await self.extra.send_turn(
                            engine=engine,
                            cwd=room["workspace_dir"],
                            prompt_text=prompt_text,
                            attachments=attachments,
                            effort="low" if fast_live else "medium",
                            on_thinking=on_thinking,
                            on_text=on_text,
                        )
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                    else:
                        raise RuntimeError(f"未注册的引擎：{engine}")
                    break
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    if (
                        self.account_pool
                        and engine in ("antigravity", "codex")
                        and is_quota_error_text(str(exc))
                    ):
                        sw = await self.account_pool.failover_on_quota_error(
                            engine, active_model, tried_profiles
                        )
                        if sw and sw.get("switched"):
                            tried_profiles.add(sw["to_id"])
                            text_buf.clear()
                            thinking_buf.clear()
                            tools_map.clear()
                            tools_order.clear()
                            if engine == "antigravity":
                                self.store.update_room(room_id, agy_session_id=None, agy_last_seen_seq=0)
                            else:
                                self.store.update_room(room_id, codex_thread_id=None, codex_last_seen_seq=0)
                            room = self.store.get_room(room_id) or room
                            prompt_text, attachments, latest_seq = self._build_incremental_prompt(
                                room, engine, role_directive, extra_attachments
                            )
                            eng_name = ENGINE_LABELS.get(engine, engine)
                            to_sum = f"（{sw['to_summary']}）" if sw.get("to_summary") else (
                                f"（余 {sw['to_pct']}%）" if sw.get("to_pct") is not None else ""
                            )
                            div = self.store.add_message(
                                room_id=room_id,
                                sender="system",
                                kind="divider",
                                content=(
                                    f"⚡ {eng_name} 账号「{sw['from_label']}」触发限流或余额不足，"
                                    f"已无缝切换至「{sw['to_label']}」{to_sum}并自动继续回复"
                                ),
                            )
                            await self.broadcast({"type": "message_created", "message": div})
                            continue
                    raise
        except asyncio.CancelledError:
            final_text = "".join(text_buf).strip() or "（已手动中止）"
            final_thinking = "".join(thinking_buf).strip()
            status = "stopped"
        except Exception as exc:
            final_text = ("".join(text_buf).strip() + f"\n\n⚠️ 执行出错: {exc}").strip()
            final_thinking = "".join(thinking_buf).strip()
            status = "error"
        finally:
            await self._set_engine_busy(room_id, engine, False)
            if self.account_pool and engine in ("antigravity", "codex"):
                self.account_pool.schedule_post_turn_refresh(engine)

        msg = await ensure_msg_created()
        msg_id = msg["id"]
        ordered_tools = [tools_map[i] for i in tools_order]
        updated = self.store.update_message(
            msg_id,
            content=final_text,
            thinking=final_thinking,
            tool_calls=ordered_tools,
            meta={"usage": usage_info, "diff": diff_holder[-1] if diff_holder else ""},
            status=status,
        )
        await self.broadcast({"type": "message_updated", "message": updated})
        await self.broadcast(
            {
                "type": "desktop_notify",
                "title": f"{ENGINE_LABELS.get(engine, engine)} 发来回复",
                "body": final_text[:120],
                "engine": engine,
                "urgent": False,
                "room_id": room_id,
            }
        )
        return updated or msg

    def _detect_peer_handoff(self, sender: str, text: str, members: list[str]) -> str | None:
        """Check whether an agent deliberately @-mentioned its peer to hand off or align."""
        peer = "antigravity" if sender == "codex" else "codex"
        if peer not in members or not text:
            return None
        # Avoid matching backticked self-instructions like `@Antigravity`
        cleaned = re.sub(r"`[^`]*`", "", text)
        if peer == "codex" and MENTION_CODEX_RE.search(cleaned):
            return "codex"
        if peer == "antigravity" and MENTION_AGY_RE.search(cleaned):
            return "antigravity"
        return None

    async def _run_organic_handoffs(
        self,
        room_id: str,
        recent_msgs: list[dict[str, Any]],
        members: list[str],
        max_rounds: int = 2,
    ) -> None:
        """Follow agent-initiated @peer handoffs naturally, bounded to avoid loops."""
        frontier = list(recent_msgs)
        for _ in range(max_rounds):
            next_targets: list[str] = []
            for m in frontier:
                if not m or m.get("status") != "done":
                    continue
                target = self._detect_peer_handoff(
                    m.get("sender", ""), m.get("content", ""), members
                )
                if target and target not in next_targets:
                    next_targets.append(target)
            if not next_targets:
                break
            if len(next_targets) == 1:
                nxt = await self._run_engine_turn(
                    room_id,
                    next_targets[0],
                    "伙伴刚刚在群里 @ 了你，请自然承接对方的协作请求或给出核查结论；如已闭环则直接收尾，不必再 @ 对方。",
                )
                frontier = [nxt]
            else:
                res = await asyncio.gather(
                    *(
                        self._run_engine_turn(
                            room_id,
                            t,
                            "伙伴刚刚在群里 @ 了你，请自然承接对方的协作请求或给出核查结论；如已闭环则直接收尾，不必再 @ 对方。",
                        )
                        for t in next_targets
                    )
                )
                frontier = list(res)

    async def _dispatch_room_turn(
        self,
        room_id: str,
        user_msg: dict[str, Any],
        forced_targets: list[str] | None = None,
        live_mode: bool = False,
    ) -> None:
        room = self.store.get_room(room_id)
        if not room:
            return
        members = room["members"]
        text = user_msg.get("content", "")
        mentions = forced_targets if forced_targets else self.parse_mentions(text, members)

        live_hint = (
            "【实时语音通话模式】用户正通过麦克风与你实时口头对话。请用自然亲切、口语化的中文回复，精炼控制在 2~4 句话内（避免朗读不便的 Markdown 表格、星号或大段代码）；如果群里还有另一位伙伴，你们各抒己见、不必客套重复。"
            if live_mode
            else ""
        )

        # Case 1: Single-member room (1-on-1 chat)
        if len(members) == 1:
            await self._run_engine_turn(room_id, members[0], live_hint, fast_live=live_mode)
            return

        # Case 2: Explicit single @mention -> wake only that member (still allow organic peer handoff if it @s peer)
        if len(mentions) == 1:
            target = mentions[0]
            dir_text = f"{live_hint}\n用户直接 @ 了你，请直接回应并完成要求。".strip()
            msg = await self._run_engine_turn(room_id, target, dir_text, fast_live=live_mode)
            await self._run_organic_handoffs(room_id, [msg], members, max_rounds=1 if live_mode else 2)
            return

        # Case 3: Group chat with multiple members (no specific single @ or @全体)
        collab = room.get("collab_mode", "natural")
        blind = bool(room.get("blind_proposal", False))

        # Live voice mode or Natural Concurrent Collaboration
        if live_mode or collab in ("natural", "free_chat"):
            directive = live_hint or (
                "独立回复用户的消息（盲写模式，先给出你的独立观点或方案）。"
                if blind
                else ""
            )
            results = await asyncio.gather(
                *(self._run_engine_turn(room_id, eng, directive, fast_live=live_mode) for eng in members)
            )
            if not live_mode:
                await self._run_organic_handoffs(room_id, list(results), members, max_rounds=2)
            return

        # Optional Structured Modes: confirm_first OR pipeline
        div1 = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content="双核正在只读对齐分工方案",
        )
        await self.broadcast({"type": "message_created", "message": div1})

        if blind:
            await asyncio.gather(
                self._run_engine_turn(
                    room_id,
                    "antigravity",
                    "【分工讨论·盲写只读】请先只读调研需求，给出你建议的整体方案以及 Antigravity 与 Codex 各自最合适的分工（严禁修改文件）。",
                    override_readonly=True,
                    phase_label="方案对齐",
                ),
                self._run_engine_turn(
                    room_id,
                    "codex",
                    "【分工讨论·盲写只读】请先只读调研需求，给出你建议的整体方案以及 Codex 与 Antigravity 各自最合适的分工（严禁修改文件）。",
                    override_readonly=True,
                    phase_label="方案对齐",
                ),
            )
        else:
            await self._run_engine_turn(
                room_id,
                "antigravity",
                "【分工讨论·只读】请先分析任务类型并提出最优分工建议：明确你（Antigravity）负责什么、建议 Codex 负责什么、各自产出哪些互不冲突的文件以及如何交叉验证。本轮严禁修改文件，简洁说清即可。",
                override_readonly=True,
                phase_label="提案分工",
            )
            await self._run_engine_turn(
                room_id,
                "codex",
                "【分工确认·只读】请审阅 Antigravity 的分工建议：如有更优分工或风险直接指出并定稿最终分工（确保同一文件只有单一写入者）。本轮严禁修改文件，简洁确认即可。",
                override_readonly=True,
                phase_label="确认分工",
            )

        if collab == "confirm_first":
            card = self.store.add_message(
                room_id=room_id,
                sender="system",
                kind="plan_card",
                content="双方已完成分工对齐。点击下方「批准开工」后，两位成员将按商定分工并行执行并自动交叉验证。",
                meta={"plan_status": "waiting"},
            )
            await self.broadcast({"type": "message_created", "message": card})
            return

        # Structured pipeline mode: auto execute & cross-verify
        await self.execute_agreed_plan(room_id, swapped=False)

    async def execute_agreed_plan(self, room_id: str, swapped: bool = False) -> None:
        room = self.store.get_room(room_id)
        if not room:
            return
        self.create_git_checkpoint(room["workspace_dir"])

        swap_note = (
            "（注意：群主已点击「互换角色」，请接手原本分配给对方的那一部分任务！）"
            if swapped
            else ""
        )
        div2 = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content="阶段 2/3 · 双核按商定分工并行开工（严格遵守单文件单写入者原则）",
        )
        await self.broadcast({"type": "message_created", "message": div2})

        await asyncio.gather(
            self._run_engine_turn(
                room_id,
                "antigravity",
                f"【正式开工】分工已确认{swap_note}。请立即动手完成分配给 Antigravity 的部分，完成后在群里清晰汇报产出的具体文件路径与验证结果。严禁触碰分配给 Codex 负责写入的文件。",
                phase_label="执行任务",
            ),
            self._run_engine_turn(
                room_id,
                "codex",
                f"【正式开工】分工已确认{swap_note}。请立即动手完成分配给 Codex 的部分，完成后在群里清晰汇报产出的具体文件路径与验证结果。严禁触碰分配给 Antigravity 负责写入的文件。",
                phase_label="执行任务",
            ),
        )

        div3 = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content="阶段 3/3 · 交叉验证中（双方互查产出、验证数据/代码/逻辑并收口）",
        )
        await self.broadcast({"type": "message_created", "message": div3})

        await self._run_engine_turn(
            room_id,
            "codex",
            "【交叉验证】请独立检查 Antigravity 刚才交付的文件与结论（查逻辑漏洞、公式/数值一致性、边界条件或运行测试）。若完全通过请明确给出「验证通过」；若发现具体问题请直接指出位置与修复建议。",
            phase_label="交叉验证",
        )
        await self._run_engine_turn(
            room_id,
            "antigravity",
            "【交叉验证与终局汇总】请独立审查 Codex 刚才的产出，同时吸收 Codex 对你的核查意见；如有明确小问题请顺手修完并复核，最后向群主输出一份简明清晰的「最终交付汇总 + 文件路径清单」。",
            phase_label="交叉验证",
        )

        await self.broadcast(
            {
                "type": "desktop_notify",
                "title": f"群聊「{room['title']}」任务已交付",
                "body": "Codex 与 Antigravity 已完成分工执行和交叉验证，请查看最终汇总。",
                "engine": "system",
                "urgent": False,
                "room_id": room_id,
            }
        )

    async def trigger_manual_cross_review(self, room_id: str) -> None:
        div = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content="已发起手动交叉评审（Codex ↔ Antigravity 互相独立审查最新成果）",
        )
        await self.broadcast({"type": "message_created", "message": div})
        await self._run_engine_turn(
            room_id,
            "codex",
            "【交叉评审】请严格独立审查本工作区及群内最新改动，重点找出逻辑缺陷、性能隐患、公式/边界错误或遗漏要求。",
            override_readonly=True,
            phase_label="交叉评审",
        )
        await self._run_engine_turn(
            room_id,
            "antigravity",
            "【交叉评审】请结合最新代码/文档和 Codex 的评审意见，补充你的独立审查发现并给出最终改进清单。",
            override_readonly=True,
            phase_label="交叉评审",
        )

    async def quote_to_peer(
        self, room_id: str, msg_id: str, target_engine: str, include_thinking: bool
    ) -> dict[str, Any]:
        src = self.store.get_message(msg_id)
        if not src:
            raise ValueError("Source message not found")
        who = "Codex" if src["sender"] == "codex" else ("Antigravity" if src["sender"] == "antigravity" else "群主")
        quoted = f"@{target_engine} 请重点参考 {who} 的以下内容：\n"
        if include_thinking and src.get("thinking"):
            quoted += f"\n> [引用思考过程]\n> {src['thinking'][:2000]}\n"
        if src.get("content"):
            quoted += f"\n> [引用发言]\n> {src['content'][:2500]}\n"
        return await self.handle_user_message(
            room_id, quoted, [], forced_targets=[target_engine]
        )

    @staticmethod
    def create_git_checkpoint(workspace_dir: str) -> str | None:
        p = Path(workspace_dir)
        if not (p / ".git").exists():
            return None
        try:
            res = subprocess.run(
                ["git", "stash", "create", "dual-agent-desk-checkpoint"],
                cwd=str(p),
                capture_output=True,
                text=True,
                timeout=8,
            )
            sha = res.stdout.strip()
            if sha:
                subprocess.run(
                    ["git", "stash", "store", "-m", "dual-agent-desk-checkpoint", sha],
                    cwd=str(p),
                    capture_output=True,
                    timeout=8,
                )
                return sha
        except Exception:
            pass
        return None

    @staticmethod
    def get_workspace_git_diff(workspace_dir: str) -> dict[str, Any]:
        p = Path(workspace_dir)
        if not (p / ".git").exists():
            return {"is_git": False, "status": "", "diff": ""}
        try:
            st = subprocess.run(
                ["git", "status", "--short"],
                cwd=str(p),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
            ).stdout
            df = subprocess.run(
                ["git", "diff", "--no-color"],
                cwd=str(p),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            ).stdout
            return {"is_git": True, "status": st, "diff": df[:60000]}
        except Exception as exc:
            return {"is_git": True, "status": str(exc), "diff": ""}
