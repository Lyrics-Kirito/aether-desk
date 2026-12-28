"""Group-chat coordinator & auto-delegation orchestrator for Codex × Antigravity."""

from __future__ import annotations

import asyncio
import json
import re
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable

from .account_pool import SUPPORTED_ENGINES, AccountPoolManager, is_quota_error_text
from .agy_adapter import AntigravityAdapter
from .codex_adapter import CodexAdapter
from .extra_engines import EXTRA_SPECS, ExtraEngineManager
from .store import Store, normalize_collab_mode, normalize_relay_order, normalize_thought_share
from .worktree_mgr import GitWorktreeManager, WorkspaceMemoryManager

CIRCLED_NUMS = ("①", "②", "③", "④", "⑤", "⑥", "⑦", "⑧")

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]

MENTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "codex": re.compile(r"@(?:codex|gpt)\b", re.IGNORECASE),
    "antigravity": re.compile(r"@(?:antigravity|agy|gemini)\b", re.IGNORECASE),
    "claude": re.compile(r"@(?:claude|claude\s*code)\b", re.IGNORECASE),
    "muse": re.compile(r"@(?:muse|muse\s*code|muse\s*spark)\b", re.IGNORECASE),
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
    "muse": "Muse",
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
        worktree_mgr: GitWorktreeManager | None = None,
        memory_mgr: WorkspaceMemoryManager | None = None,
        checkpoint_mgr: Any = None,
        inbox_mgr: Any = None,
    ) -> None:
        self.store = store
        self.codex = codex
        self.agy = agy
        self.extra = extra
        self.account_pool = account_pool
        self.worktree_mgr = worktree_mgr
        self.memory_mgr = memory_mgr
        self.checkpoint_mgr = checkpoint_mgr
        self.inbox_mgr = inbox_mgr
        self.broadcast = broadcast
        self._room_tasks: dict[str, asyncio.Task[None]] = {}
        self._engine_tasks: dict[str, dict[str, asyncio.Task[None]]] = {}
        self._engine_queues: dict[str, dict[str, list[dict[str, Any]]]] = {}
        self._pending_queue: dict[str, list[dict[str, Any]]] = {}
        self._engine_live_state: dict[str, dict[str, dict[str, Any]]] = {}
        self._relay_tasks: dict[str, asyncio.Task[None]] = {}
        self._relay_queues: dict[str, list[dict[str, Any]]] = {}
        self._pending_approvals: dict[str, asyncio.Future[str]] = {}
        self._pending_approval_meta: dict[str, dict[str, Any]] = {}
        self._active_engines: dict[str, set[str]] = {}
        self._steered_msg_ids: dict[str, dict[str, set[str]]] = {}

        self.codex.set_callbacks(self._request_approval, self.broadcast)
        self.agy.set_callbacks(self._request_approval, self.broadcast)

    async def _request_approval(self, req: dict[str, Any]) -> str:
        aid = req["id"]
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[str] = loop.create_future()
        self._pending_approvals[aid] = fut
        self._pending_approval_meta[aid] = req
        await self.broadcast({"type": "approval_request", "approval": req})
        if self.inbox_mgr is not None:
            rid = str(req.get("room_id") or "")
            rm_obj = self.store.get_room(rid) if rid else None
            notif = self.inbox_mgr.push(
                kind="approval",
                room_id=rid,
                room_title=(rm_obj or {}).get("title", "当前会话"),
                engine=str(req.get("engine") or "system"),
                title=str(req.get("title") or "需要权限审批"),
                body=str(req.get("detail") or "")[:140],
                urgent=True,
            )
            await self.broadcast(
                {
                    "type": "inbox_notification",
                    "notification": notif,
                    "inbox": self.inbox_mgr.list_inbox(),
                }
            )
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
            return await fut
        except asyncio.CancelledError:
            return "cancel"
        finally:
            self._pending_approvals.pop(aid, None)
            self._pending_approval_meta.pop(aid, None)
            if self.inbox_mgr is not None:
                rid = str(req.get("room_id") or "")
                if rid:
                    st_next = "running" if self._active_engines.get(rid) else "idle"
                    self.inbox_mgr.set_room_status(rid, st_next)
                    await self.broadcast(
                        {
                            "type": "room_statuses_updated",
                            "room_statuses": self.inbox_mgr.get_room_statuses(),
                        }
                    )
            await self.broadcast({"type": "approval_resolved", "id": aid})

    def resolve_approval(self, approval_id: str, decision: str) -> bool:
        fut = self._pending_approvals.get(approval_id)
        if fut and not fut.done():
            fut.set_result(decision)
            return True
        return False

    def list_pending_approvals(self) -> list[dict[str, Any]]:
        return list(self._pending_approval_meta.values())

    def _dismiss_pending_approvals(
        self, room_id: str, engine: str | None = None
    ) -> None:
        """Auto-cancel any lingering approval cards when a room stops or an engine turn finishes."""
        for aid, meta in list(self._pending_approval_meta.items()):
            if meta.get("room_id") != room_id:
                continue
            if engine and meta.get("engine") != engine:
                continue
            fut = self._pending_approvals.get(aid)
            if fut and not fut.done():
                fut.set_result("cancel")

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

    def _build_reply_meta(
        self, room_id: str, reply_to: dict[str, Any] | None
    ) -> dict[str, Any] | None:
        if not isinstance(reply_to, dict):
            return None
        msg_id = str(reply_to.get("msg_id") or "").strip()
        selected_text = str(reply_to.get("selected_text") or "").strip()
        from_thinking = bool(reply_to.get("from_thinking"))
        src = self.store.get_message(msg_id) if msg_id else None
        if src and src.get("room_id") != room_id:
            src = None
        if not src and not selected_text:
            return None
        sender = str((src or {}).get("sender") or reply_to.get("sender") or "")
        sender_name = (
            "我"
            if sender == "user"
            else ENGINE_LABELS.get(sender, str(reply_to.get("sender_name") or sender or "系统"))
        )
        if selected_text:
            compact = re.sub(r"\s+", " ", selected_text)
            excerpt = compact[:140] + ("…" if len(compact) > 140 else "")
            has_thinking = bool(((src or {}).get("thinking") or "").strip())
            inc_think = bool(reply_to.get("include_thinking")) and has_thinking
            return {
                "msg_id": src["id"] if src else "",
                "sender": sender,
                "sender_name": sender_name,
                "excerpt": excerpt,
                "selected_text": selected_text[:3000],
                "is_selection": True,
                "from_thinking": from_thinking,
                "has_thinking": has_thinking,
                "include_thinking": inc_think,
            }
        assert src is not None
        raw = (src.get("content") or src.get("thinking") or "").strip()
        compact = re.sub(r"\s+", " ", raw)
        excerpt = compact[:120] + ("…" if len(compact) > 120 else "")
        has_thinking = bool((src.get("thinking") or "").strip())
        inc_think = bool(reply_to.get("include_thinking")) and has_thinking
        return {
            "msg_id": src["id"],
            "sender": sender,
            "sender_name": sender_name,
            "excerpt": excerpt or "（无文本内容）",
            "is_selection": False,
            "has_thinking": has_thinking,
            "include_thinking": inc_think,
        }

    def _format_reply_context_block(self, rt: dict[str, Any]) -> str:
        """Render quoted full message OR exact user-selected excerpt (and optional thinking) for ALL engines."""
        src = self.store.get_message(str(rt.get("msg_id") or "")) if rt.get("msg_id") else None
        qsender = str((src or {}).get("sender") or rt.get("sender") or "")
        qwho = "用户" if qsender == "user" else ENGINE_LABELS.get(qsender, rt.get("sender_name") or "伙伴")
        sel = str(rt.get("selected_text") or "").strip()
        qthinking = ((src or {}).get("thinking") or "").strip() if rt.get("include_thinking") else ""
        if sel:
            src_hint = "（来自其思考过程）" if rt.get("from_thinking") else ""
            parts = [f"（引用了 {qwho} 历史消息中的选中片段{src_hint}，请重点针对该选段回应）"]
            sel_lines = "\n".join(f"> {ln}" for ln in sel[:3000].splitlines())
            parts.append(f"> [被引用选段]\n{sel_lines}")
            if qthinking:
                t_lines = "\n".join(f"> {ln}" for ln in qthinking[:1800].splitlines())
                parts.append(f"> [关联思考过程]\n{t_lines}")
            return "\n".join(parts)

        qcontent = ((src or {}).get("content") or rt.get("excerpt") or "").strip()
        parts = [f"（引用了 {qwho} 的历史消息）"]
        if qcontent:
            q_lines = "\n".join(f"> {ln}" for ln in qcontent[:2600].splitlines())
            parts.append(f"> [被引用内容]\n{q_lines}")
        if qthinking:
            t_lines = "\n".join(f"> {ln}" for ln in qthinking[:1800].splitlines())
            parts.append(f"> [被引用思考过程]\n{t_lines}")
        return "\n".join(parts)

    def get_room_busy(self, room_id: str) -> list[str]:
        return sorted(self._active_engines.get(room_id, set()))

    def get_room_queued(self, room_id: str) -> dict[str, int]:
        """Count visible user-queued messages per engine so the busy pill `排队 N` ALWAYS
        matches the visible queue strip (no invisible internal handoff ghost counts!)."""
        counts: dict[str, int] = {}
        for qit in self._pending_queue.get(room_id, []):
            for eng in qit.get("targets") or []:
                counts[eng] = counts.get(eng, 0) + 1
        return counts

    @staticmethod
    def _is_queue_item_locked(qit: dict[str, Any]) -> bool:
        if not qit.get("editing"):
            return False
        since = float(qit.get("editing_since") or 0.0)
        if since and (time.time() - since) > 120.0:
            qit["editing"] = False
            return False
        return True

    def _can_steer_engine(
        self, room_id: str, room: dict[str, Any] | None, engine: str
    ) -> bool:
        """True when `engine` is actively running AND supports native mid-turn live steering."""
        if engine not in ("codex", "antigravity"):
            return False
        if not self._is_engine_running(room_id, engine):
            return False
        if self.account_pool and self.account_pool.get_active_gateway_config(engine) is not None:
            return False
        return True

    @staticmethod
    def _make_target_meta(
        members: list[str], target_engines: list[str]
    ) -> dict[str, Any]:
        """Record which engines a user message targets so the UI can badge targeted requests
        and non-targeted peers see it as read-only background context without executing it."""
        clean = [m for m in members if m in (target_engines or [])]
        if not clean:
            clean = list(target_engines or [])
        is_targeted = len(members) > 1 and 0 < len(clean) < len(members)
        return {
            "target_engines": clean,
            "is_targeted": is_targeted,
        }

    def get_room_queue_items(self, room_id: str) -> list[dict[str, Any]]:
        room = self.store.get_room(room_id)
        out: list[dict[str, Any]] = []
        for qit in self._pending_queue.get(room_id, []):
            targs = list(qit.get("targets") or [])
            steerable = [e for e in targs if self._can_steer_engine(room_id, room, e)]
            out.append(
                {
                    "id": qit["id"],
                    "targets": targs,
                    "started_targets": list(qit.get("started_targets") or []),
                    "content": qit.get("content") or "",
                    "posted": bool(qit.get("posted_msg_id")),
                    "is_relay": bool(qit.get("relay_order")),
                    "editing": self._is_queue_item_locked(qit),
                    "steerable_engines": steerable,
                    "can_steer_codex": ("codex" in steerable),
                    "can_steer_agy": ("antigravity" in steerable),
                    "created_at": qit.get("created_at") or 0.0,
                }
            )
        return out

    def _is_engine_running(self, room_id: str, engine: str) -> bool:
        t = self._engine_tasks.get(room_id, {}).get(engine)
        return bool(t and not t.done())

    def is_engine_busy_anywhere(self, engine: str) -> bool:
        for room_tasks in self._engine_tasks.values():
            t = room_tasks.get(engine)
            if t and not t.done():
                return True
        for active_set in self._active_engines.values():
            if engine in active_set:
                return True
        return False

    async def _broadcast_busy_state(self, room_id: str) -> None:
        await self.broadcast(
            {
                "type": "room_busy",
                "room_id": room_id,
                "engines": self.get_room_busy(room_id),
                "queued": self.get_room_queued(room_id),
                "queue_items": self.get_room_queue_items(room_id),
            }
        )

    async def _ensure_queue_item_posted(
        self, room_id: str, qit: dict[str, Any]
    ) -> dict[str, Any]:
        """Materialize a queued user message into SQLite & chat stream right when it starts executing."""
        existing_id = qit.get("posted_msg_id")
        if existing_id:
            existing = self.store.get_message(existing_id)
            if existing:
                return existing
        room = self.store.get_room(room_id)
        members = list(room["members"]) if room else []
        orig_targets = list(qit.get("original_targets") or qit.get("targets") or [])
        msg_meta: dict[str, Any] = self._make_target_meta(members, orig_targets) if members else {}
        if qit.get("fast_live"):
            msg_meta["live"] = True
        if qit.get("reply_meta"):
            msg_meta["reply_to"] = qit["reply_meta"]
        user_msg = self.store.add_message(
            room_id=room_id,
            sender="user",
            kind="chat",
            content=str(qit.get("content") or ""),
            attachments=list(qit.get("attachments") or []),
            meta=msg_meta,
            status="done",
        )
        qit["posted_msg_id"] = user_msg["id"]
        await self.broadcast({"type": "message_created", "message": user_msg})
        return user_msg

    async def _wake_idle_targets_for_queue(self, room_id: str) -> None:
        """After unlocking an edited queue item, immediately start any target engine that finished while editing."""
        pq = self._pending_queue.get(room_id, [])
        for qit in list(pq):
            if self._is_queue_item_locked(qit):
                continue
            if qit.get("relay_order"):
                continue
            idle_targs = [e for e in (qit.get("targets") or []) if not self._is_engine_running(room_id, e)]
            if not idle_targs:
                continue
            await self._ensure_queue_item_posted(room_id, qit)
            started_list = qit.setdefault("started_targets", [])
            for eng in idle_targs:
                if eng not in started_list:
                    started_list.append(eng)
            qit["targets"] = [t for t in qit["targets"] if t not in idle_targs]
            if not qit["targets"] and qit in pq:
                pq.remove(qit)
            await self._broadcast_busy_state(room_id)
            await self._dispatch_targets_parallel(
                room_id,
                idle_targs,
                role_directive=str(qit.get("role_directive") or ""),
                steer_text="",
                fast_live=bool(qit.get("fast_live", False)),
                allow_handoff=bool(qit.get("allow_handoff", True)),
                handoff_rounds=int(qit.get("handoff_rounds", 2)),
            )
        await self._maybe_start_pending_relay(room_id)

    async def update_queue_item(
        self,
        room_id: str,
        item_id: str,
        new_content: str | None = None,
        *,
        editing: bool | None = None,
    ) -> dict[str, Any] | None:
        for qit in self._pending_queue.get(room_id, []):
            if qit["id"] != item_id:
                continue
            if new_content is not None:
                txt = (new_content or "").strip()
                if not txt:
                    return None
                qit["content"] = txt
                if qit.get("posted_msg_id"):
                    upd = self.store.update_message(qit["posted_msg_id"], content=txt)
                    if upd:
                        await self.broadcast({"type": "message_updated", "message": upd})
            unlocked_now = False
            if editing is not None:
                was_editing = bool(qit.get("editing"))
                qit["editing"] = bool(editing)
                qit["editing_since"] = time.time() if editing else 0.0
                unlocked_now = was_editing and not bool(editing)
            elif new_content is not None and qit.get("editing"):
                qit["editing"] = False
                qit["editing_since"] = 0.0
                unlocked_now = True

            await self._broadcast_busy_state(room_id)
            item_view = next(
                (x for x in self.get_room_queue_items(room_id) if x["id"] == item_id),
                None,
            )
            if unlocked_now:
                await self._wake_idle_targets_for_queue(room_id)
            return item_view or {"id": item_id, "unlocked": unlocked_now}
        return None

    async def delete_queue_item(self, room_id: str, item_id: str) -> bool:
        qlist = self._pending_queue.get(room_id, [])
        for i, qit in enumerate(qlist):
            if qit["id"] == item_id:
                qlist.pop(i)
                # If this message was ALREADY posted for another idle peer, shrink its target_engines badge cleanly
                posted_id = qit.get("posted_msg_id")
                withdrawn_targs = set(qit.get("targets") or [])
                if posted_id and withdrawn_targs:
                    existing = self.store.get_message(posted_id)
                    room = self.store.get_room(room_id)
                    if existing and room:
                        meta = dict(existing.get("meta") or {})
                        cur_t = list(meta.get("target_engines") or room["members"])
                        rem_t = [e for e in cur_t if e not in withdrawn_targs]
                        if rem_t:
                            meta.update(self._make_target_meta(room["members"], rem_t))
                            upd = self.store.update_message(posted_id, meta=meta)
                            if upd:
                                await self.broadcast({"type": "message_updated", "message": upd})
                await self._broadcast_busy_state(room_id)
                return True
        return False

    async def steer_queue_item(
        self,
        room_id: str,
        item_id: str,
        engine: str | None = None,
        engines: list[str] | None = None,
    ) -> dict[str, Any]:
        """Immediately steer 1, multiple, or ALL running target engines (Codex & Antigravity!)
        with a queued message so they keep doing their current work while incorporating the new guidance."""
        room = self.store.get_room(room_id)
        if not room:
            return {"ok": False, "error": "会话不存在"}
        qlist = self._pending_queue.get(room_id, [])
        idx = next((i for i, q in enumerate(qlist) if q["id"] == item_id), -1)
        if idx < 0:
            return {"ok": False, "error": "该排队消息已开始执行或已撤回"}
        qit = qlist[idx]
        qit["editing"] = False
        qit["editing_since"] = 0.0
        q_targets = list(qit.get("targets") or [])

        # Resolve selected engines: explicit list, "all", single engine, or default all steerable targets
        if engines:
            if "all" in engines:
                req_targets = list(q_targets)
            else:
                req_targets = [e for e in engines if e in q_targets]
        elif engine == "all":
            req_targets = list(q_targets)
        elif engine:
            req_targets = [engine] if engine in q_targets else []
        else:
            req_targets = [e for e in q_targets if self._can_steer_engine(room_id, room, e)] or list(q_targets)

        if not req_targets:
            return {"ok": False, "error": "该排队消息的目标不包含所选伙伴"}

        user_msg = await self._ensure_queue_item_posted(room_id, qit)
        steer_text = str(qit.get("content") or "")
        if qit.get("reply_meta"):
            steer_text = f"{self._format_reply_context_block(qit['reply_meta'])}\n\n{steer_text}".strip()

        steered_engs: list[str] = []
        started_engs: list[str] = []
        unsupported_engs: list[str] = []

        for eng in req_targets:
            # If this engine already became idle before click, launch it directly!
            if not self._is_engine_running(room_id, eng):
                qit["targets"] = [t for t in qit["targets"] if t != eng]
                if eng not in qit.setdefault("started_targets", []):
                    qit["started_targets"].append(eng)
                await self._dispatch_engine_job(
                    room_id,
                    eng,
                    {
                        "role_directive": str(qit.get("role_directive") or ""),
                        "override_readonly": False,
                        "phase_label": "",
                        "fast_live": False,
                        "allow_handoff": True,
                        "handoff_rounds": 2,
                        "steer_text": "",
                    },
                )
                started_engs.append(eng)
                continue

            if eng == "codex":
                tid = room.get("codex_thread_id") or self.codex.get_active_thread_id(room_id)
                if not tid:
                    for _ in range(15):
                        await asyncio.sleep(0.15)
                        tid = self.codex.get_active_thread_id(room_id)
                        if tid or not self._is_engine_running(room_id, eng):
                            break
                if tid and await self.codex.steer_thread(tid, steer_text):
                    qit["targets"] = [t for t in qit["targets"] if t != eng]
                    if eng not in qit.setdefault("started_targets", []):
                        qit["started_targets"].append(eng)
                    self._steered_msg_ids.setdefault(room_id, {}).setdefault("codex", set()).add(user_msg["id"])
                    steered_engs.append(eng)
                else:
                    unsupported_engs.append(eng)
            elif eng == "antigravity":
                sid = room.get("agy_session_id") or self.agy.get_active_session_id(room_id)
                if not sid:
                    for _ in range(15):
                        await asyncio.sleep(0.15)
                        sid = self.agy.get_active_session_id(room_id)
                        if sid or not self._is_engine_running(room_id, eng):
                            break
                if sid and await self.agy.steer_session(sid, steer_text):
                    qit["targets"] = [t for t in qit["targets"] if t != eng]
                    if eng not in qit.setdefault("started_targets", []):
                        qit["started_targets"].append(eng)
                    self._steered_msg_ids.setdefault(room_id, {}).setdefault("antigravity", set()).add(user_msg["id"])
                    steered_engs.append(eng)
                else:
                    unsupported_engs.append(eng)
            else:
                unsupported_engs.append(eng)

        if not qit["targets"] and qit in qlist:
            qlist.remove(qit)
        await self._broadcast_busy_state(room_id)

        if steered_engs or started_engs:
            parts: list[str] = []
            if steered_engs:
                s_names = "、".join(ENGINE_LABELS.get(e, e) for e in steered_engs)
                parts.append(f"已实时引导注入运行中的 {s_names}（继续当前任务并同步处理新要求）")
            if started_engs:
                k_names = "、".join(ENGINE_LABELS.get(e, e) for e in started_engs)
                parts.append(f"已立即启动刚空闲的 {k_names}")
            if unsupported_engs:
                u_names = "、".join(ENGINE_LABELS.get(e, e) for e in unsupported_engs)
                parts.append(f"{u_names} 继续保留排队待本轮完成自动执行")
            div = self.store.add_message(
                room_id=room_id,
                sender="system",
                kind="divider",
                content="⚡ " + "；".join(parts) + "。",
            )
            await self.broadcast({"type": "message_created", "message": div})
            return {
                "ok": True,
                "mode": "steered" if steered_engs else "started",
                "steered": steered_engs,
                "started": started_engs,
                "remaining": list(qit.get("targets") or []),
                "message": user_msg,
            }

        u_names = "、".join(ENGINE_LABELS.get(e, e) for e in unsupported_engs) or "所选伙伴"
        return {
            "ok": False,
            "error": f"{u_names} 当前节点暂不支持运行中实时插话，已保留在队列中待本轮完成后自动执行。",
        }

    async def handle_user_message(
        self,
        room_id: str,
        text: str,
        attachments: list[dict[str, Any]],
        forced_targets: list[str] | None = None,
        live_mode: bool = False,
        reply_to: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        room = self.store.get_room(room_id)
        if not room:
            raise ValueError("Room not found")

        members = list(room["members"])
        reply_meta = self._build_reply_meta(room_id, reply_to)

        # In real-time live voice barge-in mode, interrupt active speech for snappy turn-taking
        if live_mode and self.get_room_busy(room_id):
            await self.stop_room(room_id)

        explicit_targets = (
            [m for m in forced_targets if m in members]
            if forced_targets
            else self.parse_mentions(text, members)
        )
        busy_set = {m for m in members if self._is_engine_running(room_id, m)}
        active_relay = self._relay_tasks.get(room_id)
        relay_running = bool(active_relay and not active_relay.done())

        # Smart Busy-Avoidance Routing (免打扰运行中成员):
        # - Single member room -> that member;
        # - Explicit @mention or explicit targets -> exact requested targets;
        # - Group chat with NO @ when SOME are busy & SOME are idle -> auto-route ONLY to IDLE members!
        # - Group chat with NO @ when ALL are busy -> queue cleanly into editable pre-send queue!
        if len(members) == 1:
            effective_targets = [members[0]]
        elif explicit_targets:
            effective_targets = [m for m in members if m in explicit_targets]
        else:
            idle_members = [m for m in members if m not in busy_set]
            effective_targets = idle_members if (idle_members and busy_set) else list(members)

        live_hint = (
            "【实时语音通话模式】用户正通过麦克风与你实时口头对话。请用自然亲切、口语化的中文回复，精炼控制在 2~4 句话内（避免朗读不便的 Markdown 表格、星号或大段代码）；如果群里还有另一位伙伴，你们各抒己见、不必客套重复。"
            if live_mode
            else ""
        )
        collab = normalize_collab_mode(room.get("collab_mode"))
        blind = bool(room.get("blind_proposal", False))

        # Relay Mode (multi-target group message in 接力串联)
        if not live_mode and collab == "relay" and len(effective_targets) >= 2:
            full_order = normalize_relay_order(members, room.get("relay_order"))
            order = [e for e in full_order if e in effective_targets] or list(effective_targets)
            if relay_running or any(e in busy_set for e in order):
                # Hold in editable pre-send queue until current relay / busy members finish!
                qit = {
                    "id": uuid.uuid4().hex[:10],
                    "targets": list(order),
                    "original_targets": list(order),
                    "started_targets": [],
                    "relay_order": list(order),
                    "content": text,
                    "attachments": list(attachments or []),
                    "reply_meta": reply_meta,
                    "role_directive": "",
                    "fast_live": False,
                    "editing": False,
                    "editing_since": 0.0,
                    "posted_msg_id": None,
                    "created_at": time.time(),
                }
                self._pending_queue.setdefault(room_id, []).append(qit)
                await self._broadcast_busy_state(room_id)
                return {"queued": True, "id": qit["id"], "targets": list(order)}
            msg_meta: dict[str, Any] = self._make_target_meta(members, order)
            if reply_meta:
                msg_meta["reply_to"] = reply_meta
            user_msg = self.store.add_message(
                room_id=room_id,
                sender="user",
                kind="chat",
                content=text,
                attachments=attachments,
                meta=msg_meta,
                status="done",
            )
            await self.broadcast({"type": "message_created", "message": user_msg})
            rtask = asyncio.create_task(self._relay_lane_runner(room_id, {"order": order}))
            self._relay_tasks[room_id] = rtask
            self._room_tasks[room_id] = rtask
            return user_msg

        # Natural Parallel / Single-Member / Explicit @Mention
        idle_now = [e for e in effective_targets if e not in busy_set]
        busy_now = [e for e in effective_targets if e in busy_set]

        if len(effective_targets) == 1 and explicit_targets:
            role_dir = f"{live_hint}\n用户直接 @ 了你，请直接回应并完成要求。".strip()
        else:
            role_dir = live_hint or (
                "独立回复用户的消息（盲写模式，先给出你的独立观点或方案）。"
                if blind
                else ""
            )

        # Pure-busy target(s): hold in editable/withdrawable/steerable pre-send queue!
        if not idle_now and busy_now:
            qit = {
                "id": uuid.uuid4().hex[:10],
                "targets": list(busy_now),
                "original_targets": list(busy_now),
                "started_targets": [],
                "content": text,
                "attachments": list(attachments or []),
                "reply_meta": reply_meta,
                "role_directive": role_dir,
                "fast_live": live_mode,
                "allow_handoff": (not live_mode) and len(members) > 1,
                "handoff_rounds": 1 if live_mode else 2,
                "editing": False,
                "editing_since": 0.0,
                "posted_msg_id": None,
                "created_at": time.time(),
            }
            self._pending_queue.setdefault(room_id, []).append(qit)
            await self._broadcast_busy_state(room_id)
            return {"queued": True, "id": qit["id"], "targets": list(busy_now)}

        # At least 1 target is IDLE -> post user_msg immediately and run idle targets at T=0ms!
        msg_meta = self._make_target_meta(members, effective_targets)
        if live_mode:
            msg_meta["live"] = True
        if reply_meta:
            msg_meta["reply_to"] = reply_meta
        user_msg = self.store.add_message(
            room_id=room_id,
            sender="user",
            kind="chat",
            content=text,
            attachments=attachments,
            meta=msg_meta,
            status="done",
        )
        await self.broadcast({"type": "message_created", "message": user_msg})

        # If user ALSO explicitly requested any busy target(s) alongside idle ones (e.g. @全体 or [+加入排队]):
        if busy_now:
            qit = {
                "id": uuid.uuid4().hex[:10],
                "targets": list(busy_now),
                "original_targets": list(effective_targets),
                "started_targets": list(idle_now),
                "content": text,
                "attachments": list(attachments or []),
                "reply_meta": reply_meta,
                "role_directive": role_dir,
                "fast_live": live_mode,
                "allow_handoff": (not live_mode) and len(members) > 1,
                "handoff_rounds": 1 if live_mode else 2,
                "editing": False,
                "editing_since": 0.0,
                "posted_msg_id": user_msg["id"],
                "created_at": time.time(),
            }
            self._pending_queue.setdefault(room_id, []).append(qit)
            await self._broadcast_busy_state(room_id)

        wait_task = await self._dispatch_targets_parallel(
            room_id,
            idle_now,
            role_directive=role_dir,
            steer_text="",
            fast_live=live_mode,
            allow_handoff=(not live_mode) and len(members) > 1,
            handoff_rounds=1 if live_mode else 2,
        )
        if wait_task is not None:
            self._room_tasks[room_id] = wait_task
        return user_msg

    async def stop_engine(self, room_id: str, engine: str) -> None:
        """Selectively stop ONLY one engine in a room, leaving all other running engines untouched!"""
        room = self.store.get_room(room_id)
        if room:
            if engine == "codex" and room.get("codex_thread_id"):
                await self.codex.interrupt_thread(room["codex_thread_id"])
            elif engine == "antigravity" and room.get("agy_session_id"):
                await self.agy.cancel_session(room["agy_session_id"])
        self._engine_queues.get(room_id, {}).pop(engine, None)
        # Remove this engine from pending queue items (drop empty items)
        qlist = self._pending_queue.get(room_id, [])
        for qit in list(qlist):
            if engine in (qit.get("targets") or []):
                qit["targets"] = [t for t in qit["targets"] if t != engine]
                if not qit["targets"]:
                    qlist.remove(qit)
        t = self._engine_tasks.get(room_id, {}).pop(engine, None)
        if t and not t.done():
            t.cancel()
        self._dismiss_pending_approvals(room_id, engine)
        self._active_engines.get(room_id, set()).discard(engine)
        if room_id in self._engine_live_state and engine in self._engine_live_state[room_id]:
            self._engine_live_state[room_id][engine]["status"] = "idle"
        await self._broadcast_busy_state(room_id)

    async def stop_room(self, room_id: str) -> None:
        """Stop all running engines, active relay sequences, and pending queues in a room."""
        room = self.store.get_room(room_id)
        if room:
            if room.get("codex_thread_id"):
                await self.codex.interrupt_thread(room["codex_thread_id"])
            if room.get("agy_session_id"):
                await self.agy.cancel_session(room["agy_session_id"])
        self._engine_queues.pop(room_id, None)
        self._pending_queue.pop(room_id, None)
        self._relay_queues.pop(room_id, None)
        rt = self._relay_tasks.pop(room_id, None)
        if rt and not rt.done():
            rt.cancel()
        eng_map = self._engine_tasks.pop(room_id, {})
        for t in eng_map.values():
            if t and not t.done():
                t.cancel()
        wt = self._room_tasks.pop(room_id, None)
        if wt and not wt.done():
            wt.cancel()
        self._dismiss_pending_approvals(room_id)
        self._active_engines.pop(room_id, None)
        for st in self._engine_live_state.get(room_id, {}).values():
            st["status"] = "idle"
        await self._broadcast_busy_state(room_id)

    async def _set_engine_busy(self, room_id: str, engine: str, busy: bool) -> None:
        s = self._active_engines.setdefault(room_id, set())
        if busy:
            s.add(engine)
        else:
            s.discard(engine)
        await self._broadcast_busy_state(room_id)

    async def _set_engines_busy_batch(self, room_id: str, engines: list[str]) -> None:
        """Mark all parallel engines busy simultaneously at T=0ms so the UI reflects instant concurrent start."""
        s = self._active_engines.setdefault(room_id, set())
        for eng in engines:
            s.add(eng)
        await self._broadcast_busy_state(room_id)

    @staticmethod
    def _extract_thought_digest(thinking: str, max_chars: int = 280) -> str:
        """Pure-local 0ms thought digest extractor (zero extra LLM cost, zero latency!)."""
        raw = (thinking or "").strip()
        if not raw:
            return ""
        # Prefer structured bold headlines (e.g. Codex **...**) when present
        headers = [h.strip() for h in re.findall(r"\*\*([^*]{4,80})\*\*", raw) if h.strip()]
        if headers:
            dedup: list[str] = []
            for h in headers:
                if h not in dedup:
                    dedup.append(h)
            joined = " → ".join(dedup[-5:])
            if len(joined) >= 24:
                return joined[:max_chars] + ("…" if len(joined) > max_chars else "")
        compact = re.sub(r"\s+", " ", raw).strip()
        if len(compact) <= max_chars:
            return compact
        # Combine opening direction + closing conclusion for maximum signal-to-noise
        half = max_chars // 2 - 4
        return f"{compact[:half].rstrip()} … {compact[-half:].lstrip()}"

    def _build_peer_facts_block(self, room: dict[str, Any], engine: str) -> str:
        """Pure-fact 1~2 line per peer status (ZERO subjective thinking noise) to prevent file conflicts
        and smoothly align parallel subtasks for later synthesis."""
        room_states = self._engine_live_state.get(room["id"], {})
        lines: list[str] = []
        for peer in room["members"]:
            if peer == engine:
                continue
            st = room_states.get(peer)
            if not st:
                continue
            is_running = self._is_engine_running(room["id"], peer)
            parts: list[str] = []
            steps = st.get("steps") or []
            if steps:
                done_cnt = sum(1 for s in steps if s.get("status") == "done")
                active = next((s.get("title") for s in steps if s.get("status") == "in_progress"), "")
                parts.append(f"进度 {done_cnt}/{len(steps)}" + (f"（{active}）" if active else ""))
            elif st.get("focus") and is_running:
                parts.append(str(st["focus"])[:48])
            touched = st.get("touched_files") or []
            if touched:
                parts.append("涉及文件: " + "、".join(touched[-5:]))
            if parts:
                tag = "运行中" if is_running else "最近"
                lines.append(f"- {ENGINE_LABELS.get(peer, peer)} [{tag}]：{'；'.join(parts)}")
        return "\n".join(lines)

    def _build_incremental_prompt(
        self,
        room: dict[str, Any],
        engine: str,
        role_directive: str,
        extra_attachments: list[dict[str, Any]] | None = None,
        *,
        override_readonly: bool = False,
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

        is_single = len(room["members"]) <= 1
        my_name = ENGINE_LABELS.get(engine, engine)
        peers = [ENGINE_LABELS.get(m, m) for m in room["members"] if m != engine]
        peer_name = "、".join(peers) if peers else "其他伙伴"
        share_mode = normalize_thought_share(room.get("thought_share"))
        just_became_group = (not is_single) and any(
            m.get("kind") == "divider" and "加入当前对话" in (m.get("content") or "")
            for m in msgs
        )

        lines: list[str] = []
        if self.memory_mgr and need_full_intro:
            mem_blk = self.memory_mgr.get_prompt_block(room["workspace_dir"])
            if mem_blk:
                lines.append(mem_blk)
        if (not is_single) and (need_full_intro or just_became_group):
            lines.append(
                f"你现在身处多智能体协作群聊「{room['title']}」，你的身份是 **{my_name}**，"
                f"群里还有用户以及 AI 伙伴 **{peer_name}**。当前工作区目录：`{room['workspace_dir']}`。\n"
                f"协作原则：\n"
                f"1. **普通闲聊、问答或简单请求**：像正常群友一样自然简洁作答即可，不要刻意走流程，也不要无故 @ 对方。\n"
                f"2. **复杂任务（开发、改文档、仿真、多文件工程等）**：请根据内容自主决定如何配合，发挥你的长处直接推进或给出清晰分工；严禁与伙伴同时覆盖同一个文件。\n"
                f"3. **自主接力**：如果确实需要某位伙伴接棒执行、对齐方案或交叉核验，在回复中明确 `@对方名称` 即可，系统会自动把接力交给对方。\n"
                f"4. **引用回复**：当用户消息附带 `[被引用内容]`（或 `[被引用思考过程]`）时，请优先结合该条历史发言针对性回应或开展后续工作。\n"
                f"5. **进度与阶段小结**：处理复杂多步任务时，善用原生步骤/进度工具回报进度；每完成一个阶段后，可先用 1～2 句简明中文说明阶段发现或下一步动作再调用工具，全部完成后再给出完整总结。\n"
                f"6. **定向消息知情不越权**：若某条用户消息标注为「仅指派给某位伙伴」，请将其作为群聊背景知晓上下文，切勿替对方重复执行该指令。"
            )

        # Pure-fact live peer status (when thought_share != 'off' & multi-member room)
        if share_mode != "off" and not is_single:
            facts_blk = self._build_peer_facts_block(room, engine)
            if facts_blk:
                lines.append(f"### 同席伙伴实时态势（纯事实，防冲突/便统合）\n{facts_blk}")

        # Optional 0ms local thought digest ONLY when share_mode == 'digest' AND NOT blind cross-review!
        digest_eligible_ids: set[str] = set()
        if share_mode == "digest" and not override_readonly and not is_single:
            peer_ai_with_think = [
                m["id"]
                for m in msgs
                if m.get("kind") == "chat"
                and m.get("sender") not in ("user", "system", engine)
                and (m.get("thinking") or "").strip()
            ]
            digest_eligible_ids = set(peer_ai_with_think[-3:])

        steered_seen = self._steered_msg_ids.get(room["id"], {}).get(engine, set())
        collected_atts: list[dict[str, Any]] = []
        transcript_lines: list[str] = []
        single_direct_user_text: str | None = None
        chat_entries_added = 0
        for m in msgs:
            if m["kind"] == "divider":
                txt = (m.get("content") or "").strip()
                if txt and ("加入当前对话" in txt or "移出当前对话" in txt):
                    transcript_lines.append(f"[系统通知]: {txt}")
                continue
            if m["sender"] == engine and not need_full_intro:
                continue
            if not need_full_intro and m["id"] in steered_seen:
                continue
            m_meta = m.get("meta") or {}
            if m["sender"] == "user":
                t_engs = m_meta.get("target_engines")
                if m_meta.get("is_targeted") and isinstance(t_engs, list) and t_engs and engine not in t_engs:
                    t_names = "、".join(ENGINE_LABELS.get(e, e) for e in t_engs)
                    who = f"用户（仅指派给 {t_names}；你可见作群聊背景，无需替其执行）"
                else:
                    who = "用户"
            else:
                who = ENGINE_LABELS.get(m["sender"], "系统")
            body = (m.get("content") or "").strip()
            rt = m_meta.get("reply_to")
            if isinstance(rt, dict) and (rt.get("msg_id") or rt.get("selected_text")):
                qblock = self._format_reply_context_block(rt)
                if body:
                    transcript_lines.append(f"[{who}]{qblock}\n{body}")
                else:
                    transcript_lines.append(f"[{who}]{qblock}")
                chat_entries_added += 1
            elif body:
                transcript_lines.append(f"[{who}]: {body}")
                chat_entries_added += 1
                if is_single and m["sender"] == "user" and chat_entries_added == 1 and len(transcript_lines) == 1:
                    single_direct_user_text = body
                else:
                    single_direct_user_text = None
            if m["id"] in digest_eligible_ids:
                dig = self._extract_thought_digest(m.get("thinking", ""), max_chars=280)
                if dig:
                    transcript_lines.append(f"> [{who} 思绪摘要]: {dig}")
            if m.get("attachments"):
                collected_atts.extend(m["attachments"])

        # Pure 1-on-1 single-turn fast path: send raw user prompt directly (0 extra wrapper tokens, identical to native Desktop!)
        if is_single and single_direct_user_text is not None and len(transcript_lines) == 1 and not lines:
            lines.append(single_direct_user_text)
        elif transcript_lines:
            lines.append("### 历史对话记录" if is_single else "### 群聊最新消息记录")
            lines.extend(transcript_lines)
        if role_directive:
            lines.append("### 本轮指令" if is_single else "### 本轮协作指令")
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

    @staticmethod
    def _build_midtask_handoff_directive(
        base_directive: str,
        progress_state: dict[str, Any],
        tools_order: list[str],
        tools_map: dict[str, dict[str, Any]],
        thinking_buf: list[str],
        text_buf: list[str],
        diff_holder: list[str],
        *,
        from_label: str = "",
        to_label: str = "",
    ) -> str:
        """Build a rich seamless-continuation directive so a newly switched account immediately
        picks up an interrupted long-running task right where the previous account stopped!"""
        sections: list[str] = []
        if base_directive and base_directive.strip():
            sections.append(base_directive.strip())

        header = (
            f"【账号无缝切号接力 · 自动续跑当前未完成任务】\n"
            f"原账号「{from_label or '原账号'}」在执行本轮任务中途切换至新账号「{to_label or '新账号'}」。\n"
            f"请**无需等待用户确认、无需重复已经完成的步骤**，结合下方切号前的现场快照与工作区当前实际文件状态，"
            f"直接接着完成剩余工作并交付完整最终结论！"
        )
        snap_lines: list[str] = [header]

        steps = progress_state.get("steps") or []
        if steps:
            glyphs = {"done": "✓", "in_progress": "●", "failed": "✕", "skipped": "–", "pending": "○"}
            st_txt = "\n".join(
                f"  - [{glyphs.get(str(s.get('status') or 'pending'), '○')} {s.get('status', 'pending')}] {s.get('title', '')}"
                for s in steps
            )
            snap_lines.append(f"1. 切号前任务步骤清单：\n{st_txt}")

        focus = str(progress_state.get("focus") or "").strip()
        if focus:
            snap_lines.append(f"2. 切号前正在进行的焦点：{focus}")

        if tools_order:
            recent_ids = tools_order[-15:]
            t_lines = []
            for tid in recent_ids:
                tc = tools_map.get(tid) or {}
                tname = str(tc.get("name") or "tool")
                tst = str(tc.get("status") or "done")
                tdet = " ".join(str(tc.get("detail") or "").split())[:180]
                t_lines.append(f"  - [{tst}] {tname}" + (f": {tdet}" if tdet else ""))
            snap_lines.append(
                f"3. 切号前已执行操作（共 {len(tools_order)} 步，最近 {len(recent_ids)} 步）：\n"
                + "\n".join(t_lines)
            )

        think_tail = "".join(thinking_buf).strip()
        if think_tail:
            snap_lines.append(f"4. 切号前最后阶段推理与发现摘要：\n{think_tail[-1800:]}")

        partial_txt = "".join(text_buf).strip()
        if partial_txt:
            snap_lines.append(
                f"5. 切号前已草拟的部分回复（请自然衔接并输出完整最终版）：\n{partial_txt[-1800:]}"
            )

        if diff_holder:
            last_diff = diff_holder[-1].strip()
            if last_diff:
                snap_lines.append(f"6. 切号前工作区已有改动摘要：\n{last_diff[:1200]}")

        sections.append("\n\n".join(snap_lines))
        return "\n\n".join(sections)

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

        # Mark busy immediately at T=0ms before any health check or adapter call
        await self._set_engine_busy(room_id, engine, True)
        if self.inbox_mgr is not None:
            self.inbox_mgr.set_room_status(room_id, "running", f"{ENGINE_LABELS.get(engine, engine)} 处理中")
            await self.broadcast(
                {"type": "room_statuses_updated", "room_statuses": self.inbox_mgr.get_room_statuses()}
            )

        active_model = (
            room["codex_model"]
            if engine == "codex"
            else (
                room["agy_model"]
                if engine == "antigravity"
                else (self.extra.get_config(engine).get("model", "") if self.extra and engine in EXTRA_SPECS else "")
            )
        )

        # Proactive threshold-based seamless account switch BEFORE starting the turn (ALL 6 agents!)
        if self.account_pool and engine in SUPPORTED_ENGINES:
            try:
                pre_sw = await self.account_pool.ensure_healthy_before_turn(engine, active_model)
                if pre_sw and pre_sw.get("switched"):
                    if engine == "antigravity":
                        self.store.update_room(room_id, agy_session_id=None, agy_last_seen_seq=0)
                    elif engine == "codex":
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
                    if self.inbox_mgr is not None:
                        notif_sw = self.inbox_mgr.push(
                            kind="account_switch",
                            room_id=room_id,
                            room_title=room.get("title", "会话"),
                            engine=engine,
                            title=f"{eng_name} 已自动切换账号",
                            body=div_txt,
                            urgent=False,
                        )
                        await self.broadcast(
                            {
                                "type": "inbox_notification",
                                "notification": notif_sw,
                                "inbox": self.inbox_mgr.list_inbox(),
                            }
                        )
            except Exception:
                pass

        # Before assembling prompt for Antigravity after an app restart, try resuming its saved disk session first!
        # If `session/load` succeeds, Antigravity already holds all prior turns -> send ONLY genuinely new messages (0 duplicate replay!).
        # Resolve effective working directory (isolated per-agent git worktree when worktree_mode is ON)
        effective_cwd = room["workspace_dir"]
        active_wt_branch = ""
        if (
            room.get("worktree_mode")
            and self.worktree_mgr is not None
            and not override_readonly
        ):
            wt_info = self.worktree_mgr.ensure_engine_worktree(
                room_id, room["workspace_dir"], engine
            )
            if wt_info.get("ok") and wt_info.get("path"):
                effective_cwd = str(wt_info["path"])
                active_wt_branch = str(wt_info.get("branch") or "")
                wt_note = (
                    f"【Git Worktree 独立分支隔离已启用】你当前工作在独立分支 `{active_wt_branch}`（目录：`{effective_cwd}`），"
                    f"与同席其他伙伴完全物理隔离，可放心修改代码与运行测试，无需担心互相覆盖文件。"
                )
                role_directive = f"{wt_note}\n{role_directive}".strip() if role_directive else wt_note
                if wt_info.get("created"):
                    await self.broadcast({"type": "worktrees_updated", "room_id": room_id})

        # Automatic zero-pollution Git checkpoint right before agent modifies files (deduplicated by tree hash)
        if self.checkpoint_mgr is not None and not override_readonly:
            try:
                cp_target = engine if active_wt_branch else "main"
                await asyncio.to_thread(
                    self.checkpoint_mgr.create_checkpoint,
                    room_id,
                    effective_cwd,
                    label=f"{ENGINE_LABELS.get(engine, engine)} 执行前自动快照",
                    target=cp_target,
                    auto=True,
                )
            except Exception:
                pass

        if (
            engine == "antigravity"
            and room.get("agy_session_id")
            and not (self.account_pool and self.account_pool.get_active_gateway_config("antigravity"))
            and not self.agy.is_session_loaded(room.get("agy_session_id"))
            and hasattr(self.agy, "try_resume_session")
        ):
            resumed = await self.agy.try_resume_session(room.get("agy_session_id"), effective_cwd)
            if not resumed:
                self.store.update_room(room_id, agy_session_id=None, agy_last_seen_seq=0)
                room = self.store.get_room(room_id) or room

        prompt_text, attachments, latest_seq = self._build_incremental_prompt(
            room, engine, role_directive, extra_attachments, override_readonly=override_readonly
        )

        if engine == "codex":
            eff = "low" if fast_live else room["codex_effort"]
            badge = f"{room['codex_model']} · {eff}"
        elif engine == "antigravity":
            eff = "low" if fast_live else room["agy_effort"]
            badge = f"{room['agy_model']} · {eff}"
        else:
            ecfg = self.extra.get_config(engine) if self.extra else {}
            mdl = ecfg.get("model") or engine
            if engine in ("muse", "claude") and ecfg.get("effort"):
                eff = ("minimal" if engine == "muse" else "low") if fast_live else ecfg["effort"]
                badge = f"{mdl} · {eff}"
            else:
                badge = mdl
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

        thinking_buf: list[str] = []
        text_buf: list[str] = []
        tools_map: dict[str, dict[str, Any]] = {}
        tools_order: list[str] = []
        progress_state: dict[str, Any] = {"focus": "", "steps": [], "updates": [], "live_stage": ""}
        usage_info: dict[str, Any] = {}
        diff_holder: list[str] = []

        def _append_stage_update(raw_txt: str) -> bool:
            clean = (raw_txt or "").strip()
            if not clean:
                return False
            updates = progress_state["updates"]
            if updates and updates[-1].get("text") == clean:
                return False
            updates.append({"id": uuid.uuid4().hex[:8], "text": clean, "ts": time.time()})
            if len(updates) > 24:
                del updates[:-24]
            return True

        def _progress_snapshot() -> dict[str, Any]:
            return {
                "focus": progress_state["focus"],
                "steps": list(progress_state["steps"]),
                "updates": list(progress_state["updates"]),
                "live_stage": progress_state["live_stage"],
            }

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

        live_rec = self._engine_live_state.setdefault(room_id, {}).setdefault(
            engine, {"status": "running", "focus": "", "steps": [], "touched_files": [], "updated_at": time.time()}
        )
        live_rec["status"] = "running"
        live_rec["updated_at"] = time.time()

        async def on_tool(tc: dict[str, Any]) -> None:
            m = await ensure_msg_created()
            # Unified stage-summary preservation across ALL 6 engines (Antigravity / Codex / Claude / Muse / DeepSeek / Doubao):
            # Any visible text emitted BEFORE a tool call is an interim stage summary — promote it
            # into the always-visible `progress.updates` timeline so it NEVER disappears or gets buried in thinking!
            pre_txt = "".join(text_buf).strip()
            promoted = False
            if pre_txt:
                _append_stage_update(pre_txt)
                text_buf.clear()
                promoted = True
            tid = tc.get("id") or uuid.uuid4().hex[:8]
            if tid not in tools_map:
                tools_order.append(tid)
            tools_map[tid] = tc
            # Record edited/written file basenames for pure-fact peer coordination
            tname = str(tc.get("name") or "")
            ttype = str(tc.get("type") or "")
            if ttype == "fileChange" or tname.startswith(("修改 ", "编辑 ", "写入")):
                fn = tname.split(" ", 1)[1].strip() if " " in tname else ""
                if fn and fn not in live_rec["touched_files"]:
                    live_rec["touched_files"] = (live_rec["touched_files"] + [fn])[-8:]
            ordered = [tools_map[i] for i in tools_order]
            if promoted:
                snapshot = {
                    **m,
                    "content": "",
                    "thinking": "".join(thinking_buf),
                    "tool_calls": ordered,
                    "meta": {
                        **(m.get("meta") or {}),
                        "progress": _progress_snapshot(),
                    },
                    "status": "streaming",
                }
                await self.broadcast({"type": "message_updated", "message": snapshot})
            else:
                await self.broadcast(
                    {
                        "type": "message_tools",
                        "room_id": room_id,
                        "msg_id": m["id"],
                        "tool_calls": ordered,
                    }
                )

        async def on_progress(patch: dict[str, Any]) -> None:
            m = await ensure_msg_created()
            if "focus" in patch:
                progress_state["focus"] = str(patch["focus"] or "").strip()
                live_rec["focus"] = progress_state["focus"]
            if "steps" in patch and isinstance(patch["steps"], list):
                progress_state["steps"] = list(patch["steps"])
                live_rec["steps"] = list(patch["steps"])
            if "live_stage" in patch:
                progress_state["live_stage"] = str(patch["live_stage"] or "")
            if "append_update" in patch:
                _append_stage_update(str(patch["append_update"] or ""))
            live_rec["updated_at"] = time.time()
            await self.broadcast(
                {
                    "type": "message_progress",
                    "room_id": room_id,
                    "msg_id": m["id"],
                    "progress": _progress_snapshot(),
                }
            )

        async def on_fold_commentary() -> None:
            pre = "".join(text_buf).strip()
            if not pre:
                return
            m = await ensure_msg_created()
            _append_stage_update(pre)
            text_buf.clear()
            ordered = [tools_map[i] for i in tools_order]
            snapshot = {
                **m,
                "content": "",
                "thinking": "".join(thinking_buf),
                "tool_calls": ordered,
                "meta": {
                    **(m.get("meta") or {}),
                    "progress": _progress_snapshot(),
                },
                "status": "streaming",
            }
            await self.broadcast({"type": "message_updated", "message": snapshot})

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
        if self.account_pool and engine in SUPPORTED_ENGINES:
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
                            on_progress=on_progress,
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
                            cwd=effective_cwd,
                            prompt_text=prompt_text,
                            attachments=attachments,
                            model=room["codex_model"],
                            effort="low" if fast_live else room["codex_effort"],
                            approval_policy=room["codex_approval"],
                            sandbox="read-only" if override_readonly else room["codex_sandbox"],
                            on_thinking=on_thinking,
                            on_text=on_text,
                            on_tool=on_tool,
                            on_progress=on_progress,
                            on_fold_commentary=on_fold_commentary,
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
                            cwd=effective_cwd,
                            prompt_text=prompt_text,
                            attachments=attachments,
                            model=room["agy_model"],
                            effort="low" if fast_live else room["agy_effort"],
                            mode="plan" if override_readonly else room["agy_mode"],
                            auto_approve=(room["agy_mode"] == "full-auto"),
                            on_thinking=on_thinking,
                            on_text=on_text,
                            on_tool=on_tool,
                            on_progress=on_progress,
                            on_usage=on_usage,
                        )
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                        agy_status = str(res.get("status") or "").lower()
                        if (
                            ("error" in agy_status or "quota" in agy_status or "limit" in agy_status)
                            and is_quota_error_text(final_text or agy_status)
                        ) or (not tools_order and is_quota_error_text(final_text) and len(final_text) < 400):
                            raise RuntimeError(final_text or f"Antigravity quota limit ({agy_status})")
                        self.store.update_room(
                            room_id,
                            agy_session_id=res.get("session_id"),
                            agy_last_seen_seq=latest_seq,
                        )
                    elif self.extra and engine in EXTRA_SPECS:
                        ecfg = self.extra.get_config(engine)
                        eff_val = ("minimal" if engine == "muse" else "low") if fast_live else (ecfg.get("effort") or "medium")
                        res = await self.extra.send_turn(
                            engine=engine,
                            cwd=effective_cwd,
                            prompt_text=prompt_text,
                            attachments=attachments,
                            effort=eff_val,
                            on_thinking=on_thinking,
                            on_text=on_text,
                            on_tool=on_tool,
                            on_progress=on_progress,
                        )
                        final_text = "".join(text_buf).strip() or res.get("text", "")
                        final_thinking = "".join(thinking_buf).strip() or res.get("thinking", "")
                        served_mdl = str(res.get("actual_model") or "").strip()
                        if served_mdl:
                            new_badge = (
                                f"{served_mdl} · {eff_val}"
                                if engine in ("muse", "claude") and ecfg.get("effort")
                                else served_mdl
                            )
                            if phase_label:
                                new_badge = f"{new_badge} · {phase_label}"
                            badge = new_badge
                    else:
                        raise RuntimeError(f"未注册的引擎：{engine}")
                    break
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    exc_str = str(exc)
                    # Path 1: Mid-task quota / rate-limit / balance error -> failover & auto-continue with handoff snapshot!
                    # Path 2: Mid-task manual or external account switch restarted the engine -> auto-continue seamlessly!
                    is_restart_from_switch = (
                        self.account_pool is not None
                        and engine in ("antigravity", "codex")
                        and any(k in exc_str for k in ("ACP server restarted", "app-server restarted", "子进程意外退出"))
                        and self.account_pool.get_recent_switch(engine, within_sec=20.0) is not None
                    )
                    is_quota_fail = (
                        self.account_pool is not None
                        and engine in SUPPORTED_ENGINES
                        and is_quota_error_text(exc_str)
                    )

                    sw: dict[str, Any] | None = None
                    if is_restart_from_switch and self.account_pool:
                        rec = self.account_pool.get_recent_switch(engine, within_sec=20.0)
                        if rec and rec.get("to_id") not in tried_profiles:
                            sw = {
                                "switched": True,
                                "reason": rec.get("reason", "manual"),
                                "from_id": rec.get("from_id", ""),
                                "from_label": rec.get("from_label", ""),
                                "to_id": rec.get("to_id", ""),
                                "to_label": rec.get("to_label", ""),
                                "to_summary": "",
                                "to_pct": None,
                            }
                    elif is_quota_fail and self.account_pool:
                        sw = await self.account_pool.failover_on_quota_error(
                            engine, active_model, tried_profiles
                        )

                    if sw and sw.get("switched"):
                        tried_profiles.add(sw["to_id"])
                        done_steps_n = len(tools_order)
                        has_prior_progress = bool(
                            tools_order
                            or progress_state.get("steps")
                            or "".join(thinking_buf).strip()
                            or "".join(text_buf).strip()
                        )
                        resume_directive = (
                            self._build_midtask_handoff_directive(
                                role_directive,
                                progress_state,
                                tools_order,
                                tools_map,
                                thinking_buf,
                                text_buf,
                                diff_holder,
                                from_label=str(sw.get("from_label") or ""),
                                to_label=str(sw.get("to_label") or ""),
                            )
                            if has_prior_progress
                            else role_directive
                        )

                        # Keep completed progress steps & tools visible while resetting partial text cleanly
                        had_partial_text = bool("".join(text_buf).strip())
                        text_buf.clear()
                        if had_partial_text and msg_holder["msg"] is not None:
                            await self.broadcast(
                                {
                                    "type": "message_updated",
                                    "message": {
                                        **msg_holder["msg"],
                                        "content": "",
                                        "thinking": "".join(thinking_buf),
                                        "tool_calls": [tools_map[i] for i in tools_order],
                                        "meta": {
                                            **(msg_holder["msg"].get("meta") or {}),
                                            "progress": {
                                                "focus": progress_state.get("focus", ""),
                                                "steps": list(progress_state.get("steps") or []),
                                            },
                                        },
                                        "status": "streaming",
                                    },
                                }
                            )
                        if engine == "antigravity":
                            self.store.update_room(room_id, agy_session_id=None, agy_last_seen_seq=0)
                        elif engine == "codex":
                            self.store.update_room(room_id, codex_thread_id=None, codex_last_seen_seq=0)
                        room = self.store.get_room(room_id) or room
                        prompt_text, attachments, latest_seq = self._build_incremental_prompt(
                            room, engine, resume_directive, extra_attachments
                        )
                        eng_name = ENGINE_LABELS.get(engine, engine)
                        to_sum = f"（{sw['to_summary']}）" if sw.get("to_summary") else (
                            f"（余 {sw['to_pct']}%）" if sw.get("to_pct") is not None else ""
                        )
                        prog_note = f"并携带已完成的 {done_steps_n} 步现场进度" if done_steps_n else ""
                        if is_restart_from_switch:
                            div_txt = (
                                f"⚡ {eng_name} 已切换至「{sw['to_label']}」{to_sum}，"
                                f"正在{prog_note}自动无缝续跑当前任务，无需人工引导"
                            )
                        else:
                            div_txt = (
                                f"⚡ {eng_name} 账号「{sw['from_label']}」触发限流或额度不足，"
                                f"已自动无缝切换至「{sw['to_label']}」{to_sum}{prog_note}继续执行，无需人工引导"
                            )
                        div = self.store.add_message(
                            room_id=room_id,
                            sender="system",
                            kind="divider",
                            content=div_txt,
                        )
                        await self.broadcast({"type": "message_created", "message": div})
                        await on_progress({"focus": f"已无缝切号至「{sw['to_label']}」，正在自动续跑当前任务…"})
                        continue
                    raise
        except asyncio.CancelledError:
            final_text = "".join(text_buf).strip() or "（已手动中止）"
            final_thinking = "".join(thinking_buf).strip()
            status = "stopped"
        except Exception as exc:
            err_msg = str(exc).strip()
            if not err_msg:
                err_msg = (
                    "请求等待超时，上游长时间未返回新内容"
                    if isinstance(exc, (TimeoutError, asyncio.TimeoutError))
                    else f"{type(exc).__name__}"
                )
            final_text = ("".join(text_buf).strip() + f"\n\n⚠️ 执行出错: {err_msg}").strip()
            final_thinking = "".join(thinking_buf).strip()
            status = "error"
        finally:
            live_rec["status"] = "idle"
            live_rec["updated_at"] = time.time()
            self._dismiss_pending_approvals(room_id, engine)
            await self._set_engine_busy(room_id, engine, False)
            if self.account_pool and engine in SUPPORTED_ENGINES:
                self.account_pool.schedule_post_turn_refresh(engine)

        msg = await ensure_msg_created()
        msg_id = msg["id"]
        ordered_tools = [tools_map[i] for i in tools_order]
        if progress_state.get("live_stage", "").strip():
            _append_stage_update(progress_state["live_stage"])
            progress_state["live_stage"] = ""
        # Never end up with an empty reply when stage updates already produced the conclusion
        if not (final_text or "").strip() and progress_state.get("updates"):
            final_text = str(progress_state["updates"][-1].get("text") or "").strip()
        final_meta: dict[str, Any] = {
            "usage": usage_info,
            "diff": diff_holder[-1] if diff_holder else "",
        }
        if (
            progress_state.get("steps")
            or progress_state.get("focus")
            or progress_state.get("updates")
        ):
            final_meta["progress"] = {
                "focus": progress_state.get("focus", ""),
                "steps": list(progress_state.get("steps") or []),
                "updates": list(progress_state.get("updates") or []),
                "live_stage": "",
            }
        updated = self.store.update_message(
            msg_id,
            content=final_text,
            thinking=final_thinking,
            tool_calls=ordered_tools,
            model_badge=badge,
            meta=final_meta,
            status=status,
        )
        await self.broadcast({"type": "message_updated", "message": updated})
        eng_lbl = ENGINE_LABELS.get(engine, engine)
        n_tools = len(ordered_tools)
        n_title = (
            f"{eng_lbl} 执行异常"
            if status == "error"
            else (f"{eng_lbl} 已完成任务（{n_tools} 项操作）" if n_tools >= 2 else f"{eng_lbl} 发来回复")
        )
        n_body = (final_text or "")[:140]
        if self.inbox_mgr is not None:
            notif_done = self.inbox_mgr.push(
                kind="error" if status == "error" else "task_done",
                room_id=room_id,
                room_title=room.get("title", "会话"),
                engine=engine,
                title=n_title,
                body=n_body,
                urgent=(status == "error"),
            )
            await self.broadcast(
                {
                    "type": "inbox_notification",
                    "notification": notif_done,
                    "inbox": self.inbox_mgr.list_inbox(),
                }
            )
        await self.broadcast(
            {
                "type": "desktop_notify",
                "title": n_title,
                "body": n_body,
                "engine": engine,
                "urgent": (status == "error"),
                "room_id": room_id,
            }
        )
        return updated or msg

    def _detect_peer_handoff(self, sender: str, text: str, members: list[str]) -> list[str]:
        """Check whether an agent deliberately @-mentioned any peer in the room to hand off or align."""
        if not text:
            return []
        # Avoid matching backticked self-instructions like `@Antigravity`
        cleaned = re.sub(r"`[^`]*`", "", text)
        targets: list[str] = []
        for peer in members:
            if peer == sender:
                continue
            pat = MENTION_PATTERNS.get(peer)
            if pat and pat.search(cleaned) and peer not in targets:
                targets.append(peer)
        return targets

    async def _dispatch_engine_job(
        self,
        room_id: str,
        engine: str,
        job: dict[str, Any],
        *,
        mark_busy_now: bool = True,
    ) -> tuple[str, asyncio.Task[None] | None]:
        """Dispatch a job to a single engine's independent execution lane:
        - If engine is IDLE -> spawn immediately without affecting any other running engine.
        - If engine is BUSY -> natively steer Codex if supported, otherwise queue cleanly."""
        if not self._is_engine_running(room_id, engine):
            if mark_busy_now:
                await self._set_engine_busy(room_id, engine, True)
            task = asyncio.create_task(self._engine_lane_runner(room_id, engine, job))
            self._engine_tasks.setdefault(room_id, {})[engine] = task
            return "started", task

        # Engine is currently BUSY: try live steering for Codex first (when not read-only/live)
        room = self.store.get_room(room_id)
        steer_text = str(job.get("steer_text") or "").strip()
        if (
            engine == "codex"
            and steer_text
            and not job.get("fast_live")
            and not job.get("override_readonly")
            and room
            and room.get("codex_thread_id")
        ):
            steered = await self.codex.steer_thread(room["codex_thread_id"], steer_text)
            if steered:
                return "steered", self._engine_tasks.get(room_id, {}).get(engine)

        # Non-destructive follow-up queue: runs automatically right after current turn completes!
        self._engine_queues.setdefault(room_id, {}).setdefault(engine, []).append(job)
        await self._broadcast_busy_state(room_id)
        return "queued", self._engine_tasks.get(room_id, {}).get(engine)

    async def _engine_lane_runner(
        self,
        room_id: str,
        engine: str,
        first_job: dict[str, Any],
    ) -> None:
        """Independent per-engine execution lane: runs current turn, handles organic @peer handoffs,
        and drains any follow-up jobs queued while this engine was busy."""
        cur_task = asyncio.current_task()
        current_job: dict[str, Any] | None = first_job
        try:
            while current_job is not None:
                msg = await self._run_engine_turn(
                    room_id,
                    engine,
                    current_job.get("role_directive", ""),
                    override_readonly=bool(current_job.get("override_readonly", False)),
                    phase_label=str(current_job.get("phase_label", "")),
                    fast_live=bool(current_job.get("fast_live", False)),
                )
                if not msg or msg.get("status") == "stopped":
                    break

                # Organic @peer handoff (spawns/queues peers independently without killing busy ones!)
                handoff_rounds = int(current_job.get("handoff_rounds", 0))
                if (
                    current_job.get("allow_handoff")
                    and msg.get("status") == "done"
                    and handoff_rounds > 0
                ):
                    room = self.store.get_room(room_id)
                    if room:
                        targets = self._detect_peer_handoff(
                            engine, msg.get("content", ""), room["members"]
                        )
                        if targets:
                            handoff_dir = "伙伴刚刚在群里 @ 了你，请自然承接对方的协作请求或给出核查结论；如已闭环则直接收尾，不必再 @ 对方。"
                            for peer in targets:
                                # Deduplicate internal @peer handoffs: never stack duplicate invisible jobs
                                # onto a peer that is already busy AND already has a queued handoff!
                                existing_q = self._engine_queues.get(room_id, {}).get(peer) or []
                                if self._is_engine_running(room_id, peer) and existing_q:
                                    continue
                                await self._dispatch_engine_job(
                                    room_id,
                                    peer,
                                    {
                                        "role_directive": handoff_dir,
                                        "override_readonly": False,
                                        "phase_label": "",
                                        "fast_live": False,
                                        "allow_handoff": handoff_rounds > 1,
                                        "handoff_rounds": handoff_rounds - 1,
                                        "steer_text": "",
                                    },
                                )

                # Drain any follow-ups queued for THIS engine (skip items currently locked in user edit!)
                next_jobs: list[dict[str, Any]] = []
                pq = self._pending_queue.get(room_id, [])
                for qit in list(pq):
                    if qit.get("relay_order") or self._is_queue_item_locked(qit):
                        continue
                    if engine in (qit.get("targets") or []):
                        await self._ensure_queue_item_posted(room_id, qit)
                        qit["targets"] = [t for t in qit["targets"] if t != engine]
                        if engine not in qit.setdefault("started_targets", []):
                            qit["started_targets"].append(engine)
                        if not qit["targets"]:
                            pq.remove(qit)
                        next_jobs.append(
                            {
                                "role_directive": str(qit.get("role_directive") or ""),
                                "override_readonly": False,
                                "phase_label": "",
                                "fast_live": bool(qit.get("fast_live", False)),
                                "allow_handoff": bool(qit.get("allow_handoff", True)),
                                "handoff_rounds": int(qit.get("handoff_rounds", 2)),
                                "steer_text": "",
                            }
                        )
                q = self._engine_queues.get(room_id, {}).get(engine)
                if q:
                    next_jobs.extend(list(q))
                    q.clear()

                if next_jobs:
                    await self._broadcast_busy_state(room_id)
                    directives = [
                        str(j.get("role_directive") or "").strip()
                        for j in next_jobs
                        if str(j.get("role_directive") or "").strip()
                    ]
                    merged_dir = "\n".join(dict.fromkeys(directives))
                    last = next_jobs[-1]
                    current_job = {
                        "role_directive": merged_dir,
                        "override_readonly": bool(last.get("override_readonly", False)),
                        "phase_label": str(last.get("phase_label", "")),
                        "fast_live": bool(last.get("fast_live", False)),
                        "allow_handoff": any(bool(j.get("allow_handoff")) for j in next_jobs),
                        "handoff_rounds": max(int(j.get("handoff_rounds", 0)) for j in next_jobs),
                        "steer_text": "",
                    }
                else:
                    current_job = None
        except asyncio.CancelledError:
            pass
        finally:
            eng_map = self._engine_tasks.get(room_id)
            if eng_map and eng_map.get(engine) is cur_task:
                eng_map.pop(engine, None)
            await self._broadcast_busy_state(room_id)
            # Check if a queued relay item can now start once all its members are idle
            await self._maybe_start_pending_relay(room_id)

    async def _maybe_start_pending_relay(self, room_id: str) -> None:
        active_relay = self._relay_tasks.get(room_id)
        if active_relay and not active_relay.done():
            return
        pq = self._pending_queue.get(room_id, [])
        for i, qit in enumerate(pq):
            order = qit.get("relay_order")
            if not order or self._is_queue_item_locked(qit):
                continue
            if any(self._is_engine_running(room_id, eng) for eng in order):
                return
            pq.pop(i)
            await self._ensure_queue_item_posted(room_id, qit)
            await self._broadcast_busy_state(room_id)
            rtask = asyncio.create_task(self._relay_lane_runner(room_id, {"order": list(order)}))
            self._relay_tasks[room_id] = rtask
            self._room_tasks[room_id] = rtask
            return

    async def _dispatch_targets_parallel(
        self,
        room_id: str,
        targets: list[str],
        *,
        role_directive: str,
        steer_text: str,
        override_readonly: bool = False,
        phase_label: str = "",
        fast_live: bool = False,
        allow_handoff: bool = True,
        handoff_rounds: int = 2,
    ) -> asyncio.Task[None] | None:
        """Dispatch to 1..N target engines concurrently without interrupting any busy engine."""
        idle_targets = [eng for eng in targets if not self._is_engine_running(room_id, eng)]
        if len(idle_targets) >= 2:
            await self._set_engines_busy_batch(room_id, idle_targets)

        steered_engs: list[str] = []
        queued_engs: list[str] = []
        watch_tasks: list[asyncio.Task[None]] = []

        for eng in targets:
            job = {
                "role_directive": role_directive,
                "override_readonly": override_readonly,
                "phase_label": phase_label,
                "fast_live": fast_live,
                "allow_handoff": allow_handoff,
                "handoff_rounds": handoff_rounds,
                "steer_text": steer_text,
            }
            outcome, task = await self._dispatch_engine_job(
                room_id, eng, job, mark_busy_now=(len(idle_targets) < 2)
            )
            if outcome == "steered":
                steered_engs.append(eng)
            elif outcome == "queued":
                queued_engs.append(eng)
            if task is not None and task not in watch_tasks:
                watch_tasks.append(task)

        if steered_engs:
            names = "、".join(ENGINE_LABELS.get(e, e) for e in steered_engs)
            div = self.store.add_message(
                room_id=room_id,
                sender="system",
                kind="divider",
                content=f"已将你的引导实时注入正在运行中的 {names}（其余成员不受影响）。",
            )
            await self.broadcast({"type": "message_created", "message": div})
        if queued_engs:
            names = "、".join(ENGINE_LABELS.get(e, e) for e in queued_engs)
            div = self.store.add_message(
                room_id=room_id,
                sender="system",
                kind="divider",
                content=f"已为正在运行的 {names} 加入后续排队，当前任务不受影响、完成后将自动承接。",
                meta={"tooltip": "空闲伙伴已立即启动；如需打断某位成员当前任务，可点输入框上方该成员右侧的 × 单独中止。"},
            )
            await self.broadcast({"type": "message_created", "message": div})

        if not watch_tasks:
            return None
        if len(watch_tasks) == 1:
            return watch_tasks[0]

        async def _wait_all() -> None:
            await asyncio.gather(*watch_tasks, return_exceptions=True)

        return asyncio.create_task(_wait_all())

    async def _dispatch_room_turn(
        self,
        room_id: str,
        user_msg: dict[str, Any],
        forced_targets: list[str] | None = None,
        live_mode: bool = False,
        reply_meta: dict[str, Any] | None = None,
    ) -> asyncio.Task[None] | None:
        room = self.store.get_room(room_id)
        if not room:
            return None
        members = room["members"]
        text = user_msg.get("content", "")
        mentions = forced_targets if forced_targets else self.parse_mentions(text, members)

        steer_text = text
        if reply_meta:
            steer_text = f"{self._format_reply_context_block(reply_meta)}\n\n{text}".strip()

        live_hint = (
            "【实时语音通话模式】用户正通过麦克风与你实时口头对话。请用自然亲切、口语化的中文回复，精炼控制在 2~4 句话内（避免朗读不便的 Markdown 表格、星号或大段代码）；如果群里还有另一位伙伴，你们各抒己见、不必客套重复。"
            if live_mode
            else ""
        )

        # Case 1: Single-member room (1-on-1 chat)
        if len(members) == 1:
            return await self._dispatch_targets_parallel(
                room_id,
                [members[0]],
                role_directive=live_hint,
                steer_text=steer_text,
                fast_live=live_mode,
                allow_handoff=False,
            )

        # Case 2: Explicit single @mention -> wake/steer/queue ONLY that member (other running engines 100% untouched!)
        if len(mentions) == 1:
            target = mentions[0]
            dir_text = f"{live_hint}\n用户直接 @ 了你，请直接回应并完成要求。".strip()
            return await self._dispatch_targets_parallel(
                room_id,
                [target],
                role_directive=dir_text,
                steer_text=steer_text,
                fast_live=live_mode,
                allow_handoff=True,
                handoff_rounds=1 if live_mode else 2,
            )

        # Case 3: Multi-member group dispatch (respect subset if user @-mentioned 2+ specific members)
        active_targets = (
            [m for m in members if m in mentions]
            if len(mentions) >= 2
            else list(members)
        )
        collab = normalize_collab_mode(room.get("collab_mode"))
        blind = bool(room.get("blind_proposal", False))

        # Mode A: Live voice mode OR Natural Parallel Collaboration (per-engine independent lanes!)
        if live_mode or collab == "natural":
            directive = live_hint or (
                "独立回复用户的消息（盲写模式，先给出你的独立观点或方案）。"
                if blind
                else ""
            )
            return await self._dispatch_targets_parallel(
                room_id,
                active_targets,
                role_directive=directive,
                steer_text=steer_text,
                fast_live=live_mode,
                allow_handoff=not live_mode,
                handoff_rounds=2,
            )

        # Mode B: Ordered N-Member Relay (接力串联 — strictly follows per-room customizable relay_order!)
        full_order = normalize_relay_order(members, room.get("relay_order"))
        order = [e for e in full_order if e in active_targets]
        if not order:
            order = list(active_targets)

        relay_item = {"order": order}
        active_relay = self._relay_tasks.get(room_id)
        if active_relay and not active_relay.done():
            self._relay_queues.setdefault(room_id, []).append(relay_item)
            div = self.store.add_message(
                room_id=room_id,
                sender="system",
                kind="divider",
                content="当前接力串联进行中，本条消息已加入下一轮接力队列（如需单聊某位空闲成员，直接 @ 对方即可并行执行）。",
            )
            await self.broadcast({"type": "message_created", "message": div})
            return active_relay

        rtask = asyncio.create_task(self._relay_lane_runner(room_id, relay_item))
        self._relay_tasks[room_id] = rtask
        return rtask

    async def _relay_lane_runner(self, room_id: str, first_item: dict[str, Any]) -> None:
        cur_task = asyncio.current_task()
        current: dict[str, Any] | None = first_item
        try:
            while current is not None:
                order = list(current["order"])
                room = self.store.get_room(room_id)
                if not room:
                    break
                seq_parts = [
                    f"{CIRCLED_NUMS[i] if i < len(CIRCLED_NUMS) else f'{i + 1}.'} {ENGINE_LABELS.get(eng, eng)}"
                    for i, eng in enumerate(order)
                ]
                seq_str = " → ".join(seq_parts)
                div = self.store.add_message(
                    room_id=room_id,
                    sender="system",
                    kind="divider",
                    content=f"接力串联：{seq_str}",
                    meta={"tooltip": "成员严格按当前接力顺序依次发言并承接前序产出，可在顶部接力顺序栏自由调整。"},
                )
                await self.broadcast({"type": "message_created", "message": div})

                total = len(order)
                completed_all = True
                for idx, eng in enumerate(order):
                    # Wait politely if this specific member is finishing an independent parallel task
                    existing_eng_task = self._engine_tasks.get(room_id, {}).get(eng)
                    if existing_eng_task and not existing_eng_task.done():
                        try:
                            await existing_eng_task
                        except asyncio.CancelledError:
                            raise
                        except Exception:
                            pass

                    step_num = idx + 1
                    prev_names = "、".join(ENGINE_LABELS.get(e, e) for e in order[:idx])
                    next_names = "、".join(ENGINE_LABELS.get(e, e) for e in order[idx + 1 :])

                    if idx == 0:
                        phase_label = f"接力 1/{total} · 首发"
                        role_dir = (
                            f"【接力串联 · 第 1/{total} 棒（首发）】本次接力顺序为：{seq_str}。"
                            f"请先针对用户需求给出清晰完整的首版方案、分析或核心实现；"
                            f"后续将依次交由 {next_names} 审校深化与收口，请把关键依据、结论或改动路径写清楚，无需再额外 @ 伙伴。"
                        )
                    elif idx < total - 1:
                        phase_label = f"接力 {step_num}/{total} · 深化"
                        role_dir = (
                            f"【接力串联 · 第 {step_num}/{total} 棒（审校深化）】本次接力顺序为：{seq_str}。"
                            f"请仔细阅读前面 {prev_names} 的发言，不要重复已正确阐述的内容，直接在此基础上查漏补缺、深化方案、补充验证或推进实现（严禁无故覆盖前一位刚改完的正确部分）；"
                            f"后续将交由 {next_names} 继续收口，无需再额外 @ 伙伴。"
                        )
                    else:
                        phase_label = f"接力 {total}/{total} · 收口"
                        role_dir = (
                            f"【接力串联 · 第 {total}/{total} 棒（终审收口）】本次接力顺序为：{seq_str}。"
                            f"请综合审阅前面 {prev_names} 的全部产出与观点，独立核验关键逻辑与细节；"
                            f"如有明确遗漏或小问题请顺手补齐修正，最后向用户输出一份清晰简洁的最终结论或交付汇总，无需再额外 @ 伙伴。"
                        )

                    step_task = asyncio.create_task(
                        self._run_engine_turn(room_id, eng, role_dir, phase_label=phase_label)
                    )
                    self._engine_tasks.setdefault(room_id, {})[eng] = step_task
                    try:
                        res_msg = await step_task
                    finally:
                        eng_map = self._engine_tasks.get(room_id)
                        if eng_map and eng_map.get(eng) is step_task:
                            eng_map.pop(eng, None)
                    if res_msg and res_msg.get("status") == "stopped":
                        completed_all = False
                        break

                if completed_all:
                    await self.broadcast(
                        {
                            "type": "desktop_notify",
                            "title": f"群聊「{room['title']}」接力串联已完成",
                            "body": f"已按 {seq_str} 顺序完成全员接力与收口。",
                            "engine": "system",
                            "urgent": False,
                            "room_id": room_id,
                        }
                    )

                rq = self._relay_queues.get(room_id)
                if rq and completed_all:
                    current = rq.pop(0)
                elif completed_all:
                    pq = self._pending_queue.get(room_id, [])
                    nxt_idx = next(
                        (
                            i
                            for i, q in enumerate(pq)
                            if q.get("relay_order") and not self._is_queue_item_locked(q)
                        ),
                        -1,
                    )
                    if nxt_idx >= 0:
                        qit = pq.pop(nxt_idx)
                        await self._ensure_queue_item_posted(room_id, qit)
                        await self._broadcast_busy_state(room_id)
                        current = {"order": list(qit["relay_order"])}
                    else:
                        current = None
                else:
                    current = None
        except asyncio.CancelledError:
            pass
        finally:
            if self._relay_tasks.get(room_id) is cur_task:
                self._relay_tasks.pop(room_id, None)
            await self._broadcast_busy_state(room_id)

    async def execute_agreed_plan(self, room_id: str, swapped: bool = False) -> None:
        """Legacy plan_card compatibility handler — gracefully runs across current room members."""
        room = self.store.get_room(room_id)
        if not room:
            return
        self.create_git_checkpoint(room["workspace_dir"])
        order = normalize_relay_order(room["members"], room.get("relay_order"))
        if swapped and len(order) >= 2:
            order = list(reversed(order))

        swap_note = (
            "（注意：群主已点击「互换角色」，请接手原本分配给对方的那一部分任务！）"
            if swapped
            else ""
        )
        div2 = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content="按商定分工并行开工（严格遵守单文件单写入者原则）",
        )
        await self.broadcast({"type": "message_created", "message": div2})

        await self._set_engines_busy_batch(room_id, order)
        await asyncio.gather(
            *(
                self._run_engine_turn(
                    room_id,
                    eng,
                    f"【正式开工】分工已确认{swap_note}。请立即动手完成分配给 {ENGINE_LABELS.get(eng, eng)} 的部分，完成后在群里清晰汇报产出的具体文件路径与验证结果，严禁覆盖其他伙伴负责写入的文件。",
                    phase_label="执行任务",
                )
                for eng in order
            )
        )
        await self.trigger_manual_cross_review(room_id)

    async def start_cross_review(
        self,
        room_id: str,
        *,
        content: str = "",
        attachments: list[dict[str, Any]] | None = None,
        targets: list[str] | None = None,
        reply_to: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        """Launch parallel N-member read-only blind cross-review for an explicit user target
        (or legacy auto-review fallback), non-destructively (idle start immediately, busy queue cleanly)."""
        room = self.store.get_room(room_id)
        if not room:
            return None
        members = list(room["members"])
        if targets:
            reviewers = [m for m in members if m in targets]
        else:
            parsed = self.parse_mentions(content, members) if content else []
            reviewers = [m for m in members if m in parsed] if parsed else list(members)
        if not reviewers:
            reviewers = list(members)

        clean_content = (content or "").strip()
        clean_atts = list(attachments or [])
        reply_meta = self._build_reply_meta(room_id, reply_to)
        user_msg: dict[str, Any] | None = None

        if clean_content or clean_atts or reply_meta:
            msg_meta: dict[str, Any] = {
                **self._make_target_meta(members, reviewers),
                "cross_review": True,
                "review_targets": list(reviewers),
            }
            if reply_meta:
                msg_meta["reply_to"] = reply_meta
            user_msg = self.store.add_message(
                room_id=room_id,
                sender="user",
                kind="chat",
                content=clean_content,
                attachments=clean_atts,
                meta=msg_meta,
                status="done",
            )
            await self.broadcast({"type": "message_created", "message": user_msg})

        names = " · ".join(ENGINE_LABELS.get(m, m) for m in reviewers)
        n_rev = len(reviewers)
        div = self.store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content=f"交叉评审启动 · {names}（{n_rev} 位同步只读盲评）",
            meta={
                "tooltip": "所有参评伙伴同时以只读权限独立审查本次指定目标，自动屏蔽彼此思绪摘要，互不盲从、更快定位隐患。"
            },
        )
        await self.broadcast({"type": "message_created", "message": div})

        if clean_content or clean_atts or reply_meta:
            role_directive = (
                f"【并行交叉评审 · 只读盲评】本次共有 {n_rev} 位伙伴（{names}）同步独立盲评，严禁修改任何文件，"
                f"也不要依赖或等待其他评审者的结论。"
                f"本次参评名单由群主在交叉评审栏明确指定为：{names}；即使评审说明正文中提及了某位伙伴的 @ 名称，"
                f"也仅表示被评审或参考的对象，所有列入本次参评名单的伙伴都必须独立完成只读盲评，切勿因正文中的 @ 而回避或跳过。"
                f"请严格围绕群主刚刚指定的评审目标、关注重点、附件或引用内容"
                f"（必要时可只读查阅相关工作区文件）展开独立审查，并清晰输出："
                f"1) 逻辑漏洞、边界条件遗漏、性能或实现隐患（附具体位置与依据）；"
                f"2) 确认无误或设计合理的部分；"
                f"3) 精炼可落地的修复或优化建议。"
            )
        else:
            role_directive = (
                f"【并行交叉评审 · 只读盲评】本次共有 {n_rev} 位伙伴（{names}）同步独立盲评，严禁修改任何文件。"
                f"本次参评名单由群主在交叉评审栏明确指定为：{names}，所有列入名单的伙伴都必须独立完成只读盲评。"
                f"请严格独立审查群内最新讨论与当前工作区改动，重点找出逻辑缺陷、边界条件遗漏、性能或公式/实现隐患；"
                f"若确认无误请明确说明依据，有隐患请直接给出位置与修复建议。"
            )

        wt = await self._dispatch_targets_parallel(
            room_id,
            reviewers,
            role_directive=role_directive,
            steer_text="",
            override_readonly=True,
            phase_label="交叉评审",
            allow_handoff=False,
        )
        if wt is not None:
            self._room_tasks[room_id] = wt
        return user_msg

    async def trigger_manual_cross_review(self, room_id: str) -> None:
        await self.start_cross_review(room_id)

    async def quote_to_peer(
        self, room_id: str, msg_id: str, target_engine: str, include_thinking: bool
    ) -> dict[str, Any]:
        src = self.store.get_message(msg_id)
        if not src:
            raise ValueError("Source message not found")
        who = "群主" if src["sender"] == "user" else ENGINE_LABELS.get(src["sender"], src["sender"])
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
