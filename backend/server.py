"""FastAPI + WebSocket backend server for Dual-Agent Desktop Workspace."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, Response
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
from .store import Store
from .updater import AutoUpdater
from .version import APP_VERSION
from .voice import DEFAULT_VOICE_BY_ENGINE, NEURAL_VOICES, synthesize_speech, transcribe_audio

FRONTEND_DIR = get_frontend_dir()

app = FastAPI(title="Dual-Agent Desktop Workspace")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_static_cache(request: Request, call_next):
    resp = await call_next(request)
    p = request.url.path
    if p == "/" or p.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        resp.headers["Pragma"] = "no-cache"
    return resp

store = Store()
codex = CodexAdapter()
agy = AntigravityAdapter()
extra_engines = ExtraEngineManager(store)


class ConnectionHub:
    def __init__(self) -> None:
        self._sockets: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        async with self._lock:
            self._sockets.add(ws)

    async def disconnect(self, ws: WebSocket) -> None:
        async with self._lock:
            self._sockets.discard(ws)

    async def broadcast(self, event: dict[str, Any]) -> None:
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


hub = ConnectionHub()
extra_engines.set_event_broadcast(hub.broadcast)
account_pool = AccountPoolManager(store, agy, codex, hub.broadcast, extra=extra_engines)
coordinator = Coordinator(
    store, codex, agy, hub.broadcast, extra=extra_engines, account_pool=account_pool
)
updater = AutoUpdater(store, hub.broadcast)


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


_warmup_agy_task: asyncio.Task[None] | None = None
_warmup_agy_booting: bool = False
_warmup_agy_done_evt: asyncio.Event | None = None
_bg_pool_refresh_task: asyncio.Task[None] | None = None


@app.on_event("startup")
async def on_startup() -> None:
    global _warmup_agy_task, _warmup_agy_booting, _warmup_agy_done_evt
    # Warm up native runtimes in background so UI loads instantaneously
    _warmup_agy_booting = True
    _warmup_agy_done_evt = asyncio.Event()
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


async def _warmup_rest() -> None:
    try:
        await codex.ensure_started()
    except Exception:
        pass
    other_engines = [eng for eng in SUPPORTED_ENGINES if eng != "antigravity"]
    await asyncio.gather(
        *(account_pool.refresh_all_profiles(eng) for eng in other_engines),
        return_exceptions=True,
    )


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
    await asyncio.gather(
        codex.stop(),
        agy.stop(),
        account_pool.wsl_mgr.shutdown(),
        return_exceptions=True,
    )


# ---------- WebSocket ----------

@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket) -> None:
    await hub.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        await hub.disconnect(ws)
    except Exception:
        await hub.disconnect(ws)


# ---------- Engine Status & Native Auth ----------

@app.get("/api/engines/status")
async def engines_status(refresh: bool = False) -> dict[str, Any]:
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

    pool_task = _trigger_bg_pool_refresh() if refresh else None
    c_stat, a_stat, extras = await asyncio.gather(
        codex.get_status(),
        _get_agy(),
        extra_engines.get_all_statuses_async(force_refresh=refresh),
    )
    if pool_task is not None and not pool_task.done():
        try:
            await asyncio.wait_for(asyncio.shield(pool_task), timeout=4.0)
        except Exception:
            pass
    return {
        "codex": c_stat,
        "antigravity": a_stat,
        **extras,
        "account_pools": account_pool.get_all_pools_view(),
        "cli_installers": cli_installer.get_all_states(),
        "pending_approvals": coordinator.list_pending_approvals(),
    }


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
    room = store.create_room(
        title=req.title.strip() or "新对话",
        kind=kind,
        members=valid_members,
        relay_order=req.relay_order,
        workspace_dir=req.workspace_dir.strip(),
        collab_mode=req.collab_mode,
        thought_share=req.thought_share,
    )
    await hub.broadcast({"type": "rooms_updated"})
    return {"room": room}


@app.delete("/api/rooms/{room_id}")
async def api_delete_room(room_id: str) -> dict[str, Any]:
    await coordinator.stop_room(room_id)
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
def api_list_messages(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return {
        "room": room,
        "messages": store.list_messages(room_id),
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


@app.get("/api/fs/preview")
def api_fs_preview(path: str) -> FileResponse:
    p = Path(path).expanduser().resolve()
    if not p.is_file():
        raise HTTPException(404, "File not found")
    return FileResponse(str(p))


@app.get("/api/rooms/{room_id}/git")
def api_room_git(room_id: str) -> dict[str, Any]:
    room = store.get_room(room_id)
    if not room:
        raise HTTPException(404, "Room not found")
    return coordinator.get_workspace_git_diff(room["workspace_dir"])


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
        return await updater.apply_update_and_restart()
    except Exception as exc:
        raise HTTPException(400, str(exc))


# ---------- Static Frontend ----------

app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def serve_index() -> HTMLResponse:
    html = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
    html = html.replace("/static/styles.css", f"/static/styles.css?v={APP_VERSION}")
    html = html.replace("/static/app.js", f"/static/app.js?v={APP_VERSION}")
    return HTMLResponse(
        content=html,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )
