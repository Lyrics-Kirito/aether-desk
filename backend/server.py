"""FastAPI + WebSocket backend server for Dual-Agent Desktop Workspace."""

from __future__ import annotations

import asyncio
import gzip
import json
import os
import time
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .account_pool import EXTRA_POOL_ENGINES, SUPPORTED_ENGINES, AccountPoolManager
from .agy_adapter import AntigravityAdapter, find_agy_exe
from .attachments import (
    inspect_local_path,
    open_with_default_app,
    reveal_in_explorer,
    save_uploaded_bytes,
)
from .browser_proxy import fetch_design_proxy_page
from .cli_installer import INSTALLABLE_CLI_ENGINES, CliInstallerManager
from .codex_adapter import CodexAdapter
from .coordinator import Coordinator
from .extra_engines import EXTRA_SPECS, ExtraEngineManager
from .live_realtime import (
    get_public_realtime_status,
    run_native_live_bridge,
    save_realtime_config,
)
from .paths import get_frontend_dir
from .platform_compat import get_arch_name, get_os_name, get_platform_tag, is_windows
from .remote_access import (
    REMOTE_COOKIE_NAME,
    SESSION_TTL_SECONDS,
    RemoteAccessManager,
    build_ios_mobileconfig,
    get_embedded_android_apk_version,
    is_loopback_host,
)
from .remote_files import (
    build_file_preview_payload,
    get_fs_roots,
    is_path_allowed,
    list_directory_entries,
)
from .store import Store
from .updater import AutoUpdater
from .version import APP_VERSION
from .voice import DEFAULT_VOICE_BY_ENGINE, NEURAL_VOICES, synthesize_speech, transcribe_audio
from .worktree_mgr import GitWorktreeManager, WorkspaceMemoryManager, WorkspaceTerminalManager
from .engineering_ops import GitHubOpsManager, ProjectWorkflowConfig, WorkspaceCheckpointManager
from .workspace_hub import HostRegistryManager, NotificationInboxManager, SkillsRegistryManager

FRONTEND_DIR = get_frontend_dir()

class PureGZipMiddleware:
    """Zero-dependency stdlib gzip ASGI middleware (100% safe across frozen HotPatches)."""

    def __init__(self, app: Any, minimum_size: int = 500, compresslevel: int = 6) -> None:
        self.app = app
        self.minimum_size = minimum_size
        self.compresslevel = compresslevel

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        accept_enc = ""
        for k, v in scope.get("headers") or ():
            if k.lower() == b"accept-encoding":
                accept_enc = v.decode("latin-1", errors="ignore").lower()
                break
        if "gzip" not in accept_enc:
            await self.app(scope, receive, send)
            return

        start_msg: dict[str, Any] | None = None
        chunks: list[bytes] = []
        passthrough = False

        async def send_wrapper(message: dict[str, Any]) -> None:
            nonlocal start_msg, passthrough
            mtype = message.get("type")
            if mtype == "http.response.start":
                status = int(message.get("status", 200))
                hdrs = list(message.get("headers") or [])
                ctype = ""
                has_ce = False
                for hk, hv in hdrs:
                    lk = hk.lower()
                    if lk == b"content-type":
                        ctype = hv.decode("latin-1", errors="ignore").lower()
                    elif lk == b"content-encoding":
                        has_ce = True
                skip_ct = (
                    ctype.startswith(("image/png", "image/jpeg", "image/webp", "audio/", "video/", "text/event-stream"))
                    or "package-archive" in ctype
                    or "application/zip" in ctype
                )
                if has_ce or status < 200 or status in (204, 304) or skip_ct:
                    passthrough = True
                    await send(message)
                    return
                start_msg = {"type": "http.response.start", "status": status, "headers": hdrs}
                return

            if mtype == "http.response.body":
                if passthrough or start_msg is None:
                    await send(message)
                    return
                body = message.get("body", b"") or b""
                if body:
                    chunks.append(body)
                if message.get("more_body", False):
                    return
                raw = b"".join(chunks)
                hdrs = start_msg["headers"]
                if len(raw) >= self.minimum_size:
                    compressed = gzip.compress(raw, compresslevel=self.compresslevel)
                    if len(compressed) < len(raw):
                        new_hdrs = [(k, v) for k, v in hdrs if k.lower() != b"content-length"]
                        new_hdrs.append((b"content-encoding", b"gzip"))
                        new_hdrs.append((b"content-length", str(len(compressed)).encode("ascii")))
                        if not any(k.lower() == b"vary" for k, _ in new_hdrs):
                            new_hdrs.append((b"vary", b"Accept-Encoding"))
                        start_msg["headers"] = new_hdrs
                        await send(start_msg)
                        await send({"type": "http.response.body", "body": compressed, "more_body": False})
                        return
                await send(start_msg)
                await send({"type": "http.response.body", "body": raw, "more_body": False})
                return

            await send(message)

        await self.app(scope, receive, send_wrapper)


app = FastAPI(title="Dual-Agent Desktop Workspace")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


_REMOTE_PAIR_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0" />
<title>星屿 · Aether 远程安全配对</title>
<style>
  :root {
    color-scheme: light;
    --p-bg: #f7f7f5; --p-card: #ffffff; --p-border: #e5e6ea;
    --p-text: #14161a; --p-muted: #5b616e; --p-in-bg: #f3f4f6; --p-in-bd: #d8dce3;
    --p-btn-bg: #14161a; --p-btn-fg: #ffffff; --p-err: #d64c4c;
    --p-shadow: 0 12px 32px rgba(15,23,42,.08);
  }
  body { margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center;
         background:var(--p-bg); color:var(--p-text); font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei UI",sans-serif; padding:16px; box-sizing:border-box; }
  .card { width:100%; max-width:380px; background:var(--p-card); border:1px solid var(--p-border); border-radius:16px;
          padding:24px; box-shadow:var(--p-shadow); }
  h1 { margin:0 0 6px; font-size:18px; color:var(--p-text); }
  p { margin:0 0 16px; font-size:13px; color:var(--p-muted); line-height:1.5; }
  input { width:100%; box-sizing:border-box; height:40px; border:1px solid var(--p-in-bd); border-radius:10px;
          background:var(--p-in-bg); color:var(--p-text); padding:0 12px; font-size:14px; outline:none; margin-bottom:12px; }
  input:focus { border-color:#5b8def; }
  button { width:100%; height:40px; border:none; border-radius:10px; background:var(--p-btn-bg); color:var(--p-btn-fg);
           font-size:14px; font-weight:600; cursor:pointer; }
  .err { color:var(--p-err); font-size:12px; margin-bottom:10px; min-height:16px; }
</style>
</head>
<body>
  <div class="card">
    <h1>星屿 · Aether 远程安全配对</h1>
    <p>请输入宿主机桌面端「📱 远程连入」弹窗显示的配对令牌，或直接用手机扫描二维码免密接入。</p>
    <div id="err" class="err"></div>
    <input id="tok" type="password" placeholder="粘贴配对令牌…" autocomplete="off" />
    <button id="go" type="button">验证并进入工作台</button>
  </div>
  <script>
    const btn = document.getElementById("go");
    const inp = document.getElementById("tok");
    const err = document.getElementById("err");
    async function submit() {
      err.textContent = "";
      const token = inp.value.trim();
      if (!token) { err.textContent = "请输入配对令牌"; return; }
      btn.disabled = true; btn.textContent = "验证中…";
      try {
        const r = await fetch("/api/remote/pair", {
          method: "POST", headers: {"Content-Type": "application/json"},
          body: JSON.stringify({ token })
        });
        if (!r.ok) {
          const j = await r.json().catch(() => ({}));
          err.textContent = j.detail || "令牌无效或远程访问未开启";
          btn.disabled = false; btn.textContent = "验证并进入工作台";
          return;
        }
        const j = await r.json().catch(() => ({}));
        if (j && j.sid) {
          try { localStorage.setItem("aether_remote_sid", j.sid); } catch (e) {}
          location.href = "/?sid=" + encodeURIComponent(j.sid);
        } else {
          location.href = "/";
        }
      } catch (e) {
        err.textContent = "网络请求失败：" + e;
        btn.disabled = false; btn.textContent = "验证并进入工作台";
      }
    }
    btn.onclick = submit;
    inp.addEventListener("keydown", (e) => { if (e.key === "Enter") submit(); });
  </script>
</body>
</html>"""


def _build_inline_bootstrap() -> dict[str, Any]:
    """Build an instant, zero-I/O-blocking initial state snapshot embedded right into index.html
    so mobile/remote clients open with the EXACT live desktop state in 0 extra API round-trips."""
    rooms = store.list_rooms()
    active_room = rooms[0] if rooms else None
    active_room_id = active_room["id"] if active_room else ""
    all_msgs = store.list_messages(active_room_id, limit=120) if active_room_id else []
    active_messages = []
    for _m in all_msgs[-30:]:
        if isinstance(_m, dict) and isinstance(_m.get("thinking"), str) and len(_m["thinking"]) > 12000:
            _m = {**_m, "thinking": _m["thinking"][:12000] + "\n…"}
        active_messages.append(_m)
    ws_dir = active_room.get("workspace_dir", "") if active_room else ""
    cached_engines = _get_cached_engines_snapshot(allow_stale=True)
    return {
        "platform": {
            "os": get_os_name(),
            "arch": get_arch_name(),
            "platform_tag": get_platform_tag(),
            "supports_wsl": is_windows(),
            "version": APP_VERSION,
        },
        "rooms": rooms,
        "active_room_id": active_room_id,
        "active_room": active_room,
        "active_messages": active_messages,
        "active_busy_engines": coordinator.get_room_busy(active_room_id) if active_room_id else [],
        "active_queued_engines": coordinator.get_room_queued(active_room_id) if active_room_id else {},
        "active_queue_items": coordinator.get_room_queue_items(active_room_id) if active_room_id else [],
        "engines": cached_engines,
        "remote_status": remote_access.get_status(include_qr=False),
        "inbox": inbox_mgr.list_inbox(),
        "skills": skills_mgr.list_skills(ws_dir),
    }


def _render_index_html(boot_sid: str = "", *, include_bootstrap: bool = True) -> str:
    html = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    html = html.replace("/static/styles.css", f"/static/styles.css?v={APP_VERSION}")
    html = html.replace("/static/app.js", f"/static/app.js?v={APP_VERSION}")
    html = html.replace("/static/favicon.svg", f"/static/favicon.svg?v={APP_VERSION}")
    html = html.replace("/static/icon-192.png", f"/static/icon-192.png?v={APP_VERSION}")
    scripts: list[str] = []
    if boot_sid:
        safe_sid = json.dumps(boot_sid)
        scripts.append(
            f"window.__AETHER_BOOT_SID={safe_sid};try{{localStorage.setItem('aether_remote_sid',{safe_sid});}}catch(e){{}}"
        )
    if include_bootstrap:
        try:
            boot_json = json.dumps(_build_inline_bootstrap(), ensure_ascii=False).replace("</", "<\\/")
            scripts.append(f"window.__AETHER_BOOTSTRAP={boot_json};")
        except Exception:
            pass
    if scripts:
        inject = f"<script>{''.join(scripts)}</script></head>"
        html = html.replace("</head>", inject, 1)
    return html


@app.middleware("http")
async def remote_auth_and_cache_middleware(request: Request, call_next):
    # Let CORS preflight pass cleanly through to CORSMiddleware
    if request.method == "OPTIONS":
        return await call_next(request)

    p = request.url.path
    raw_host = request.client.host if request.client else "127.0.0.1"
    srv_scope = request.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, real_ip, is_https = remote_access.classify_request(
        client_host=raw_host,
        headers=request.headers,
        server_port=srv_port,
        url_scheme=request.url.scheme,
    )
    req_cid = (
        request.headers.get("x-aether-client-id")
        or request.query_params.get("cid")
        or ""
    ).strip()
    conn_mode, conn_label, conn_route, conn_ephem = remote_access.detect_connection_detail(
        real_ip=real_ip, headers=request.headers
    )

    # Handle one-click QR pairing URLs:
    # - Path-based `/p/<token>` (PRIMARY: preserved across third-party GET interstitial forms like Serveo!)
    # - Query-based `/?pair=<token>` (legacy backwards-compatible)
    pair_tok: str | None = None
    is_pair_route = False
    if p.startswith("/p/"):
        rest = p[3:].rstrip("/")
        if rest and "/" not in rest:
            pair_tok = rest
            is_pair_route = True
    elif p == "/" and request.query_params.get("pair"):
        pair_tok = request.query_params.get("pair")
        is_pair_route = True

    if is_pair_route:
        if not remote_access.is_enabled:
            return HTMLResponse(_REMOTE_PAIR_HTML, status_code=403)
        if remote_access.verify_token(pair_tok):
            existing_sid = (
                request.cookies.get(REMOTE_COOKIE_NAME)
                or request.headers.get("x-aether-session")
                or request.query_params.get("sid")
            )
            sid = remote_access.create_session(
                client_ip=real_ip,
                user_agent=request.headers.get("user-agent", ""),
                existing_sid=existing_sid,
                client_id=req_cid,
                connection_mode=conn_mode,
                connection_label=conn_label,
                connection_route=conn_route,
                ephemeral_tunnel=conn_ephem,
            )
            asyncio.create_task(
                hub.broadcast({"type": "remote_status_updated", "status": remote_access.get_status()})
            )
            page = HTMLResponse(
                content=_render_index_html(boot_sid=sid),
                status_code=200,
                headers={
                    "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                    "Pragma": "no-cache",
                },
            )
            page.set_cookie(
                REMOTE_COOKIE_NAME,
                sid,
                httponly=True,
                secure=is_https,
                samesite="lax",
                max_age=SESSION_TTL_SECONDS,
            )
            return page
        return HTMLResponse(_REMOTE_PAIR_HTML, status_code=401)

    # Allow pairing/ping endpoints, generic Android companion APK, and PWA manifest/icons without auth
    if p not in (
        "/api/remote/pair",
        "/api/remote/ping",
        "/api/remote/unpair-self",
        "/api/remote/download/android",
        "/static/manifest.json",
        "/static/favicon.svg",
        "/static/icon-192.png",
        "/static/icon-512.png",
    ):
        sess_sid = (
            request.cookies.get(REMOTE_COOKIE_NAME)
            or request.headers.get("x-aether-session")
            or request.query_params.get("sid")
        )
        authed = remote_access.is_request_authorized(
            client_host=real_ip,
            cookie_sid=sess_sid,
            auth_header=request.headers.get("authorization"),
            query_token=request.query_params.get("token"),
            is_trusted_local=is_local,
        )
        if not authed:
            cors_hdr = {"Access-Control-Allow-Origin": "*"} if request.headers.get("origin") else {}
            if not is_local and not remote_access.is_enabled:
                if p.startswith("/api/"):
                    return JSONResponse(
                        {"detail": "宿主机已关闭远程访问", "reason": "remote_disabled"},
                        status_code=403,
                        headers=cors_hdr,
                    )
                return HTMLResponse(_REMOTE_PAIR_HTML, status_code=403)
            if p.startswith("/api/"):
                return JSONResponse(
                    {"detail": "远程访问未授权，请先扫描桌面端二维码或输入配对令牌"},
                    status_code=401,
                    headers=cors_hdr,
                )
            return HTMLResponse(_REMOTE_PAIR_HTML, status_code=401)
        if not is_local and sess_sid:
            if remote_access.touch_session(
                sess_sid,
                client_ip=real_ip,
                connection_mode=conn_mode,
                connection_label=conn_label,
                connection_route=conn_route,
                ephemeral_tunnel=conn_ephem,
                client_id=req_cid,
            ):
                asyncio.create_task(
                    hub.broadcast({"type": "remote_status_updated", "status": remote_access.get_status()})
                )

    resp = await call_next(request)
    if p == "/":
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
    elif p.startswith("/static/"):
        if request.query_params.get("v"):
            # Version-busted static assets are aggressively cached by remote/mobile browsers!
            resp.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        else:
            resp.headers["Cache-Control"] = "no-cache, must-revalidate"
    return resp

store = Store()
codex = CodexAdapter()
agy = AntigravityAdapter()
extra_engines = ExtraEngineManager(store)


class ConnectionHub:
    def __init__(self) -> None:
        self._sockets: set[WebSocket] = set()
        self._remote_sockets: set[WebSocket] = set()
        self._tunneled_sockets: set[WebSocket] = set()
        self._socket_sids: dict[WebSocket, str] = {}
        self._socket_routes: dict[WebSocket, str] = {}
        self._socket_modes: dict[WebSocket, str] = {}
        self._lock = asyncio.Lock()

    async def connect(
        self,
        ws: WebSocket,
        *,
        is_remote: bool = False,
        is_tunneled: bool = False,
        sid: str = "",
        route: str = "",
        mode: str = "",
    ) -> None:
        await ws.accept()
        async with self._lock:
            self._sockets.add(ws)
            if is_remote:
                self._remote_sockets.add(ws)
            if is_tunneled:
                self._tunneled_sockets.add(ws)
            if sid:
                self._socket_sids[ws] = sid
            if route:
                self._socket_routes[ws] = route
            if mode:
                self._socket_modes[ws] = mode

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._sockets.discard(ws)
            self._remote_sockets.discard(ws)
            self._tunneled_sockets.discard(ws)
            self._socket_sids.pop(ws, None)
            self._socket_routes.pop(ws, None)
            self._socket_modes.pop(ws, None)

    def get_active_sids(self) -> set[str]:
        """Thread-safe snapshot of currently connected WebSocket session IDs."""
        return {s for s in list(self._socket_sids.values()) if s}

    async def disconnect_sids(
        self, sids: list[str], *, reason: str = "device_removed", code: int = 4401
    ) -> int:
        sid_set = {s for s in (sids or []) if s}
        if not sid_set:
            return 0
        async with self._lock:
            targets = [ws for ws, s in list(self._socket_sids.items()) if s in sid_set]
            for ws in targets:
                self._socket_sids.pop(ws, None)
                self._socket_routes.pop(ws, None)
                self._socket_modes.pop(ws, None)
                self._tunneled_sockets.discard(ws)
                self._remote_sockets.discard(ws)
                self._sockets.discard(ws)
        if not targets:
            return 0
        payload = json.dumps({"type": "remote_disconnected", "reason": reason}, ensure_ascii=False)
        for ws in targets:
            try:
                await asyncio.wait_for(ws.send_text(payload), timeout=0.6)
            except Exception:
                pass
            try:
                await asyncio.wait_for(ws.close(code=code, reason=reason), timeout=0.6)
            except Exception:
                pass
        return len(targets)

    async def disconnect_route(
        self, route_id: str, *, reason: str = "tunnel_disabled", code: int = 4403
    ) -> int:
        """Immediately notify and close ONLY remote WebSockets connected via `route_id`."""
        rid = (route_id or "").strip().lower()
        if not rid:
            return 0
        async with self._lock:
            targets = [ws for ws, r in list(self._socket_routes.items()) if (r or "").lower() == rid]
            for ws in targets:
                self._socket_sids.pop(ws, None)
                self._socket_routes.pop(ws, None)
                self._socket_modes.pop(ws, None)
                self._tunneled_sockets.discard(ws)
                self._remote_sockets.discard(ws)
                self._sockets.discard(ws)
        if not targets:
            return 0
        payload = json.dumps({"type": "remote_disconnected", "reason": reason}, ensure_ascii=False)
        for ws in targets:
            try:
                await asyncio.wait_for(ws.send_text(payload), timeout=0.6)
            except Exception:
                pass
            try:
                await asyncio.wait_for(ws.close(code=code, reason=reason), timeout=0.6)
            except Exception:
                pass
        return len(targets)

    async def disconnect_mode(
        self, mode: str, *, reason: str = "disabled", code: int = 4403
    ) -> int:
        """Immediately notify and close ONLY remote WebSockets connected via `mode` (`lan`/`mesh`/`tunnel`)."""
        m = (mode or "").strip().lower()
        if not m:
            return 0
        async with self._lock:
            targets = [ws for ws, sm in list(self._socket_modes.items()) if (sm or "").lower() == m]
            for ws in targets:
                self._socket_sids.pop(ws, None)
                self._socket_routes.pop(ws, None)
                self._socket_modes.pop(ws, None)
                self._tunneled_sockets.discard(ws)
                self._remote_sockets.discard(ws)
                self._sockets.discard(ws)
        if not targets:
            return 0
        payload = json.dumps({"type": "remote_disconnected", "reason": reason}, ensure_ascii=False)
        for ws in targets:
            try:
                await asyncio.wait_for(ws.send_text(payload), timeout=0.6)
            except Exception:
                pass
            try:
                await asyncio.wait_for(ws.close(code=code, reason=reason), timeout=0.6)
            except Exception:
                pass
        return len(targets)

    async def disconnect_remote(
        self, *, reason: str = "disabled", code: int = 4403, tunneled_only: bool = False
    ) -> int:
        """Immediately notify and close remote (or tunneled-only) WebSocket clients."""
        async with self._lock:
            targets = list(self._tunneled_sockets if tunneled_only else self._remote_sockets)
            for ws in targets:
                self._tunneled_sockets.discard(ws)
                self._remote_sockets.discard(ws)
                self._sockets.discard(ws)
                self._socket_sids.pop(ws, None)
                self._socket_routes.pop(ws, None)
                self._socket_modes.pop(ws, None)
        if not targets:
            return 0
        payload = json.dumps({"type": "remote_disconnected", "reason": reason}, ensure_ascii=False)
        for ws in targets:
            try:
                await asyncio.wait_for(ws.send_text(payload), timeout=0.6)
            except Exception:
                pass
            try:
                await asyncio.wait_for(ws.close(code=code, reason=reason), timeout=0.6)
            except Exception:
                pass
        return len(targets)

    async def broadcast(self, event: dict[str, Any]) -> None:
        if event.get("type") in ("engine_auth_updated", "account_switched"):
            _invalidate_engines_status_cache()
        raw = json.dumps(event, ensure_ascii=False)
        async with self._lock:
            targets = list(self._sockets)
        dead: list[WebSocket] = []
        for ws in targets:
            try:
                await ws.send_text(raw)
            except Exception:
                dead.append(ws)
        if dead:
            async with self._lock:
                for ws in dead:
                    self._sockets.discard(ws)
                    self._remote_sockets.discard(ws)
                    self._tunneled_sockets.discard(ws)
                    self._socket_sids.pop(ws, None)


hub = ConnectionHub()
extra_engines.set_event_broadcast(hub.broadcast)
account_pool = AccountPoolManager(store, agy, codex, hub.broadcast, extra=extra_engines)
worktree_mgr = GitWorktreeManager()
memory_mgr = WorkspaceMemoryManager()
terminal_mgr = WorkspaceTerminalManager(hub.broadcast)
checkpoint_mgr = WorkspaceCheckpointManager()
inbox_mgr = NotificationInboxManager(store)
skills_mgr = SkillsRegistryManager()
hosts_mgr = HostRegistryManager(store)
remote_access = RemoteAccessManager(store)
remote_access.attach_app(app)
remote_access.set_active_sids_provider(hub.get_active_sids)
coordinator = Coordinator(
    store,
    codex,
    agy,
    hub.broadcast,
    extra=extra_engines,
    account_pool=account_pool,
    worktree_mgr=worktree_mgr,
    memory_mgr=memory_mgr,
    checkpoint_mgr=checkpoint_mgr,
    inbox_mgr=inbox_mgr,
)
account_pool.set_engine_busy_checker(coordinator.is_engine_busy_anywhere)
updater = AutoUpdater(store, hub.broadcast)

_engines_status_cache: dict[str, Any] | None = None
_engines_status_cache_ts: float = 0.0
_engines_warm_task: asyncio.Task[None] | None = None
_ENGINES_CACHE_TTL = 90.0


def _invalidate_engines_status_cache() -> None:
    """Mark engine cache stale WITHOUT wiping last-known snapshot so remote bootstrap never regresses to '检测中...'."""
    global _engines_status_cache_ts
    _engines_status_cache_ts = 0.0
    _schedule_bg_engines_warm()


def _schedule_bg_engines_warm() -> None:
    global _engines_warm_task
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return
    if _engines_warm_task is not None and not _engines_warm_task.done():
        return
    _engines_warm_task = loop.create_task(_warm_engines_status_cache())


def _get_cached_engines_snapshot(*, allow_stale: bool = False) -> dict[str, Any] | None:
    if _engines_status_cache is None:
        return None
    is_stale = (time.monotonic() - _engines_status_cache_ts) > _ENGINES_CACHE_TTL
    if is_stale and not allow_stale:
        return None
    snap = dict(_engines_status_cache)
    snap["account_pools"] = account_pool.get_all_pools_view()
    snap["cli_installers"] = cli_installer.get_all_states()
    snap["pending_approvals"] = coordinator.list_pending_approvals()
    return snap


async def _warm_engines_status_cache() -> None:
    try:
        await engines_status(refresh=False, _bypass_stale=True)
    except Exception:
        pass


async def _before_cli_replace(engine: str) -> None:
    if engine == "antigravity":
        await agy.stop()
    elif engine == "codex":
        await codex.stop()


async def _after_cli_installed(engine: str, cli_exe: str, auto_login: bool, profile_id: str) -> None:
    if engine == "antigravity":
        await agy.restart()
    elif engine == "codex":
        await codex.restart()
    elif engine in ("claude", "muse"):
        extra_engines.save_config(engine, {"cli_path": cli_exe, "native_detached": False})
        extra_engines._native_auth_cache.pop(engine, None)
    if auto_login:
        try:
            pid = profile_id or "default"
            if engine == "antigravity" and pid != "default":
                pid = "default"
            await account_pool.start_profile_login(engine, pid)
        except Exception:
            pass
    await account_pool.probe_profile(engine, profile_id or "default", save=True)
    await account_pool._broadcast_pool(engine)
    await hub.broadcast({"type": "engine_auth_updated", "engine": engine})


cli_installer = CliInstallerManager(
    hub.broadcast,
    on_before_replace=_before_cli_replace,
    on_installed=_after_cli_installed,
)


_server_boot_ts: float = time.monotonic()
_warmup_agy_task: asyncio.Task[None] | None = None
_warmup_agy_booting: bool = False
_warmup_agy_done_evt: asyncio.Event | None = None
_warmup_codex_booting: bool = False
_warmup_codex_done_evt: asyncio.Event | None = None
_bg_pool_refresh_task: asyncio.Task[None] | None = None


@app.on_event("startup")
async def on_startup() -> None:
    global _server_boot_ts, _warmup_agy_task, _warmup_agy_booting, _warmup_agy_done_evt, _warmup_codex_booting, _warmup_codex_done_evt
    _server_boot_ts = time.monotonic()
    remote_access.attach_loop(asyncio.get_running_loop())
    # Warm up native runtimes in background so UI loads instantaneously without flashing false offline/timeouts
    _warmup_agy_booting = True
    _warmup_agy_done_evt = asyncio.Event()
    _warmup_codex_booting = True
    _warmup_codex_done_evt = asyncio.Event()
    _warmup_agy_task = asyncio.create_task(_warmup_agy())
    asyncio.create_task(_warmup_rest())
    asyncio.create_task(_auto_check_update_on_boot())


async def _auto_check_update_on_boot() -> None:
    await asyncio.sleep(4.0)
    try:
        cfg = updater.get_config()
        if cfg.get("auto_check", True) and (cfg.get("source") or "").strip():
            await updater.check_for_updates(silent=True)
    except Exception:
        pass


def _finish_agy_boot_phase() -> None:
    global _warmup_agy_booting
    _warmup_agy_booting = False
    if _warmup_agy_done_evt is not None and not _warmup_agy_done_evt.is_set():
        _warmup_agy_done_evt.set()


def _finish_codex_boot_phase() -> None:
    global _warmup_codex_booting
    _warmup_codex_booting = False
    if _warmup_codex_done_evt is not None and not _warmup_codex_done_evt.is_set():
        _warmup_codex_done_evt.set()


async def _warmup_agy() -> None:
    broadcasted_final = False
    try:
        # 1. If active Antigravity profile uses WSL 2, wake WSL 2 + proxy bridge FIRST
        #    before any concurrent CLI probes pile on!
        if agy._wsl_user and account_pool.wsl_mgr:
            try:
                await account_pool.wsl_mgr.ensure_proxy_env()
            except Exception:
                pass
        # 2. Boot Antigravity ACP runtime and pre-load models/metadata (includes 1x auto-retry)
        st = await agy.get_status(force_refresh=False)
        if st.get("ready"):
            _finish_agy_boot_phase()
            broadcasted_final = True
            await hub.broadcast({"type": "engine_auth_updated", "engine": "antigravity", "force": False})
        # 3. Refresh Antigravity multi-account pool now that WSL 2 is warm
        try:
            await account_pool.refresh_all_profiles("antigravity")
        except Exception:
            pass
        # 4. Self-heal guard: if pool discovered online accounts while initial ACP boot had failed,
        #    retry once now that WSL 2 & keyring are warm and push fresh status to the UI!
        if not broadcasted_final:
            try:
                apool = account_pool.get_pool_view("antigravity")
                if apool.get("signed_in_count", 0) > 0 and not agy.is_ready():
                    await agy.get_status(force_refresh=True)
            except Exception:
                pass
    finally:
        _finish_agy_boot_phase()
        if not broadcasted_final:
            try:
                await hub.broadcast({"type": "engine_auth_updated", "engine": "antigravity", "force": False})
            except Exception:
                pass
        await _warm_engines_status_cache()


async def _warmup_rest() -> None:
    try:
        try:
            await codex.ensure_started()
        except Exception:
            pass
    finally:
        _finish_codex_boot_phase()
    # Immediately push warm Codex status to connected UI so startup `…` flips to `已连` with zero manual refresh!
    await _warm_engines_status_cache()
    other_engines = [eng for eng in SUPPORTED_ENGINES if eng != "antigravity"]
    await asyncio.gather(
        *(account_pool.refresh_all_profiles(eng) for eng in other_engines),
        return_exceptions=True,
    )
    await _warm_engines_status_cache()


def _trigger_bg_pool_refresh() -> asyncio.Task[None]:
    global _bg_pool_refresh_task
    if _bg_pool_refresh_task is not None and not _bg_pool_refresh_task.done():
        return _bg_pool_refresh_task

    async def _run() -> None:
        await asyncio.gather(
            *(account_pool.refresh_all_profiles(eng) for eng in SUPPORTED_ENGINES),
            return_exceptions=True,
        )

    _bg_pool_refresh_task = asyncio.create_task(_run())
    return _bg_pool_refresh_task


@app.on_event("shutdown")
async def on_shutdown() -> None:
    remote_access.shutdown()
    await asyncio.gather(
        codex.stop(),
        agy.stop(),
        account_pool.wsl_mgr.shutdown(),
        return_exceptions=True,
    )


# ---------- WebSocket ----------

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    raw_host = ws.client.host if ws.client else "127.0.0.1"
    srv_scope = ws.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, real_ip, _ = remote_access.classify_request(
        client_host=raw_host,
        headers=ws.headers,
        server_port=srv_port,
        url_scheme=ws.url.scheme,
    )
    is_remote = not is_local
    is_tunneled = is_remote and remote_access.is_tunneled_request(ws.headers)
    if is_remote and not remote_access.is_enabled:
        await ws.close(code=4403, reason="remote_disabled")
        return
    sess_sid = (
        ws.cookies.get(REMOTE_COOKIE_NAME)
        or ws.headers.get("x-aether-session")
        or ws.query_params.get("sid")
        or ""
    )
    if not remote_access.is_request_authorized(
        client_host=real_ip,
        cookie_sid=sess_sid,
        auth_header=ws.headers.get("authorization"),
        query_token=ws.query_params.get("token"),
        is_trusted_local=is_local,
    ):
        await ws.close(code=4401, reason="unauthorized")
        return
    ws_mode = ""
    ws_route = ""
    if is_remote:
        conn_mode, conn_label, conn_route, conn_ephem = remote_access.detect_connection_detail(
            real_ip=real_ip, headers=ws.headers
        )
        ws_mode = conn_mode
        ws_route = conn_route
        if sess_sid:
            ws_cid = (ws.headers.get("x-aether-client-id") or ws.query_params.get("cid") or "").strip()
            remote_access.touch_session(
                sess_sid,
                client_ip=real_ip,
                connection_mode=conn_mode,
                connection_label=conn_label,
                connection_route=conn_route,
                ephemeral_tunnel=conn_ephem,
                client_id=ws_cid,
            )
    await hub.connect(
        ws, is_remote=is_remote, is_tunneled=is_tunneled, sid=sess_sid, route=ws_route, mode=ws_mode
    )
    if is_remote:
        asyncio.create_task(
            hub.broadcast({"type": "remote_status_updated", "status": remote_access.get_status(include_qr=True)})
        )
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await hub.disconnect(ws)
    except Exception:
        await hub.disconnect(ws)
    finally:
        if is_remote:
            async def _broadcast_presence_after_close() -> None:
                await asyncio.sleep(0.35)
                await hub.broadcast(
                    {"type": "remote_status_updated", "status": remote_access.get_status(include_qr=True)}
                )
            asyncio.create_task(_broadcast_presence_after_close())


# ---------- Engine Status & Native Auth ----------

@app.get("/api/engines/status")
async def engines_status(
    request: Request = None,  # type: ignore[assignment]
    refresh: bool = False,
    _bypass_stale: bool = False,
) -> dict[str, Any]:
    global _engines_status_cache, _engines_status_cache_ts
    is_local_req = True if request is None else _is_req_local(request)
    if not refresh and not _bypass_stale:
        fresh = _get_cached_engines_snapshot(allow_stale=False)
        if fresh is not None and not (fresh.get("antigravity") or {}).get("starting") and not (fresh.get("codex") or {}).get("starting"):
            return fresh
        # Stale-while-revalidate: serve last-known live snapshot instantly & refresh quietly in background
        stale = _get_cached_engines_snapshot(allow_stale=True)
        if stale is not None and not (stale.get("antigravity") or {}).get("starting") and not (stale.get("codex") or {}).get("starting"):
            _schedule_bg_engines_warm()
            return stale

    # Local desktop cold starts (WSL2 / Node / Language Server) need generous headroom (24s);
    # remote public-tunnel manual refreshes stay isolated at 12s so one bad engine never hangs remote UI.
    eng_timeout = 24.0 if is_local_req else 12.0
    in_cold_boot = (time.monotonic() - _server_boot_ts) < 35.0

    async def _get_codex() -> dict[str, Any]:
        if not refresh and _warmup_codex_booting and _warmup_codex_done_evt is not None:
            try:
                await asyncio.wait_for(_warmup_codex_done_evt.wait(), timeout=1.8)
            except asyncio.TimeoutError:
                return {
                    "engine": "codex",
                    "ready": False,
                    "starting": True,
                    "provider": codex.provider,
                    "models": getattr(codex, "_models", []) or [],
                    "error": None,
                }
            except Exception:
                pass
        return await codex.get_status()

    async def _get_agy() -> dict[str, Any]:
        # During cold startup (especially WSL 2 cold boot), wait briefly so warm starts resolve in 1 shot,
        # and if WSL 2 is still waking up, report `starting: True` so the UI keeps pulsing `…` instead of flashing `离线`!
        if not refresh and _warmup_agy_booting and _warmup_agy_done_evt is not None and not agy.is_ready():
            try:
                await asyncio.wait_for(_warmup_agy_done_evt.wait(), timeout=1.8)
            except asyncio.TimeoutError:
                win_cli = find_agy_exe()
                return {
                    "engine": "antigravity",
                    "ready": False,
                    "starting": True,
                    "is_wsl": bool(agy._wsl_user),
                    "exe": agy._agy_exe,
                    "cli_found": bool(win_cli or agy._wsl_user),
                    "cli_exe": win_cli or "",
                    "profile_id": agy._profile_id,
                    "auth_mode": "starting",
                    "models": agy._cached_models,
                    "efforts": agy._cached_efforts,
                    "error": None,
                }
            except Exception:
                pass
        return await agy.get_status(force_refresh=refresh)

    codex_timed_out = False
    agy_timed_out = False

    async def _safe_codex() -> dict[str, Any]:
        nonlocal codex_timed_out
        try:
            return await asyncio.wait_for(_get_codex(), timeout=eng_timeout)
        except Exception:
            codex_timed_out = True
            prev = (_engines_status_cache or {}).get("codex")
            if isinstance(prev, dict) and prev.get("ready"):
                _schedule_bg_engines_warm()
                return dict(prev)
            if in_cold_boot and not refresh:
                _schedule_bg_engines_warm()
                return {
                    "engine": "codex",
                    "ready": False,
                    "starting": True,
                    "provider": codex.provider,
                    "models": getattr(codex, "_models", []) or [],
                    "error": None,
                }
            return {"engine": "codex", "ready": False, "starting": False, "error": "连接 Codex 引擎超时，请点右上角刷新重试"}

    async def _safe_agy() -> dict[str, Any]:
        nonlocal agy_timed_out
        try:
            return await asyncio.wait_for(_get_agy(), timeout=eng_timeout)
        except Exception:
            agy_timed_out = True
            prev = (_engines_status_cache or {}).get("antigravity")
            if isinstance(prev, dict) and prev.get("ready"):
                _schedule_bg_engines_warm()
                return dict(prev)
            if in_cold_boot and not refresh:
                _schedule_bg_engines_warm()
                win_cli = find_agy_exe()
                return {
                    "engine": "antigravity",
                    "ready": False,
                    "starting": True,
                    "is_wsl": bool(agy._wsl_user),
                    "cli_found": bool(win_cli or agy._wsl_user),
                    "models": agy._cached_models,
                    "efforts": agy._cached_efforts,
                    "error": None,
                }
            return {"engine": "antigravity", "ready": False, "starting": False, "error": "连接 Antigravity 引擎超时，请点右上角刷新重试"}

    async def _safe_extras() -> dict[str, Any]:
        try:
            return await asyncio.wait_for(extra_engines.get_all_statuses_async(force_refresh=refresh), timeout=eng_timeout)
        except Exception:
            prev = _engines_status_cache or {}
            return {k: prev[k] for k in ("claude", "muse", "deepseek", "doubao") if k in prev}

    pool_task = _trigger_bg_pool_refresh() if refresh else None
    c_stat, a_stat, extras = await asyncio.gather(
        _safe_codex(),
        _safe_agy(),
        _safe_extras(),
    )
    if pool_task is not None and not pool_task.done():
        try:
            await asyncio.wait_for(asyncio.shield(pool_task), timeout=3.5)
        except Exception:
            pass
    payload = {
        "codex": c_stat,
        "antigravity": a_stat,
        **extras,
        "account_pools": account_pool.get_all_pools_view(),
        "cli_installers": cli_installer.get_all_states(),
        "pending_approvals": coordinator.list_pending_approvals(),
    }
    any_starting = bool((a_stat or {}).get("starting") or (c_stat or {}).get("starting"))
    if not any_starting and not (codex_timed_out and agy_timed_out):
        _engines_status_cache = dict(payload)
        _engines_status_cache_ts = time.monotonic()
    # Real-time Host -> UI & Remote live sync: broadcast fresh partner status snapshot over WebSocket
    # so both local desktop cold-boot AND remote devices flip instantaneously with ZERO manual refresh!
    if refresh or _bypass_stale:
        asyncio.create_task(hub.broadcast({"type": "engines_status_snapshot", "engines": payload}))
    return payload


class CodexAuthRequest(BaseModel):
    action: str  # 'chatgpt_login' | 'switch_provider' | 'api_key' | 'logout' | 'restart'
    provider_id: str | None = None
    api_key: str | None = None


@app.post("/api/engines/codex/auth")
async def codex_auth(req: CodexAuthRequest) -> dict[str, Any]:
    if req.action == "chatgpt_login":
        return await codex.start_chatgpt_login()
    if req.action == "switch_provider":
        return await codex.switch_provider(req.provider_id or "sub2api")
    if req.action == "api_key":
        if not req.api_key:
            raise HTTPException(400, "api_key required")
        return await codex.login_api_key(req.api_key)
    if req.action == "logout":
        return await codex.logout()
    if req.action == "restart":
        await codex.restart()
        return {"ok": True}
    raise HTTPException(400, f"Unknown action: {req.action}")


class AgyAuthRequest(BaseModel):
    action: str  # 'google_login' | 'logout' | 'restart'


@app.post("/api/engines/antigravity/auth")
async def agy_auth(req: AgyAuthRequest) -> dict[str, Any]:
    if req.action == "google_login":
        return await agy.start_google_login()
    if req.action == "logout":
        return await agy.logout()
    if req.action == "restart":
        await agy.restart()
        return {"ok": True}
    raise HTTPException(400, f"Unknown action: {req.action}")


class ExtraAuthRequest(BaseModel):
    action: str  # 'native_login' | 'enable_cli' | 'api_key' | 'gateway' | 'logout'
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None
    protocol: str | None = None
    custom_models: str | None = None
    cli_path: str | None = None


@app.post("/api/engines/{engine}/auth")
async def extra_engine_auth(engine: str, req: ExtraAuthRequest) -> dict[str, Any]:
    if engine not in EXTRA_SPECS:
        raise HTTPException(404, f"Unknown engine: {engine}")
    try:
        res = await extra_engines.handle_auth_action(engine, req.model_dump())
        await hub.broadcast({"type": "engine_auth_updated", "engine": engine})
        return res
    except Exception as exc:
        raise HTTPException(400, str(exc))


class ExtraTestRequest(BaseModel):
    api_key: str | None = None
    base_url: str | None = None
    model: str | None = None
    protocol: str | None = None


@app.post("/api/engines/{engine}/test")
async def extra_engine_test(engine: str, req: ExtraTestRequest) -> dict[str, Any]:
    if engine not in EXTRA_SPECS:
        raise HTTPException(404, f"Unknown engine: {engine}")
    return await extra_engines.test_connection(engine, req.model_dump())


class ExtraModelSwitchRequest(BaseModel):
    model: str | None = None
    effort: str | None = None
    room_id: str | None = None


@app.post("/api/engines/{engine}/model")
async def extra_engine_switch_model(engine: str, req: ExtraModelSwitchRequest) -> dict[str, Any]:
    if engine not in EXTRA_SPECS:
        raise HTTPException(404, f"Unknown engine: {engine}")
    cur = extra_engines.get_config(engine)
    before_m = cur.get("model") or EXTRA_SPECS[engine]["default_model"]
    before_e = cur.get("effort") or EXTRA_SPECS[engine].get("default_effort") or "medium"
    updates: dict[str, Any] = {}
    new_model = (req.model or "").strip() if req.model is not None else before_m
    new_effort = (req.effort or "").strip() if req.effort is not None else before_e
    if req.model is not None:
        if not new_model:
            raise HTTPException(400, "model required")
        updates["model"] = new_model
    if req.effort is not None and new_effort:
        updates["effort"] = new_effort
    if not updates:
        raise HTTPException(400, "model or effort required")
    extra_engines.save_config(engine, updates)
    label = EXTRA_SPECS[engine]["name"]
    if req.room_id:
        if "model" in updates and new_model != before_m:
            div = store.add_message(
                room_id=req.room_id,
                sender="system",
                kind="divider",
                content=f"{label} 模型已从 {before_m} 更改为 {new_model}。",
                meta={"tooltip": "切换模型后下一轮回复将立即使用新模型。"},
            )
            await hub.broadcast({"type": "message_created", "message": div})
        if "effort" in updates and new_effort != before_e:
            div = store.add_message(
                room_id=req.room_id,
                sender="system",
                kind="divider",
                content=f"{label} 推理强度已从 {before_e} 更改为 {new_effort}。",
                meta={"tooltip": "下一轮回复将立即应用新的推理深度。"},
            )
            await hub.broadcast({"type": "message_created", "message": div})
    await hub.broadcast({"type": "engine_auth_updated", "engine": engine})
    return {"ok": True, "model": new_model, "effort": new_effort}


# ---------- Multi-Account Pool & Seamless Auto-Failover ----------

class AccountPolicyRequest(BaseModel):
    auto_switch: bool | None = None
    threshold_pct: int | None = None
    short_threshold_pct: int | None = None
    weekly_threshold_pct: int | None = None
    api_balance_threshold: float | None = None


class AddProfileRequest(BaseModel):
    label: str = ""
    start_login: bool = False


class RenameProfileRequest(BaseModel):
    label: str


class ProfileLoginRequest(BaseModel):
    mode: str = "oauth"  # 'oauth' | 'api_key' | 'gateway'
    api_key: str | None = None
    base_url: str | None = None
    protocol: str | None = None
    model: str | None = None


@app.get("/api/accounts/{engine}")
async def get_account_pool(engine: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    return account_pool.get_pool_view(engine)


@app.post("/api/accounts/{engine}/refresh")
async def refresh_account_pool(engine: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    return await account_pool.refresh_all_profiles(engine)


@app.post("/api/accounts/{engine}/policy")
async def update_account_policy(engine: str, req: AccountPolicyRequest) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    return await account_pool.update_policy(
        engine,
        auto_switch=req.auto_switch,
        threshold_pct=req.threshold_pct,
        short_threshold_pct=req.short_threshold_pct,
        weekly_threshold_pct=req.weekly_threshold_pct,
        api_balance_threshold=req.api_balance_threshold,
    )


@app.post("/api/accounts/{engine}/profiles/{profile_id}/primary")
async def set_primary_account_profile(engine: str, profile_id: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        return await account_pool.set_primary_profile(engine, profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/{engine}/profiles")
async def create_account_profile(engine: str, req: AddProfileRequest) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    res = await account_pool.add_profile(engine, req.label)
    if req.start_login:
        login_res = await account_pool.start_profile_login(engine, res["profile_id"])
        res["login"] = login_res
    return res


@app.post("/api/accounts/{engine}/profiles/{profile_id}/switch")
async def switch_account_profile(engine: str, profile_id: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        return await account_pool.switch_profile(engine, profile_id, reason="manual")
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/{engine}/profiles/{profile_id}/login")
async def login_account_profile(engine: str, profile_id: str, req: ProfileLoginRequest) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        if req.mode == "gateway":
            return await account_pool.configure_gateway_profile(
                engine,
                profile_id,
                base_url=req.base_url or "",
                api_key=req.api_key or "",
                protocol=req.protocol or "openai",
                model=req.model or "",
            )
        if req.mode == "api_key":
            if engine in EXTRA_POOL_ENGINES:
                return await account_pool.login_extra_profile_api_key(
                    engine,
                    profile_id,
                    api_key=req.api_key or "",
                    base_url=req.base_url or "",
                    protocol=req.protocol or "",
                    model=req.model or "",
                )
            if not (req.api_key or "").strip():
                raise ValueError("请输入有效的 API Key")
            if engine == "antigravity":
                return await account_pool.login_agy_profile_api_key(profile_id, req.api_key or "")
            if engine == "codex":
                return await account_pool.login_codex_profile_api_key(profile_id, req.api_key or "")
        if req.mode == "wsl_oauth" and engine == "antigravity":
            return await account_pool.start_agy_wsl_login(profile_id)
        if req.mode == "follow_desktop" and engine == "antigravity" and profile_id == "default":
            return await account_pool.follow_agy_desktop_default()
        return await account_pool.start_profile_login(engine, profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/{engine}/profiles/{profile_id}/test-gateway")
async def test_account_profile_gateway(engine: str, profile_id: str, req: ProfileLoginRequest) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    return await account_pool.test_profile_connection(
        engine,
        profile_id,
        mode=req.mode or "gateway",
        base_url=req.base_url or "",
        api_key=req.api_key or "",
        protocol=req.protocol or "",
        model=req.model or "",
    )


# ---------- Unified Official CLI Installer (Byte-Level Progress / Size / Speed / ETA) ----------

class CliInstallRequest(BaseModel):
    auto_login: bool = True
    profile_id: str = "default"


@app.get("/api/cli/install/state")
async def get_cli_install_states() -> dict[str, Any]:
    return {"installers": cli_installer.get_all_states()}


@app.post("/api/cli/install/{engine}")
async def start_cli_install(engine: str, req: CliInstallRequest | None = None) -> dict[str, Any]:
    if engine not in INSTALLABLE_CLI_ENGINES:
        raise HTTPException(404, f"Unsupported CLI installer engine: {engine}")
    try:
        return await cli_installer.start_install(
            engine,
            auto_login=req.auto_login if req else True,
            profile_id=(req.profile_id if req else "default") or "default",
        )
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/cli/install/{engine}/cancel")
async def cancel_cli_install(engine: str) -> dict[str, Any]:
    if engine not in INSTALLABLE_CLI_ENGINES:
        raise HTTPException(404, f"Unsupported CLI installer engine: {engine}")
    return await cli_installer.cancel_install(engine)


@app.post("/api/accounts/{engine}/profiles/{profile_id}/logout")
async def logout_account_profile(engine: str, profile_id: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        return await account_pool.logout_profile(engine, profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.patch("/api/accounts/{engine}/profiles/{profile_id}")
async def rename_account_profile(engine: str, profile_id: str, req: RenameProfileRequest) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        return await account_pool.rename_profile(engine, profile_id, req.label)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/accounts/{engine}/profiles/{profile_id}")
async def delete_account_profile(engine: str, profile_id: str) -> dict[str, Any]:
    if engine not in SUPPORTED_ENGINES:
        raise HTTPException(404, f"Unsupported engine: {engine}")
    try:
        return await account_pool.delete_profile(engine, profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


# ---------- WSL 2 Isolated Native Antigravity Sandbox ----------

class WslCodeSubmitRequest(BaseModel):
    code: str


@app.get("/api/wsl/status")
async def get_wsl_sandbox_status(force: bool = False) -> dict[str, Any]:
    return await account_pool.wsl_mgr.get_status(force=force)


@app.post("/api/wsl/enable")
async def enable_wsl_feature() -> dict[str, Any]:
    try:
        return account_pool.wsl_mgr.trigger_enable_wsl()
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/wsl/init")
async def init_wsl_sandbox() -> dict[str, Any]:
    try:
        return await account_pool.wsl_mgr.start_init_sandbox()
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/antigravity/profiles/{profile_id}/wsl-login/start")
async def start_agy_wsl_login(profile_id: str) -> dict[str, Any]:
    try:
        return await account_pool.start_agy_wsl_login(profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/antigravity/profiles/{profile_id}/wsl-login/submit")
async def submit_agy_wsl_login(profile_id: str, req: WslCodeSubmitRequest) -> dict[str, Any]:
    try:
        return await account_pool.submit_agy_wsl_login(profile_id, req.code)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/antigravity/profiles/{profile_id}/wsl-login/reopen")
async def reopen_agy_wsl_login(profile_id: str) -> dict[str, Any]:
    try:
        return account_pool.wsl_mgr.reopen_oauth_url(profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/accounts/antigravity/profiles/{profile_id}/wsl-login/cancel")
async def cancel_agy_wsl_login(profile_id: str) -> dict[str, Any]:
    try:
        return await account_pool.cancel_agy_wsl_login(profile_id)
    except Exception as exc:
        raise HTTPException(400, str(exc))


# ---------- Rooms & Settings (with automatic model/permission switch dividers!) ----------

class CreateRoomRequest(BaseModel):
    title: str
    kind: str = "group"  # 'group' | 'codex' | 'antigravity'
    members: list[str] | None = None
    relay_order: list[str] | None = None
    workspace_dir: str = ""
    collab_mode: str = "natural"
    thought_share: str = "facts"
    worktree_mode: bool = False


@app.get("/api/rooms")
def api_list_rooms() -> dict[str, Any]:
    return {"rooms": store.list_rooms()}


@app.post("/api/rooms")
async def api_create_room(req: CreateRoomRequest) -> dict[str, Any]:
    allowed_engs = ("codex", "antigravity", "claude", "muse", "deepseek", "doubao")
    valid_members = (
        [m for m in req.members if m in allowed_engs]
        if req.members
        else None
    )
    if req.members is not None and not valid_members:
        raise HTTPException(400, "至少需要选择一位智能体成员")
    kind = req.kind
    if valid_members:
        kind = "group" if len(valid_members) > 1 else valid_members[0]
    ws_clean = req.workspace_dir.strip()
    wt_enabled = bool(req.worktree_mode)
    if wt_enabled:
        repo_root = worktree_mgr.get_git_root(ws_clean or str(store._default_ws_dir() if hasattr(store, "_default_ws_dir") else ""))
        if not repo_root or not worktree_mgr.has_head_commit(repo_root):
            wt_enabled = False
    room = store.create_room(
        title=req.title.strip() or "新对话",
        kind=kind,
        members=valid_members,
        relay_order=req.relay_order,
        workspace_dir=ws_clean,
        collab_mode=req.collab_mode,
        thought_share=req.thought_share,
        worktree_mode=wt_enabled,
    )
    await hub.broadcast({"type": "rooms_updated"})
    return {"room": room}


@app.delete("/api/rooms/{room_id}")
async def api_delete_room(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    await coordinator.stop_room(room_id)
    await terminal_mgr.stop_command(room_id)
    if room:
        worktree_mgr.cleanup_room_worktrees(room_id, room["workspace_dir"])
    store.delete_room(room_id)
    await hub.broadcast({"type": "rooms_updated"})
    return {"ok": True}


class UpdateRoomRequest(BaseModel):
    title: str | None = None
    kind: str | None = None
    members: list[str] | None = None
    relay_order: list[str] | None = None
    workspace_dir: str | None = None
    collab_mode: str | None = None
    thought_share: str | None = None
    worktree_mode: bool | None = None
    blind_proposal: bool | None = None
    codex_model: str | None = None
    codex_effort: str | None = None
    codex_approval: str | None = None
    codex_sandbox: str | None = None
    agy_model: str | None = None
    agy_effort: str | None = None
    agy_mode: str | None = None
    emit_divider: bool = True


@app.patch("/api/rooms/{room_id}")
async def api_update_room(room_id: str, req: UpdateRoomRequest) -> dict[str, Any]:
    before = store.get_room(room_id)
    if not before:
        raise HTTPException(404, "Room not found")

    updates = {
        k: v
        for k, v in req.model_dump(exclude={"emit_divider"}).items()
        if v is not None
    }
    if "worktree_mode" in updates and updates["worktree_mode"]:
        ws_dir = updates.get("workspace_dir") or before["workspace_dir"]
        repo_root = worktree_mgr.get_git_root(ws_dir)
        if not repo_root:
            raise HTTPException(400, "当前工作区目录不是 Git 仓库，无法开启 Worktree 分支隔离")
        if not worktree_mgr.has_head_commit(repo_root):
            raise HTTPException(400, "当前 Git 仓库尚未有任何提交（HEAD 为空），请先 commit 一次后再开启分支隔离")
        if not before.get("worktree_mode"):
            updates["codex_thread_id"] = None
            updates["agy_session_id"] = None
    elif "worktree_mode" in updates and not updates["worktree_mode"] and before.get("worktree_mode"):
        updates["codex_thread_id"] = None
        updates["agy_session_id"] = None
    if "members" in updates:
        allowed_ids = {"codex", "antigravity", "claude", "muse", "deepseek", "doubao"}
        deduped: list[str] = []
        for m in updates["members"]:
            if m in allowed_ids and m not in deduped:
                deduped.append(m)
        if not deduped:
            raise HTTPException(400, "会话至少需要保留 1 位智能体成员")
        updates["members"] = deduped
        updates["kind"] = "group" if len(deduped) > 1 else deduped[0]

    # If workspace changes, reset underlying thread/session so engines bind to the new cwd
    if "workspace_dir" in updates and updates["workspace_dir"] != before["workspace_dir"]:
        updates["codex_thread_id"] = None
        updates["agy_session_id"] = None

    after = store.update_room(room_id, **updates)
    assert after is not None

    # Generate native-style centered chat divider notices on model / effort / permission / member changes
    if req.emit_divider:
        notices: list[tuple[str, str]] = []
        if "codex_model" in updates and updates["codex_model"] != before["codex_model"]:
            notices.append(
                (
                    f"Codex 模型已从 {before['codex_model']} 更改为 {updates['codex_model']}。",
                    "对话中途切换模型会重置该成员的提示词缓存，性能与风格可能略有变化。",
                )
            )
        if "codex_effort" in updates and updates["codex_effort"] != before["codex_effort"]:
            notices.append(
                (
                    f"Codex 推理强度已从 {before['codex_effort']} 更改为 {updates['codex_effort']}。",
                    "",
                )
            )
        if "codex_approval" in updates and updates["codex_approval"] != before["codex_approval"]:
            notices.append(
                (
                    f"Codex 原生审批权限已更改为 {updates['codex_approval']}。",
                    "",
                )
            )
        if "codex_sandbox" in updates and updates["codex_sandbox"] != before["codex_sandbox"]:
            notices.append(
                (
                    f"Codex 原生沙盒权限已更改为 {updates['codex_sandbox']}。",
                    "",
                )
            )
        if "agy_model" in updates and updates["agy_model"] != before["agy_model"]:
            notices.append(
                (
                    f"Antigravity 模型已从 {before['agy_model']} 更改为 {updates['agy_model']}。",
                    "对话中途切换模型会重置该成员的上下文缓存，性能与风格可能略有变化。",
                )
            )
        if "agy_effort" in updates and updates["agy_effort"] != before["agy_effort"]:
            notices.append(
                (
                    f"Antigravity 思考强度已从 {before['agy_effort']} 更改为 {updates['agy_effort']}。",
                    "",
                )
            )
        if "agy_mode" in updates and updates["agy_mode"] != before["agy_mode"]:
            notices.append(
                (
                    f"Antigravity 原生权限模式已更改为 {updates['agy_mode']}。",
                    "",
                )
            )
        if "worktree_mode" in updates and bool(updates["worktree_mode"]) != bool(before.get("worktree_mode", False)):
            if updates["worktree_mode"]:
                notices.append(
                    (
                        "已开启「Git Worktree 分支隔离」：同席伙伴将在各自独立分支目录中并行修改代码，互不覆盖文件。",
                        "可在右侧「工作区变更」面板按伙伴切换审阅各分支 Diff、添加行级批注或一键合并回主分支。",
                    )
                )
            else:
                notices.append(
                    (
                        "已切回「共享工作区模式」：所有伙伴直接在当前主工作区目录中协作。",
                        "",
                    )
                )
        if "members" in updates and set(updates["members"]) != set(before["members"]):
            member_labels = {
                "codex": "Codex",
                "antigravity": "Antigravity",
                "claude": "Claude Code",
                "muse": "Muse",
                "deepseek": "DeepSeek Harness",
                "doubao": "豆包",
            }
            added = [m for m in updates["members"] if m not in before["members"]]
            removed = [m for m in before["members"] if m not in updates["members"]]
            if added:
                joined_names = "、".join(member_labels.get(m, m) for m in added)
                notices.append(
                    (
                        f"已邀请 {joined_names} 加入当前对话，将自动同步历史上下文共同协作。",
                        "新加入的智能体在下一轮回复时会自动读取此前的群聊记录，也支持 @ 单独指定发言。",
                    )
                )
            if removed:
                left_names = "、".join(member_labels.get(m, m) for m in removed)
                notices.append((f"已将 {left_names} 移出当前对话。", ""))
        if "workspace_dir" in updates and updates["workspace_dir"] != before["workspace_dir"]:
            notices.append((f"工作区目录已切换为 {updates['workspace_dir']}。", ""))

        for text, tip in notices:
            div = store.add_message(
                room_id=room_id,
                sender="system",
                kind="divider",
                content=text,
                meta={"tooltip": tip} if tip else {},
            )
            await hub.broadcast({"type": "message_created", "message": div})

    await hub.broadcast({"type": "room_updated", "room": after})
    return {"room": after}


# ---------- Messages & Collaboration Actions ----------

@app.get("/api/rooms/{room_id}/messages")
def api_list_messages(room_id: str, limit: int = 0) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    msgs = store.list_messages(room_id)
    if limit and limit > 0 and len(msgs) > limit:
        msgs = msgs[-limit:]
    return {
        "room": room,
        "messages": msgs,
        "checklist": store.list_checklist(room_id),
        "busy_engines": coordinator.get_room_busy(room_id),
        "queued_engines": coordinator.get_room_queued(room_id),
        "queue_items": coordinator.get_room_queue_items(room_id),
    }


class SendMessageRequest(BaseModel):
    content: str
    attachments: list[dict[str, Any]] = []
    targets: list[str] | None = None
    live_mode: bool = False
    reply_to: dict[str, Any] | None = None


@app.post("/api/rooms/{room_id}/messages")
async def api_send_message(room_id: str, req: SendMessageRequest) -> dict[str, Any]:
    if not req.content.strip() and not req.attachments:
        raise HTTPException(400, "Empty message")
    res = await coordinator.handle_user_message(
        room_id,
        req.content,
        req.attachments,
        req.targets,
        live_mode=req.live_mode,
        reply_to=req.reply_to,
    )
    return {"message": res}


class UpdateQueueItemRequest(BaseModel):
    content: str | None = None
    editing: bool | None = None


class SteerQueueItemRequest(BaseModel):
    engine: str | None = None
    engines: list[str] | None = None


@app.patch("/api/rooms/{room_id}/queue/{item_id}")
async def api_update_queue_item(room_id: str, item_id: str, req: UpdateQueueItemRequest) -> dict[str, Any]:
    item = await coordinator.update_queue_item(
        room_id, item_id, req.content, editing=req.editing
    )
    if not item:
        raise HTTPException(404, "Queue item not found")
    return {"ok": True, "item": item}


@app.delete("/api/rooms/{room_id}/queue/{item_id}")
async def api_delete_queue_item(room_id: str, item_id: str) -> dict[str, Any]:
    ok = await coordinator.delete_queue_item(room_id, item_id)
    if not ok:
        raise HTTPException(404, "Queue item not found")
    return {"ok": True}


@app.post("/api/rooms/{room_id}/queue/{item_id}/steer")
async def api_steer_queue_item(
    room_id: str, item_id: str, req: SteerQueueItemRequest | None = None
) -> dict[str, Any]:
    eng = (req.engine or "").strip() or None if req else None
    engs = list(req.engines) if (req and req.engines) else None
    res = await coordinator.steer_queue_item(room_id, item_id, engine=eng, engines=engs)
    if not res.get("ok"):
        raise HTTPException(400, res.get("error") or "无法立即引导该排队消息")
    return res


class StopRoomRequest(BaseModel):
    engine: str | None = None


@app.post("/api/rooms/{room_id}/stop")
async def api_stop_room(room_id: str, req: StopRoomRequest | None = None) -> dict[str, Any]:
    eng = (req.engine or "").strip() if req else ""
    if eng:
        await coordinator.stop_engine(room_id, eng)
    else:
        await coordinator.stop_room(room_id)
    return {"ok": True}


class ApprovePlanRequest(BaseModel):
    card_msg_id: str | None = None
    swap_roles: bool = False


@app.post("/api/rooms/{room_id}/approve-plan")
async def api_approve_plan(room_id: str, req: ApprovePlanRequest) -> dict[str, Any]:
    if req.card_msg_id:
        card = store.get_message(req.card_msg_id)
        if card:
            meta = dict(card.get("meta") or {})
            meta["plan_status"] = "swapped_running" if req.swap_roles else "approved"
            updated = store.update_message(req.card_msg_id, meta=meta)
            await hub.broadcast({"type": "message_updated", "message": updated})
    asyncio.create_task(coordinator.execute_agreed_plan(room_id, swapped=req.swap_roles))
    return {"ok": True}


class CrossReviewRequest(BaseModel):
    content: str = ""
    attachments: list[dict[str, Any]] = []
    targets: list[str] | None = None
    reply_to: dict[str, Any] | None = None


@app.post("/api/rooms/{room_id}/cross-review")
async def api_cross_review(room_id: str, req: CrossReviewRequest | None = None) -> dict[str, Any]:
    msg = await coordinator.start_cross_review(
        room_id,
        content=(req.content if req else ""),
        attachments=(req.attachments if req else []),
        targets=(req.targets if req else None),
        reply_to=(req.reply_to if req else None),
    )
    return {"ok": True, "message": msg}


class QuoteRequest(BaseModel):
    msg_id: str
    target_engine: str
    include_thinking: bool = True


@app.post("/api/rooms/{room_id}/quote")
async def api_quote(room_id: str, req: QuoteRequest) -> dict[str, Any]:
    msg = await coordinator.quote_to_peer(
        room_id, req.msg_id, req.target_engine, req.include_thinking
    )
    return {"message": msg}


# ---------- Approvals ----------

class ApprovalReplyRequest(BaseModel):
    decision: str


@app.post("/api/approvals/{approval_id}")
def api_resolve_approval(approval_id: str, req: ApprovalReplyRequest) -> dict[str, Any]:
    ok = coordinator.resolve_approval(approval_id, req.decision)
    return {"ok": ok}


# ---------- Files, Attachments, Explorer & Workspace Diff ----------

@app.post("/api/attachments/upload")
async def api_upload_file(file: UploadFile = File(...)) -> dict[str, Any]:
    data = await file.read()
    att = save_uploaded_bytes(file.filename or "upload.bin", data)
    return {"attachment": att}


class PathRequest(BaseModel):
    path: str


@app.post("/api/attachments/local-path")
def api_attach_local_path(req: PathRequest) -> dict[str, Any]:
    att = inspect_local_path(req.path)
    return {"attachment": att}


@app.post("/api/fs/reveal")
def api_fs_reveal(req: PathRequest) -> dict[str, Any]:
    ok = reveal_in_explorer(req.path)
    return {"ok": ok}


@app.post("/api/fs/open")
def api_fs_open(req: PathRequest) -> dict[str, Any]:
    ok = open_with_default_app(req.path)
    return {"ok": ok}


def _is_req_local(request: Request) -> bool:
    raw_host = request.client.host if request.client else "127.0.0.1"
    srv_scope = request.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, _, _ = remote_access.classify_request(
        client_host=raw_host,
        headers=request.headers,
        server_port=srv_port,
        url_scheme=request.url.scheme,
    )
    return is_local


@app.get("/api/fs/roots")
def api_fs_roots(request: Request, room_id: str = "") -> dict[str, Any]:
    return get_fs_roots(
        store,
        room_id=room_id,
        is_local=_is_req_local(request),
        allow_full_fs=remote_access.allow_full_fs,
    )


@app.get("/api/fs/list")
def api_fs_list(
    request: Request,
    path: str = "",
    room_id: str = "",
    sort: str = "mtime",
    q: str = "",
) -> dict[str, Any]:
    is_local = _is_req_local(request)
    target = path.strip()
    if not target:
        roots_info = get_fs_roots(
            store,
            room_id=room_id,
            is_local=is_local,
            allow_full_fs=remote_access.allow_full_fs,
        )
        target = roots_info["default_path"]
    try:
        return list_directory_entries(
            target,
            store,
            is_local=is_local,
            allow_full_fs=remote_access.allow_full_fs,
            sort_by=sort,
            query=q,
        )
    except PermissionError as exc:
        raise HTTPException(403, str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))


@app.get("/api/fs/view")
def api_fs_view(request: Request, path: str) -> dict[str, Any]:
    try:
        return build_file_preview_payload(
            path,
            store,
            is_local=_is_req_local(request),
            allow_full_fs=remote_access.allow_full_fs,
        )
    except PermissionError as exc:
        raise HTTPException(403, str(exc))
    except FileNotFoundError as exc:
        raise HTTPException(404, str(exc))


@app.get("/api/fs/preview")
def api_fs_preview(request: Request, path: str, download: bool = False) -> FileResponse:
    from urllib.parse import quote as _url_quote

    ok, p, err = is_path_allowed(
        path,
        store,
        is_local=_is_req_local(request),
        allow_full_fs=remote_access.allow_full_fs,
    )
    if not ok or p is None:
        raise HTTPException(403, err or "无权访问该文件")
    if not p.is_file():
        raise HTTPException(404, "File not found")
    if download:
        enc_name = _url_quote(p.name, safe="")
        ascii_fallback = "".join(c if 32 <= ord(c) < 127 and c not in '"\\' else "_" for c in p.name) or "download"
        return FileResponse(
            str(p),
            headers={
                "Content-Disposition": f"attachment; filename=\"{ascii_fallback}\"; filename*=UTF-8''{enc_name}",
                "Cache-Control": "no-store",
            },
        )
    return FileResponse(str(p))


@app.post("/api/fs/upload-to-dir")
async def api_fs_upload_to_dir(
    request: Request,
    dir_path: str,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    is_local = _is_req_local(request)
    ok, target_dir, err = is_path_allowed(
        dir_path,
        store,
        is_local=is_local,
        allow_full_fs=remote_access.allow_full_fs,
    )
    if not ok or target_dir is None or not target_dir.is_dir():
        raise HTTPException(403, err or "无权上传到该目录")
    safe_name = Path(file.filename or "upload.bin").name
    safe_name = "".join(c if c not in '<>:"/\\|?*' else "_" for c in safe_name) or "upload.bin"
    dest = target_dir / safe_name
    if dest.exists():
        stem, sfx = dest.stem, dest.suffix
        idx = 1
        while dest.exists() and idx < 999:
            dest = target_dir / f"{stem}_{idx}{sfx}"
            idx += 1
    data = await file.read()
    dest.write_bytes(data)
    return {"ok": True, "file": inspect_local_path(str(dest))}


@app.get("/api/rooms/{room_id}/git")
def api_room_git(room_id: str, target: str = "main") -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return worktree_mgr.get_diff_for_target(room_id, room["workspace_dir"], target=target)


@app.get("/api/rooms/{room_id}/worktrees")
def api_room_worktrees(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    info = worktree_mgr.list_room_worktrees(room_id, room["workspace_dir"], room.get("members"))
    info["worktree_mode"] = bool(room.get("worktree_mode", False))
    return info


class WorktreeMergeRequest(BaseModel):
    cleanup_after: bool = False


@app.post("/api/rooms/{room_id}/worktrees/{engine}/merge")
async def api_merge_worktree(
    room_id: str, engine: str, req: WorktreeMergeRequest | None = None
) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    res = await asyncio.to_thread(
        worktree_mgr.merge_worktree,
        room_id,
        room["workspace_dir"],
        engine,
        cleanup_after=bool(req.cleanup_after) if req else False,
    )
    if not res.get("ok"):
        raise HTTPException(400, res.get("error") or "合并失败")
    if res.get("merged"):
        div = store.add_message(
            room_id=room_id,
            sender="system",
            kind="divider",
            content=res.get("message") or f"已合并 {engine} 分支到主工作区",
        )
        await hub.broadcast({"type": "message_created", "message": div})
    await hub.broadcast({"type": "worktrees_updated", "room_id": room_id})
    return res


@app.delete("/api/rooms/{room_id}/worktrees/{engine}")
async def api_delete_worktree(room_id: str, engine: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    res = await asyncio.to_thread(
        worktree_mgr.remove_worktree, room_id, room["workspace_dir"], engine, delete_branch=True
    )
    await hub.broadcast({"type": "worktrees_updated", "room_id": room_id})
    return res


# ---------- Workspace Memory (MEMORY.md) ----------

class MemorySaveRequest(BaseModel):
    content: str = ""


@app.get("/api/rooms/{room_id}/memory")
def api_get_memory(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return memory_mgr.read_memory(room["workspace_dir"])


@app.put("/api/rooms/{room_id}/memory")
def api_save_memory(room_id: str, req: MemorySaveRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return memory_mgr.write_memory(room["workspace_dir"], req.content)


# ---------- Workspace Interactive Terminal ----------

class TerminalRunRequest(BaseModel):
    command: str
    target: str = "main"


@app.get("/api/rooms/{room_id}/terminal")
def api_terminal_history(room_id: str) -> dict[str, Any]:
    return terminal_mgr.get_history(room_id)


@app.post("/api/rooms/{room_id}/terminal/run")
async def api_terminal_run(room_id: str, req: TerminalRunRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    target_label = "主工作区"
    t = (req.target or "main").strip()
    if t and t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
            target_label = f"{t} 分支"
    try:
        return await terminal_mgr.run_command(room_id, cwd, req.command, target_label=target_label)
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/rooms/{room_id}/terminal/stop")
async def api_terminal_stop(room_id: str) -> dict[str, Any]:
    stopped = await terminal_mgr.stop_command(room_id)
    return {"ok": True, "stopped": stopped}


@app.delete("/api/rooms/{room_id}/terminal")
def api_terminal_clear(room_id: str) -> dict[str, Any]:
    terminal_mgr.clear_history(room_id)
    return {"ok": True}


# ---------- Built-in Browser Design Mode Proxy ----------

@app.get("/api/browser/proxy")
async def api_browser_proxy(url: str, design: bool = True) -> Response:
    try:
        body, ctype, status = await fetch_design_proxy_page(url, design_enabled=design)
        return Response(content=body, media_type=ctype, status_code=status)
    except Exception as exc:
        err_html = (
            f"<html><body style='font-family:sans-serif;padding:24px;color:#333'>"
            f"<h3>无法加载预览页</h3><p>{str(exc)}</p>"
            f"<p style='color:#666;font-size:12px'>提示：可尝试点击右上角「弹出」在独立窗口中打开该网址。</p></body></html>"
        )
        return HTMLResponse(err_html, status_code=502)


# ---------- Platform Info & Secure Remote / Mobile QR Pairing ----------

@app.get("/api/system/platform")
def api_system_platform() -> dict[str, Any]:
    return {
        "os": get_os_name(),
        "arch": get_arch_name(),
        "platform_tag": get_platform_tag(),
        "supports_wsl": is_windows(),
        "version": APP_VERSION,
    }


@app.get("/api/remote/status")
def api_remote_status(lite: bool = False) -> dict[str, Any]:
    return remote_access.get_status(include_qr=not lite)


class RemoteToggleRequest(BaseModel):
    enabled: bool
    port: int | None = None
    scope: str = "all"  # "lan" | "custom" | "all"
    url: str | None = None


@app.get("/api/remote/ping")
async def api_remote_ping(request: Request) -> JSONResponse:
    """Fast unauthenticated liveness & session-validity probe for mobile/multi-host clients."""
    raw_host = request.client.host if request.client else "127.0.0.1"
    srv_scope = request.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, real_ip, _ = remote_access.classify_request(
        client_host=raw_host,
        headers=request.headers,
        server_port=srv_port,
        url_scheme=request.url.scheme,
    )
    cors_headers = {
        "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Headers": "*",
    }
    enabled = bool(remote_access.is_enabled or is_local)
    if not enabled:
        return JSONResponse(
            {"ok": False, "enabled": False, "authorized": False, "reason": "remote_disabled"},
            status_code=403,
            headers=cors_headers,
        )
    authed = remote_access.is_request_authorized(
        client_host=real_ip,
        cookie_sid=(
            request.cookies.get(REMOTE_COOKIE_NAME)
            or request.headers.get("x-aether-session")
            or request.query_params.get("sid")
        ),
        auth_header=request.headers.get("authorization"),
        query_token=request.query_params.get("token"),
        is_trusted_local=is_local,
    )
    conn_mode, conn_label = remote_access.detect_connection_mode(real_ip=real_ip, headers=request.headers)
    _, conn_detail, conn_route, _ = remote_access.detect_connection_detail(real_ip=real_ip, headers=request.headers)
    apk_path = FRONTEND_DIR / "Aether-Android.apk"
    apk_ver = get_embedded_android_apk_version(apk_path) if apk_path.is_file() else APP_VERSION
    payload: dict[str, Any] = {
        "ok": True,
        "enabled": True,
        "authorized": bool(authed),
        "version": APP_VERSION,
        "android_apk_version": apk_ver,
        "host_id": remote_access.host_id,
        "host_name": remote_access.host_name,
        "allow_remote_relay": bool(remote_access.allow_remote_relay),
        "connection_mode": conn_mode,
        "connection_label": conn_label,
        "connection_detail": conn_detail,
        "connection_route": conn_route,
    }
    # ONLY for already-authorized paired devices: return current active endpoint URLs so devices
    # reconnecting via LAN / Mesh / Live session automatically follow auto-healed public tunnel URLs!
    if authed:
        st_lite = remote_access.get_status(include_qr=False)
        pub_info = st_lite.get("public_tunnel") or {}
        payload["endpoints"] = {
            "lan_pair_url": st_lite.get("pair_url") or "",
            "public_pair_url": pub_info.get("pair_url") or "",
            "public_base_url": pub_info.get("public_url") or "",
            "custom_pair_url": st_lite.get("custom_pair_url") or "",
        }
    return JSONResponse(
        payload,
        status_code=200,
        headers=cors_headers,
    )


@app.post("/api/remote/toggle")
async def api_remote_toggle(req: RemoteToggleRequest) -> dict[str, Any]:
    remote_access.attach_loop(asyncio.get_running_loop())
    scope = (req.scope or "all").strip().lower()
    try:
        if scope == "lan":
            if req.enabled:
                st = await asyncio.to_thread(remote_access.enable_lan_access, req.port)
            else:
                await hub.disconnect_mode("lan", reason="disabled", code=4403)
                st = await asyncio.to_thread(remote_access.disable_lan_direct)
                if not st.get("enabled"):
                    await hub.disconnect_remote(reason="disabled", code=4403)
        elif scope == "custom":
            if req.enabled:
                st = await asyncio.to_thread(remote_access.enable_custom_access, req.url)
            else:
                await hub.disconnect_mode("mesh", reason="disabled", code=4403)
                st = await asyncio.to_thread(remote_access.disable_custom_access)
                if not st.get("enabled"):
                    await hub.disconnect_remote(reason="disabled", code=4403)
        else:
            if req.enabled:
                st = await asyncio.to_thread(remote_access.enable_lan_access, req.port)
            else:
                # Notify & close all connected mobile/remote WebSockets BEFORE tearing down LAN listener & tunnel
                await hub.disconnect_remote(reason="disabled", code=4403)
                st = await asyncio.to_thread(remote_access.disable_lan_access)
        await hub.broadcast({"type": "remote_status_updated", "status": st})
        return st
    except Exception as exc:
        raise HTTPException(400, str(exc))


class RemoteTunnelToggleRequest(BaseModel):
    enabled: bool
    provider: str = "auto"
    force_restart: bool = False


@app.post("/api/remote/tunnel/toggle")
async def api_remote_tunnel_toggle(req: RemoteTunnelToggleRequest) -> dict[str, Any]:
    loop = asyncio.get_running_loop()
    remote_access.attach_loop(loop)

    def _on_tunnel_change() -> None:
        try:
            st_now = remote_access.get_status()
            asyncio.run_coroutine_threadsafe(
                hub.broadcast({"type": "remote_status_updated", "status": st_now}),
                loop,
            )
        except Exception:
            pass

    def _on_tunnel_auto_healed(new_public_url: str) -> None:
        """Broadcast ONLY on automatic self-heal URL rotation (never on manual token reset/close!)
        so paired clients seamlessly follow the new public tunnel URL without re-scanning."""
        try:
            st_now = remote_access.get_status(include_qr=False)
            pub = st_now.get("public_tunnel") or {}
            asyncio.run_coroutine_threadsafe(
                hub.broadcast(
                    {
                        "type": "tunnel_url_rotated",
                        "auto_healed": True,
                        "host_id": remote_access.host_id,
                        "host_name": remote_access.host_name,
                        "public_url": new_public_url,
                        "pair_url": pub.get("pair_url") or f"{new_public_url.rstrip('/')}/p/{remote_access.token}",
                        "lan_pair_url": st_now.get("pair_url") or "",
                        "custom_pair_url": st_now.get("custom_pair_url") or "",
                    }
                ),
                loop,
            )
        except Exception:
            pass

    remote_access.set_tunnel_change_callback(_on_tunnel_change)
    remote_access.set_tunnel_auto_healed_callback(_on_tunnel_auto_healed)
    try:
        if req.enabled:
            st = await asyncio.to_thread(
                remote_access.enable_public_tunnel, req.provider, force_restart=req.force_restart
            )
        else:
            raw_prov = (req.provider or "").strip().lower()
            if not raw_prov or raw_prov in ("all", "auto"):
                await hub.disconnect_remote(reason="tunnel_disabled", code=4403, tunneled_only=True)
                st = await asyncio.to_thread(remote_access.disable_public_tunnel, "all")
            else:
                target_rid = remote_access._tunnel.resolve_route_id(raw_prov)
                await hub.disconnect_route(target_rid, reason="tunnel_disabled", code=4403)
                st = await asyncio.to_thread(remote_access.disable_public_tunnel, target_rid)
        await hub.broadcast({"type": "remote_status_updated", "status": st})
        return st
    except Exception as exc:
        await hub.broadcast({"type": "remote_status_updated", "status": remote_access.get_status()})
        raise HTTPException(400, str(exc))


class RemoteCustomUrlRequest(BaseModel):
    url: str = ""


@app.post("/api/remote/custom-url")
async def api_remote_custom_url(req: RemoteCustomUrlRequest) -> dict[str, Any]:
    try:
        st = remote_access.set_custom_public_url(req.url)
        await hub.broadcast({"type": "remote_status_updated", "status": st})
        return st
    except Exception as exc:
        raise HTTPException(400, str(exc))


class RemoteFsScopeRequest(BaseModel):
    allow_full_fs: bool = False


@app.post("/api/remote/fs-scope")
async def api_remote_fs_scope(request: Request, req: RemoteFsScopeRequest) -> dict[str, Any]:
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可更改远程目录访问权限")
    st = remote_access.set_allow_full_fs(req.allow_full_fs)
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return st


class RemoteRelayPermissionRequest(BaseModel):
    allow_remote_relay: bool = False


@app.post("/api/remote/relay-permission")
async def api_remote_relay_permission(
    request: Request, req: RemoteRelayPermissionRequest
) -> dict[str, Any]:
    """Host-local-only toggle controlling whether remote visitors (A) can see or cascade-control
    other remote hosts managed by this PC (B -> C)."""
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可更改嵌套远程操控（级联套娃）权限")
    st = remote_access.set_allow_remote_relay(req.allow_remote_relay)
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return st


class RemoteTunnelConfigRequest(BaseModel):
    serveo_subdomain: str | None = None
    cf_tunnel_token: str | None = None
    cf_fixed_url: str | None = None
    ngrok_authtoken: str | None = None
    ngrok_domain: str | None = None


@app.post("/api/remote/tunnel/config")
async def api_remote_tunnel_config(
    request: Request, req: RemoteTunnelConfigRequest
) -> dict[str, Any]:
    """Host-local-only persistent 24h tunnel settings (ngrok / Serveo fixed subdomain / Cloudflare Named Tunnel)."""
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可配置永久公网穿透参数")
    try:
        st = remote_access.set_tunnel_persistent_config(
            serveo_subdomain=req.serveo_subdomain,
            cf_tunnel_token=req.cf_tunnel_token,
            cf_fixed_url=req.cf_fixed_url,
            ngrok_authtoken=req.ngrok_authtoken,
            ngrok_domain=req.ngrok_domain,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return st


class OpenExternalUrlRequest(BaseModel):
    url: str


@app.post("/api/system/open-url")
async def api_open_external_url(request: Request, req: OpenExternalUrlRequest) -> dict[str, Any]:
    """Host-local-only helper to open tutorial / official account links in the OS default browser."""
    if not _is_req_local(request):
        raise HTTPException(403, "仅主电脑本机可调用系统浏览器打开外链")
    import re
    import webbrowser
    raw = (req.url or "").strip()
    if not re.match(r"^https://[^\s]+$", raw, re.I):
        raise HTTPException(400, "仅允许打开合法的 https:// 链接")
    webbrowser.open(raw)
    return {"ok": True}


@app.delete("/api/remote/devices/offline")
async def api_remote_clear_offline_devices(request: Request) -> dict[str, Any]:
    """Host-local-only: clear all currently disconnected remembered paired sessions in 1 click."""
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可清理离线配对设备")
    removed = remote_access.clear_offline_sessions()
    st = remote_access.get_status()
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return {"ok": True, "removed": removed, "status": st}


@app.delete("/api/remote/devices/{sid_id}")
async def api_remote_kick_device(request: Request, sid_id: str) -> dict[str, Any]:
    """Host-local-only endpoint to remove a single paired device and disconnect it immediately."""
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可移除已配对设备")
    revoked_sid = remote_access.revoke_session_by_public_id(sid_id)
    if revoked_sid:
        await hub.disconnect_sids([revoked_sid], reason="device_removed", code=4401)
    st = remote_access.get_status()
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return st


class RemoteUnpairSelfRequest(BaseModel):
    token: str = ""
    client_id: str = ""


@app.post("/api/remote/unpair-self")
async def api_remote_unpair_self(
    request: Request, req: RemoteUnpairSelfRequest | None = None
) -> JSONResponse:
    """Called by a paired remote device when it removes this host from its saved list, so the
    host PC's paired-device list dynamically removes it in real time."""
    raw_host = request.client.host if request.client else ""
    srv_scope = request.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, real_ip, _ = remote_access.classify_request(
        client_host=raw_host,
        headers=request.headers,
        server_port=srv_port,
        url_scheme=request.url.scheme,
    )
    sess_sid = (
        request.cookies.get(REMOTE_COOKIE_NAME)
        or request.headers.get("x-aether-session")
        or request.query_params.get("sid")
        or ""
    )
    body_tok = (req.token if req else "") or ""
    body_cid = (req.client_id if req else "") or ""
    req_cid = (body_cid or request.headers.get("x-aether-client-id") or request.query_params.get("cid") or "").strip()

    authed = remote_access.is_request_authorized(
        client_host=real_ip,
        cookie_sid=sess_sid,
        auth_header=request.headers.get("authorization"),
        query_token=body_tok or request.query_params.get("token"),
        is_trusted_local=is_local,
    )
    cors_headers = {"Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*"}
    if not authed:
        return JSONResponse({"ok": False, "detail": "未授权的解绑请求"}, status_code=401, headers=cors_headers)

    removed = remote_access.revoke_sessions_for_client(
        sid=sess_sid or None,
        client_id=req_cid,
        user_agent=request.headers.get("user-agent", ""),
    )
    if removed:
        await hub.disconnect_sids(removed, reason="unpaired_self", code=4401)
    st = remote_access.get_status()
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    resp = JSONResponse({"ok": True, "removed": len(removed)}, status_code=200, headers=cors_headers)
    resp.delete_cookie(REMOTE_COOKIE_NAME)
    return resp


class RemoteHostNameRequest(BaseModel):
    host_name: str


@app.post("/api/remote/host-name")
async def api_remote_host_name(request: Request, req: RemoteHostNameRequest) -> dict[str, Any]:
    if not _is_req_local(request):
        raise HTTPException(403, "安全限制：仅主电脑本机可修改本机展示名称")
    try:
        st = remote_access.set_host_name(req.host_name)
        await hub.broadcast({"type": "remote_status_updated", "status": st})
        return st
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/remote/rotate")
async def api_remote_rotate() -> dict[str, Any]:
    remote_access.rotate_token()
    await hub.disconnect_remote(reason="rotated", code=4401)
    st = remote_access.get_status()
    await hub.broadcast({"type": "remote_status_updated", "status": st})
    return st


class RemotePairRequest(BaseModel):
    token: str
    client_id: str = ""


@app.post("/api/remote/pair")
async def api_remote_pair(request: Request, req: RemotePairRequest) -> JSONResponse:
    if not remote_access.is_enabled:
        raise HTTPException(403, "宿主机尚未开启远程访问")
    if not remote_access.verify_token(req.token):
        raise HTTPException(401, "配对令牌无效")
    raw_host = request.client.host if request.client else ""
    srv_scope = request.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    _, real_ip, is_https = remote_access.classify_request(
        client_host=raw_host,
        headers=request.headers,
        server_port=srv_port,
        url_scheme=request.url.scheme,
    )
    conn_mode, conn_label, conn_route, conn_ephem = remote_access.detect_connection_detail(
        real_ip=real_ip, headers=request.headers
    )
    req_cid = (req.client_id or request.headers.get("x-aether-client-id") or "").strip()
    sid = remote_access.create_session(
        client_ip=real_ip,
        user_agent=request.headers.get("user-agent", ""),
        existing_sid=request.cookies.get(REMOTE_COOKIE_NAME),
        client_id=req_cid,
        connection_mode=conn_mode,
        connection_label=conn_label,
        connection_route=conn_route,
        ephemeral_tunnel=conn_ephem,
    )
    await hub.broadcast({"type": "remote_status_updated", "status": remote_access.get_status()})
    resp = JSONResponse({"ok": True, "sid": sid})
    resp.set_cookie(
        REMOTE_COOKIE_NAME,
        sid,
        httponly=True,
        secure=is_https,
        samesite="lax",
        max_age=SESSION_TTL_SECONDS,
    )
    return resp


@app.get("/api/remote/download/android")
def api_remote_download_android() -> FileResponse:
    apk_path = FRONTEND_DIR / "Aether-Android.apk"
    if not apk_path.is_file():
        raise HTTPException(404, "当前版本未内嵌安卓客户端安装包，请更新至最新版或从 GitHub Releases 下载")
    apk_ver = get_embedded_android_apk_version(apk_path)
    ver_name = f"Aether-Android-v{apk_ver}.apk"
    return FileResponse(
        path=str(apk_path),
        media_type="application/vnd.android.package-archive",
        filename=ver_name,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )


@app.get("/api/remote/download/ios.mobileconfig")
def api_remote_download_ios(request: Request) -> Response:
    st = remote_access.get_status()
    host_hdr = (request.headers.get("host") or "").strip()
    if host_hdr and not host_hdr.startswith(("127.0.0.1", "localhost", "[::1]")):
        _, _, is_https = remote_access.classify_request(
            client_host=request.client.host if request.client else "127.0.0.1",
            headers=request.headers,
            url_scheme=request.url.scheme,
        )
        scheme = "https" if is_https else (request.url.scheme or "http")
        pair_url = f"{scheme}://{host_hdr}/p/{remote_access.token}"
    else:
        pub = (st.get("public_tunnel") or {}).get("pair_url") or ""
        pair_url = pub or st["pair_url"]
    icon_path = FRONTEND_DIR / "icon-192.png"
    icon_bytes = icon_path.read_bytes() if icon_path.is_file() else None
    xml_bytes = build_ios_mobileconfig(pair_url, label="星屿", icon_png=icon_bytes)
    return Response(
        content=xml_bytes,
        media_type="application/x-apple-aspen-config",
        headers={
            "Content-Disposition": 'attachment; filename="Aether-iOS.mobileconfig"',
            "Cache-Control": "no-store",
        },
    )


# ---------- Checkpoints, aether.yaml Workflow Scripts & Git/PR/CI Loop ----------

class CheckpointCreateRequest(BaseModel):
    label: str = "手动存档检查点"
    target: str = "main"


@app.get("/api/rooms/{room_id}/checkpoints")
def api_list_checkpoints(room_id: str, target: str | None = None) -> dict[str, Any]:
    return {"checkpoints": checkpoint_mgr.list_checkpoints(room_id, target=target)}


@app.post("/api/rooms/{room_id}/checkpoints")
async def api_create_checkpoint(room_id: str, req: CheckpointCreateRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    t = (req.target or "main").strip() or "main"
    if t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
    res = await asyncio.to_thread(
        checkpoint_mgr.create_checkpoint, room_id, cwd, label=req.label.strip() or "手动存档检查点", target=t, auto=False
    )
    if not res.get("ok"):
        raise HTTPException(400, res.get("error", "创建检查点失败"))
    return res


@app.post("/api/rooms/{room_id}/checkpoints/{cp_id}/restore")
async def api_restore_checkpoint(room_id: str, cp_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    res = await asyncio.to_thread(
        checkpoint_mgr.restore_checkpoint, room_id, cp_id, room["workspace_dir"]
    )
    if not res.get("ok"):
        raise HTTPException(400, res.get("error", "回滚失败"))
    div = store.add_message(
        room_id=room_id,
        sender="system",
        kind="divider",
        content=f"⏪ 已回滚工作区至检查点「{res['checkpoint'].get('label', cp_id)}」（回滚前已自动保留保护快照）",
    )
    await hub.broadcast({"type": "message_created", "message": div})
    return res


class WorkflowConfigRequest(BaseModel):
    setup: str = ""
    verify: str = ""
    verify_before_merge: bool = False
    copy_files: list[str] | None = None


@app.get("/api/rooms/{room_id}/workflow-config")
def api_get_workflow_config(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return ProjectWorkflowConfig.load_config(room["workspace_dir"])


@app.put("/api/rooms/{room_id}/workflow-config")
def api_save_workflow_config(room_id: str, req: WorkflowConfigRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return ProjectWorkflowConfig.save_config(
        room["workspace_dir"],
        setup=req.setup,
        verify=req.verify,
        verify_before_merge=req.verify_before_merge,
        copy_files=req.copy_files,
    )


class VerifyGateRequest(BaseModel):
    target: str = "main"


@app.post("/api/rooms/{room_id}/verify")
async def api_run_verify_gate(room_id: str, req: VerifyGateRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    t = (req.target or "main").strip() or "main"
    if t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
    return await asyncio.to_thread(ProjectWorkflowConfig.run_verify_gate, cwd, room["workspace_dir"])


@app.get("/api/rooms/{room_id}/git/ops")
async def api_git_ops_status(room_id: str, target: str = "main") -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    t = (target or "main").strip() or "main"
    if t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
    suggested = await asyncio.to_thread(GitHubOpsManager.suggest_commit_message, cwd)
    gh_info = await asyncio.to_thread(GitHubOpsManager.get_ci_and_pr_status, cwd)
    return {"suggested_commit": suggested, **gh_info}


class GitCommitRequest(BaseModel):
    message: str
    push: bool = False
    target: str = "main"


@app.post("/api/rooms/{room_id}/git/commit")
async def api_git_commit(room_id: str, req: GitCommitRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    t = (req.target or "main").strip() or "main"
    if t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
    res = await asyncio.to_thread(GitHubOpsManager.commit_and_push, cwd, req.message, push=req.push)
    if not res.get("ok"):
        raise HTTPException(400, res.get("error", "提交失败"))
    return res


class GitPrRequest(BaseModel):
    title: str
    body: str = ""
    draft: bool = True
    target: str = "main"


@app.post("/api/rooms/{room_id}/git/pr")
async def api_git_create_pr(room_id: str, req: GitPrRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    cwd = room["workspace_dir"]
    t = (req.target or "main").strip() or "main"
    if t != "main":
        wt_dir = worktree_mgr.worktree_dir_for(room_id, t)
        if wt_dir.is_dir():
            cwd = str(wt_dir)
    res = await asyncio.to_thread(GitHubOpsManager.create_draft_pr, cwd, req.title, req.body, draft=req.draft)
    if not res.get("ok"):
        raise HTTPException(400, res.get("error", "创建 PR 失败"))
    return res


class CiLogRequest(BaseModel):
    run_id: str


@app.post("/api/rooms/{room_id}/git/ci-log")
async def api_git_ci_log(room_id: str, req: CiLogRequest) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    res = await asyncio.to_thread(GitHubOpsManager.fetch_failed_ci_log, room["workspace_dir"], req.run_id)
    if not res.get("ok"):
        raise HTTPException(400, res.get("error", "拉取 CI 日志失败"))
    return res


# ---------- Task Notification Inbox, Cross-Engine /Slash Skills & Multi-Host Switcher ----------

@app.get("/api/notifications")
def api_list_notifications() -> dict[str, Any]:
    return inbox_mgr.list_inbox()


class NotifReadRequest(BaseModel):
    id: str | None = None
    room_id: str | None = None


@app.post("/api/notifications/read")
async def api_read_notifications(req: NotifReadRequest) -> dict[str, Any]:
    data = inbox_mgr.mark_read(notif_id=req.id, room_id=req.room_id)
    await hub.broadcast({"type": "room_statuses_updated", "room_statuses": data["room_statuses"]})
    return data


@app.delete("/api/notifications")
async def api_clear_notifications() -> dict[str, Any]:
    return inbox_mgr.clear_all()


@app.get("/api/skills")
def api_list_skills(room_id: str = "") -> dict[str, Any]:
    ws = ""
    if room_id:
        rm = store.get_room(room_id)
        if rm:
            ws = rm.get("workspace_dir", "")
    return {"skills": skills_mgr.list_skills(ws)}


class SkillSaveRequest(BaseModel):
    command: str
    title: str
    description: str = ""
    prompt: str
    scope: str = "global"
    room_id: str = ""


@app.post("/api/skills")
def api_save_skill(req: SkillSaveRequest) -> dict[str, Any]:
    ws = ""
    if req.room_id:
        rm = store.get_room(req.room_id)
        if rm:
            ws = rm.get("workspace_dir", "")
    try:
        sk = skills_mgr.save_skill(
            command=req.command,
            title=req.title,
            description=req.description,
            prompt=req.prompt,
            scope=req.scope,
            workspace_dir=ws,
        )
        return {"ok": True, "skill": sk, "skills": skills_mgr.list_skills(ws)}
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/skills/{scope}/{slug}")
def api_delete_skill(scope: str, slug: str, room_id: str = "") -> dict[str, Any]:
    ws = ""
    if room_id:
        rm = store.get_room(room_id)
        if rm:
            ws = rm.get("workspace_dir", "")
    ok = skills_mgr.delete_skill(slug, scope=scope, workspace_dir=ws)
    return {"ok": ok, "skills": skills_mgr.list_skills(ws)}


def _require_host_registry_access(request: Request) -> None:
    """Enforce zero-knowledge isolation when a remote visitor (PC A) accesses this host (PC B):
    unless PC B explicitly enabled `allow_remote_relay` locally, PC A gets 403 and can NEVER
    discover, probe, add, or cascade into PC B's saved hosts (e.g. PC C)."""
    if not _is_req_local(request) and not remote_access.allow_remote_relay:
        raise HTTPException(403, "主电脑未开启嵌套远程操控（级联）权限，禁止读取或操作其远端主机列表")


async def _notify_remote_host_unpair(host_url: str, client_id: str = "", user_agent: str = "") -> bool:
    """Best-effort notify a remote host's `/api/remote/unpair-self` when this PC deletes its saved pairing."""
    import re
    from urllib.parse import parse_qs, urlsplit
    import httpx
    from .platform_compat import get_system_proxy_url

    raw = (host_url or "").strip()
    if not raw:
        return False
    if not re.match(r"^https?://", raw, re.I):
        raw = "http://" + raw
    parsed = urlsplit(raw)
    if not parsed.netloc:
        return False
    origin = f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
    tok = ""
    if parsed.path.startswith("/p/"):
        tok = parsed.path[3:].strip("/").split("/")[0]
    if not tok:
        qs = parse_qs(parsed.query)
        tok = (qs.get("pair") or qs.get("token") or [""])[0]
    is_private = bool(
        re.match(r"^https?://(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.|localhost)", origin, re.I)
    )
    hdrs = {
        "serveo-skip-browser-warning": "true",
        "ngrok-skip-browser-warning": "true",
        "Bypass-Tunnel-Reminder": "true",
        "Content-Type": "application/json",
    }
    if tok:
        hdrs["Authorization"] = f"Bearer {tok}"
    if client_id:
        hdrs["X-Aether-Client-Id"] = client_id
    if user_agent:
        hdrs["User-Agent"] = user_agent
    proxy = None if is_private else get_system_proxy_url()
    for px in ([None, proxy] if proxy else [None]):
        kw: dict[str, Any] = {"timeout": 3.5, "follow_redirects": True, "trust_env": False}
        if px:
            kw["proxy"] = px
        try:
            async with httpx.AsyncClient(**kw) as cli:
                r = await cli.post(
                    f"{origin}/api/remote/unpair-self",
                    headers=hdrs,
                    json={"token": tok, "client_id": client_id},
                )
                if r.status_code == 200:
                    return True
        except Exception:
            continue
    return False


@app.get("/api/hosts")
def api_list_hosts(request: Request) -> dict[str, Any]:
    _require_host_registry_access(request)
    return {
        "hosts": hosts_mgr.list_hosts(),
        "relay_authorized": (not _is_req_local(request)) and remote_access.allow_remote_relay,
    }


class HostSaveRequest(BaseModel):
    id: str | None = None
    name: str
    url: str
    note: str = ""
    remote_host_id: str = ""


@app.post("/api/hosts")
def api_save_host(request: Request, req: HostSaveRequest) -> dict[str, Any]:
    _require_host_registry_access(request)
    try:
        rec = hosts_mgr.save_host(
            name=req.name,
            url=req.url,
            note=req.note,
            host_id=req.id,
            remote_host_id=req.remote_host_id,
        )
        return {"ok": True, "host": rec, "hosts": hosts_mgr.list_hosts()}
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.delete("/api/hosts/{host_id}")
async def api_delete_host(
    request: Request,
    host_id: str,
    notify_remote: bool = True,
    client_id: str = "",
) -> dict[str, Any]:
    _require_host_registry_access(request)
    target = next((h for h in hosts_mgr.list_hosts() if h.get("id") == host_id), None)
    ok = hosts_mgr.delete_host(host_id)
    notified = False
    if ok and notify_remote and target and target.get("url"):
        cid = (client_id or request.headers.get("x-aether-client-id") or "").strip()
        notified = await _notify_remote_host_unpair(
            str(target.get("url") or ""),
            client_id=cid,
            user_agent=request.headers.get("user-agent", ""),
        )
    return {"ok": ok, "notified_remote": notified, "hosts": hosts_mgr.list_hosts()}


class HostProbeRequest(BaseModel):
    url: str


@app.post("/api/hosts/probe")
async def api_probe_host(request: Request, req: HostProbeRequest) -> dict[str, Any]:
    _require_host_registry_access(request)
    return await hosts_mgr.probe_host(req.url)


@app.get("/api/fs/suggest")
def api_fs_suggest(room_id: str, q: str = "") -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        return {"items": []}
    root = Path(room["workspace_dir"])
    if not root.is_dir():
        return {"items": []}
    ql = q.lower().strip()
    items: list[dict[str, Any]] = []
    try:
        for entry in sorted(os.scandir(root), key=lambda e: (not e.is_dir(), e.name.lower())):
            if entry.name.startswith(".") and not ql.startswith("."):
                continue
            if ql and ql not in entry.name.lower():
                continue
            items.append(
                {
                    "name": entry.name,
                    "path": entry.path,
                    "is_dir": entry.is_dir(),
                }
            )
            if len(items) >= 20:
                break
    except OSError:
        pass
    return {"items": items}


# ---------- Voice Transcription & Live Neural TTS ----------

@app.post("/api/voice/transcribe")
async def api_voice_transcribe(file: UploadFile = File(...)) -> dict[str, Any]:
    raw = await file.read()
    try:
        text = await transcribe_audio(
            raw,
            filename=file.filename or "voice.wav",
            content_type=file.content_type or "audio/wav",
        )
        return {"text": text}
    except Exception as exc:
        raise HTTPException(502, str(exc))


class TtsRequest(BaseModel):
    text: str
    engine: str = "antigravity"
    voice: str | None = None


@app.get("/api/voice/config")
def api_voice_config() -> dict[str, Any]:
    return {
        "neural_voices": NEURAL_VOICES,
        "default_voices": DEFAULT_VOICE_BY_ENGINE,
        "realtime": get_public_realtime_status(store),
    }


class RealtimeConfigRequest(BaseModel):
    openai_key: str | None = None
    openai_ws_url: str | None = None
    openai_voice: str | None = None
    gemini_key: str | None = None
    gemini_model: str | None = None
    gemini_voice: str | None = None


@app.post("/api/voice/config")
def api_save_voice_config(req: RealtimeConfigRequest) -> dict[str, Any]:
    save_realtime_config(store, req.model_dump())
    return {"ok": True, "realtime": get_public_realtime_status(store)}


@app.post("/api/voice/tts")
async def api_voice_tts(req: TtsRequest) -> Response:
    try:
        audio = await synthesize_speech(req.text, engine=req.engine, voice=req.voice)
        return Response(content=audio, media_type="audio/mpeg")
    except Exception as exc:
        raise HTTPException(502, str(exc))


@app.websocket("/ws/live")
async def ws_native_live(ws: WebSocket) -> None:
    raw_host = ws.client.host if ws.client else "127.0.0.1"
    srv_scope = ws.scope.get("server")
    srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
    is_local, real_ip, _ = remote_access.classify_request(
        client_host=raw_host,
        headers=ws.headers,
        server_port=srv_port,
        url_scheme=ws.url.scheme,
    )
    if not remote_access.is_request_authorized(
        client_host=real_ip,
        cookie_sid=(
            ws.cookies.get(REMOTE_COOKIE_NAME)
            or ws.headers.get("x-aether-session")
            or ws.query_params.get("sid")
        ),
        auth_header=ws.headers.get("authorization"),
        query_token=ws.query_params.get("token"),
        is_trusted_local=is_local,
    ):
        await ws.close(code=4401)
        return
    await ws.accept()
    try:
        init_raw = await ws.receive_text()
        init_msg = json.loads(init_raw)
        targets = init_msg.get("targets") or ["codex", "antigravity"]
        voices = init_msg.get("voices") or {}
        await run_native_live_bridge(ws, store, targets, voices)
    except WebSocketDisconnect:
        pass
    except Exception:
        pass


# ---------- In-App Online Updater ----------

class UpdateConfigRequest(BaseModel):
    source: str | None = None
    mirror_mode: str | None = None
    custom_mirror: str | None = None
    github_token: str | None = None
    clear_token: bool = False
    auto_check: bool | None = None
    auto_download: bool | None = None
    check_now: bool = False


@app.get("/api/update/state")
def api_update_state() -> dict[str, Any]:
    return updater.get_state()


@app.post("/api/update/config")
async def api_update_config(req: UpdateConfigRequest) -> dict[str, Any]:
    updater.save_config(
        source=req.source,
        mirror_mode=req.mirror_mode,
        custom_mirror=req.custom_mirror,
        github_token=req.github_token,
        clear_token=req.clear_token,
        auto_check=req.auto_check,
        auto_download=req.auto_download,
    )
    if req.check_now:
        return await updater.check_for_updates(silent=False)
    return updater.get_state()


@app.post("/api/update/check")
async def api_update_check() -> dict[str, Any]:
    return await updater.check_for_updates(silent=False)


@app.post("/api/update/download")
async def api_update_download() -> dict[str, Any]:
    try:
        return await updater.start_download()
    except Exception as exc:
        raise HTTPException(400, str(exc))


@app.post("/api/update/cancel")
async def api_update_cancel() -> dict[str, Any]:
    return await updater.cancel_download()


@app.post("/api/update/install")
async def api_update_install() -> dict[str, Any]:
    try:
        # Cleanly stop any running public tunnel (Serveo SSH / ngrok / cloudflared) BEFORE update exit
        # so restarted Aether NEVER collides with an orphaned process holding the user's fixed domain!
        try:
            await asyncio.to_thread(remote_access.disable_public_tunnel)
        except Exception:
            pass
        return await updater.apply_update_and_restart()
    except Exception as exc:
        raise HTTPException(400, str(exc))


# ---------- Static Frontend ----------

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index(request: Request) -> HTMLResponse:
    q_sid = (request.query_params.get("sid") or "").strip()
    boot_sid = q_sid if (q_sid and remote_access.verify_session(q_sid)) else ""
    resp = HTMLResponse(
        content=_render_index_html(boot_sid=boot_sid),
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )
    if boot_sid:
        raw_host = request.client.host if request.client else "127.0.0.1"
        srv_scope = request.scope.get("server")
        srv_port = int(srv_scope[1]) if (srv_scope and len(srv_scope) > 1 and srv_scope[1]) else None
        _, _, is_https = remote_access.classify_request(
            client_host=raw_host,
            headers=request.headers,
            server_port=srv_port,
            url_scheme=request.url.scheme,
        )
        resp.set_cookie(
            REMOTE_COOKIE_NAME,
            boot_sid,
            httponly=True,
            secure=is_https,
            samesite="lax",
            max_age=SESSION_TTL_SECONDS,
        )
    return resp


# Register PureGZipMiddleware LAST so in Starlette's LIFO stack it runs OUTERMOST,
# compressing 100% of responses including `/p/<token>`, `/?pair=`, `/`, `/static/*`, and `/api/*`!
app.add_middleware(PureGZipMiddleware, minimum_size=500, compresslevel=6)
