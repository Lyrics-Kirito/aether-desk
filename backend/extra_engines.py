"""Pluggable adapters for Claude Code, Muse (Meta Muse Code / Muse Spark), DeepSeek Harness, and 豆包 (Doubao).

Each engine supports:
1. Native CLI / Official OAuth web login entry (e.g. `claude login`, `muse` browser login, DeepSeek/Volcengine portals)
2. Official API Key login
3. Compatible proxy gateway login (e.g. Sub2API / OneAPI / custom Base URL + API Key)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import webbrowser
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .attachments import format_attachments_for_prompt
from .codex_adapter import _get_windows_proxy_env
from .store import Store

EXTRA_SPECS: dict[str, dict[str, Any]] = {
    "claude": {
        "name": "Claude Code",
        "protocol": "anthropic",  # 'anthropic' | 'openai' | 'cli'
        "supports_native_oauth": True,
        "account_label": "Claude 官方账号",
        "official_url": "https://claude.ai/login",
        "default_base_url": "https://api.anthropic.com",
        "cli_candidates": ["claude", "claude.exe", "claude.cmd"],
        "install_cmd": "irm https://claude.ai/install.ps1 | iex",
        "install_hint": "支持 Claude 官方账号 OAuth 登录（Pro / Max 订阅直连，自动识别本机已登录态）、Anthropic API Key 或 Sub2API 兼容网关",
        "default_model": "claude-sonnet-5-5",
        "cli_default_model": "sonnet",
        "default_effort": "high",
        "efforts": [
            {"value": "low", "label": "Low"},
            {"value": "medium", "label": "Medium"},
            {"value": "high", "label": "High"},
            {"value": "xhigh", "label": "XHigh"},
            {"value": "max", "label": "Max"},
        ],
        "cli_models": [
            {"id": "sonnet", "name": "Claude Sonnet (CLI 最新)"},
            {"id": "opus", "name": "Claude Opus (CLI 最新)"},
            {"id": "fable", "name": "Claude Fable (CLI 最新)"},
            {"id": "haiku", "name": "Claude Haiku (CLI 最新)"},
            {"id": "claude-opus-5-5", "name": "Claude Opus 5.5"},
            {"id": "claude-fable-5-2", "name": "Claude Fable 5.2"},
            {"id": "claude-sonnet-5-5", "name": "Claude Sonnet 5.5"},
            {"id": "claude-haiku-5-5", "name": "Claude Haiku 5.5"},
        ],
        "models": [
            {"id": "claude-opus-5-5", "name": "Claude Opus 5.5"},
            {"id": "claude-fable-5-2", "name": "Claude Fable 5.2"},
            {"id": "claude-sonnet-5-5", "name": "Claude Sonnet 5.5"},
            {"id": "claude-haiku-5-5", "name": "Claude Haiku 5.5"},
        ],
    },
    "muse": {
        "name": "Muse",
        "protocol": "openai",
        "supports_native_oauth": True,
        "account_label": "Meta 官方账号",
        "official_url": "https://dev.meta.ai/",
        "default_base_url": "https://api.meta.ai/v1",
        "cli_candidates": ["muse", "muse.exe", "muse.cmd"],
        "install_cmd": "irm https://dev.meta.ai/install.ps1 | iex",
        "install_hint": "对接 Meta 开发者端 Muse Code CLI（需开发者端订阅，与消费端 Muse 免费版额度不互通）、Meta Model API Key 或 Sub2API 兼容网关",
        "default_model": "muse-spark-1.3",
        "default_effort": "high",
        "efforts": [
            {"value": "minimal", "label": "Minimal"},
            {"value": "low", "label": "Low"},
            {"value": "medium", "label": "Medium"},
            {"value": "high", "label": "High"},
            {"value": "xhigh", "label": "XHigh"},
            {"value": "max", "label": "Max"},
        ],
        "models": [
            {"id": "muse-wonder-full-1.0", "name": "Muse Wonder Full 1.0"},
            {"id": "muse-wonder-1.0", "name": "Muse Wonder 1.0"},
            {"id": "muse-spark-1.3", "name": "Muse Spark 1.3"},
            {"id": "muse-spark-1.3-contributor", "name": "Muse Spark 1.3 Contributor"},
            {"id": "muse-spark-1.2", "name": "Muse Spark 1.2"},
            {"id": "muse-ember-1.1", "name": "Muse Ember 1.1"},
        ],
    },
    "deepseek": {
        "name": "DeepSeek Harness",
        "protocol": "openai",
        "supports_native_oauth": False,
        "account_label": "",
        "official_url": "https://platform.deepseek.com/api_keys",
        "default_base_url": "https://api.deepseek.com/v1",
        "cli_candidates": ["deepseek", "deepseek-harness", "ds-harness"],
        "install_hint": "DeepSeek 官方暂未开放第三方桌面端账号 OAuth 登录协议，请使用官方 API Key 或 Sub2API 等兼容中转网关接入",
        "default_model": "deepseek-v4-pro",
        "models": [
            {"id": "deepseek-v4-pro", "name": "DeepSeek V4 Pro"},
            {"id": "deepseek-flash", "name": "DeepSeek V4.1 Flash"},
            {"id": "deepseek-reasoner", "name": "DeepSeek Reasoner (官方别名)"},
            {"id": "deepseek-chat", "name": "DeepSeek Chat (官方别名)"},
        ],
    },
    "doubao": {
        "name": "豆包 (Doubao)",
        "protocol": "openai",
        "supports_native_oauth": False,
        "account_label": "",
        "official_url": "https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
        "default_base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "cli_candidates": ["doubao", "ark"],
        "install_hint": "豆包桌面端暂未开放第三方账号 OAuth 登录协议，请使用火山方舟 API Key（可填推理接入点 ep-...）或 Sub2API 兼容网关接入",
        "default_model": "doubao-seed-2.1-pro",
        "models": [
            {"id": "doubao-seed-2.1-pro", "name": "Doubao Seed 2.1 Pro"},
            {"id": "doubao-seed-2.1-turbo", "name": "Doubao Seed 2.1 Turbo"},
            {"id": "doubao-seed-2.1-lite", "name": "Doubao Seed 2.1 Lite"},
            {"id": "doubao-seed-2.0-pro", "name": "Doubao Seed 2.0 Pro"},
            {"id": "doubao-seed-2.0-lite", "name": "Doubao Seed 2.0 Lite"},
        ],
    },
}

LEGACY_PRESET_MODELS: dict[str, set[str]] = {
    "deepseek": {"deepseek-reasoner", "deepseek-chat"},
    "claude": {"claude-sonnet-4-6", "claude-opus-4-6", "claude-haiku-4-5", "sonnet", "opus", "haiku", "fable"},
    "doubao": {"doubao-seed-1-6-thinking", "doubao-seed-1-6", "doubao-1-5-thinking-pro", "doubao-1-5-pro-32k"},
    "muse": set(),
}
NON_CHAT_MODEL_RE = re.compile(
    r"(?:^|/|-|_)(?:embed|embedding|whisper|tts|dall-e|moderation|rerank|bge|text-embedding|omni-moderation|audio|transcribe)",
    re.IGNORECASE,
)


def _ver_sort_key(path: Path) -> tuple[int, ...]:
    nums = [int(x) for x in re.findall(r"\d+", path.parent.name)]
    return tuple(nums) if nums else (0,)


def _has_muse_store_app() -> bool:
    """Detect whether the isolated Microsoft Store Meta Muse desktop app is installed."""
    local_app = os.environ.get("LOCALAPPDATA", "")
    if not local_app:
        return False
    p = Path(local_app)
    return (p / "Microsoft" / "WindowsApps" / "MuseChromeHost.exe").exists() or (
        p / "Packages" / "Facebook.Muse_8xx8rvfyw5nnt"
    ).is_dir()


def _find_cli(candidates: list[str], custom_path: str = "", engine: str = "") -> str | None:
    if custom_path and Path(custom_path).is_file():
        return custom_path

    appdata = os.environ.get("APPDATA", "")
    local_app = os.environ.get("LOCALAPPDATA", "")
    home = Path.home()

    # For Muse, prefer the direct native binary (`muse-bin-*.exe`) over `muse.cmd`
    # so every turn and usage probe skips an extra PowerShell wrapper hop!
    if engine == "muse" or "muse.cmd" in candidates:
        muse_bins: list[Path] = []
        if local_app:
            la = Path(local_app)
            for mdir in (la / "Programs" / "muse", la / "muse", la / "muse" / "bin", la / "Muse" / "bin"):
                if mdir.is_dir():
                    for p in mdir.glob("muse-bin-*.exe"):
                        if p.is_file():
                            muse_bins.append(p)
        if muse_bins:
            muse_bins.sort(key=lambda p: p.stat().st_mtime, reverse=True)
            return str(muse_bins[0])

    for c in candidates:
        found = shutil.which(c)
        if found:
            return found

    # Engine-specific official Windows versioned installer paths (e.g. Claude-3p/claude-code/<ver>/claude.exe)
    if engine == "claude" or "claude.exe" in candidates:
        versioned_hits: list[Path] = []
        if local_app:
            la = Path(local_app)
            for root in (la / "Claude-3p" / "claude-code", la / "AnthropicClaude", la / "Claude", la / "Programs" / "claude-code"):
                if root.is_dir():
                    for p in root.rglob("claude.exe"):
                        if p.is_file():
                            versioned_hits.append(p)
        for root in (home / ".claude" / "local", home / ".local" / "bin"):
            if root.is_dir():
                for c in ("claude.exe", "claude.cmd", "claude"):
                    p = root / c
                    if p.is_file():
                        versioned_hits.append(p)
        if versioned_hits:
            versioned_hits.sort(key=_ver_sort_key, reverse=True)
            return str(versioned_hits[0])

    # Check common Windows CLI install locations (npm global, ~/.local/bin, ~/.muse/bin, LocalAppData)
    extra_dirs: list[Path] = []
    if appdata:
        extra_dirs.append(Path(appdata) / "npm")
    if local_app:
        la = Path(local_app)
        extra_dirs.extend([
            la / "muse" / "bin",
            la / "muse",
            la / "Muse" / "bin",
            la / "Programs" / "muse",
            la / "Programs" / "muse" / "bin",
        ])
    extra_dirs.extend([home / ".muse" / "bin", home / ".muse", home / ".local" / "bin", home / ".cargo" / "bin"])
    for d in extra_dirs:
        if not d.is_dir():
            continue
        for c in candidates:
            p = d / c
            if p.is_file():
                return str(p)
    return None


class ExtraEngineManager:
    """Manages configuration, native OAuth auto-detection, and streaming turns for Claude / Muse / DeepSeek / Doubao."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self._active_tasks: dict[str, asyncio.Task[Any]] = {}
        self._native_auth_cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._probe_tasks: dict[str, asyncio.Task[Any]] = {}
        self._remote_models_cache: dict[str, tuple[float, str, list[dict[str, str]]]] = {}
        self._models_probe_tasks: dict[str, asyncio.Task[Any]] = {}
        self._main_loop: asyncio.AbstractEventLoop | None = None
        self._event_broadcast: Callable[[dict[str, Any]], Awaitable[None]] | None = None
        self._profile_ids: dict[str, str] = {}
        self._profile_envs: dict[str, dict[str, str]] = {}

    def configure_profile(
        self, engine: str, profile_id: str, env_overrides: dict[str, str] | None = None
    ) -> None:
        """Bind an isolated per-profile environment (e.g. CLAUDE_CONFIG_DIR or XDG_CONFIG_HOME/MUSE_AUTH_PATH)."""
        self._profile_ids[engine] = profile_id or "default"
        self._profile_envs[engine] = dict(env_overrides or {})
        self._native_auth_cache.pop(engine, None)

    def _build_cli_env(self, engine: str) -> dict[str, str]:
        env = _get_windows_proxy_env()
        ov = self._profile_envs.get(engine)
        if ov:
            env.update(ov)
        return env

    def set_event_broadcast(
        self, cb: Callable[[dict[str, Any]], Awaitable[None]]
    ) -> None:
        self._event_broadcast = cb

    def _cfg_key(self, engine: str) -> str:
        return f"engine_cfg_{engine}"

    def get_config(self, engine: str) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        saved = self.store.get_setting(self._cfg_key(engine), {}) or {}
        return {
            "auth_mode": saved.get("auth_mode") or "unconfigured",  # 'unconfigured' | 'cli' | 'api_key' | 'gateway'
            "protocol": saved.get("protocol") or spec["protocol"],
            "base_url": saved.get("base_url") or spec["default_base_url"],
            "api_key": saved.get("api_key") or "",
            "model": saved.get("model") or spec["default_model"],
            "effort": saved.get("effort") or spec.get("default_effort") or "medium",
            "custom_models": saved.get("custom_models") or [],
            "cli_path": saved.get("cli_path") or "",
            "native_detached": bool(saved.get("native_detached", False)),
            "last_native_logged_in": bool(saved.get("last_native_logged_in", False)),
            "last_native_method": str(saved.get("last_native_method") or ""),
            "discovered_models": list(saved.get("discovered_models") or []),
            "discovered_key": str(saved.get("discovered_key") or ""),
        }

    def save_config(self, engine: str, updates: dict[str, Any]) -> dict[str, Any]:
        cfg = self.get_config(engine)
        endpoint_changed = False
        for k in (
            "auth_mode",
            "protocol",
            "base_url",
            "api_key",
            "model",
            "effort",
            "custom_models",
            "cli_path",
            "native_detached",
            "last_native_logged_in",
            "last_native_method",
            "discovered_models",
            "discovered_key",
        ):
            if k in updates and updates[k] is not None:
                if k in ("auth_mode", "protocol", "base_url", "api_key") and cfg.get(k) != updates[k]:
                    endpoint_changed = True
                cfg[k] = updates[k]
        if endpoint_changed:
            self._remote_models_cache.pop(engine, None)
        self.store.set_setting(self._cfg_key(engine), cfg)
        return cfg

    def clear_auth(self, engine: str) -> None:
        cfg = self.get_config(engine)
        cfg["auth_mode"] = "unconfigured"
        cfg["api_key"] = ""
        cfg["native_detached"] = True
        cfg["discovered_models"] = []
        cfg["discovered_key"] = ""
        self.store.set_setting(self._cfg_key(engine), cfg)
        self._native_auth_cache.pop(engine, None)
        self._remote_models_cache.pop(engine, None)

    def _probe_native_auth_sync(
        self,
        engine: str,
        cli_exe: str | None,
        *,
        env: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Fast non-secret local check for official CLI OAuth sign-in state (Claude / Muse)."""
        if not cli_exe:
            return {"logged_in": False, "method": ""}
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        run_env = env if env is not None else self._build_cli_env(engine)
        if engine == "claude":
            try:
                res = subprocess.run(
                    [cli_exe, "auth", "status"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=25.0,
                    env=run_env,
                    creationflags=creationflags,
                )
                raw = (res.stdout or "").strip()
                if raw:
                    lbrace = raw.find("{")
                    rbrace = raw.rfind("}")
                    if lbrace >= 0 and rbrace > lbrace:
                        data = json.loads(raw[lbrace : rbrace + 1])
                        if isinstance(data, dict) and data.get("loggedIn"):
                            return {
                                "logged_in": True,
                                "method": str(data.get("authMethod") or "oauth"),
                                "email": str(data.get("email") or data.get("accountEmail") or ""),
                                "plan": str(data.get("subscriptionType") or data.get("plan") or ""),
                            }
            except Exception:
                pass
            return {"logged_in": False, "method": ""}
        if engine == "muse":
            custom_auth = run_env.get("MUSE_AUTH_PATH", "").strip()
            is_isolated = bool(custom_auth or run_env.get("XDG_CONFIG_HOME"))
            if is_isolated:
                if custom_auth and not Path(custom_auth).is_file():
                    return {"logged_in": False, "method": ""}
            else:
                if os.environ.get("META_API_KEY") or os.environ.get("MODEL_API_KEY"):
                    return {"logged_in": True, "method": "env_key"}
            try:
                res = subprocess.run(
                    [cli_exe, "usage"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=10.0,
                    env=run_env,
                    creationflags=creationflags,
                )
                out = f"{res.stdout or ''}\n{res.stderr or ''}".strip()
                low = out.lower()
                if res.returncode == 0 and "not logged in" not in low and "run muse login" not in low:
                    return {"logged_in": True, "method": "meta_oauth", "usage_text": out}
            except Exception:
                pass
            if not is_isolated:
                home = Path.home()
                appdata = os.environ.get("APPDATA", "")
                local_app = os.environ.get("LOCALAPPDATA", "")
                candidate_roots = [home / ".muse", home / ".config" / "muse"]
                if appdata:
                    candidate_roots.append(Path(appdata) / "muse")
                if local_app:
                    candidate_roots.append(Path(local_app) / "muse")
                for root in candidate_roots:
                    if not root.is_dir():
                        continue
                    for fname in ("auth.json", "credentials.json", "session.json", "token.json", "oauth.json"):
                        f = root / fname
                        if f.is_file() and f.stat().st_size > 8:
                            return {"logged_in": True, "method": "meta_oauth"}
            return {"logged_in": False, "method": ""}
        return {"logged_in": False, "method": ""}

    def _get_native_auth_cached(
        self, engine: str, cli_exe: str | None, force_refresh: bool = False
    ) -> dict[str, Any]:
        if engine not in ("claude", "muse") or not cli_exe:
            return {"logged_in": False, "method": ""}
        now = time.monotonic()
        cached = self._native_auth_cache.get(engine)
        if cached and not force_refresh and (now - cached[0]) < 120.0:
            return cached[1]
        if not force_refresh:
            # Zero-blocking fast path: return last persisted native state in <1ms
            # and refresh the real CLI auth status asynchronously in the background!
            cfg = self.get_config(engine)
            self._schedule_bg_probe(engine, cli_exe)
            return {
                "logged_in": bool(cfg.get("last_native_logged_in")),
                "method": str(cfg.get("last_native_method") or ""),
            }
        info = self._probe_native_auth_sync(engine, cli_exe)
        self._native_auth_cache[engine] = (now, info)
        self.save_config(
            engine,
            {
                "last_native_logged_in": bool(info.get("logged_in")),
                "last_native_method": str(info.get("method") or ""),
            },
        )
        return info

    def _resolve_event_loop(self) -> asyncio.AbstractEventLoop | None:
        try:
            return asyncio.get_running_loop()
        except RuntimeError:
            loop = self._main_loop
            if loop is not None and not loop.is_closed():
                return loop
            return None

    def _schedule_bg_probe(self, engine: str, cli_exe: str) -> None:
        loop = self._resolve_event_loop()
        if loop is None:
            return

        async def _run() -> None:
            info = await asyncio.to_thread(self._probe_native_auth_sync, engine, cli_exe)
            self._native_auth_cache[engine] = (time.monotonic(), info)
            cfg = self.get_config(engine)
            prev_li = bool(cfg.get("last_native_logged_in"))
            new_li = bool(info.get("logged_in"))
            updates: dict[str, Any] = {
                "last_native_logged_in": new_li,
                "last_native_method": str(info.get("method") or ""),
            }
            if (
                new_li
                and cfg.get("auth_mode") == "unconfigured"
                and not cfg.get("native_detached")
            ):
                updates["auth_mode"] = "cli"
                updates["cli_path"] = cli_exe
            self.save_config(engine, updates)
            if (new_li != prev_li or "auth_mode" in updates) and self._event_broadcast:
                await self._event_broadcast({"type": "engine_auth_updated", "engine": engine, "force": False})

        def _spawn() -> None:
            existing = self._probe_tasks.get(engine)
            if existing and not existing.done():
                return
            self._probe_tasks[engine] = loop.create_task(_run())

        loop.call_soon_threadsafe(_spawn)

    @staticmethod
    def _endpoint_cache_key(cfg: dict[str, Any]) -> str:
        mode = str(cfg.get("auth_mode") or "")
        base = str(cfg.get("base_url") or "").strip().rstrip("/")
        proto = str(cfg.get("protocol") or "openai").strip().lower()
        key = str(cfg.get("api_key") or "").strip()
        kh = hashlib.sha256(key.encode("utf-8")).hexdigest()[:8] if key else ""
        return f"{mode}|{base}|{proto}|{kh}"

    @staticmethod
    def _pick_preferred_model(engine: str, models: list[dict[str, str]]) -> str:
        if not models:
            return EXTRA_SPECS[engine]["default_model"]
        ids = [m["id"] for m in models if m.get("id")]
        preferred: dict[str, tuple[str, ...]] = {
            "deepseek": ("deepseek-v4-pro", "deepseek-v4", "deepseek-flash", "deepseek-reasoner"),
            "claude": ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2", "claude-sonnet"),
            "doubao": ("doubao-seed-2.1-pro", "doubao-seed-2.0-pro", "doubao-seed"),
            "muse": ("muse-spark-1.3", "muse-wonder-1.0", "muse-spark"),
        }
        for want in preferred.get(engine, ()):
            for mid in ids:
                if mid == want or mid.startswith(want):
                    return mid
        return ids[0]

    def _fetch_remote_models_sync(
        self, engine: str, cfg: dict[str, Any], *, timeout: float = 8.0
    ) -> list[dict[str, str]] | None:
        """Query live `/models` endpoint for OpenAI-compatible (DeepSeek / Ark / Meta / Sub2API) or Anthropic APIs."""
        api_key = (cfg.get("api_key") or "").strip()
        base = (cfg.get("base_url") or "").strip().rstrip("/")
        proto = str(cfg.get("protocol") or EXTRA_SPECS[engine]["protocol"]).strip().lower()
        if not api_key or not base:
            return None
        for suf in ("/chat/completions", "/messages"):
            if base.endswith(suf):
                base = base[: -len(suf)]
                break
        if proto == "anthropic":
            urls = [f"{base}/models" if base.endswith("/v1") else f"{base}/v1/models"]
            headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01"}
        else:
            if base.endswith(("/v1", "/v2", "/v3", "/v4")):
                urls = [f"{base}/models"]
                if "api.deepseek.com" in base.lower():
                    urls.append(f"{base.rsplit('/', 1)[0]}/models")
            else:
                urls = [f"{base}/models", f"{base}/v1/models"]
            headers = {"Authorization": f"Bearer {api_key}"}

        verify_ssl = not self._is_ip_or_local(base)
        trust_env = not self._is_domestic_url(base)
        raw_items: list[Any] | None = None
        try:
            with httpx.Client(timeout=timeout, verify=verify_ssl, trust_env=trust_env) as client:
                for u in urls:
                    try:
                        resp = client.get(u, headers=headers)
                        if resp.status_code == 200:
                            payload = resp.json()
                            if isinstance(payload, dict):
                                arr = payload.get("data")
                                if not isinstance(arr, list):
                                    arr = payload.get("models")
                                if isinstance(arr, list):
                                    raw_items = arr
                                    break
                            elif isinstance(payload, list):
                                raw_items = payload
                                break
                    except Exception:
                        continue
        except Exception:
            return None

        if not raw_items:
            return None

        parsed: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in raw_items:
            if isinstance(item, str):
                mid, disp = item.strip(), ""
            elif isinstance(item, dict):
                mid = str(item.get("id") or item.get("model") or "").strip()
                disp = str(item.get("display_name") or item.get("name") or "").strip()
            else:
                continue
            if not mid or mid in seen:
                continue
            seen.add(mid)
            label = disp if disp else mid
            parsed.append({"id": mid, "name": label})

        if len(parsed) > 5:
            chat_only = [m for m in parsed if not NON_CHAT_MODEL_RE.search(m["id"])]
            if chat_only:
                parsed = chat_only

        # Prioritize flagship / latest models cleanly at the top for DeepSeek / Claude / Doubao
        if engine == "deepseek":
            rank = {"deepseek-v4-pro": 0, "deepseek-flash": 1, "deepseek-reasoner": 2, "deepseek-chat": 3}
            parsed.sort(key=lambda m: (rank.get(m["id"], 10), m["id"]))
        return parsed or None

    def _apply_discovered_models(
        self, engine: str, cfg: dict[str, Any], cache_key: str, models: list[dict[str, str]]
    ) -> bool:
        prev_models = cfg.get("discovered_models") or []
        prev_key = cfg.get("discovered_key") or ""
        cur_model = (cfg.get("model") or "").strip()
        live_ids = {m["id"] for m in models}
        updates: dict[str, Any] = {
            "discovered_models": models,
            "discovered_key": cache_key,
        }
        # Auto-upgrade obsolete hardcoded defaults (e.g. old deepseek-reasoner/R1 -> live deepseek-v4-pro)
        # when the live /models endpoint does not include that legacy default!
        if cur_model not in live_ids and cur_model in LEGACY_PRESET_MODELS.get(engine, set()):
            updates["model"] = self._pick_preferred_model(engine, models)
        changed = (prev_models != models) or (prev_key != cache_key) or ("model" in updates)
        if changed:
            self.save_config(engine, updates)
        return changed

    def _get_remote_models_cached(
        self, engine: str, cfg: dict[str, Any], force_refresh: bool = False
    ) -> list[dict[str, str]]:
        if cfg.get("auth_mode") not in ("api_key", "gateway") or not (cfg.get("api_key") or "").strip():
            return []
        ck = self._endpoint_cache_key(cfg)
        now = time.monotonic()
        cached = self._remote_models_cache.get(engine)
        if cached and not force_refresh and cached[1] == ck and (now - cached[0]) < 300.0:
            return cached[2]

        if not force_refresh:
            # Zero-blocking fast path: return persisted discovered_models if endpoint matches,
            # and refresh asynchronously in background so model dropdowns always stay live!
            persisted = cfg.get("discovered_models") or []
            persisted_ok = isinstance(persisted, list) and bool(persisted) and cfg.get("discovered_key") == ck
            self._schedule_bg_models_probe(engine, dict(cfg), ck)
            return list(persisted) if persisted_ok else []

        live = self._fetch_remote_models_sync(engine, cfg)
        if live:
            self._remote_models_cache[engine] = (now, ck, live)
            self._apply_discovered_models(engine, cfg, ck, live)
            return live
        if cfg.get("discovered_key") == ck and isinstance(cfg.get("discovered_models"), list):
            return list(cfg["discovered_models"])
        return []

    def _schedule_bg_models_probe(self, engine: str, cfg: dict[str, Any], cache_key: str) -> None:
        loop = self._resolve_event_loop()
        if loop is None:
            return

        async def _run() -> None:
            live = await asyncio.to_thread(self._fetch_remote_models_sync, engine, cfg)
            if not live:
                return
            latest_cfg = self.get_config(engine)
            if self._endpoint_cache_key(latest_cfg) != cache_key:
                return
            self._remote_models_cache[engine] = (time.monotonic(), cache_key, live)
            changed = self._apply_discovered_models(engine, latest_cfg, cache_key, live)
            if changed and self._event_broadcast:
                await self._event_broadcast({"type": "engine_auth_updated", "engine": engine, "force": False})

        def _spawn() -> None:
            existing = self._models_probe_tasks.get(engine)
            if existing and not existing.done():
                return
            self._models_probe_tasks[engine] = loop.create_task(_run())

        loop.call_soon_threadsafe(_spawn)

    async def refresh_remote_models_async(self, engine: str) -> list[dict[str, str]]:
        cfg = self.get_config(engine)
        if cfg.get("auth_mode") not in ("api_key", "gateway") or not (cfg.get("api_key") or "").strip():
            return []
        ck = self._endpoint_cache_key(cfg)
        live = await asyncio.to_thread(self._fetch_remote_models_sync, engine, cfg)
        if live:
            self._remote_models_cache[engine] = (time.monotonic(), ck, live)
            self._apply_discovered_models(engine, cfg, ck, live)
            return live
        return []

    async def get_all_statuses_async(self, force_refresh: bool = False) -> dict[str, dict[str, Any]]:
        """Probe native CLI auth and remote `/models` concurrently in worker threads so startup never blocks."""
        self._main_loop = asyncio.get_running_loop()
        async def _one(eng: str) -> tuple[str, dict[str, Any]]:
            return eng, await asyncio.to_thread(self.get_status, eng, force_refresh)

        pairs = await asyncio.gather(*(_one(e) for e in EXTRA_SPECS))
        return dict(pairs)

    def get_status(self, engine: str, force_refresh: bool = False) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        cfg = self.get_config(engine)
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""), engine=engine)
        has_key = bool(cfg.get("api_key", "").strip())
        auth_mode = cfg.get("auth_mode", "unconfigured")
        if auth_mode == "cli" and not cli_exe:
            auth_mode = "unconfigured"

        native_info = self._get_native_auth_cached(engine, cli_exe, force_refresh=force_refresh)
        native_logged_in = bool(native_info.get("logged_in"))

        # Auto-recognize already signed-in local official CLI accounts (just like Antigravity & Codex!)
        if (
            auth_mode == "unconfigured"
            and native_logged_in
            and cli_exe
            and not cfg.get("native_detached")
        ):
            auth_mode = "cli"
            self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe, "native_detached": False})

        ready = (auth_mode in ("api_key", "gateway") and has_key) or (auth_mode == "cli" and bool(cli_exe))
        # Dynamically sync live models from API / Gateway `/models` (just like Codex & Antigravity!),
        # or use CLI rolling latest aliases for Claude Code CLI!
        discovered = (
            self._get_remote_models_cached(engine, cfg, force_refresh=force_refresh)
            if auth_mode in ("api_key", "gateway") and has_key
            else []
        )
        # Re-read cfg in case _get_remote_models_cached auto-upgraded a stale legacy default model
        cfg = self.get_config(engine)

        if auth_mode == "cli" and engine == "claude":
            if cfg.get("model") in ("claude-sonnet-4-6", "claude-opus-4-6", "claude-haiku-4-5"):
                cfg = self.save_config(engine, {"model": spec.get("cli_default_model") or "sonnet"})
            models = list(spec.get("cli_models") or spec["models"])
        elif discovered:
            models = list(discovered)
        else:
            models = list(spec["models"])

        seen = {m["id"] for m in models}
        for cm in cfg.get("custom_models") or []:
            cid = str(cm).strip()
            if cid and cid not in seen:
                seen.add(cid)
                models.insert(0, {"id": cid, "name": cid})
        if cfg.get("model") and cfg["model"] not in seen:
            models.insert(0, {"id": cfg["model"], "name": cfg["model"]})
        masked_key = ""
        if has_key:
            k = cfg["api_key"].strip()
            masked_key = f"{k[:4]}…{k[-4:]}" if len(k) > 10 else "已保存"

        return {
            "engine": engine,
            "name": spec["name"],
            "ready": ready,
            "auth_mode": auth_mode,
            "models_live": bool(discovered),
            "supports_native_oauth": bool(spec.get("supports_native_oauth", False)),
            "account_label": spec.get("account_label") or "",
            "native_logged_in": native_logged_in,
            "native_auth_method": native_info.get("method") or "",
            "muse_store_detected": _has_muse_store_app() if engine == "muse" else False,
            "protocol": cfg["protocol"],
            "base_url": cfg["base_url"],
            "has_key": has_key,
            "masked_key": masked_key,
            "cli_found": bool(cli_exe),
            "cli_exe": cli_exe or "",
            "install_cmd": spec.get("install_cmd") or "",
            "official_url": spec["official_url"],
            "install_hint": spec["install_hint"],
            "default_model": cfg["model"],
            "default_effort": cfg["effort"],
            "models": models,
            "efforts": spec.get("efforts") or [
                {"value": "low", "label": "Low"},
                {"value": "medium", "label": "Medium"},
                {"value": "high", "label": "High"},
            ],
        }

    def get_all_statuses(self) -> dict[str, dict[str, Any]]:
        return {eng: self.get_status(eng) for eng in EXTRA_SPECS}

    @staticmethod
    def _is_ip_or_local(url: str) -> bool:
        host = (urlparse(url or "").hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1") or bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host))

    @classmethod
    def _is_domestic_url(cls, url: str) -> bool:
        low = (url or "").lower()
        return cls._is_ip_or_local(url) or any(h in low for h in ("api.deepseek.com", "volces.com"))

    async def test_connection(self, engine: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        if engine not in EXTRA_SPECS:
            raise ValueError(f"Unknown engine: {engine}")
        cfg = self.get_config(engine)
        if overrides:
            for k in ("api_key", "base_url", "model", "protocol"):
                if overrides.get(k):
                    cfg[k] = str(overrides[k]).strip()
        key = (cfg.get("api_key") or "").strip()
        base = (cfg.get("base_url") or "").strip().rstrip("/")
        model = (cfg.get("model") or EXTRA_SPECS[engine]["default_model"]).strip()
        proto = cfg.get("protocol") or EXTRA_SPECS[engine]["protocol"]
        if not key:
            return {"ok": False, "message": "未填写 API Key，请先粘贴密钥。"}

        # Smart key-format diagnosis (e.g. UUID pasted into api.deepseek.com!)
        is_uuid = bool(re.match(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", key))
        if "api.deepseek.com" in base.lower() and is_uuid:
            return {
                "ok": False,
                "message": "密钥格式不匹配：你填入的是 36 位 UUID（通常是火山方舟/豆包 API Key 或密钥 ID），而 DeepSeek 官方 Key 必须以 sk- 开头（35 位）。如果这是火山方舟的 DeepSeek 密钥，请将网关地址改为 https://ark.cn-beijing.volces.com/api/v3 并填写方舟模型/接入点 ID。",
            }

        verify_ssl = not self._is_ip_or_local(base)
        trust_env = not self._is_domestic_url(base)
        try:
            async with httpx.AsyncClient(timeout=20.0, verify=verify_ssl, trust_env=trust_env) as client:
                if proto == "anthropic":
                    url = base if base.endswith("/messages") else (f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages")
                    resp = await client.post(
                        url,
                        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
                        json={"model": model, "max_tokens": 16, "messages": [{"role": "user", "content": "hi"}]},
                    )
                else:
                    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
                    test_body: dict[str, Any] = {
                        "model": model,
                        "max_tokens": 128 if engine == "muse" else 16,
                        "messages": [{"role": "user", "content": "hi"}],
                    }
                    if engine == "muse" and not model.lower().endswith("-contributor"):
                        test_body["reasoning_effort"] = "minimal"
                    resp = await client.post(
                        url,
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json=test_body,
                    )
                if resp.status_code < 400:
                    return {"ok": True, "message": f"连接成功！模型 {model} 响应正常（HTTP {resp.status_code}）。"}
                err_txt = resp.text[:240]
                return {"ok": False, "message": f"HTTP {resp.status_code}：{err_txt}"}
        except Exception as exc:
            return {"ok": False, "message": f"网络请求失败：{exc}"}

    async def handle_auth_action(self, engine: str, payload: dict[str, Any]) -> dict[str, Any]:
        if engine not in EXTRA_SPECS:
            raise ValueError(f"Unknown engine: {engine}")
        spec = EXTRA_SPECS[engine]
        action = payload.get("action", "")

        if action == "native_login":
            cli_exe = _find_cli(spec["cli_candidates"], payload.get("cli_path", ""), engine=engine)
            if engine == "claude" and cli_exe:
                env = _get_windows_proxy_env()
                subprocess.Popen([cli_exe, "auth", "login"], env=env)
                self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe, "native_detached": False})
                self._native_auth_cache.pop(engine, None)
                return {"ok": True, "message": "已启动 Claude 官方账号浏览器 OAuth 登录，授权完成后点击「刷新状态」即可使用。"}
            if engine == "muse" and cli_exe:
                env = _get_windows_proxy_env()
                subprocess.Popen([cli_exe, "login"], env=env)
                self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe, "native_detached": False})
                self._native_auth_cache.pop(engine, None)
                return {"ok": True, "message": "已启动 Meta Muse 官方账号浏览器登录（muse login），授权完成后点击「刷新状态」即可使用。"}
            # Open official web console / portal in browser
            webbrowser.open(spec["official_url"])
            return {
                "ok": True,
                "cli_found": bool(cli_exe),
                "message": f"已在浏览器打开 {spec['name']} 官方入口。",
            }

        if action == "install_and_login":
            install_cmd = spec.get("install_cmd") or ""
            if not install_cmd:
                raise RuntimeError(f"{spec['name']} 暂不支持一键安装官方账号 CLI，请使用下方 API Key 或兼容网关。")
            env = _get_windows_proxy_env()
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = await asyncio.create_subprocess_exec(
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                install_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                creationflags=creationflags,
            )
            try:
                out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=180.0)
            except asyncio.TimeoutError:
                proc.kill()
                raise RuntimeError(f"下载安装 {spec['name']} 官方 CLI 超时，请检查代理网络后重试。")
            out_s = (out_b or b"").decode("utf-8", errors="replace").strip()
            err_s = (err_b or b"").decode("utf-8", errors="replace").strip()
            cli_exe = _find_cli(spec["cli_candidates"], "", engine=engine)
            if not cli_exe:
                detail = (err_s or out_s)[-260:]
                raise RuntimeError(
                    f"官方安装脚本已执行（退出码 {proc.returncode}），但暂未检测到可执行文件。{detail}"
                )
            self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe, "native_detached": False})
            self._native_auth_cache.pop(engine, None)
            login_args = [cli_exe, "auth", "login"] if engine == "claude" else [cli_exe, "login"]
            subprocess.Popen(login_args, env=env)
            return {
                "ok": True,
                "cli_exe": cli_exe,
                "message": f"已安装 {spec['name']} 官方 CLI 并拉起浏览器账号登录，请在弹出的页面完成授权后点击「刷新状态」！",
            }

        if action == "enable_cli":
            cli_exe = _find_cli(spec["cli_candidates"], payload.get("cli_path", ""), engine=engine)
            if not cli_exe:
                raise RuntimeError(f"未在本机找到 {spec['name']} CLI。安装方式：{spec['install_hint']}")
            self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe, "native_detached": False})
            self._native_auth_cache.pop(engine, None)
            return {"ok": True, "message": f"已启用本机 {spec['name']} 官方账号通道：{cli_exe}"}

        if action == "api_key":
            key = (payload.get("api_key") or "").strip()
            if not key:
                raise ValueError("请输入 API Key")
            base_url = (payload.get("base_url") or spec["default_base_url"]).strip()
            model = (payload.get("model") or spec["default_model"]).strip()
            protocol = payload.get("protocol") or spec["protocol"]
            self.save_config(
                engine,
                {
                    "auth_mode": "api_key",
                    "api_key": key,
                    "base_url": base_url,
                    "model": model,
                    "protocol": protocol,
                },
            )
            await self.refresh_remote_models_async(engine)
            return {"ok": True, "message": f"{spec['name']} 官方 API 已保存并上线"}

        if action == "gateway":
            key = (payload.get("api_key") or "").strip()
            base_url = (payload.get("base_url") or "").strip()
            if not key or not base_url:
                raise ValueError("请输入中转网关地址（Base URL）与密钥（API Key）")
            model = (payload.get("model") or spec["default_model"]).strip()
            protocol = payload.get("protocol") or "openai"
            custom_models = [
                m.strip()
                for m in (payload.get("custom_models") or "").replace("，", ",").split(",")
                if m.strip()
            ] if isinstance(payload.get("custom_models"), str) else (payload.get("custom_models") or [])
            self.save_config(
                engine,
                {
                    "auth_mode": "gateway",
                    "api_key": key,
                    "base_url": base_url.rstrip("/"),
                    "model": model,
                    "protocol": protocol,
                    "custom_models": custom_models,
                },
            )
            await self.refresh_remote_models_async(engine)
            return {"ok": True, "message": f"{spec['name']} 兼容网关已接入并上线"}

        if action == "logout":
            self.clear_auth(engine)
            return {"ok": True, "message": f"已退出 {spec['name']}"}

        raise ValueError(f"Unsupported action: {action}")

    async def send_turn(
        self,
        *,
        engine: str,
        cwd: str,
        prompt_text: str,
        attachments: list[dict[str, Any]],
        model: str | None = None,
        effort: str = "medium",
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        cfg = self.get_config(engine)
        spec = EXTRA_SPECS[engine]
        use_model = model or cfg["model"] or spec["default_model"]

        full_text = prompt_text
        att_block = format_attachments_for_prompt(attachments)
        if att_block:
            full_text = f"{prompt_text}\n\n{att_block}"

        use_effort = effort or cfg.get("effort") or spec.get("default_effort") or "medium"

        if cfg["auth_mode"] == "cli":
            if engine == "muse":
                return await self._run_muse_cli_turn(
                    cfg,
                    cwd,
                    full_text,
                    model=use_model,
                    effort=use_effort,
                    on_thinking=on_thinking,
                    on_text=on_text,
                    on_tool=on_tool,
                    on_progress=on_progress,
                )
            if engine == "claude":
                return await self._run_claude_cli_turn(
                    cfg,
                    cwd,
                    full_text,
                    model=use_model,
                    effort=use_effort,
                    on_thinking=on_thinking,
                    on_text=on_text,
                    on_tool=on_tool,
                    on_progress=on_progress,
                )
            return await self._run_cli_turn(
                engine, cfg, cwd, full_text, on_text, on_progress=on_progress
            )

        api_key = cfg.get("api_key", "").strip()
        if not api_key:
            raise RuntimeError(f"{spec['name']} 尚未登录或配置密钥，请点击左侧「{spec['name']}」卡片完成配置。")

        if cfg.get("protocol") == "anthropic":
            return await self._stream_anthropic(
                cfg, use_model, use_effort, full_text, on_thinking, on_text,
                on_tool=on_tool, on_progress=on_progress,
            )
        return await self._stream_openai_compat(
            cfg, use_model, full_text, on_thinking, on_text,
            on_tool=on_tool, on_progress=on_progress,
            engine=engine, effort=use_effort,
        )

    @staticmethod
    def _short_extra_tool_name(raw: str) -> str:
        s = " ".join(str(raw or "工具").split()).strip()
        return s[:26] + ("…" if len(s) > 26 else "")

    async def _run_cli_turn(
        self,
        engine: str,
        cfg: dict[str, Any],
        cwd: str,
        full_text: str,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""), engine=engine)
        if not cli_exe:
            raise RuntimeError(f"未找到 {engine} CLI 可执行文件")
        if on_progress:
            await on_progress({"focus": f"正在通过本地 {spec['name']} CLI 处理任务…"})
        env = self._build_cli_env(engine)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        args = [cli_exe, "-p", full_text]
        proc = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd or None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
        chunks: list[str] = []
        try:
            assert proc.stdout is not None and proc.stderr is not None
            while True:
                data = await proc.stdout.read(2048)
                if not data:
                    break
                piece = data.decode("utf-8", errors="replace")
                if piece:
                    chunks.append(piece)
                    if on_text:
                        await on_text(piece)
            err_b = await proc.stderr.read()
            await proc.wait()
        except asyncio.CancelledError:
            try:
                proc.terminate()
            except Exception:
                pass
            raise
        text = "".join(chunks).strip()
        if not text and err_b:
            text = err_b.decode("utf-8", errors="replace").strip()
            if text and on_text:
                await on_text(text)
        return {"text": text, "thinking": "", "status": "done"}

    async def _run_claude_cli_turn(
        self,
        cfg: dict[str, Any],
        cwd: str,
        full_text: str,
        *,
        model: str = "",
        effort: str = "high",
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        """Run native Claude Code CLI with official OAuth account login using `--output-format stream-json`
        and `--no-session-persistence` (isolated from standalone Claude Code history, prompt via stdin)."""
        spec = EXTRA_SPECS["claude"]
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""), engine="claude")
        if not cli_exe:
            raise RuntimeError(f"未找到本机 Claude Code CLI。安装方式：{spec['install_hint']}")
        if on_progress:
            await on_progress({"focus": "正在通过本机 Claude 官方账号思考与执行…"})

        env = self._build_cli_env("claude")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        args = [
            cli_exe,
            "-p",
            "--output-format",
            "stream-json",
            "--verbose",
            "--include-partial-messages",
            "--no-session-persistence",
            "--permission-mode",
            "bypassPermissions",
        ]
        if model:
            args.extend(["--model", model])
        if effort in ("low", "medium", "high", "xhigh", "max"):
            args.extend(["--effort", effort])

        proc = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd or None,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
            limit=16 * 1024 * 1024,
        )
        assert proc.stdin is not None and proc.stdout is not None and proc.stderr is not None
        proc.stdin.write(full_text.encode("utf-8"))
        await proc.stdin.drain()
        proc.stdin.close()

        text_buf: list[str] = []
        think_buf: list[str] = []
        result_fallback = ""
        actual_model = ""
        seen_tools: set[str] = set()
        try:
            while True:
                raw = await proc.stdout.readline()
                if not raw:
                    break
                line = raw.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(ev, dict):
                    continue
                etype = str(ev.get("type") or "")
                if etype == "system" and ev.get("model"):
                    actual_model = str(ev.get("model") or "").strip()
                elif etype == "stream_event":
                    inner = ev.get("event") or {}
                    itype = str(inner.get("type") or "")
                    if itype == "message_start":
                        m_obj = inner.get("message") or {}
                        if isinstance(m_obj, dict) and m_obj.get("model"):
                            actual_model = str(m_obj.get("model") or "").strip()
                    elif itype == "content_block_start" and on_tool:
                        blk = inner.get("content_block") or {}
                        if blk.get("type") == "tool_use":
                            tid = str(blk.get("id") or f"cl-t-{inner.get('index', 0)}")
                            if tid not in seen_tools:
                                seen_tools.add(tid)
                                await on_tool({
                                    "id": tid,
                                    "name": self._short_extra_tool_name(blk.get("name") or "工具"),
                                    "type": "tool",
                                    "status": "running",
                                    "detail": "",
                                })
                    elif itype == "content_block_delta":
                        d = inner.get("delta") or {}
                        dtype = d.get("type")
                        if dtype == "thinking_delta" and d.get("thinking"):
                            if not think_buf and on_progress:
                                await on_progress({"focus": ""})
                            think_buf.append(d["thinking"])
                            if on_thinking:
                                await on_thinking(d["thinking"])
                        elif dtype == "text_delta" and d.get("text"):
                            if not text_buf and on_progress:
                                await on_progress({"focus": ""})
                            text_buf.append(d["text"])
                            if on_text:
                                await on_text(d["text"])
                elif etype == "assistant":
                    msg = ev.get("message") or {}
                    if isinstance(msg, dict) and msg.get("model"):
                        actual_model = str(msg.get("model") or "").strip()
                    for blk in msg.get("content") or []:
                        if not isinstance(blk, dict):
                            continue
                        if blk.get("type") == "tool_use" and on_tool:
                            tid = str(blk.get("id") or "")
                            if tid:
                                seen_tools.add(tid)
                                inp = blk.get("input") or {}
                                det = json.dumps(inp, ensure_ascii=False)[:220] if inp else ""
                                await on_tool({
                                    "id": tid,
                                    "name": self._short_extra_tool_name(blk.get("name") or "工具"),
                                    "type": "tool",
                                    "status": "done",
                                    "detail": det,
                                })
                elif etype == "result":
                    if ev.get("is_error"):
                        err_txt = str(ev.get("result") or ev.get("error") or "Claude CLI 返回错误")
                        raise RuntimeError(err_txt[:300])
                    res_s = str(ev.get("result") or "").strip()
                    if res_s:
                        result_fallback = res_s

            err_b = await proc.stderr.read()
            rc = await proc.wait()
        except asyncio.CancelledError:
            try:
                proc.terminate()
            except Exception:
                pass
            raise

        final_text = "".join(text_buf).strip()
        if not final_text and result_fallback:
            final_text = result_fallback
            if on_text:
                await on_text(result_fallback)
        if not final_text and rc != 0:
            err_s = (err_b or b"").decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"Claude Code CLI 退出码 {rc}：{err_s[:300]}")
        return {
            "text": final_text,
            "thinking": "".join(think_buf).strip(),
            "actual_model": actual_model,
            "status": "done",
        }

    async def _run_muse_cli_turn(
        self,
        cfg: dict[str, Any],
        cwd: str,
        full_text: str,
        *,
        model: str = "",
        effort: str = "high",
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        """Run local Meta Muse Code CLI (`muse exec --json --no-session-log --prompt-file ...`)
        with real-time JSONL progress, checklist, tool, reasoning, and text streaming."""
        spec = EXTRA_SPECS["muse"]
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""), engine="muse")
        if not cli_exe:
            raise RuntimeError(f"未找到本机 Muse Code CLI。安装方式：{spec['install_hint']}")
        if on_progress:
            await on_progress({"focus": "正在通过本地 Muse Code CLI 规划与执行…"})

        env = self._build_cli_env("muse")
        saved_key = (cfg.get("api_key") or "").strip()
        if saved_key:
            env.setdefault("META_API_KEY", saved_key)
            env.setdefault("MODEL_API_KEY", saved_key)

        prompt_file: Path | None = None
        try:
            fd, tmp_name = tempfile.mkstemp(prefix="aether_muse_", suffix=".txt")
            os.close(fd)
            prompt_file = Path(tmp_name)
            prompt_file.write_text(full_text, encoding="utf-8")

            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            args = [cli_exe, "exec", "--json", "--no-session-log", "--yolo", "--prompt-file", str(prompt_file)]
            if model:
                args.extend(["--model", model])
            if effort in ("minimal", "low", "medium", "high", "xhigh", "max") and not model.lower().endswith("-contributor"):
                args.extend(["--reasoning-effort", effort])
            proc = await asyncio.create_subprocess_exec(
                *args,
                cwd=cwd or None,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                creationflags=creationflags,
                limit=16 * 1024 * 1024,
            )
            text_buf: list[str] = []
            think_buf: list[str] = []
            terminal_text = ""
            tool_seq = 0
            try:
                assert proc.stdout is not None and proc.stderr is not None
                while True:
                    raw = await proc.stdout.readline()
                    if not raw:
                        break
                    line = raw.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        # Plain-text fallback if CLI emits non-JSON output
                        text_buf.append(line + "\n")
                        if on_text:
                            await on_text(line + "\n")
                        continue
                    if not isinstance(ev, dict):
                        continue
                    ptype = str(ev.get("payload_type") or ev.get("type") or "").strip()
                    pl = ev.get("payload") if isinstance(ev.get("payload"), dict) else ev

                    if ptype == "todo.snapshot.updated" and on_progress:
                        raw_items = pl.get("todos") or pl.get("items") or pl.get("steps") or []
                        norm_steps = []
                        for st in raw_items:
                            if not isinstance(st, dict):
                                continue
                            title = str(st.get("title") or st.get("content") or st.get("task") or st.get("step") or "").strip()
                            raw_st = str(st.get("status") or "pending").strip().lower()
                            st_val = (
                                "done" if raw_st in ("done", "completed")
                                else "in_progress" if raw_st in ("in_progress", "inprogress", "running", "active")
                                else "failed" if raw_st in ("failed", "error")
                                else "pending"
                            )
                            if title:
                                norm_steps.append({"title": title, "status": st_val})
                        if norm_steps:
                            await on_progress({"steps": norm_steps})
                    elif ptype.startswith("task.lifecycle.") and on_progress:
                        msg = str(pl.get("summary") or pl.get("message") or pl.get("phase") or ptype.split(".")[-1]).strip()
                        if msg:
                            await on_progress({"focus": msg[:60]})
                    elif ("tool" in ptype) and on_tool:
                        tool_seq += 1
                        tname = str(pl.get("tool_name") or pl.get("name") or "工具").strip()
                        tid = str(pl.get("tool_call_id") or pl.get("call_id") or pl.get("id") or f"muse-t-{tool_seq}")
                        ok_flag = pl.get("ok")
                        st_str = "running" if ("start" in ptype or "call" in ptype and "result" not in ptype) else (
                            "failed" if (ok_flag is False or pl.get("error")) else "done"
                        )
                        det = str(pl.get("output") or pl.get("summary") or pl.get("error") or "")[:240]
                        await on_tool({
                            "id": tid,
                            "name": self._short_extra_tool_name(tname),
                            "type": "tool",
                            "status": st_str,
                            "detail": det,
                        })
                    elif ("reason" in ptype or "thought" in ptype or "thinking" in ptype):
                        delta = str(pl.get("delta") or pl.get("text") or pl.get("content") or "")
                        if delta:
                            think_buf.append(delta)
                            if on_thinking:
                                await on_thinking(delta)
                    elif ptype == "run.terminal.completed":
                        terminal_text = str(
                            pl.get("final_output")
                            or pl.get("output")
                            or pl.get("text")
                            or pl.get("summary")
                            or pl.get("message")
                            or ""
                        ).strip()
                    elif ("message" in ptype or "assistant" in ptype or "text" in ptype or "delta" in ptype):
                        delta = str(pl.get("delta") or pl.get("text") or pl.get("content") or "")
                        if delta:
                            text_buf.append(delta)
                            if on_text:
                                await on_text(delta)

                err_b = await proc.stderr.read()
                rc = await proc.wait()
            except asyncio.CancelledError:
                try:
                    proc.terminate()
                except Exception:
                    pass
                raise

            final_text = "".join(text_buf).strip()
            if not final_text and terminal_text:
                final_text = terminal_text
                if on_text:
                    await on_text(terminal_text)
            if not final_text and err_b:
                err_s = err_b.decode("utf-8", errors="replace").strip()
                if rc != 0:
                    raise RuntimeError(f"Muse Code CLI 退出码 {rc}：{err_s[:300]}")
                final_text = err_s
                if final_text and on_text:
                    await on_text(final_text)
            return {
                "text": final_text,
                "thinking": "".join(think_buf).strip(),
                "status": "done",
            }
        finally:
            if prompt_file and prompt_file.exists():
                try:
                    prompt_file.unlink()
                except Exception:
                    pass

    async def _stream_openai_compat(
        self,
        cfg: dict[str, Any],
        model: str,
        full_text: str,
        on_thinking: Callable[[str], Awaitable[None]] | None,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        *,
        engine: str = "",
        effort: str = "",
    ) -> dict[str, Any]:
        base = cfg["base_url"].rstrip("/")
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {cfg['api_key'].strip()}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model,
            "messages": [{"role": "user", "content": full_text}],
            "stream": True,
        }
        # Meta Model API supports reasoning_effort (minimal..max) on Muse Spark/Wonder/Ember
        # except *-contributor variants (and never send "none" which triggers HTTP 400).
        if (
            engine == "muse"
            and effort in ("minimal", "low", "medium", "high", "xhigh", "max")
            and not model.lower().endswith("-contributor")
        ):
            body["reasoning_effort"] = effort
        verify_ssl = not self._is_ip_or_local(url)
        trust_env = not self._is_domestic_url(url)
        text_buf: list[str] = []
        think_buf: list[str] = []
        actual_model = ""
        seen_tools: set[str] = set()
        if on_progress:
            await on_progress({"focus": f"正在等待 {model} 思考与响应…"})
        stream_timeout = httpx.Timeout(connect=30.0, read=None, write=60.0, pool=30.0)
        async with httpx.AsyncClient(timeout=stream_timeout, verify=verify_ssl, trust_env=trust_env) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code >= 400:
                    err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                    raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    if not actual_model and isinstance(chunk, dict) and chunk.get("model"):
                        actual_model = str(chunk.get("model") or "").strip()
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
                    if rc:
                        if not think_buf and on_progress:
                            await on_progress({"focus": ""})
                        think_buf.append(rc)
                        if on_thinking:
                            await on_thinking(rc)
                    tcs = delta.get("tool_calls") or []
                    if isinstance(tcs, list) and on_tool:
                        for tc in tcs:
                            if not isinstance(tc, dict):
                                continue
                            fn = tc.get("function") or {}
                            tname = fn.get("name")
                            tid = str(tc.get("id") or f"tc-{tc.get('index', 0)}")
                            if tname and tid not in seen_tools:
                                seen_tools.add(tid)
                                await on_tool({
                                    "id": tid,
                                    "name": self._short_extra_tool_name(tname),
                                    "type": "tool",
                                    "status": "done",
                                    "detail": "",
                                })
                    ct = delta.get("content") or ""
                    if ct:
                        text_buf.append(ct)
                        if on_text:
                            await on_text(ct)
        return {
            "text": "".join(text_buf).strip(),
            "thinking": "".join(think_buf).strip(),
            "actual_model": actual_model,
            "status": "done",
        }

    async def _stream_anthropic(
        self,
        cfg: dict[str, Any],
        model: str,
        effort: str,
        full_text: str,
        on_thinking: Callable[[str], Awaitable[None]] | None,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        base = cfg["base_url"].rstrip("/")
        url = base if base.endswith("/messages") else (f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages")
        headers = {
            "x-api-key": cfg["api_key"].strip(),
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": full_text}],
            "stream": True,
        }
        if effort in ("medium", "high"):
            body["thinking"] = {"type": "enabled", "budget_tokens": 2048 if effort == "high" else 1024}
        verify_ssl = not self._is_ip_or_local(url)
        trust_env = not self._is_domestic_url(url)
        text_buf: list[str] = []
        think_buf: list[str] = []
        actual_model = ""
        if on_progress:
            await on_progress({"focus": f"正在等待 {model} 思考与响应…"})
        stream_timeout = httpx.Timeout(connect=30.0, read=None, write=60.0, pool=30.0)
        async with httpx.AsyncClient(timeout=stream_timeout, verify=verify_ssl, trust_env=trust_env) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code >= 400:
                    err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                    raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str:
                        continue
                    try:
                        ev = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    etype = ev.get("type")
                    if etype == "message_start":
                        m_obj = ev.get("message") or {}
                        if isinstance(m_obj, dict) and m_obj.get("model"):
                            actual_model = str(m_obj.get("model") or "").strip()
                    elif etype == "content_block_start" and on_tool:
                        blk = ev.get("content_block") or {}
                        if blk.get("type") == "tool_use":
                            await on_tool({
                                "id": str(blk.get("id") or f"tu-{ev.get('index', 0)}"),
                                "name": self._short_extra_tool_name(blk.get("name") or "工具"),
                                "type": "tool",
                                "status": "done",
                                "detail": "",
                            })
                    elif etype == "content_block_delta":
                        d = ev.get("delta") or {}
                        if d.get("type") == "thinking_delta" and d.get("thinking"):
                            if not think_buf and on_progress:
                                await on_progress({"focus": ""})
                            think_buf.append(d["thinking"])
                            if on_thinking:
                                await on_thinking(d["thinking"])
                        elif d.get("type") == "text_delta" and d.get("text"):
                            text_buf.append(d["text"])
                            if on_text:
                                await on_text(d["text"])
        return {
            "text": "".join(text_buf).strip(),
            "thinking": "".join(think_buf).strip(),
            "actual_model": actual_model,
            "status": "done",
        }
