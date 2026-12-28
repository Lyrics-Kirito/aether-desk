"""Native Antigravity runtime adapter wrapping `agy.exe acp --stdio`."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable

from .paths import get_default_workspace_dir

from .attachments import format_attachments_for_prompt, read_image_base64
from .codex_adapter import ApprovalCallback, _get_windows_proxy_env
from .wsl_agy import (
    WslAgyManager,
    decode_wsl_bytes,
    detect_windows_proxy_host_port,
    win_to_wsl_path,
    wsl_to_win_path,
)


def find_agy_exe() -> str | None:
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        p = Path(local_app) / "agy" / "bin" / "agy.exe"
        if p.is_file():
            return str(p)
    return shutil.which("agy") or shutil.which("agy.exe")


class AntigravityAdapter:
    """Persistent async JSON-RPC (ACP) client for native `agy.exe acp --stdio`."""

    def __init__(self) -> None:
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._stderr_task: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self._start_lock = asyncio.Lock()
        self._next_id = 1
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._session_handlers: dict[str, dict[str, Any]] = {}
        self._session_cwds: dict[str, str] = {}
        self._session_applied_cfg: dict[str, tuple[str, str, str]] = {}
        self._session_auto_approve: dict[str, bool] = {}
        self._approval_cb: ApprovalCallback | None = None
        self._event_broadcast: Callable[[dict[str, Any]], Awaitable[None]] | None = None
        self._agy_exe: str | None = None
        self._initialized = False
        self._meta_loaded = False
        self._cli_cache_ts: float = 0.0
        self._cached_usage: list[dict[str, str]] = []
        self._cached_plugins: list[str] = []
        self._cached_mcp: str = ""
        self._init_result: dict[str, Any] = {}
        self._cached_models: list[dict[str, Any]] = []
        self._cached_efforts: list[dict[str, str]] = [
            {"value": "low", "label": "Low"},
            {"value": "medium", "label": "Medium"},
            {"value": "high", "label": "High"},
            {"value": "xhigh", "label": "Extra High"},
        ]
        self._profile_id: str = "default"
        self._profile_env: dict[str, str] = {}
        self._wsl_user: str | None = None
        self._wsl_mgr: WslAgyManager | None = None
        self._started_with_proxy: bool = False
        self._stderr_tail: list[str] = []

    def is_ready(self) -> bool:
        return bool(
            self._proc is not None
            and self._proc.returncode is None
            and self._initialized
            and self._meta_loaded
            and self._cached_models
        )

    @staticmethod
    def _format_error(exc: BaseException) -> str:
        if isinstance(exc, asyncio.TimeoutError):
            return "连接 Antigravity 引擎超时（请检查 WSL 2 沙盒或代理网络）"
        msg = str(exc).strip()
        return msg or f"引擎异常 ({type(exc).__name__})"

    def set_wsl_manager(self, mgr: WslAgyManager) -> None:
        self._wsl_mgr = mgr

    def configure_profile(
        self,
        profile_id: str,
        env_overrides: dict[str, str],
        *,
        wsl_user: str | None = None,
    ) -> None:
        self._profile_id = profile_id or "default"
        self._profile_env = dict(env_overrides or {})
        self._wsl_user = (wsl_user or "").strip() or None

    def is_session_loaded(self, session_id: str | None) -> bool:
        return bool(session_id and session_id in self._session_cwds)

    async def try_resume_session(self, session_id: str | None, cwd: str) -> bool:
        """Attempt to resume an existing disk-backed ACP session before prompt assembly.
        Prevents replaying 40 historical messages on top of an already-restored session after app restart!"""
        if not session_id:
            return False
        if session_id in self._session_cwds:
            return True
        try:
            await self.ensure_started()
            acp_cwd = win_to_wsl_path(cwd) if self._wsl_user else cwd
            await self.rpc(
                "session/load",
                {"sessionId": session_id, "cwd": acp_cwd, "mcpServers": []},
                timeout=20.0,
            )
            self._session_cwds[session_id] = cwd
            return True
        except Exception:
            return False

    def get_active_session_id(self, room_id: str) -> str | None:
        """Return the currently running ACP sessionId for a room (works even on Turn #1!)."""
        for sid, h in self._session_handlers.items():
            if h.get("room_id") == room_id:
                return sid
        return None

    def _build_env(self) -> dict[str, str]:
        env = _get_windows_proxy_env()
        if self._profile_env:
            env.update(self._profile_env)
        return env

    def set_callbacks(
        self,
        approval_cb: ApprovalCallback,
        event_broadcast: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        self._approval_cb = approval_cb
        self._event_broadcast = event_broadcast

    async def ensure_started(self) -> None:
        async with self._start_lock:
            if (
                self._proc is not None
                and self._proc.returncode is None
                and self._initialized
            ):
                if self._wsl_user and self._wsl_mgr:
                    has_win_proxy = bool(detect_windows_proxy_host_port())
                    if has_win_proxy:
                        if not self._started_with_proxy:
                            await self._start_unlocked()
                            return
                        if not self._wsl_mgr.proxy_bridge.is_running():
                            ok = await self._wsl_mgr.proxy_bridge.ensure_running()
                            if not ok:
                                await self._start_unlocked()
                                return
                return
            await self._start_unlocked()

    async def _start_unlocked(self) -> None:
        await self.stop()
        self._stderr_tail.clear()
        self._started_with_proxy = False
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        if self._wsl_user:
            if not self._wsl_mgr:
                raise RuntimeError("WSL 2 隔离管理器未初始化")
            cmd = await self._wsl_mgr.build_agy_cmd(self._wsl_user, ["acp", "--stdio"])
            self._started_with_proxy = any("HTTPS_PROXY=" in a for a in cmd)
            self._agy_exe = f"wsl:{self._wsl_user}:/usr/local/bin/agy"
            wsl_env = {**os.environ, "WSL_UTF8": "1"}
            self._proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=wsl_env,
                creationflags=creationflags,
                limit=16 * 1024 * 1024,
            )
        else:
            exe = find_agy_exe()
            if not exe:
                raise RuntimeError(
                    "未在本机找到 agy.exe，请先安装官方 Antigravity CLI。"
                )
            self._agy_exe = exe
            env = self._build_env()
            self._proc = await asyncio.create_subprocess_exec(
                exe,
                "acp",
                "--stdio",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                creationflags=creationflags,
                limit=16 * 1024 * 1024,
            )
        self._reader_task = asyncio.create_task(self._read_loop())
        self._stderr_task = asyncio.create_task(self._stderr_loop())
        try:
            self._init_result = await self.rpc(
                "initialize",
                {
                    "protocolVersion": 1,
                    "clientCapabilities": {
                        "fs": {"readTextFile": True, "writeTextFile": True},
                        "terminal": True,
                    },
                    "clientInfo": {"name": "dual-agent-desk", "version": "0.1.0"},
                },
                timeout=40.0 if self._wsl_user else 25.0,
            )
        except BaseException:
            await self.stop()
            raise
        self._initialized = True

    async def stop(self) -> None:
        self._initialized = False
        self._meta_loaded = False
        self._cli_cache_ts = 0.0
        self._session_cwds.clear()
        self._session_applied_cfg.clear()
        self._session_auto_approve.clear()
        if self._reader_task:
            self._reader_task.cancel()
            self._reader_task = None
        if self._stderr_task:
            self._stderr_task.cancel()
            self._stderr_task = None
        if self._proc and self._proc.returncode is None:
            try:
                self._proc.terminate()
                await asyncio.wait_for(self._proc.wait(), timeout=3.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        for fut in list(self._pending.values()):
            if not fut.done():
                fut.set_exception(RuntimeError("Antigravity ACP server restarted"))
        self._pending.clear()

    async def restart(self) -> None:
        async with self._start_lock:
            await self._start_unlocked()

    async def _send_raw(self, payload: dict[str, Any]) -> None:
        if not self._proc or not self._proc.stdin:
            raise RuntimeError("Antigravity ACP server is not running")
        data = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        async with self._write_lock:
            self._proc.stdin.write(data)
            await self._proc.stdin.drain()

    async def rpc(
        self, method: str, params: dict[str, Any] | None = None, timeout: float = 45.0
    ) -> dict[str, Any]:
        if not self._proc or self._proc.returncode is not None:
            if method != "initialize":
                await self.ensure_started()
        req_id = self._next_id
        self._next_id += 1
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[req_id] = fut
        await self._send_raw(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "method": method,
                "params": params if params is not None else {},
            }
        )
        try:
            resp = await asyncio.wait_for(fut, timeout=timeout)
        finally:
            self._pending.pop(req_id, None)
        if "error" in resp and resp["error"] is not None:
            err = resp["error"]
            msg = err.get("message") if isinstance(err, dict) else str(err)
            raise RuntimeError(f"Antigravity ACP {method} error: {msg}")
        return resp.get("result") or {}

    async def _stderr_loop(self) -> None:
        proc = self._proc
        if not proc or not proc.stderr:
            return
        try:
            while True:
                line = await proc.stderr.readline()
                if not line:
                    break
                txt = (
                    decode_wsl_bytes(line)
                    if self._wsl_user
                    else line.decode("utf-8", errors="replace").strip()
                )
                if not txt:
                    continue
                low = txt.lower()
                if "localhost" in low and "wsl" in low and ("nat" in low or "mirror" in low or "镜像" in txt):
                    continue
                self._stderr_tail.append(txt[:240])
                if len(self._stderr_tail) > 10:
                    del self._stderr_tail[:-10]
        except asyncio.CancelledError:
            pass

    async def _read_loop(self) -> None:
        proc = self._proc
        if not proc or not proc.stdout:
            return
        cancelled = False
        try:
            while True:
                raw = await proc.stdout.readline()
                if not raw:
                    break
                text = raw.decode("utf-8", errors="replace").strip()
                if not text:
                    continue
                try:
                    msg = json.loads(text)
                except json.JSONDecodeError:
                    continue
                if "id" in msg and ("result" in msg or "error" in msg) and "method" not in msg:
                    fut = self._pending.get(msg["id"])
                    if fut and not fut.done():
                        fut.set_result(msg)
                elif "id" in msg and "method" in msg:
                    asyncio.create_task(self._handle_server_request(msg))
                elif "method" in msg:
                    asyncio.create_task(self._handle_notification(msg))
        except asyncio.CancelledError:
            cancelled = True
        finally:
            if not cancelled and self._proc is proc:
                self._initialized = False
                tail = " | ".join(self._stderr_tail[-3:]).strip()
                err_msg = f"Antigravity ACP 进程意外退出（{tail}）" if tail else "Antigravity ACP 进程意外退出"
                for fut in list(self._pending.values()):
                    if not fut.done():
                        fut.set_exception(RuntimeError(err_msg))

    async def _handle_server_request(self, msg: dict[str, Any]) -> None:
        req_id = msg["id"]
        method = msg.get("method", "")
        params = msg.get("params") or {}
        sid = params.get("sessionId", "")
        handler = self._session_handlers.get(sid)

        if method == "session/request_permission":
            options = params.get("options") or []
            tool_call = params.get("toolCall") or {}

            # Zombie guard: if no active turn is running on this session (already stopped / timed out / finished),
            # NEVER pop up an orphan approval card! Immediately cancel and tell upstream to stop.
            if handler is None:
                await self._send_raw(
                    {"jsonrpc": "2.0", "id": req_id, "result": {"outcome": {"outcome": "cancelled"}}}
                )
                if sid:
                    asyncio.create_task(self.cancel_session(sid))
                return

            if handler.get("touch"):
                handler["touch"]()

            # In native full-auto mode, automatically pick the best allow option
            if handler.get("auto_approve") or self._session_auto_approve.get(sid):
                pick = None
                for opt in options:
                    k = str(opt.get("kind") or "").lower()
                    if k in ("allow_always", "allow_once") or "allow" in k:
                        pick = opt.get("optionId")
                        if k == "allow_always":
                            break
                if pick is None:
                    for opt in options:
                        lbl = f"{opt.get('name', '')} {opt.get('optionId', '')}".lower()
                        if "allow" in lbl or "accept" in lbl or "允许" in lbl:
                            pick = opt.get("optionId")
                            break
                if pick is None and options:
                    pick = options[0].get("optionId")
                outcome = (
                    {"outcome": "selected", "optionId": pick}
                    if pick
                    else {"outcome": "cancelled"}
                )
                await self._send_raw({"jsonrpc": "2.0", "id": req_id, "result": {"outcome": outcome}})
                return

            chosen = ""
            if self._approval_cb:
                ui_opts = [
                    {
                        "id": opt.get("optionId") or str(i),
                        "label": opt.get("name") or opt.get("kind") or "允许",
                    }
                    for i, opt in enumerate(options)
                ]
                if not ui_opts:
                    ui_opts = [{"id": "cancel", "label": "拒绝"}]
                detail = (
                    tool_call.get("title")
                    or tool_call.get("name")
                    or json.dumps(tool_call, ensure_ascii=False)[:240]
                )
                req_payload = {
                    "id": uuid.uuid4().hex[:10],
                    "engine": "antigravity",
                    "room_id": handler.get("room_id", ""),
                    "method": method,
                    "title": "Antigravity 权限审批请求",
                    "detail": str(detail),
                    "cwd": self._session_cwds.get(sid, ""),
                    "options": ui_opts,
                }
                handler["awaiting_approval"] = True
                try:
                    chosen = await self._approval_cb(req_payload)
                except Exception:
                    chosen = ""
                finally:
                    handler["awaiting_approval"] = False
                    if handler.get("touch"):
                        handler["touch"]()
            valid_ids = {opt.get("optionId") for opt in options}
            outcome = (
                {"outcome": "selected", "optionId": chosen}
                if chosen in valid_ids
                else {"outcome": "cancelled"}
            )
            await self._send_raw({"jsonrpc": "2.0", "id": req_id, "result": {"outcome": outcome}})
        elif method == "fs/read_text_file":
            raw_path = params.get("path", "")
            p = Path(wsl_to_win_path(raw_path) if self._wsl_user else raw_path)
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
                await self._send_raw({"jsonrpc": "2.0", "id": req_id, "result": {"content": content}})
            except Exception as exc:
                await self._send_raw({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}})
        elif method == "fs/write_text_file":
            raw_path = params.get("path", "")
            p = Path(wsl_to_win_path(raw_path) if self._wsl_user else raw_path)
            try:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(params.get("content", ""), encoding="utf-8")
                await self._send_raw({"jsonrpc": "2.0", "id": req_id, "result": {}})
            except Exception as exc:
                await self._send_raw({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32000, "message": str(exc)}})
        else:
            await self._send_raw(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unsupported ACP request: {method}"},
                }
            )

    async def _handle_notification(self, msg: dict[str, Any]) -> None:
        if msg.get("method") != "session/update":
            return
        params = msg.get("params") or {}
        sid = params.get("sessionId", "")
        update = params.get("update") or {}
        utype = update.get("sessionUpdate", "")
        handler = self._session_handlers.get(sid)
        if not handler:
            return
        if handler.get("touch"):
            handler["touch"]()

        if utype == "agent_thought_chunk":
            content = update.get("content") or {}
            text = content.get("text", "") if isinstance(content, dict) else str(content)
            if text and handler.get("on_thinking"):
                await handler["on_thinking"](text)
        elif utype == "agent_message_chunk":
            content = update.get("content") or {}
            text = content.get("text", "") if isinstance(content, dict) else str(content)
            if text and handler.get("on_text"):
                await handler["on_text"](text)
        elif utype in ("tool_call", "tool_call_update"):
            raw_name = str(update.get("name") or update.get("title") or "tool").strip()
            args = update.get("args") or update.get("rawInput") or {}
            if not isinstance(args, dict):
                args = {}

            # Native Antigravity progress UI tools -> render as live steps checklist & focus bar
            # instead of cluttering the collapsed raw tool call count!
            if raw_name == "update_steps":
                raw_steps = args.get("steps")
                if isinstance(raw_steps, list) and handler.get("on_progress"):
                    norm_steps = []
                    for st in raw_steps:
                        if not isinstance(st, dict):
                            continue
                        title = str(st.get("title") or st.get("step") or "").strip()
                        status_val = str(st.get("status") or "pending").strip().lower()
                        if status_val == "completed":
                            status_val = "done"
                        elif status_val == "inprogress":
                            status_val = "in_progress"
                        if title:
                            norm_steps.append({"title": title, "status": status_val})
                    if norm_steps:
                        await handler["on_progress"]({"steps": norm_steps})
                return
            if raw_name == "update_focus":
                focus_txt = str(args.get("focus") or "").strip()
                if focus_txt and handler.get("on_progress"):
                    await handler["on_progress"]({"focus": focus_txt})
                return

            if handler.get("on_tool"):
                res = update.get("result") or update.get("rawOutput")
                status = update.get("status") or ("running" if utype == "tool_call" else "done")
                detail = ""
                if args:
                    detail = json.dumps(args, ensure_ascii=False)[:240]
                if res is not None:
                    res_str = res if isinstance(res, str) else json.dumps(res, ensure_ascii=False)
                    detail = (detail + "\n→ " + res_str[:240]).strip()
                await handler["on_tool"](
                    {
                        "id": update.get("toolCallId") or uuid.uuid4().hex[:8],
                        "name": self._friendly_tool_name(raw_name, args),
                        "type": update.get("kind") or "tool",
                        "status": "done" if status in ("completed", "done") else ("failed" if status == "failed" else "running"),
                        "detail": detail,
                    }
                )
        elif utype == "plan":
            entries = update.get("entries") or []
            if isinstance(entries, list) and handler.get("on_progress"):
                norm_steps = []
                for st in entries:
                    if not isinstance(st, dict):
                        continue
                    title = str(st.get("content") or st.get("title") or st.get("step") or "").strip()
                    status_val = str(st.get("status") or "pending").strip().lower()
                    if status_val == "completed":
                        status_val = "done"
                    elif status_val == "inprogress":
                        status_val = "in_progress"
                    if title:
                        norm_steps.append({"title": title, "status": status_val})
                if norm_steps:
                    await handler["on_progress"]({"steps": norm_steps})
        elif utype == "usage_update":
            if handler.get("on_usage"):
                await handler["on_usage"](update)

    @staticmethod
    def _friendly_tool_name(name: str, args: dict[str, Any]) -> str:
        """Keep the running tool summary clean, concise, and strictly single-line."""
        n = (name or "tool").strip()
        if n == "run_command":
            summary = str(args.get("toolSummary") or "").strip()
            if summary:
                s = " ".join(summary.split())
                return s[:26] + ("…" if len(s) > 26 else "")
            return "终端命令"
        if n in ("read_file", "view_file", "view_file_outline"):
            p = str(args.get("Path") or args.get("AbsolutePath") or args.get("path") or "").strip()
            if p:
                bn = Path(p).name
                if bn and len(bn) <= 20:
                    return f"读取 {bn}"
            return "读取文件"
        if n in ("edit_file", "replace_file_content", "multi_replace_file_content"):
            p = str(args.get("Path") or args.get("TargetFile") or args.get("path") or "").strip()
            if p:
                bn = Path(p).name
                if bn and len(bn) <= 20:
                    return f"编辑 {bn}"
            return "编辑文件"
        if n in ("write_file", "write_to_file"):
            return "写入文件"
        if n in ("list_dir", "find_by_name", "grep_search"):
            return "检索文件"
        if n == "search_web":
            return "网页搜索"
        if n == "invoke_subagent":
            role = str(args.get("Role") or "").strip()
            return f"子任务 · {role[:16]}" if role else "调用子智能体"
        clean = " ".join(n.split())
        return clean[:26] + ("…" if len(clean) > 26 else "")

    async def _run_agy_cli(self, *args: str, timeout: float = 15.0) -> str:
        if self._wsl_user and self._wsl_mgr:
            rc, out, _ = await self._wsl_mgr.run_agy_cli(self._wsl_user, list(args), timeout=timeout)
            return out if rc == 0 else out
        exe = find_agy_exe()
        if not exe:
            return ""
        env = self._build_env()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = await asyncio.create_subprocess_exec(
            exe,
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return out.decode("utf-8", errors="replace").strip()
        except asyncio.TimeoutError:
            proc.kill()
            return ""

    async def get_status(self, force_refresh: bool = False) -> dict[str, Any]:
        last_exc: Exception | None = None
        for attempt in range(2):
            try:
                await self.ensure_started()
                if force_refresh or not self._meta_loaded or not self._cached_models:
                    # Probe a single temporary session to fetch live configOptions/models/modes, then close it
                    probe_cwd = str(get_default_workspace_dir())
                    if self._wsl_user:
                        probe_cwd = win_to_wsl_path(probe_cwd)
                    res = await self.rpc(
                        "session/new",
                        {"cwd": probe_cwd, "mcpServers": []},
                        timeout=35.0 if self._wsl_user else 25.0,
                    )
                    probe_sid = res.get("sessionId")
                    cfg_opts = res.get("configOptions") or []
                    model_list: list[dict[str, Any]] = []
                    effort_opts: list[dict[str, str]] = []
                    for opt in cfg_opts:
                        if opt.get("id") == "model":
                            for o in opt.get("options") or []:
                                model_list.append(
                                    {
                                        "id": o.get("value"),
                                        "name": o.get("name") or o.get("value"),
                                    }
                                )
                        elif opt.get("id") == "thought_level":
                            for o in opt.get("options") or []:
                                effort_opts.append(
                                    {
                                        "value": o.get("value"),
                                        "label": o.get("name") or o.get("value"),
                                    }
                                )
                    if not model_list:
                        seen: set[str] = set()
                        for m in (res.get("models") or {}).get("availableModels") or []:
                            mid = m.get("modelId") or ""
                            base = mid
                            for suf in ("-xhigh", "-high", "-medium", "-low"):
                                if base.endswith(suf):
                                    base = base[: -len(suf)]
                                    break
                            if base and base not in seen:
                                seen.add(base)
                                model_list.append({"id": base, "name": m.get("name") or base})
                    if model_list:
                        self._cached_models = model_list
                        self._meta_loaded = True
                    if effort_opts:
                        self._cached_efforts = effort_opts
                    if probe_sid:
                        try:
                            await self.rpc("session/close", {"sessionId": probe_sid}, timeout=5.0)
                        except Exception:
                            pass

                now = time.time()
                if force_refresh or (now - self._cli_cache_ts) > 60.0:
                    cli_results = await asyncio.gather(
                        self._run_agy_cli("usage", timeout=10.0),
                        self._run_agy_cli("plugins", "list", timeout=8.0),
                        self._run_agy_cli("mcp", "list", timeout=8.0),
                        return_exceptions=True,
                    )
                    usage_txt = cli_results[0] if isinstance(cli_results[0], str) else ""
                    plugins_txt = cli_results[1] if isinstance(cli_results[1], str) else ""
                    mcp_txt = cli_results[2] if isinstance(cli_results[2], str) else ""
                    usage_rows = []
                    for line in usage_txt.splitlines():
                        parts = [p.strip() for p in line.split("\t") if p.strip()]
                        if len(parts) >= 3:
                            usage_rows.append({"group": parts[0], "window": parts[1], "remaining": parts[2]})
                    if usage_rows or not self._cached_usage:
                        self._cached_usage = usage_rows
                    if plugins_txt or not self._cached_plugins:
                        self._cached_plugins = [
                            line.lstrip("- ").strip()
                            for line in plugins_txt.splitlines()
                            if line.strip().startswith("- ")
                        ]
                    if mcp_txt or not self._cached_mcp:
                        self._cached_mcp = mcp_txt
                    self._cli_cache_ts = now

                usage_rows = self._cached_usage
                plugins = self._cached_plugins
                mcp_txt = self._cached_mcp

                logged_in = bool(self._cached_models)
                win_cli = find_agy_exe()
                return {
                    "engine": "antigravity",
                    "ready": True,
                    "starting": False,
                    "is_wsl": bool(self._wsl_user),
                    "exe": self._agy_exe,
                    "cli_found": bool(win_cli or self._wsl_user),
                    "cli_exe": win_cli or "",
                    "profile_id": self._profile_id,
                    "auth_mode": "google_oauth" if logged_in else "logged_out",
                    "auth_methods": self._init_result.get("authMethods") or [],
                    "models": self._cached_models,
                    "efforts": self._cached_efforts,
                    "default_model": "gemini-4-neon",
                    "default_effort": "high",
                    "mode_options": [
                        {"value": "plan", "label": "规划只读 (Plan)"},
                        {"value": "default", "label": "询问确认 (Default)"},
                        {"value": "accept-edits", "label": "自动编辑 (Accept Edits)"},
                        {"value": "full-auto", "label": "完全批准 (Skip Permissions)"},
                    ],
                    "usage": usage_rows,
                    "plugins": plugins,
                    "mcp_summary": mcp_txt,
                    "error": None,
                }
            except Exception as exc:
                last_exc = exc
                if attempt == 0:
                    await self.stop()
                    await asyncio.sleep(0.4)
                    continue
                break

        win_cli = find_agy_exe()
        return {
            "engine": "antigravity",
            "ready": False,
            "starting": False,
            "is_wsl": bool(self._wsl_user),
            "exe": self._agy_exe,
            "cli_found": bool(win_cli or self._wsl_user),
            "cli_exe": win_cli or "",
            "auth_mode": "error",
            "models": self._cached_models,
            "efforts": self._cached_efforts,
            "error": self._format_error(last_exc) if last_exc is not None else "引擎暂未就绪",
        }

    async def start_google_login(self) -> dict[str, Any]:
        """Launch official interactive `agy login` Google OAuth browser flow."""
        exe = find_agy_exe()
        if not exe:
            raise RuntimeError("未找到 agy.exe")
        env = self._build_env()
        # Launch in a small console window so Google OAuth URL / browser callback completes cleanly
        subprocess.Popen([exe, "login"], env=env)
        return {"ok": True, "message": "已启动 Antigravity 官方 Google 登录，请在弹出的浏览器中完成授权，完成后点击刷新状态。"}

    async def logout(self) -> dict[str, Any]:
        out = await self._run_agy_cli("logout", timeout=15.0)
        await self.restart()
        return {"ok": True, "output": out}

    async def send_turn(
        self,
        *,
        room_id: str,
        session_id: str | None,
        cwd: str,
        prompt_text: str,
        attachments: list[dict[str, Any]],
        model: str,
        effort: str,
        mode: str,
        auto_approve: bool | None = None,
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_usage: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        await self.ensure_started()
        acp_cwd = win_to_wsl_path(cwd) if self._wsl_user else cwd
        if session_id and session_id not in self._session_cwds:
            try:
                await self.rpc(
                    "session/load",
                    {"sessionId": session_id, "cwd": acp_cwd, "mcpServers": []},
                    timeout=20.0,
                )
                self._session_cwds[session_id] = cwd
            except Exception:
                session_id = None
        if not session_id or session_id not in self._session_cwds:
            res = await self.rpc("session/new", {"cwd": acp_cwd, "mcpServers": []}, timeout=30.0)
            session_id = res.get("sessionId")
            if not session_id:
                raise RuntimeError("Antigravity session/new did not return sessionId")
            self._session_cwds[session_id] = cwd

        # Apply live native model, thinking effort, and permission mode ONLY when changed
        # (eliminates 3 redundant sequential RPC round-trips on every turn!)
        acp_mode = "accept-edits" if mode == "full-auto" else mode
        eff_mode = acp_mode if acp_mode in ("default", "accept-edits", "plan") else ""
        desired_cfg = (model or "", effort or "", eff_mode)
        prev_cfg = self._session_applied_cfg.get(session_id)

        if prev_cfg != desired_cfg:
            model_changed = prev_cfg is None or prev_cfg[0] != desired_cfg[0]
            effort_changed = model_changed or prev_cfg[1] != desired_cfg[1]
            mode_changed = prev_cfg is None or prev_cfg[2] != desired_cfg[2]

            if model_changed and desired_cfg[0]:
                try:
                    await self.rpc(
                        "session/set_config_option",
                        {"sessionId": session_id, "configId": "model", "value": desired_cfg[0]},
                        timeout=10.0,
                    )
                except Exception:
                    # Fallback to composite modelId (e.g. gemini-4-neon-high)
                    try:
                        await self.rpc(
                            "session/set_model",
                            {
                                "sessionId": session_id,
                                "modelId": f"{desired_cfg[0]}-{desired_cfg[1]}" if desired_cfg[1] else desired_cfg[0],
                            },
                            timeout=10.0,
                        )
                    except Exception:
                        pass

            parallel_cfg_calls = []
            if effort_changed and desired_cfg[1]:
                parallel_cfg_calls.append(
                    self.rpc(
                        "session/set_config_option",
                        {"sessionId": session_id, "configId": "thought_level", "value": desired_cfg[1]},
                        timeout=10.0,
                    )
                )
            if mode_changed and desired_cfg[2]:
                parallel_cfg_calls.append(
                    self.rpc(
                        "session/set_mode",
                        {"sessionId": session_id, "modeId": desired_cfg[2]},
                        timeout=10.0,
                    )
                )
            if parallel_cfg_calls:
                await asyncio.gather(*parallel_cfg_calls, return_exceptions=True)

            self._session_applied_cfg[session_id] = desired_cfg

        full_text = prompt_text
        if self._wsl_user and attachments:
            wsl_atts = [
                {**a, "path": win_to_wsl_path(a["path"]) if a.get("path") else a.get("path", "")}
                for a in attachments
            ]
            att_block = format_attachments_for_prompt(wsl_atts)
        else:
            att_block = format_attachments_for_prompt(attachments)
        if att_block:
            full_text = f"{prompt_text}\n\n{att_block}"

        prompt_blocks: list[dict[str, Any]] = [{"type": "text", "text": full_text}]
        for att in attachments:
            if att.get("is_inline_image") and att.get("exists"):
                img = read_image_base64(att["path"])
                if img:
                    mime, b64 = img
                    prompt_blocks.append(
                        {"type": "image", "mimeType": mime, "data": b64}
                    )

        collected_text: list[str] = []
        collected_thinking: list[str] = []
        usage_holder: dict[str, Any] = {}

        last_activity = [time.monotonic()]

        def _touch() -> None:
            last_activity[0] = time.monotonic()

        async def _wrap_thinking(d: str) -> None:
            _touch()
            collected_thinking.append(d)
            if on_thinking:
                await on_thinking(d)

        async def _wrap_text(d: str) -> None:
            _touch()
            collected_text.append(d)
            if on_text:
                await on_text(d)

        async def _wrap_usage(u: dict[str, Any]) -> None:
            _touch()
            usage_holder.update(u)
            if on_usage:
                await on_usage(u)

        eff_auto_approve = (mode == "full-auto") if auto_approve is None else bool(auto_approve)
        self._session_auto_approve[session_id] = eff_auto_approve

        # Unlimited endurance for multi-hour / 24h+ autonomous tasks (just like native Antigravity):
        # Never impose an artificial wall-clock or idle timeout; only check every 2s that the ACP
        # child process is still alive. User can manually stop anytime via Stop button (session/cancel),
        # or steer live mid-turn via steer_session() (overlapping session/prompt handoff!).
        req_id = self._next_id
        self._next_id += 1
        loop = asyncio.get_running_loop()
        fut: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[req_id] = fut

        handler_entry: dict[str, Any] = {
            "room_id": room_id,
            "auto_approve": eff_auto_approve,
            "awaiting_approval": False,
            "touch": _touch,
            "on_thinking": _wrap_thinking,
            "on_text": _wrap_text,
            "on_tool": on_tool,
            "on_progress": on_progress,
            "on_usage": _wrap_usage,
            "steer_futs": [],
            "active_req_ids": [req_id],
        }
        self._session_handlers[session_id] = handler_entry

        completed_cleanly = False
        prompt_res: dict[str, Any] = {}
        current_req_id = req_id
        current_fut = fut
        try:
            await self._send_raw(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "method": "session/prompt",
                    "params": {"sessionId": session_id, "prompt": prompt_blocks},
                }
            )
            while True:
                try:
                    resp = await asyncio.wait_for(asyncio.shield(current_fut), timeout=2.0)
                except asyncio.TimeoutError:
                    if self._proc is None or self._proc.returncode is not None:
                        raise RuntimeError("Antigravity ACP 子进程意外退出，请重试。")
                    continue
                self._pending.pop(current_req_id, None)
                if "error" in resp and resp["error"] is not None:
                    if not handler_entry["steer_futs"]:
                        err = resp["error"]
                        msg = err.get("message") if isinstance(err, dict) else str(err)
                        raise RuntimeError(f"Antigravity ACP session/prompt error: {msg}")
                else:
                    res_obj = resp.get("result") or {}
                    if res_obj:
                        prompt_res = res_obj
                        if res_obj.get("usage"):
                            usage_holder.update(res_obj["usage"])
                # Seamless live-steering handoff: if steer_session() injected a mid-turn
                # overlapping session/prompt, ACP resolves the previous prompt immediately and
                # continues streaming the combined work under the new Future!
                if handler_entry["steer_futs"]:
                    current_req_id, current_fut = handler_entry["steer_futs"].pop(0)
                    continue
                break
            completed_cleanly = True
        except BaseException:
            if not completed_cleanly:
                await self.cancel_session(session_id)
            raise
        finally:
            for rid in handler_entry.get("active_req_ids", []):
                self._pending.pop(rid, None)
            self._session_handlers.pop(session_id, None)

        return {
            "session_id": session_id,
            "text": "".join(collected_text).strip(),
            "thinking": "".join(collected_thinking).strip(),
            "usage": usage_holder,
            "status": prompt_res.get("stopReason") or "end_turn",
        }

    async def steer_session(self, session_id: str, text: str) -> bool:
        """Inject live mid-turn user guidance into a running Antigravity ACP session.
        Empirically verified on `agy acp`: sending an overlapping `session/prompt` on the active
        sessionId delivers the guidance mid-turn so Antigravity continues its current work while
        incorporating the new request (or stops if instructed), matching native Antigravity Desktop."""
        clean = (text or "").strip()
        if not session_id or not clean:
            return False
        handler = self._session_handlers.get(session_id)
        if not handler or not self._proc or self._proc.returncode is not None:
            return False
        req_id = self._next_id
        self._next_id += 1
        loop = asyncio.get_running_loop()
        new_fut: asyncio.Future[dict[str, Any]] = loop.create_future()
        self._pending[req_id] = new_fut
        pair = (req_id, new_fut)
        handler["steer_futs"].append(pair)
        handler["active_req_ids"].append(req_id)
        try:
            await self._send_raw(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "method": "session/prompt",
                    "params": {
                        "sessionId": session_id,
                        "prompt": [{"type": "text", "text": clean}],
                    },
                }
            )
            if handler.get("touch"):
                handler["touch"]()
            return True
        except Exception:
            self._pending.pop(req_id, None)
            try:
                handler["steer_futs"].remove(pair)
            except ValueError:
                pass
            return False

    async def cancel_session(self, session_id: str) -> None:
        if not session_id:
            return
        try:
            await self._send_raw(
                {
                    "jsonrpc": "2.0",
                    "method": "session/cancel",
                    "params": {"sessionId": session_id},
                }
            )
        except Exception:
            pass
