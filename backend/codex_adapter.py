"""Native Codex runtime adapter wrapping `codex.exe app-server --stdio`."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import time
import uuid
import webbrowser
from pathlib import Path
from typing import Any, Awaitable, Callable

from .attachments import format_attachments_for_prompt

ApprovalCallback = Callable[[dict[str, Any]], Awaitable[str]]


def find_codex_exe() -> str | None:
    """Dynamically locate the latest installed native `codex.exe`."""
    candidates: list[Path] = []
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        bin_root = Path(local_app) / "OpenAI" / "Codex" / "bin"
        if bin_root.is_dir():
            for p in bin_root.rglob("codex.exe"):
                candidates.append(p)
    if candidates:
        candidates.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        return str(candidates[0])
    in_path = shutil.which("codex") or shutil.which("codex.exe")
    if in_path:
        return in_path
    # Fallback: MSIX package install location
    try:
        out = subprocess.check_output(
            [
                "powershell.exe",
                "-NoProfile",
                "-Command",
                "(Get-AppxPackage OpenAI.Codex).InstallLocation",
            ],
            text=True,
            timeout=5,
        ).strip()
        if out:
            for p in Path(out).rglob("codex.exe"):
                return str(p)
    except Exception:
        pass
    return None


def _get_windows_proxy_env() -> dict[str, str]:
    env = dict(os.environ)
    if env.get("HTTP_PROXY") or env.get("HTTPS_PROXY"):
        return env
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
        ) as key:
            enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
            server, _ = winreg.QueryValueEx(key, "ProxyServer")
            if enabled and server:
                proxy = str(server).strip()
                if "=" in proxy:
                    parts = dict(
                        p.split("=", 1) for p in proxy.split(";") if "=" in p
                    )
                    proxy = parts.get("https") or parts.get("http") or ""
                if proxy and not proxy.startswith("http"):
                    proxy = "http://" + proxy
                if proxy:
                    env["HTTP_PROXY"] = proxy
                    env["HTTPS_PROXY"] = proxy
    except Exception:
        pass
    return env


class CodexAdapter:
    """Persistent async JSON-RPC client for native `codex.exe app-server --stdio`."""

    def __init__(self) -> None:
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._stderr_task: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self._start_lock = asyncio.Lock()
        self._next_id = 1
        self._pending: dict[int, asyncio.Future[dict[str, Any]]] = {}
        self._turn_handlers: dict[str, dict[str, Any]] = {}
        self._approval_cb: ApprovalCallback | None = None
        self._event_broadcast: Callable[[dict[str, Any]], Awaitable[None]] | None = None
        self._codex_exe: str | None = None
        self._initialized = False
        self._loaded_threads: set[str] = set()
        self._cached_models: list[dict[str, Any]] = []
        self._last_error: str | None = None
        self._profile_id: str = "default"
        self._profile_env: dict[str, str] = {}

    def configure_profile(self, profile_id: str, env_overrides: dict[str, str]) -> None:
        self._profile_id = profile_id or "default"
        self._profile_env = dict(env_overrides or {})

    def is_running(self) -> bool:
        return bool(self._proc is not None and self._proc.returncode is None and self._initialized)

    def _build_env(self) -> dict[str, str]:
        env = _get_windows_proxy_env()
        if self._profile_env:
            env.update(self._profile_env)
        return env

    async def read_account_and_limits(self) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        try:
            await self.ensure_started()
            acc = await self.rpc("account/read", {}, timeout=8.0)
            rl = None
            try:
                rl = await self.rpc("account/rateLimits/read", {}, timeout=8.0)
            except Exception:
                rl = None
            return acc, rl
        except Exception:
            return None, None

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
                return
            await self._start_unlocked()

    async def _start_unlocked(self) -> None:
        await self.stop()
        exe = find_codex_exe()
        if not exe:
            raise RuntimeError("未在本机找到 codex.exe，请先安装 Codex 桌面端或 CLI。")
        self._codex_exe = exe
        env = self._build_env()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        cmd: list[str] = [exe]
        # Non-default isolated profiles ALWAYS store credentials in CODEX_HOME/auth.json
        # so they NEVER touch Windows Credential Manager or external Codex Desktop!
        if self._profile_id != "default":
            cmd.extend(["-c", 'cli_auth_credentials_store="file"'])
        cmd.extend(
            [
                "app-server",
                "--stdio",
                "-c",
                "mcp_servers.node_repl.enabled=false",
                "-c",
                "notify=[]",
            ]
        )
        self._proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
            limit=16 * 1024 * 1024,
        )
        self._reader_task = asyncio.create_task(self._read_loop())
        self._stderr_task = asyncio.create_task(self._stderr_loop())
        await self.rpc(
            "initialize",
            {"clientInfo": {"name": "dual-agent-desk", "version": "0.1.0"}},
            timeout=20.0,
        )
        await self._send_raw({"jsonrpc": "2.0", "method": "initialized", "params": {}})
        self._initialized = True
        self._last_error = None

    async def stop(self) -> None:
        self._initialized = False
        self._loaded_threads.clear()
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
                fut.set_exception(RuntimeError("Codex app-server restarted"))
        self._pending.clear()
        for h in list(self._turn_handlers.values()):
            h["restarted"] = True
            ev = h.get("done_event")
            if ev and not ev.is_set():
                ev.set()

    async def restart(self) -> None:
        async with self._start_lock:
            await self._start_unlocked()

    async def _send_raw(self, payload: dict[str, Any]) -> None:
        if not self._proc or not self._proc.stdin:
            raise RuntimeError("Codex app-server is not running")
        data = (json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8")
        async with self._write_lock:
            self._proc.stdin.write(data)
            await self._proc.stdin.drain()

    async def rpc(
        self, method: str, params: dict[str, Any] | None = None, timeout: float = 30.0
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
            raise RuntimeError(f"Codex RPC {method} error: {msg}")
        return resp.get("result") or {}

    async def _stderr_loop(self) -> None:
        if not self._proc or not self._proc.stderr:
            return
        try:
            while True:
                line = await self._proc.stderr.readline()
                if not line:
                    break
        except asyncio.CancelledError:
            pass

    async def _read_loop(self) -> None:
        if not self._proc or not self._proc.stdout:
            return
        try:
            while True:
                raw = await self._proc.stdout.readline()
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
            pass
        except Exception as exc:
            self._last_error = str(exc)

    async def _handle_server_request(self, msg: dict[str, Any]) -> None:
        req_id = msg["id"]
        method = msg.get("method", "")
        params = msg.get("params") or {}
        thread_id = params.get("threadId", "")
        handler = self._turn_handlers.get(thread_id)
        decision = "decline"

        if method in (
            "item/commandExecution/requestApproval",
            "item/fileChange/requestApproval",
            "item/permissions/requestApproval",
            "execCommandApproval",
            "applyPatchApproval",
        ):
            # Zombie guard: never pop up an approval card if no turn is actively running
            if handler is None:
                decision = "cancel"
            elif handler.get("auto_approve"):
                if handler.get("touch"):
                    handler["touch"]()
                decision = "accept"
            elif self._approval_cb:
                if handler.get("touch"):
                    handler["touch"]()
                summary = (
                    params.get("command")
                    or params.get("reason")
                    or f"Codex 请求权限: {method}"
                )
                req_payload = {
                    "id": uuid.uuid4().hex[:10],
                    "engine": "codex",
                    "room_id": handler.get("room_id", ""),
                    "method": method,
                    "title": "Codex 执行审批请求",
                    "detail": str(summary),
                    "cwd": params.get("cwd") or params.get("grantRoot") or "",
                    "options": [
                        {"id": "accept", "label": "允许本次"},
                        {"id": "acceptForSession", "label": "本会话始终允许"},
                        {"id": "decline", "label": "拒绝"},
                    ],
                }
                handler["awaiting_approval"] = True
                try:
                    decision = await self._approval_cb(req_payload)
                except Exception:
                    decision = "decline"
                finally:
                    handler["awaiting_approval"] = False
                    if handler.get("touch"):
                        handler["touch"]()
            result: dict[str, Any]
            if method == "item/permissions/requestApproval":
                result = {"permissions": params.get("permissions") or {}, "scope": "turn"} if decision.startswith("accept") else {"permissions": {}}
            elif method in ("execCommandApproval", "applyPatchApproval"):
                result = {"decision": "approved" if decision.startswith("accept") else "denied"}
            else:
                result = {"decision": decision if decision in ("accept", "acceptForSession", "decline", "cancel") else "decline"}
            await self._send_raw({"jsonrpc": "2.0", "id": req_id, "result": result})
        else:
            await self._send_raw(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Unsupported server request: {method}"},
                }
            )

    async def _handle_notification(self, msg: dict[str, Any]) -> None:
        method = msg.get("method", "")
        params = msg.get("params") or {}
        if method in ("account/updated", "account/login/completed"):
            if self._event_broadcast:
                await self._event_broadcast(
                    {"type": "engine_auth_updated", "engine": "codex", "payload": params}
                )
            return

        thread_id = params.get("threadId", "")
        handler = self._turn_handlers.get(thread_id)
        if not handler:
            return
        if handler.get("touch"):
            handler["touch"]()

        if method in ("item/reasoning/summaryTextDelta", "item/reasoning/textDelta"):
            delta = params.get("delta") or ""
            if delta and handler.get("on_thinking"):
                await handler["on_thinking"](delta)
        elif method == "item/agentMessage/delta":
            delta = params.get("delta") or ""
            if delta:
                iid = str(params.get("itemId") or "")
                phase = handler["agent_msg_phases"].get(iid)
                if iid:
                    handler["streamed_agent_items"].add(iid)
                # Route intermediate execution narration (phase == "commentary") into the collapsed
                # thinking drawer just like Antigravity, keeping the main answer bubble clean!
                if phase == "commentary":
                    buf = handler["commentary_bufs"].get(iid, "") + delta
                    handler["commentary_bufs"][iid] = buf
                    if handler.get("on_thinking"):
                        await handler["on_thinking"](delta)
                    # Surface concise 1-line live focus headline (matching Antigravity's update_focus!)
                    focus_line = self._extract_focus_headline(buf)
                    if focus_line and focus_line != handler.get("last_focus_sent") and handler.get("on_progress"):
                        handler["last_focus_sent"] = focus_line
                        await handler["on_progress"]({"focus": focus_line})
                else:
                    if handler.get("on_text"):
                        await handler["on_text"](delta)
        elif method == "item/started":
            item = params.get("item") or {}
            itype = item.get("type", "")
            if itype == "agentMessage":
                iid = str(item.get("id") or "")
                phase = item.get("phase")
                if iid:
                    handler["agent_msg_phases"][iid] = phase
                    handler["commentary_bufs"][iid] = ""
                if phase == "commentary":
                    if handler.get("has_thinking_content") and handler.get("on_thinking"):
                        await handler["on_thinking"]("\n\n")
                else:
                    if handler.get("has_text_content") and handler.get("on_text"):
                        await handler["on_text"]("\n\n")
            elif itype not in ("userMessage", "reasoning", "plan") and handler.get("on_tool"):
                # Fallback for relays that strip MessagePhase: if untagged text arrived BEFORE
                # a tool call, fold that pre-tool progress narration into the collapsed thinking drawer!
                if handler.get("on_fold_commentary"):
                    await handler["on_fold_commentary"]()
                await handler["on_tool"](
                    {
                        "id": item.get("id") or uuid.uuid4().hex[:8],
                        "name": self._friendly_codex_tool_name(item),
                        "type": itype,
                        "status": "running",
                        "detail": self._summarize_codex_item(item),
                    }
                )
        elif method == "item/completed":
            item = params.get("item") or {}
            itype = item.get("type", "")
            if itype == "reasoning":
                # Some reasoning models deliver full summary on item/completed
                parts = item.get("summary") or item.get("content") or []
                if isinstance(parts, list) and not handler.get("saw_thinking_delta"):
                    joined = "\n".join(
                        p.get("text", "") if isinstance(p, dict) else str(p)
                        for p in parts
                    ).strip()
                    if joined and handler.get("on_thinking"):
                        await handler["on_thinking"](joined)
            elif itype == "agentMessage":
                iid = str(item.get("id") or "")
                phase = item.get("phase") or handler["agent_msg_phases"].get(iid)
                txt = (item.get("text") or "").strip()
                if phase == "commentary":
                    if txt:
                        handler["last_commentary_text"] = txt
                        focus_line = self._extract_focus_headline(txt)
                        if focus_line and focus_line != handler.get("last_focus_sent") and handler.get("on_progress"):
                            handler["last_focus_sent"] = focus_line
                            await handler["on_progress"]({"focus": focus_line})
                    if iid not in handler["streamed_agent_items"] and txt and handler.get("on_thinking"):
                        prefix = "\n\n" if handler.get("has_thinking_content") else ""
                        await handler["on_thinking"](prefix + txt)
                else:
                    if txt:
                        handler["last_final_text"] = txt
                    if iid not in handler["streamed_agent_items"] and txt and handler.get("on_text"):
                        prefix = "\n\n" if handler.get("has_text_content") else ""
                        await handler["on_text"](prefix + txt)
            elif itype not in ("userMessage", "plan") and handler.get("on_tool"):
                await handler["on_tool"](
                    {
                        "id": item.get("id") or uuid.uuid4().hex[:8],
                        "name": self._friendly_codex_tool_name(item),
                        "type": itype,
                        "status": "failed" if item.get("status") == "failed" else "done",
                        "detail": self._summarize_codex_item(item),
                    }
                )
        elif method == "turn/plan/updated":
            # Native Codex update_plan -> unified live checklist & focus card (same as Antigravity!)
            raw_plan = params.get("plan") or []
            explanation = str(params.get("explanation") or "").strip()
            norm_steps: list[dict[str, str]] = []
            for st in raw_plan:
                if not isinstance(st, dict):
                    continue
                title = str(st.get("step") or st.get("title") or "").strip()
                raw_st = str(st.get("status") or "pending").strip()
                if raw_st in ("completed", "done"):
                    st_val = "done"
                elif raw_st in ("inProgress", "in_progress"):
                    st_val = "in_progress"
                else:
                    st_val = "pending"
                if title:
                    norm_steps.append({"title": title, "status": st_val})
            patch: dict[str, Any] = {}
            if norm_steps:
                patch["steps"] = norm_steps
            if explanation:
                patch["focus"] = self._extract_focus_headline(explanation)
            if patch and handler.get("on_progress"):
                await handler["on_progress"](patch)
        elif method == "item/commandExecution/outputDelta":
            if handler.get("on_tool_output"):
                await handler["on_tool_output"](
                    params.get("itemId", ""), params.get("delta", "")
                )
        elif method == "turn/diff/updated":
            if handler.get("on_diff"):
                await handler["on_diff"](params.get("diff", ""))
        elif method == "thread/tokenUsage/updated":
            if handler.get("on_usage"):
                await handler["on_usage"](params)
        elif method == "turn/completed":
            turn = params.get("turn") or {}
            done_evt: asyncio.Event | None = handler.get("done_event")
            handler["turn_result"] = turn
            if done_evt and not done_evt.is_set():
                done_evt.set()

    @staticmethod
    def _extract_focus_headline(text: str) -> str:
        """Extract a clean single-line progress headline (<= 46 chars) from commentary/plan text."""
        s = " ".join((text or "").replace("`", "").split()).strip()
        if not s:
            return ""
        for sep in ("。", "！", "？", "\n", ". "):
            idx = s.find(sep)
            if 6 <= idx <= 48:
                return s[: idx + (0 if sep in ("\n", ". ") else 1)].strip()
        return s[:46] + ("…" if len(s) > 46 else "")

    @staticmethod
    def _friendly_codex_tool_name(item: dict[str, Any]) -> str:
        """Never dump raw multi-line PowerShell commands into the collapsed summary title!"""
        itype = str(item.get("type") or "")
        if itype == "commandExecution":
            cmd = str(item.get("command") or "").lower()
            if "ssh " in cmd or "ssh.exe" in cmd:
                return "远程命令 (SSH)"
            if "docker " in cmd:
                return "Docker 命令"
            if "sqlite" in cmd or "psql" in cmd:
                return "数据库查询"
            if "git " in cmd:
                return "Git 命令"
            if "pytest" in cmd or "unittest" in cmd:
                return "运行测试"
            if "curl " in cmd or "invoke-webrequest" in cmd or "invoke-restmethod" in cmd:
                return "网络探测"
            if "python" in cmd:
                return "Python 脚本"
            return "终端命令"
        if itype == "fileChange":
            changes = item.get("changes") or []
            if len(changes) == 1 and isinstance(changes[0], dict) and changes[0].get("path"):
                bn = Path(str(changes[0]["path"])).name
                if bn and len(bn) <= 20:
                    return f"修改 {bn}"
            return "修改文件"
        if itype == "mcpToolCall":
            srv = str(item.get("server") or "").strip()
            tl = str(item.get("tool") or "").strip()
            combo = f"{srv}.{tl}".strip(".") or "MCP 工具"
            return combo[:26] + ("…" if len(combo) > 26 else "")
        if itype == "webSearch":
            return "网页搜索"
        if itype == "viewImage":
            return "查看图片"
        if itype in ("enteredReviewMode", "exitedReviewMode"):
            return "代码审查"
        raw = str(item.get("tool") or itype or "工具").strip()
        clean = " ".join(raw.split())
        return clean[:26] + ("…" if len(clean) > 26 else "")

    @staticmethod
    def _summarize_codex_item(item: dict[str, Any]) -> str:
        itype = item.get("type", "")
        if itype == "commandExecution":
            cmd = item.get("command") or ""
            out = (item.get("aggregatedOutput") or "")[:300]
            return f"$ {cmd}" + (f"\n{out}" if out else "")
        if itype == "fileChange":
            changes = item.get("changes") or []
            paths = [c.get("path", "") for c in changes if isinstance(c, dict)]
            return ", ".join(paths) if paths else "文件修改"
        if itype == "mcpToolCall":
            return f"{item.get('server', '')}.{item.get('tool', '')}"
        return json.dumps(item, ensure_ascii=False)[:220]

    async def get_status(self) -> dict[str, Any]:
        try:
            await self.ensure_started()
            acc = await self.rpc("account/read", {})
            cfg = await self.rpc("config/read", {"includeLayers": False, "cwd": None})
            cfg_obj = cfg.get("config") or {}
            provider = cfg_obj.get("model_provider") or "openai"
            models_res = await self.rpc(
                "model/list",
                {"modelProvider": provider, "includeHidden": False, "cursor": None, "limit": 100},
            )
            raw_models = models_res.get("data") or []
            models = []
            for m in raw_models:
                efforts = [
                    e.get("reasoningEffort")
                    for e in (m.get("supportedReasoningEfforts") or [])
                    if isinstance(e, dict) and e.get("reasoningEffort")
                ]
                models.append(
                    {
                        "id": m.get("model") or m.get("id"),
                        "name": m.get("displayName") or m.get("model") or m.get("id"),
                        "default_effort": m.get("defaultReasoningEffort") or "medium",
                        "efforts": efforts or ["low", "medium", "high", "xhigh", "max"],
                        "is_default": bool(m.get("isDefault")),
                    }
                )
            self._cached_models = models

            providers_list = []
            try:
                pr = await self.rpc("modelProvider/list", {})
                providers_list = pr.get("data") or pr.get("providers") or []
            except Exception:
                pass

            plugins = []
            try:
                pl = await self.rpc("plugin/installed", {})
                plugins = pl.get("data") or pl.get("plugins") or []
            except Exception:
                pass

            mcps = []
            try:
                mc = await self.rpc("mcpServerStatus/list", {})
                mcps = mc.get("data") or []
            except Exception:
                pass

            rate_limits = None
            try:
                rate_limits = await self.rpc("account/rateLimits/read", {}, timeout=6.0)
            except Exception:
                pass

            account_info = acc.get("account")
            auth_mode = "chatgpt" if (account_info and account_info.get("type") == "chatgpt") else (
                "api" if provider != "openai" or not acc.get("requiresOpenaiAuth") else "logged_out"
            )
            win_cli = find_codex_exe()
            return {
                "engine": "codex",
                "ready": True,
                "exe": self._codex_exe,
                "cli_found": bool(win_cli),
                "cli_exe": win_cli or "",
                "profile_id": self._profile_id,
                "auth_mode": auth_mode,
                "provider": provider,
                "account": account_info,
                "rate_limits": rate_limits,
                "providers": providers_list,
                "models": models,
                "default_model": cfg_obj.get("model") or "gpt-6.3-astra-fast",
                "default_effort": cfg_obj.get("model_reasoning_effort") or "medium",
                "approval_options": [
                    {"value": "untrusted", "label": "每次询问 (untrusted)"},
                    {"value": "on-request", "label": "按需询问 (on-request)"},
                    {"value": "never", "label": "完全批准 (never)"},
                ],
                "sandbox_options": [
                    {"value": "read-only", "label": "只读沙盒 (read-only)"},
                    {"value": "workspace-write", "label": "工作区可写 (workspace-write)"},
                    {"value": "danger-full-access", "label": "完全访问 (danger-full-access)"},
                ],
                "plugins": plugins,
                "mcp_servers": mcps,
                "error": None,
            }
        except Exception as exc:
            win_cli = find_codex_exe()
            return {
                "engine": "codex",
                "ready": False,
                "exe": self._codex_exe,
                "cli_found": bool(win_cli),
                "cli_exe": win_cli or "",
                "auth_mode": "error",
                "models": self._cached_models,
                "error": str(exc),
            }

    async def start_chatgpt_login(self) -> dict[str, Any]:
        await self.ensure_started()
        # Switch default provider to built-in openai when signing in with ChatGPT account
        try:
            await self.rpc("modelProvider/default/set", {"providerId": "openai"})
        except Exception:
            pass
        res = await self.rpc("account/login/start", {"type": "chatgpt"})
        auth_url = res.get("authUrl") or res.get("url")
        if auth_url:
            webbrowser.open(auth_url)
        return res

    async def switch_provider(self, provider_id: str) -> dict[str, Any]:
        await self.ensure_started()
        res = await self.rpc("modelProvider/default/set", {"providerId": provider_id})
        return {"ok": True, "provider": provider_id, "result": res}

    async def login_api_key(self, api_key: str) -> dict[str, Any]:
        await self.ensure_started()
        res = await self.rpc("account/login/start", {"type": "apiKey", "apiKey": api_key.strip()})
        return res

    async def logout(self) -> dict[str, Any]:
        await self.ensure_started()
        return await self.rpc("account/logout", {})

    def is_thread_loaded(self, thread_id: str | None) -> bool:
        return bool(thread_id and thread_id in self._loaded_threads)

    @staticmethod
    def _to_sandbox_policy(sandbox: str, cwd: str) -> dict[str, Any]:
        if sandbox == "read-only":
            return {"type": "readOnly", "networkAccess": False}
        if sandbox == "danger-full-access":
            return {"type": "dangerFullAccess"}
        return {
            "type": "workspaceWrite",
            "writableRoots": [cwd] if cwd else [],
            "networkAccess": True,
        }

    async def send_turn(
        self,
        *,
        room_id: str,
        thread_id: str | None,
        cwd: str,
        prompt_text: str,
        attachments: list[dict[str, Any]],
        model: str,
        effort: str,
        approval_policy: str,
        sandbox: str,
        developer_instructions: str | None = None,
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_fold_commentary: Callable[[], Awaitable[None]] | None = None,
        on_usage: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_diff: Callable[[str], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        await self.ensure_started()
        if thread_id and thread_id not in self._loaded_threads:
            # Ephemeral threads live only in memory; never resume/lock disk threads shared with Codex Desktop
            thread_id = None
        if not thread_id:
            start_params: dict[str, Any] = {
                "cwd": cwd,
                "model": model,
                "approvalPolicy": approval_policy,
                "sandbox": sandbox,
                "ephemeral": True,
            }
            if developer_instructions:
                start_params["developerInstructions"] = developer_instructions
            res = await self.rpc("thread/start", start_params, timeout=30.0)
            thread_id = (res.get("thread") or {}).get("id") or res.get("threadId")
            if not thread_id:
                raise RuntimeError("Codex thread/start did not return threadId")
            self._loaded_threads.add(thread_id)

        full_text = prompt_text
        att_block = format_attachments_for_prompt(attachments)
        if att_block:
            full_text = f"{prompt_text}\n\n{att_block}"

        input_items: list[dict[str, Any]] = [{"type": "text", "text": full_text}]
        for att in attachments:
            if att.get("is_inline_image") and att.get("exists"):
                input_items.append({"type": "localImage", "path": att["path"]})

        done_event = asyncio.Event()
        collected_text: list[str] = []
        collected_thinking: list[str] = []
        usage_holder: dict[str, Any] = {}
        last_activity = [time.monotonic()]

        def _touch() -> None:
            last_activity[0] = time.monotonic()

        async def _wrap_thinking(d: str) -> None:
            _touch()
            handler_entry["saw_thinking_delta"] = True
            if d.strip():
                handler_entry["has_thinking_content"] = True
            collected_thinking.append(d)
            if on_thinking:
                await on_thinking(d)

        async def _wrap_text(d: str) -> None:
            _touch()
            if d.strip():
                handler_entry["has_text_content"] = True
            collected_text.append(d)
            if on_text:
                await on_text(d)

        async def _wrap_usage(u: dict[str, Any]) -> None:
            _touch()
            usage_holder.update(u)
            if on_usage:
                await on_usage(u)

        async def _wrap_fold_commentary() -> None:
            pre = "".join(collected_text).strip()
            if not pre:
                return
            collected_text.clear()
            handler_entry["has_text_content"] = False
            handler_entry["last_commentary_text"] = pre
            handler_entry["last_final_text"] = ""
            prefix = "\n\n" if handler_entry.get("has_thinking_content") else ""
            collected_thinking.append(prefix + pre)
            handler_entry["has_thinking_content"] = True
            focus_line = self._extract_focus_headline(pre)
            if focus_line and on_progress:
                handler_entry["last_focus_sent"] = focus_line
                await on_progress({"focus": focus_line})
            if on_fold_commentary:
                await on_fold_commentary()

        handler_entry: dict[str, Any] = {
            "room_id": room_id,
            "done_event": done_event,
            "auto_approve": approval_policy == "never",
            "awaiting_approval": False,
            "touch": _touch,
            "saw_thinking_delta": False,
            "has_thinking_content": False,
            "has_text_content": False,
            "agent_msg_phases": {},
            "commentary_bufs": {},
            "streamed_agent_items": set(),
            "last_focus_sent": "",
            "last_final_text": "",
            "last_commentary_text": "",
            "on_thinking": _wrap_thinking,
            "on_text": _wrap_text,
            "on_tool": on_tool,
            "on_progress": on_progress,
            "on_fold_commentary": _wrap_fold_commentary,
            "on_usage": _wrap_usage,
            "on_diff": on_diff,
            "turn_result": None,
        }
        self._turn_handlers[thread_id] = handler_entry

        turn_params: dict[str, Any] = {
            "threadId": thread_id,
            "input": input_items,
            "model": model,
            "approvalPolicy": approval_policy,
            "sandboxPolicy": self._to_sandbox_policy(sandbox, cwd),
            "cwd": cwd,
        }
        if effort:
            turn_params["effort"] = effort
        turn_params["summary"] = "auto"

        # Unlimited endurance for multi-hour / 24h+ autonomous / Persistent tasks (just like native Codex):
        # Never impose an artificial wall-clock or idle timeout; only check every 2s that codex app-server
        # is still alive. User can manually stop anytime via Stop button (turn/interrupt).
        turn_id = ""
        completed_cleanly = False
        try:
            turn_res = await self.rpc("turn/start", turn_params, timeout=30.0)
            turn_id = (turn_res.get("turn") or {}).get("id") or ""
            handler_entry["turn_id"] = turn_id
            _touch()
            while not done_event.is_set():
                try:
                    await asyncio.wait_for(done_event.wait(), timeout=2.0)
                    break
                except asyncio.TimeoutError:
                    if self._proc is None or self._proc.returncode is not None:
                        raise RuntimeError("Codex app-server 子进程意外退出，请重试。")
                    continue
            if handler_entry.get("restarted"):
                raise RuntimeError("Codex app-server restarted")
            completed_cleanly = True
        except BaseException:
            if not completed_cleanly:
                await self.interrupt_thread(thread_id)
            raise
        finally:
            self._turn_handlers.pop(thread_id, None)

        turn_obj = handler_entry.get("turn_result") or {}
        final_text = "".join(collected_text).strip() or handler_entry.get("last_final_text") or ""
        if not final_text:
            # Prefer explicit final_answer or non-commentary items from turn_result
            fallback_any = ""
            for it in turn_obj.get("items") or []:
                if isinstance(it, dict) and it.get("type") == "agentMessage":
                    t = (it.get("text") or "").strip()
                    if not t:
                        continue
                    fallback_any = t
                    if it.get("phase") != "commentary":
                        final_text = t
            if not final_text:
                final_text = fallback_any or handler_entry.get("last_commentary_text") or ""
        return {
            "thread_id": thread_id,
            "turn_id": turn_id,
            "text": final_text,
            "thinking": "".join(collected_thinking).strip(),
            "usage": usage_holder,
            "status": turn_obj.get("status") or "completed",
            "error": turn_obj.get("error"),
        }

    async def interrupt_thread(self, thread_id: str) -> None:
        handler = self._turn_handlers.get(thread_id)
        if not handler:
            return
        turn_id = handler.get("turn_id") or ""
        if turn_id:
            try:
                await self.rpc("turn/interrupt", {"threadId": thread_id, "turnId": turn_id}, timeout=5.0)
            except Exception:
                pass
        ev: asyncio.Event | None = handler.get("done_event")
        if ev and not ev.is_set():
            ev.set()

    def get_active_thread_id(self, room_id: str) -> str | None:
        """Return the actively running Codex threadId for a room (works even on Turn #1!)."""
        for tid, h in self._turn_handlers.items():
            if h.get("room_id") == room_id and h.get("turn_id"):
                return tid
        return None

    async def steer_thread(self, thread_id: str, text: str) -> bool:
        handler = self._turn_handlers.get(thread_id)
        if not handler or not handler.get("turn_id"):
            return False
        try:
            await self.rpc(
                "turn/steer",
                {
                    "threadId": thread_id,
                    "expectedTurnId": handler["turn_id"],
                    "input": [{"type": "text", "text": text}],
                },
                timeout=10.0,
            )
            return True
        except Exception:
            return False
