"""Multi-Account Isolated Profile Pool & Seamless Quota Auto-Failover Manager.

Uses official documented CLI profile isolation:
- Antigravity (`agy.exe`): isolated `USERPROFILE` + `HOME` per profile under `<data_dir>/profiles/antigravity/<id>`
- Codex (`codex.exe`): isolated `CODEX_HOME` per profile under `<data_dir>/profiles/codex/<id>`

Each profile authenticates independently through official OAuth / API Key flows,
retains its own persistent login state & refresh tokens, monitors live remaining quota,
and seamlessly switches + hands off conversation context when quota falls below the
user-configured threshold (default 10%) or hits a rate limit.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .agy_adapter import AntigravityAdapter, find_agy_exe
from .attachments import format_attachments_for_prompt
from .codex_adapter import CodexAdapter, _get_windows_proxy_env, find_codex_exe
from .extra_engines import EXTRA_SPECS, ExtraEngineManager, _find_cli
from .paths import get_data_dir
from .store import Store
from .wsl_agy import WslAgyManager

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]

POOL_SETTING_KEY = "account_pool_v1"
SUPPORTED_ENGINES = ("antigravity", "codex", "claude", "muse", "deepseek", "doubao")
EXTRA_POOL_ENGINES = ("claude", "muse", "deepseek", "doubao")
ENGINE_FRIENDLY_NAMES: dict[str, str] = {
    "antigravity": "Antigravity",
    "codex": "Codex",
    "claude": "Claude Code",
    "muse": "Muse",
    "deepseek": "DeepSeek Harness",
    "doubao": "豆包",
}

QUOTA_ERROR_RE = re.compile(
    r"(?:402|429|payment[\s_-]?required|resource[_\s-]?exhausted|rate[\s_-]?limit|"
    r"quota[\s_-]?(?:exceeded|exhausted|reached|limit)|over[\s_-]?quota|"
    r"usage[\s_-]?limit|limit[\s_-]?(?:reached|exceeded)|weekly[\s_-]?limit|5-?hour[\s_-]?limit|"
    r"too\s+many\s+requests|insufficient[_\s]?(?:quota|balance|funds|credit)|"
    r"credit\s+balance|balance[\s_-]?(?:low|insufficient|exhausted)|spend[_\s]?control|"
    r"额度已用尽|额度不足|配额不足|配额已满|余额不足|欠费|触发限流)",
    re.IGNORECASE,
)

EMAIL_RE = re.compile(r"Signed in as\s+([^\s(]+)", re.IGNORECASE)
PCT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def is_quota_error_text(text: str) -> bool:
    return bool(text and QUOTA_ERROR_RE.search(text))


def _default_engine_state(engine: str = "codex") -> dict[str, Any]:
    default_auth = "api_key" if engine in ("deepseek", "doubao") else "oauth"
    default_cur = "¥" if engine in ("deepseek", "doubao") else "$"
    return {
        "active_id": "default",
        "primary_id": "default",
        "auto_switch": True,
        "threshold_pct": 10,
        "short_threshold_pct": 10,
        "weekly_threshold_pct": 10,
        "api_balance_threshold": 1.0,
        "profiles": [
            {
                "id": "default",
                "label": "主账号（系统默认）",
                "is_default": True,
                "auth_type": default_auth,
                "wsl_user": "",
                "created_at": time.time(),
                "last_email": "",
                "last_plan": "",
                "last_signed_in": False,
                "last_usage": [],
                "last_min_pct": None,
                "last_short_pct": None,
                "last_weekly_pct": None,
                "last_group_pcts": {},
                "last_group_buckets": {},
                "last_balance": None,
                "last_balance_currency": default_cur,
                "last_checked_at": 0.0,
                "cooldown_until": 0.0,
            }
        ],
    }


class AccountPoolManager:
    """Manages multiple simultaneously signed-in profiles & seamless auto-failover for ALL 6 agents."""

    def __init__(
        self,
        store: Store,
        agy: AntigravityAdapter,
        codex: CodexAdapter,
        broadcast: BroadcastFn,
        wsl_mgr: WslAgyManager | None = None,
        extra: ExtraEngineManager | None = None,
    ) -> None:
        self.store = store
        self.agy = agy
        self.codex = codex
        self.extra = extra
        self.broadcast = broadcast
        self.wsl_mgr = wsl_mgr or WslAgyManager(broadcast)
        self.agy.set_wsl_manager(self.wsl_mgr)
        self._locks: dict[str, asyncio.Lock] = {eng: asyncio.Lock() for eng in SUPPORTED_ENGINES}
        self._post_refresh_ts: dict[str, float] = {}
        self._bg_refresh_ts: dict[str, float] = {}
        self._last_switch_info: dict[str, dict[str, Any]] = {}
        self._login_watchers: dict[str, asyncio.Task[None]] = {}
        self._is_engine_busy: Callable[[str], bool] | None = None
        self._on_auto_switch_cb: Callable[[str, dict[str, Any]], Any] | None = None
        self._state: dict[str, dict[str, Any]] = self._load_state()
        # Apply persisted active profiles to all adapters right away before startup warmup
        for eng in SUPPORTED_ENGINES:
            self._sync_adapter_profile_config(eng)

    def set_engine_busy_checker(self, fn: Callable[[str], bool] | None) -> None:
        self._is_engine_busy = fn

    def set_auto_switch_callback(self, cb: Callable[[str, dict[str, Any]], Any] | None) -> None:
        self._on_auto_switch_cb = cb

    def _is_busy(self, engine: str) -> bool:
        fn = self._is_engine_busy
        if fn is None:
            return False
        try:
            return bool(fn(engine))
        except Exception:
            return False

    # ---------- Persistence & Profile Paths ----------

    def _migrate_legacy_extra_engine(self, engine: str) -> dict[str, Any]:
        """One-time lossless migration from single-account `engine_cfg_{engine}` into pool 'default' slot."""
        st = _default_engine_state(engine)
        saved = self.store.get_setting(f"engine_cfg_{engine}", {}) or {}
        if not isinstance(saved, dict) or not saved:
            return st
        spec = EXTRA_SPECS.get(engine, {})
        prof = st["profiles"][0]
        mode = str(saved.get("auth_mode") or "unconfigured")
        key = str(saved.get("api_key") or "").strip()
        base = str(saved.get("base_url") or spec.get("default_base_url") or "").strip()
        proto = str(saved.get("protocol") or spec.get("protocol") or "openai").strip()
        model = str(saved.get("model") or "").strip()
        custom_models = list(saved.get("custom_models") or [])

        if mode == "gateway" and key and base:
            gf = self._gateway_file(engine, "default")
            gf.write_text(
                json.dumps(
                    {"base_url": base, "api_key": key, "protocol": proto, "model": model},
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            host = (urlparse(base).netloc or base).strip()
            masked = f"{key[:5]}...{key[-4:]}" if len(key) > 10 else "已配密钥"
            prof["auth_type"] = "gateway"
            prof["last_signed_in"] = True
            prof["last_email"] = f"{host} ({masked})"
            prof["last_plan"] = f"Sub2API / 中转 ({proto.upper()})" + (f" · {model}" if model else "")
        elif mode == "api_key" and key:
            af = self._api_config_file(engine, "default")
            af.write_text(
                json.dumps(
                    {
                        "base_url": base or spec.get("default_base_url", ""),
                        "api_key": key,
                        "protocol": proto,
                        "model": model,
                        "custom_models": custom_models,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            host = (urlparse(base).netloc or base).strip()
            masked = f"{key[:5]}...{key[-4:]}" if len(key) > 10 else "已配密钥"
            prof["auth_type"] = "api_key"
            prof["last_signed_in"] = True
            prof["last_email"] = f"{host} ({masked})" if host else f"API Key ({masked})"
            prof["last_plan"] = f"{ENGINE_FRIENDLY_NAMES.get(engine, engine)} 官方 API" + (f" · {model}" if model else "")
        elif mode == "cli" and engine in ("claude", "muse"):
            prof["auth_type"] = "oauth"
            prof["last_signed_in"] = bool(saved.get("last_native_logged_in", True))
            prof["last_plan"] = f"{spec.get('account_label') or '官方账号'}"
        return st

    def _load_state(self) -> dict[str, dict[str, Any]]:
        raw = self.store.get_setting(POOL_SETTING_KEY)
        state: dict[str, dict[str, Any]] = {}
        migrated_any = False
        for eng in SUPPORTED_ENGINES:
            eng_raw = raw.get(eng) if isinstance(raw, dict) else None
            if not isinstance(eng_raw, dict):
                if eng in EXTRA_POOL_ENGINES:
                    state[eng] = self._migrate_legacy_extra_engine(eng)
                    migrated_any = True
                else:
                    state[eng] = _default_engine_state(eng)
                continue
            profs = eng_raw.get("profiles")
            if not isinstance(profs, list) or not profs:
                profs = _default_engine_state(eng)["profiles"]
            # Ensure default profile always exists at index 0
            if not any(isinstance(p, dict) and p.get("id") == "default" for p in profs):
                profs.insert(0, _default_engine_state(eng)["profiles"][0])
            default_auth = "api_key" if eng in ("deepseek", "doubao") else "oauth"
            default_cur = "¥" if eng in ("deepseek", "doubao") else "$"
            clean_profs: list[dict[str, Any]] = []
            for p in profs:
                if not isinstance(p, dict) or not p.get("id"):
                    continue
                clean_profs.append(
                    {
                        "id": str(p["id"]),
                        "label": str(p.get("label") or ("主账号（系统默认）" if p["id"] == "default" else p["id"])),
                        "is_default": bool(p["id"] == "default"),
                        "auth_type": str(p.get("auth_type") or default_auth),
                        "wsl_user": str(p.get("wsl_user") or ""),
                        "created_at": float(p.get("created_at") or time.time()),
                        "last_email": str(p.get("last_email") or ""),
                        "last_plan": str(p.get("last_plan") or ""),
                        "last_signed_in": bool(p.get("last_signed_in", False)),
                        "last_usage": list(p.get("last_usage") or []),
                        "last_min_pct": p.get("last_min_pct") if isinstance(p.get("last_min_pct"), (int, float)) else None,
                        "last_short_pct": p.get("last_short_pct") if isinstance(p.get("last_short_pct"), (int, float)) else None,
                        "last_weekly_pct": p.get("last_weekly_pct") if isinstance(p.get("last_weekly_pct"), (int, float)) else None,
                        "last_group_pcts": dict(p.get("last_group_pcts") or {}),
                        "last_group_buckets": dict(p.get("last_group_buckets") or {}),
                        "last_balance": float(p["last_balance"]) if isinstance(p.get("last_balance"), (int, float)) else None,
                        "last_balance_currency": str(p.get("last_balance_currency") or default_cur),
                        "last_checked_at": float(p.get("last_checked_at") or 0.0),
                        "cooldown_until": float(p.get("cooldown_until") or 0.0),
                    }
                )
            active_id = str(eng_raw.get("active_id") or "default")
            if not any(p["id"] == active_id for p in clean_profs):
                active_id = "default"
            primary_id = str(eng_raw.get("primary_id") or "default")
            if not any(p["id"] == primary_id for p in clean_profs):
                primary_id = "default"
            legacy_th = eng_raw.get("threshold_pct", 10)
            try:
                legacy_th = max(0, min(50, int(legacy_th)))
            except Exception:
                legacy_th = 10
            try:
                short_th = max(0, min(50, int(eng_raw.get("short_threshold_pct", legacy_th))))
            except Exception:
                short_th = legacy_th
            try:
                weekly_th = max(0, min(50, int(eng_raw.get("weekly_threshold_pct", legacy_th))))
            except Exception:
                weekly_th = legacy_th
            try:
                bal_th = max(0.0, min(10000.0, float(eng_raw.get("api_balance_threshold", 1.0))))
            except Exception:
                bal_th = 1.0
            state[eng] = {
                "active_id": active_id,
                "primary_id": primary_id,
                "auto_switch": bool(eng_raw.get("auto_switch", True)),
                "threshold_pct": short_th,
                "short_threshold_pct": short_th,
                "weekly_threshold_pct": weekly_th,
                "api_balance_threshold": round(bal_th, 2),
                "profiles": clean_profs,
            }
        if migrated_any:
            self.store.set_setting(POOL_SETTING_KEY, state)
        return state

    def _save_state(self) -> None:
        self.store.set_setting(POOL_SETTING_KEY, self._state)

    def _profile_dir(self, engine: str, profile_id: str) -> Path | None:
        if profile_id == "default":
            return None
        d = get_data_dir() / "profiles" / engine / profile_id
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _gateway_file(self, engine: str, profile_id: str) -> Path:
        d = get_data_dir() / "profiles" / engine / profile_id
        d.mkdir(parents=True, exist_ok=True)
        return d / "gateway.json"

    def _read_gateway_config(self, engine: str, profile_id: str) -> dict[str, Any] | None:
        gf = get_data_dir() / "profiles" / engine / profile_id / "gateway.json"
        if not gf.is_file():
            return None
        try:
            data = json.loads(gf.read_text(encoding="utf-8"))
            if isinstance(data, dict) and (data.get("base_url") or "").strip() and (data.get("api_key") or "").strip():
                return data
        except Exception:
            pass
        return None

    def _api_config_file(self, engine: str, profile_id: str) -> Path:
        d = get_data_dir() / "profiles" / engine / profile_id
        d.mkdir(parents=True, exist_ok=True)
        return d / "api_config.json"

    def _read_api_config(self, engine: str, profile_id: str) -> dict[str, Any] | None:
        af = get_data_dir() / "profiles" / engine / profile_id / "api_config.json"
        if not af.is_file():
            return None
        try:
            data = json.loads(af.read_text(encoding="utf-8"))
            if isinstance(data, dict) and (data.get("api_key") or "").strip():
                return data
        except Exception:
            pass
        return None

    def get_active_gateway_config(self, engine: str) -> dict[str, Any] | None:
        if engine not in SUPPORTED_ENGINES:
            return None
        pid = self._state[engine]["active_id"]
        p = self._find_profile(engine, pid)
        if not p or p.get("auth_type") != "gateway":
            return None
        return self._read_gateway_config(engine, pid)

    @staticmethod
    def _is_ip_or_local(url: str) -> bool:
        try:
            host = (urlparse(url).hostname or "").strip().lower()
            if not host or host in ("localhost", "127.0.0.1", "::1"):
                return True
            return bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host))
        except Exception:
            return False

    @classmethod
    def _is_domestic_url(cls, url: str) -> bool:
        low = (url or "").lower()
        return cls._is_ip_or_local(url) or any(h in low for h in ("api.deepseek.com", "volces.com"))

    def _read_agy_byok_key(self, profile_id: str) -> str:
        if profile_id == "default":
            return ""
        pdir = self._profile_dir("antigravity", profile_id)
        if not pdir:
            return ""
        byok_file = pdir / "byok.json"
        if not byok_file.is_file():
            return ""
        try:
            data = json.loads(byok_file.read_text(encoding="utf-8"))
            return str(data.get("gemini_api_key") or "").strip()
        except Exception:
            return ""

    def get_profile_env_overrides(self, engine: str, profile_id: str) -> dict[str, str]:
        pdir = self._profile_dir(engine, profile_id)
        if pdir is None:
            return {}
        if engine == "antigravity":
            ov = {"USERPROFILE": str(pdir), "HOME": str(pdir)}
            key = self._read_agy_byok_key(profile_id)
            if key:
                ov["GEMINI_API_KEY"] = key
            return ov
        if engine == "codex":
            return {"CODEX_HOME": str(pdir)}
        if engine == "claude":
            # Officially supported by Claude Code CLI: 100% isolated credentials & config on Windows!
            return {"CLAUDE_CONFIG_DIR": str(pdir)}
        if engine == "muse":
            # Officially supported by Meta Muse Code CLI (`muse-launcher.ps1` / `muse-bin`): 100% isolated on Windows!
            muse_cfg_dir = pdir / "muse"
            muse_cfg_dir.mkdir(parents=True, exist_ok=True)
            return {
                "XDG_CONFIG_HOME": str(pdir),
                "MUSE_AUTH_PATH": str(muse_cfg_dir / "auth.json"),
            }
        return {}

    @staticmethod
    def _codex_cmd_prefix(exe: str, profile_id: str) -> list[str]:
        """Force file-backed credential storage inside CODEX_HOME for non-default profiles
        so they are 100% isolated from Windows Credential Manager and external Codex Desktop."""
        if profile_id != "default":
            return [exe, "-c", 'cli_auth_credentials_store="file"']
        return [exe]

    def _build_env(self, engine: str, profile_id: str) -> dict[str, str]:
        env = _get_windows_proxy_env()
        env.update(self.get_profile_env_overrides(engine, profile_id))
        return env

    def _sync_adapter_profile_config(self, engine: str) -> None:
        active_id = self._state[engine]["active_id"]
        overrides = self.get_profile_env_overrides(engine, active_id)
        if engine == "antigravity":
            p = self._find_profile("antigravity", active_id)
            wsl_user = (
                str(p.get("wsl_user") or "").strip()
                if (p and p.get("auth_type") == "wsl_oauth")
                else ""
            ) or None
            self.agy.configure_profile(active_id, overrides, wsl_user=wsl_user)
        elif engine == "codex":
            self.codex.configure_profile(active_id, overrides)
        elif engine in EXTRA_POOL_ENGINES and self.extra is not None:
            self.extra.configure_profile(engine, active_id, overrides)
            p = self._find_profile(engine, active_id)
            if not p:
                return
            spec = EXTRA_SPECS[engine]
            cur_cfg = self.extra.get_config(engine)
            atype = p.get("auth_type") or ("api_key" if engine in ("deepseek", "doubao") else "oauth")
            gw = self._read_gateway_config(engine, active_id) if atype == "gateway" else None
            apicfg = self._read_api_config(engine, active_id) if atype == "api_key" else None

            if atype == "gateway" and gw:
                upd: dict[str, Any] = {
                    "auth_mode": "gateway",
                    "api_key": gw["api_key"],
                    "base_url": gw["base_url"],
                    "protocol": gw.get("protocol") or "openai",
                    "native_detached": False,
                }
                if (gw.get("model") or "").strip():
                    upd["model"] = str(gw["model"]).strip()
                self.extra.save_config(engine, upd)
            elif atype == "api_key" and apicfg:
                upd = {
                    "auth_mode": "api_key",
                    "api_key": apicfg["api_key"],
                    "base_url": apicfg.get("base_url") or spec["default_base_url"],
                    "protocol": apicfg.get("protocol") or spec["protocol"],
                    "native_detached": False,
                }
                if (apicfg.get("model") or "").strip():
                    upd["model"] = str(apicfg["model"]).strip()
                if apicfg.get("custom_models"):
                    upd["custom_models"] = list(apicfg["custom_models"])
                self.extra.save_config(engine, upd)
            elif engine in ("claude", "muse") and atype == "oauth":
                cli_exe = _find_cli(spec["cli_candidates"], cur_cfg.get("cli_path", ""), engine=engine)
                if p.get("last_signed_in") and cli_exe:
                    self.extra.save_config(
                        engine,
                        {
                            "auth_mode": "cli",
                            "cli_path": cli_exe,
                            "api_key": "",
                            "native_detached": False,
                            "last_native_logged_in": True,
                        },
                    )
                elif p.get("last_checked_at", 0.0) > 0.0 or not p.get("is_default"):
                    self.extra.save_config(
                        engine,
                        {
                            "auth_mode": "unconfigured",
                            "api_key": "",
                            "native_detached": bool(not p.get("last_signed_in") and p.get("is_default")),
                            "last_native_logged_in": False,
                        },
                    )
            else:
                if p.get("last_checked_at", 0.0) > 0.0 or not p.get("is_default") or cur_cfg.get("auth_mode") != "unconfigured":
                    self.extra.save_config(
                        engine,
                        {
                            "auth_mode": "unconfigured",
                            "api_key": "",
                            "native_detached": True,
                            "last_native_logged_in": False,
                        },
                    )

    def _find_profile(self, engine: str, profile_id: str) -> dict[str, Any] | None:
        for p in self._state[engine]["profiles"]:
            if p["id"] == profile_id:
                return p
        return None

    # ---------- Public Read Views ----------

    def get_pool_view(self, engine: str) -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        st = self._state[engine]
        now = time.time()
        active_id = st["active_id"]
        primary_id = st.get("primary_id") or "default"
        profiles_out = []
        signed_in_count = 0
        active_profile = None
        has_short_bucket = False
        has_weekly_bucket = False
        has_api_or_gw = False
        for p in st["profiles"]:
            if p.get("last_signed_in"):
                signed_in_count += 1
            if p.get("last_short_pct") is not None:
                has_short_bucket = True
            if p.get("last_weekly_pct") is not None:
                has_weekly_bucket = True
            if p.get("auth_type") in ("api_key", "gateway") or p.get("last_balance") is not None:
                has_api_or_gw = True
            in_cooldown = float(p.get("cooldown_until") or 0.0) > now
            gw = self._read_gateway_config(engine, p["id"])
            apicfg = self._read_api_config(engine, p["id"]) if engine in EXTRA_POOL_ENGINES else None
            spec = EXTRA_SPECS.get(engine, {})
            default_auth = "api_key" if engine in ("deepseek", "doubao") else "oauth"
            default_cur = "¥" if engine in ("deepseek", "doubao") else "$"
            item = {
                "id": p["id"],
                "label": p["label"],
                "is_default": p["is_default"],
                "is_primary": p["id"] == primary_id,
                "auth_type": p.get("auth_type") or ("gateway" if gw else default_auth),
                "wsl_user": str(p.get("wsl_user") or ""),
                "gateway_base_url": str(gw.get("base_url") or "") if gw else "",
                "gateway_protocol": str(gw.get("protocol") or spec.get("protocol") or "openai") if gw else (spec.get("protocol") or "openai"),
                "gateway_model": str(gw.get("model") or "") if gw else "",
                "api_base_url": str(apicfg.get("base_url") or spec.get("default_base_url") or "") if apicfg else str(spec.get("default_base_url") or ""),
                "api_protocol": str(apicfg.get("protocol") or spec.get("protocol") or "openai") if apicfg else str(spec.get("protocol") or "openai"),
                "api_model": str(apicfg.get("model") or spec.get("default_model") or "") if apicfg else str(spec.get("default_model") or ""),
                "has_api_key": bool(apicfg and (apicfg.get("api_key") or "").strip()),
                "active": p["id"] == active_id,
                "signed_in": bool(p.get("last_signed_in")),
                "email": p.get("last_email") or "",
                "plan": p.get("last_plan") or "",
                "min_pct": p.get("last_min_pct"),
                "short_pct": p.get("last_short_pct"),
                "weekly_pct": p.get("last_weekly_pct"),
                "group_pcts": dict(p.get("last_group_pcts") or {}),
                "group_buckets": dict(p.get("last_group_buckets") or {}),
                "balance": p.get("last_balance"),
                "balance_currency": p.get("last_balance_currency") or default_cur,
                "usage": list(p.get("last_usage") or []),
                "checked_at": float(p.get("last_checked_at") or 0.0),
                "in_cooldown": in_cooldown,
                "cooldown_remaining_s": max(0, int(float(p.get("cooldown_until") or 0.0) - now)) if in_cooldown else 0,
            }
            if item["active"]:
                active_profile = item
            profiles_out.append(item)
        # Always pin the designated ★ 主账号 (primary_id) at the very top of the list!
        profiles_out.sort(key=lambda it: (0 if it["is_primary"] else 1))
        return {
            "engine": engine,
            "active_id": active_id,
            "primary_id": primary_id,
            "active_label": active_profile["label"] if active_profile else "",
            "active_email": active_profile["email"] if active_profile else "",
            "active_min_pct": active_profile["min_pct"] if active_profile else None,
            "active_balance": active_profile["balance"] if active_profile else None,
            "active_balance_currency": active_profile["balance_currency"] if active_profile else "$",
            "auto_switch": bool(st["auto_switch"]),
            "threshold_pct": int(st.get("short_threshold_pct", st.get("threshold_pct", 10))),
            "short_threshold_pct": int(st.get("short_threshold_pct", st.get("threshold_pct", 10))),
            "weekly_threshold_pct": int(st.get("weekly_threshold_pct", st.get("threshold_pct", 10))),
            "api_balance_threshold": float(st.get("api_balance_threshold", 1.0)),
            "has_short_bucket": has_short_bucket,
            "has_weekly_bucket": has_weekly_bucket,
            "has_api_or_gw": has_api_or_gw,
            "signed_in_count": signed_in_count,
            "total_count": len(profiles_out),
            "profiles": profiles_out,
        }

    def get_all_pools_view(self) -> dict[str, dict[str, Any]]:
        return {eng: self.get_pool_view(eng) for eng in SUPPORTED_ENGINES}

    async def _broadcast_pool(self, engine: str) -> None:
        await self.broadcast(
            {
                "type": "account_pool_updated",
                "engine": engine,
                "pool": self.get_pool_view(engine),
            }
        )

    # ---------- Config & Profile CRUD ----------

    async def update_policy(
        self,
        engine: str,
        *,
        auto_switch: bool | None = None,
        threshold_pct: int | None = None,
        short_threshold_pct: int | None = None,
        weekly_threshold_pct: int | None = None,
        api_balance_threshold: float | None = None,
    ) -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        st = self._state[engine]
        if auto_switch is not None:
            st["auto_switch"] = bool(auto_switch)
        if threshold_pct is not None and short_threshold_pct is None and weekly_threshold_pct is None:
            v = max(0, min(50, int(threshold_pct)))
            st["threshold_pct"] = v
            st["short_threshold_pct"] = v
            st["weekly_threshold_pct"] = v
        if short_threshold_pct is not None:
            v = max(0, min(50, int(short_threshold_pct)))
            st["short_threshold_pct"] = v
            st["threshold_pct"] = v
        if weekly_threshold_pct is not None:
            st["weekly_threshold_pct"] = max(0, min(50, int(weekly_threshold_pct)))
        if api_balance_threshold is not None:
            st["api_balance_threshold"] = round(max(0.0, min(10000.0, float(api_balance_threshold))), 2)
        self._save_state()
        await self._broadcast_pool(engine)
        if st.get("auto_switch", True):
            try:
                await self.reconcile_auto_switch(engine)
            except Exception:
                pass
        return self.get_pool_view(engine)

    async def set_primary_profile(self, engine: str, profile_id: str) -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号槽位")
        st = self._state[engine]
        st["primary_id"] = profile_id
        # Physically move the designated ★ 主账号 to index 0 so order persists cleanly across restarts
        st["profiles"] = [p] + [x for x in st["profiles"] if x["id"] != profile_id]
        self._save_state()
        await self._broadcast_pool(engine)
        if st.get("auto_switch", True):
            try:
                await self.reconcile_auto_switch(engine)
            except Exception:
                pass
        return self.get_pool_view(engine)

    async def add_profile(self, engine: str, label: str = "") -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        st = self._state[engine]
        idx = len(st["profiles"]) + 1
        eng_title = ENGINE_FRIENDLY_NAMES.get(engine, engine)
        clean_label = (label or "").strip()[:40] or f"{eng_title} 辅号 #{idx - 1}"
        pid = f"p_{uuid.uuid4().hex[:8]}"
        self._profile_dir(engine, pid)  # ensure directory exists
        default_auth = (
            "wsl_oauth"
            if engine == "antigravity"
            else ("api_key" if engine in ("deepseek", "doubao") else "oauth")
        )
        default_cur = "¥" if engine in ("deepseek", "doubao") else "$"
        prof = {
            "id": pid,
            "label": clean_label,
            "is_default": False,
            "auth_type": default_auth,
            "wsl_user": "",
            "created_at": time.time(),
            "last_email": "",
            "last_plan": "",
            "last_signed_in": False,
            "last_usage": [],
            "last_min_pct": None,
            "last_short_pct": None,
            "last_weekly_pct": None,
            "last_group_pcts": {},
            "last_group_buckets": {},
            "last_balance": None,
            "last_balance_currency": default_cur,
            "last_checked_at": 0.0,
            "cooldown_until": 0.0,
        }
        st["profiles"].append(prof)
        self._save_state()
        await self._broadcast_pool(engine)
        return {"ok": True, "profile_id": pid, "label": clean_label, "pool": self.get_pool_view(engine)}

    async def rename_profile(self, engine: str, profile_id: str, label: str) -> dict[str, Any]:
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号配置")
        clean = (label or "").strip()[:40]
        if not clean:
            raise ValueError("账号备注名不能为空")
        p["label"] = clean
        self._save_state()
        await self._broadcast_pool(engine)
        return self.get_pool_view(engine)

    async def delete_profile(self, engine: str, profile_id: str) -> dict[str, Any]:
        if profile_id == "default":
            raise ValueError("系统默认槽位不可删除（可退出登录、改名或将其他槽位设为主账号）")
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号配置")
        if self._state[engine].get("primary_id") == profile_id:
            self._state[engine]["primary_id"] = "default"
        if self._state[engine]["active_id"] == profile_id:
            fallback_id = self._state[engine].get("primary_id") or "default"
            if fallback_id == profile_id:
                fallback_id = "default"
            await self.switch_profile(engine, fallback_id, reason="deleted_active")
        wsl_user_to_del = str(p.get("wsl_user") or "").strip()
        self._state[engine]["profiles"] = [
            x for x in self._state[engine]["profiles"] if x["id"] != profile_id
        ]
        self._save_state()
        if engine == "antigravity":
            await self.wsl_mgr.cancel_oauth_login(profile_id)
            if wsl_user_to_del:
                try:
                    await self.wsl_mgr.delete_user(wsl_user_to_del)
                except Exception:
                    pass
        pdir = get_data_dir() / "profiles" / engine / profile_id
        if pdir.exists():
            try:
                shutil.rmtree(pdir, ignore_errors=True)
            except Exception:
                pass
        await self._broadcast_pool(engine)
        return self.get_pool_view(engine)

    # ---------- Probing Live Auth & Quota ----------

    async def _run_cmd(
        self, args: list[str], env: dict[str, str], timeout: float = 12.0, stdin_text: str | None = None
    ) -> tuple[int, str, str]:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdin=asyncio.subprocess.PIPE if stdin_text is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
        try:
            in_bytes = stdin_text.encode("utf-8") if stdin_text is not None else None
            out, err = await asyncio.wait_for(proc.communicate(input=in_bytes), timeout=timeout)
            return (
                int(proc.returncode or 0),
                out.decode("utf-8", errors="replace").strip(),
                err.decode("utf-8", errors="replace").strip(),
            )
        except asyncio.TimeoutError:
            try:
                proc.kill()
            except Exception:
                pass
            return -1, "", "timeout"

    @staticmethod
    def _classify_window_kind(window_name: str, mins: float | int | None = None) -> str:
        """Classify a quota window as 'short' (e.g. 5-hour) or 'weekly' (e.g. 7-day / 30-day)."""
        if isinstance(mins, (int, float)) and mins > 0:
            return "short" if mins <= 720 else "weekly"
        wl = (window_name or "").lower()
        if any(k in wl for k in ("five", "5h", "5-hour", "5 hour", "hour", "小时", "short", "daily", "天")):
            if "week" not in wl and "7天" not in wl and "30天" not in wl and "month" not in wl:
                return "short"
        if any(k in wl for k in ("week", "7天", "30天", "month", "长周期")):
            return "weekly"
        return "weekly"

    @classmethod
    def _parse_agy_usage(
        cls, raw_json_or_text: str
    ) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, dict[str, int | None]], int | None, int | None, int | None]:
        rows: list[dict[str, Any]] = []
        group_pcts: dict[str, int] = {}
        group_buckets: dict[str, dict[str, int | None]] = {}

        def _record_row(group: str, window: str, rem_str: str, resets: str = "") -> None:
            m = PCT_RE.search(rem_str or "")
            pct = int(round(float(m.group(1)))) if m else None
            wkind = cls._classify_window_kind(window)
            rows.append(
                {
                    "group": group,
                    "window": window,
                    "window_kind": wkind,
                    "remaining": rem_str or (f"{pct}%" if pct is not None else ""),
                    "pct": pct,
                    "resets_at": resets,
                }
            )
            if pct is not None:
                gl = group.lower()
                bucket_key = "gemini" if "gemini" in gl else ("third_party" if ("claude" in gl or "gpt" in gl) else "other")
                if bucket_key not in group_pcts or pct < group_pcts[bucket_key]:
                    group_pcts[bucket_key] = pct
                gb = group_buckets.setdefault(bucket_key, {"short": None, "weekly": None})
                cur_v = gb.get(wkind)
                if cur_v is None or pct < cur_v:
                    gb[wkind] = pct

        parsed_json = None
        try:
            parsed_json = json.loads(raw_json_or_text)
        except Exception:
            parsed_json = None

        if isinstance(parsed_json, dict):
            resp_txt = parsed_json.get("response") or ""
            for line in resp_txt.splitlines():
                parts = [p.strip() for p in line.split("\t")]
                if len(parts) >= 3 and parts[0]:
                    _record_row(parts[0], parts[1], parts[2], parts[3] if len(parts) >= 4 else "")
            if not rows:
                groups = ((parsed_json.get("command") or {}).get("data") or {}).get("groups") or []
                for g in groups:
                    gname = str(g.get("name") or "Quota")
                    for b in g.get("buckets") or []:
                        rem = b.get("remainingPercent")
                        if rem is None:
                            rem = b.get("remaining_percent")
                        rem_str = f"{int(round(float(rem)))}%" if isinstance(rem, (int, float)) else str(b.get("remaining") or "")
                        _record_row(gname, str(b.get("name") or b.get("id") or ""), rem_str, str(b.get("resetTime") or ""))
        else:
            for line in (raw_json_or_text or "").splitlines():
                parts = [p.strip() for p in line.split("\t")]
                if len(parts) >= 3 and parts[0]:
                    _record_row(parts[0], parts[1], parts[2], parts[3] if len(parts) >= 4 else "")

        primary_group = "gemini" if "gemini" in group_buckets else (next(iter(group_buckets), "") if group_buckets else "")
        short_pct = group_buckets[primary_group]["short"] if primary_group else None
        weekly_pct = group_buckets[primary_group]["weekly"] if primary_group else None
        if "gemini" in group_pcts:
            min_pct: int | None = group_pcts["gemini"]
        elif group_pcts:
            min_pct = min(group_pcts.values())
        else:
            min_pct = None
        return rows, group_pcts, group_buckets, min_pct, short_pct, weekly_pct

    @classmethod
    def _parse_codex_limits(
        cls, rl_result: dict[str, Any] | None
    ) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, dict[str, int | None]], int | None, int | None, int | None, str, float | None]:
        if not isinstance(rl_result, dict):
            return [], {}, {}, None, None, None, "", None
        rl = rl_result.get("rateLimits") or {}
        if not isinstance(rl, dict):
            return [], {}, {}, None, None, None, "", None
        plan = str(rl.get("planType") or "")
        credits = rl.get("credits") or {}
        balance: float | None = None
        if isinstance(credits, dict) and credits.get("hasCredits") and credits.get("balance") is not None:
            try:
                balance = round(float(credits["balance"]), 2)
            except Exception:
                balance = None
        if isinstance(credits, dict) and credits.get("unlimited"):
            return (
                [{"group": "Codex", "window": "Unlimited", "window_kind": "weekly", "remaining": "100%", "pct": 100, "resets_at": ""}],
                {"codex": 100},
                {"codex": {"short": None, "weekly": 100}},
                100,
                None,
                100,
                plan,
                balance,
            )
        if rl.get("rateLimitReachedType") or rl.get("spendControlReached"):
            return (
                [{"group": "Codex", "window": "Limit Reached", "window_kind": "short", "remaining": "0%", "pct": 0, "resets_at": ""}],
                {"codex": 0},
                {"codex": {"short": 0, "weekly": 0}},
                0,
                0,
                0,
                plan,
                balance,
            )

        rows: list[dict[str, Any]] = []
        rem_vals: list[int] = []
        short_pct: int | None = None
        weekly_pct: int | None = None
        for key, label in (("primary", "短周期额度"), ("secondary", "长周期额度")):
            bucket = rl.get(key)
            if isinstance(bucket, dict) and isinstance(bucket.get("usedPercent"), (int, float)):
                rem = max(0, min(100, int(round(100 - float(bucket["usedPercent"])))))
                rem_vals.append(rem)
                mins = bucket.get("windowDurationMins")
                wkind = cls._classify_window_kind(label, mins)
                wlabel = label
                if isinstance(mins, (int, float)) and mins > 0:
                    if mins >= 1440:
                        wlabel = f"{int(round(mins / 1440))}天周期"
                    elif mins >= 60:
                        wlabel = f"{int(round(mins / 60))}小时周期"
                if wkind == "short":
                    short_pct = rem if short_pct is None else min(short_pct, rem)
                else:
                    weekly_pct = rem if weekly_pct is None else min(weekly_pct, rem)
                rows.append(
                    {
                        "group": "Codex",
                        "window": wlabel,
                        "window_kind": wkind,
                        "remaining": f"{rem}%",
                        "pct": rem,
                        "resets_at": str(bucket.get("resetsAt") or ""),
                    }
                )
        min_pct = min(rem_vals) if rem_vals else None
        group_pcts = {"codex": min_pct} if min_pct is not None else {}
        group_buckets = {"codex": {"short": short_pct, "weekly": weekly_pct}} if rem_vals else {}
        return rows, group_pcts, group_buckets, min_pct, short_pct, weekly_pct, plan, balance

    async def _probe_gateway_balance(
        self, base_url: str, api_key: str, protocol: str = "openai"
    ) -> tuple[float | None, str]:
        """Best-effort balance query for Sub2API / NewAPI / OneAPI / OpenAI / DeepSeek relays.
        Returns (remaining_balance, currency_symbol) or (None, '$') if relay hides billing endpoints."""
        root = base_url.rstrip("/")
        for suffix in ("/v1/chat/completions", "/v1/messages", "/v1beta", "/v1"):
            if root.endswith(suffix):
                root = root[: -len(suffix)]
                break
        if not root:
            return None, "$"
        verify_ssl = not self._is_ip_or_local(root)
        trust_env = not self._is_domestic_url(root)
        headers = {"Authorization": f"Bearer {api_key.strip()}"}
        try:
            async with httpx.AsyncClient(timeout=5.0, verify=verify_ssl, trust_env=trust_env) as client:
                # 1. OpenAI / OneAPI / NewAPI / Sub2API standard billing subscription + usage
                try:
                    sub_r = await client.get(f"{root}/v1/dashboard/billing/subscription", headers=headers)
                    if sub_r.status_code == 200:
                        sub = sub_r.json()
                        hard = sub.get("hard_limit_usd")
                        if hard is None:
                            hard = sub.get("system_hard_limit_usd")
                        if isinstance(hard, (int, float)):
                            now_t = time.localtime()
                            end_d = time.strftime("%Y-%m-%d", now_t)
                            start_d = time.strftime("%Y-%m-01", now_t)
                            used = 0.0
                            try:
                                us_r = await client.get(
                                    f"{root}/v1/dashboard/billing/usage?start_date={start_d}&end_date={end_d}",
                                    headers=headers,
                                )
                                if us_r.status_code == 200:
                                    tu = us_r.json().get("total_usage")
                                    if isinstance(tu, (int, float)):
                                        used = float(tu) / 100.0
                            except Exception:
                                pass
                            return round(max(0.0, float(hard) - used), 2), "$"
                except Exception:
                    pass

                # 2. Credit grants endpoint (OpenAI / OpenRouter / Relay)
                for path in ("/v1/dashboard/billing/credit_grants", "/dashboard/billing/credit_grants"):
                    try:
                        r = await client.get(f"{root}{path}", headers=headers)
                        if r.status_code == 200:
                            d = r.json()
                            avail = d.get("total_available")
                            if isinstance(avail, (int, float)):
                                return round(max(0.0, float(avail)), 2), "$"
                    except Exception:
                        pass

                # 3. DeepSeek / Sub2API / custom user balance endpoints
                for path in ("/user/balance", "/v1/user/balance", "/api/user/balance"):
                    try:
                        r = await client.get(f"{root}{path}", headers=headers)
                        if r.status_code == 200:
                            d = r.json()
                            infos = d.get("balance_infos")
                            if isinstance(infos, list) and infos:
                                cur = str(infos[0].get("currency") or "USD").upper()
                                sym = "¥" if cur == "CNY" else "$"
                                val = float(infos[0].get("total_balance") or 0)
                                return round(max(0.0, val), 2), sym
                            for key in ("balance", "remaining", "remaining_balance", "quota"):
                                if isinstance(d.get(key), (int, float)):
                                    return round(max(0.0, float(d[key])), 2), "$"
                    except Exception:
                        pass
        except Exception:
            pass
        return None, "$"

    @classmethod
    def _parse_muse_usage(
        cls, raw_text: str
    ) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, dict[str, int | None]], int | None, int | None, int | None, str]:
        """Parse `muse usage` output for any 5h/weekly remaining percentages and optional account email."""
        rows: list[dict[str, Any]] = []
        rem_vals: list[int] = []
        short_pct: int | None = None
        weekly_pct: int | None = None
        email = ""
        m_em = re.search(r"([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})", raw_text or "")
        if m_em:
            email = m_em.group(1)
        for line in (raw_text or "").splitlines():
            clean = line.strip()
            if not clean:
                continue
            m = PCT_RE.search(clean)
            if not m:
                continue
            raw_pct = float(m.group(1))
            low = clean.lower()
            is_used = ("used" in low or "已用" in low) and ("remain" not in low and "left" not in low and "剩余" not in low)
            pct = max(0, min(100, int(round(100.0 - raw_pct if is_used else raw_pct))))
            wkind = cls._classify_window_kind(clean)
            wlabel = "5小时周期" if wkind == "short" else "周/长周期"
            if wkind == "short":
                short_pct = pct if short_pct is None else min(short_pct, pct)
            else:
                weekly_pct = pct if weekly_pct is None else min(weekly_pct, pct)
            rem_vals.append(pct)
            rows.append(
                {
                    "group": "Muse",
                    "window": wlabel,
                    "window_kind": wkind,
                    "remaining": f"{pct}%",
                    "pct": pct,
                    "resets_at": "",
                }
            )
        min_pct = min(rem_vals) if rem_vals else None
        gpcts = {"muse": min_pct} if min_pct is not None else {}
        gbuckets = {"muse": {"short": short_pct, "weekly": weekly_pct}} if rem_vals else {}
        return rows, gpcts, gbuckets, min_pct, short_pct, weekly_pct, email

    async def _probe_deepseek_balance(self, api_key: str, base_url: str = "") -> tuple[float | None, str]:
        """Query DeepSeek official `/user/balance` API (direct domestic connection bypassing system proxy)."""
        root = (base_url or "https://api.deepseek.com").rstrip("/")
        for suf in ("/v1/chat/completions", "/chat/completions", "/v1"):
            if root.endswith(suf):
                root = root[: -len(suf)]
                break
        if not root:
            root = "https://api.deepseek.com"
        verify_ssl = not self._is_ip_or_local(root)
        trust_env = not self._is_domestic_url(root)
        try:
            async with httpx.AsyncClient(timeout=6.0, verify=verify_ssl, trust_env=trust_env) as client:
                r = await client.get(
                    f"{root}/user/balance",
                    headers={"Authorization": f"Bearer {api_key.strip()}", "Accept": "application/json"},
                )
                if r.status_code == 200:
                    d = r.json()
                    infos = d.get("balance_infos")
                    if isinstance(infos, list) and infos:
                        # Prefer CNY when present, otherwise first entry
                        chosen = next((x for x in infos if str(x.get("currency") or "").upper() == "CNY"), infos[0])
                        cur = str(chosen.get("currency") or "CNY").upper()
                        sym = "¥" if cur == "CNY" else "$"
                        val = float(chosen.get("total_balance") or 0.0)
                        if d.get("is_available") is False:
                            val = 0.0
                        return round(max(0.0, val), 2), sym
                    if d.get("is_available") is False:
                        return 0.0, "¥"
        except Exception:
            pass
        return None, "¥"

    async def _probe_codex_rpc_oneshot(
        self, env: dict[str, str], profile_id: str = "default", timeout: float = 10.0
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        exe = find_codex_exe()
        if not exe:
            return None, None
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        cmd = [*self._codex_cmd_prefix(exe, profile_id), "app-server", "--stdio"]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
            limit=8 * 1024 * 1024,
        )

        async def _rpc(req_id: int, method: str, params: dict[str, Any]) -> dict[str, Any]:
            assert proc.stdin and proc.stdout
            proc.stdin.write((json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}) + "\n").encode("utf-8"))
            await proc.stdin.drain()
            while True:
                line = await proc.stdout.readline()
                if not line:
                    return {}
                try:
                    obj = json.loads(line.decode("utf-8", errors="replace"))
                except Exception:
                    continue
                if obj.get("id") == req_id:
                    return obj.get("result") or {}

        try:
            await asyncio.wait_for(_rpc(1, "initialize", {"clientInfo": {"name": "aether-probe", "version": "1.0"}}), timeout=timeout)
            assert proc.stdin
            proc.stdin.write((json.dumps({"jsonrpc": "2.0", "method": "initialized", "params": {}}) + "\n").encode("utf-8"))
            await proc.stdin.drain()
            acc = await asyncio.wait_for(_rpc(2, "account/read", {}), timeout=timeout)
            rl = None
            try:
                rl = await asyncio.wait_for(_rpc(3, "account/rateLimits/read", {}), timeout=timeout)
            except Exception:
                rl = None
            return acc, rl
        except Exception:
            return None, None
        finally:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), timeout=1.5)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    async def probe_profile(self, engine: str, profile_id: str, *, save: bool = True) -> dict[str, Any] | None:
        p = self._find_profile(engine, profile_id)
        if not p:
            return None
        env = self._build_env(engine, profile_id)
        now = time.time()

        # Check Sub2API / third-party compatible gateway mode first (works for both Antigravity & Codex!)
        gw = self._read_gateway_config(engine, profile_id)
        if gw and p.get("auth_type") == "gateway":
            host = (urlparse(gw["base_url"]).netloc or gw["base_url"]).strip()
            k = gw["api_key"].strip()
            masked = f"{k[:5]}...{k[-4:]}" if len(k) > 10 else "已配密钥"
            proto = str(gw.get("protocol") or "openai").upper()
            bal, sym = await self._probe_gateway_balance(gw["base_url"], k, proto.lower())
            p["last_signed_in"] = True
            p["last_email"] = f"{host} ({masked})"
            p["last_plan"] = f"Sub2API / 中转 ({proto})" + (f" · {gw['model']}" if gw.get("model") else "")
            p["last_usage"] = []
            p["last_group_pcts"] = {}
            p["last_group_buckets"] = {}
            p["last_min_pct"] = None
            p["last_short_pct"] = None
            p["last_weekly_pct"] = None
            p["last_balance"] = bal
            p["last_balance_currency"] = sym
            if bal is not None and bal > float(self._state[engine].get("api_balance_threshold", 1.0)):
                p["cooldown_until"] = 0.0
            p["last_checked_at"] = now
            if engine in EXTRA_POOL_ENGINES and self._state[engine]["active_id"] == profile_id:
                self._sync_adapter_profile_config(engine)
            if save:
                self._save_state()
            return p

        if engine == "antigravity":
            # WSL 2 isolated official Google OAuth slot (100% isolated from Windows Credential Manager & Desktop!)
            if p.get("auth_type") == "wsl_oauth" and p.get("wsl_user"):
                wsl_user = str(p["wsl_user"]).strip()
                wsl_st = await self.wsl_mgr.get_status(force=False)
                if not wsl_st.get("sandbox_ready"):
                    p["last_signed_in"] = False
                    p["last_plan"] = "WSL 2 沙盒未就绪"
                    p["last_checked_at"] = now
                    if save:
                        self._save_state()
                    return p
                try:
                    rc, out, err = await self.wsl_mgr.run_agy_cli(wsl_user, ["login", "--status"], timeout=18.0)
                except Exception:
                    return p
                # Preserve previously known sign-in state on transient cold-start timeout
                if rc == -1 and err == "timeout":
                    return p
                signed_in = rc == 0 and "signed in" in (out + " " + err).lower()
                p["last_signed_in"] = signed_in
                if signed_in:
                    m = EMAIL_RE.search(out or err)
                    if m:
                        p["last_email"] = m.group(1).strip()
                    p["last_plan"] = "Google 官方账号 · WSL 2 独立隔离"
                    try:
                        rc_u, out_u, _ = await self.wsl_mgr.run_agy_cli(wsl_user, ["usage", "--json"], timeout=18.0)
                    except Exception:
                        rc_u, out_u = -1, ""
                    if rc_u == 0 and out_u:
                        rows, gpcts, gbuckets, min_pct, short_pct, weekly_pct = self._parse_agy_usage(out_u)
                        p["last_usage"] = rows
                        p["last_group_pcts"] = gpcts
                        p["last_group_buckets"] = gbuckets
                        p["last_min_pct"] = min_pct
                        p["last_short_pct"] = short_pct
                        p["last_weekly_pct"] = weekly_pct
                        p["last_balance"] = None
                        if self._evaluate_profile_health(engine, p)["healthy"]:
                            p["cooldown_until"] = 0.0
                else:
                    p["last_email"] = ""
                    p["last_plan"] = "WSL 2 独立隔离（未登录）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                p["last_checked_at"] = now
                if save:
                    self._save_state()
                return p

            # BYOK Gemini API Key mode (when explicitly configured on this slot)
            byok_key = self._read_agy_byok_key(profile_id)
            if byok_key and (p.get("auth_type") == "api_key" or profile_id != "default"):
                masked = f"{byok_key[:6]}...{byok_key[-4:]}" if len(byok_key) > 12 else "已配置"
                p["auth_type"] = "api_key"
                p["last_signed_in"] = True
                p["last_email"] = f"Gemini API ({masked})"
                p["last_plan"] = "官方 API Key · 零干扰隔离"
                p["last_usage"] = []
                p["last_group_pcts"] = {}
                p["last_group_buckets"] = {}
                p["last_min_pct"] = None
                p["last_short_pct"] = None
                p["last_weekly_pct"] = None
                p["last_balance"] = None
                p["last_checked_at"] = now
                if save:
                    self._save_state()
                return p

            # Never let unconfigured Antigravity backup slots fall through to Windows `agy.exe`,
            # which would falsely mirror the Windows Desktop account!
            if profile_id != "default":
                p["last_signed_in"] = False
                p["last_email"] = ""
                p["last_plan"] = "待接入（请点击「独立登录 (WSL2)」「API Key」或「中转」）"
                p["last_usage"] = []
                p["last_group_pcts"] = {}
                p["last_group_buckets"] = {}
                p["last_min_pct"] = None
                p["last_short_pct"] = None
                p["last_weekly_pct"] = None
                p["last_balance"] = None
                p["last_checked_at"] = now
                if save:
                    self._save_state()
                return p

            exe = find_agy_exe()
            if not exe:
                return p
            rc, out, err = await self._run_cmd([exe, "login", "--status"], env=env, timeout=10.0)
            signed_in = rc == 0 and "signed in" in (out + " " + err).lower()
            p["last_signed_in"] = signed_in
            if signed_in:
                m = EMAIL_RE.search(out or err)
                if m:
                    p["last_email"] = m.group(1).strip()
                p["last_plan"] = "Google 官方账号"
                rc_u, out_u, _ = await self._run_cmd([exe, "usage", "--json"], env=env, timeout=14.0)
                if rc_u == 0 and out_u:
                    rows, gpcts, gbuckets, min_pct, short_pct, weekly_pct = self._parse_agy_usage(out_u)
                    p["last_usage"] = rows
                    p["last_group_pcts"] = gpcts
                    p["last_group_buckets"] = gbuckets
                    p["last_min_pct"] = min_pct
                    p["last_short_pct"] = short_pct
                    p["last_weekly_pct"] = weekly_pct
                    p["last_balance"] = None
                    if self._evaluate_profile_health(engine, p)["healthy"]:
                        p["cooldown_until"] = 0.0
            else:
                p["last_email"] = ""
                p["last_plan"] = ""
                p["last_usage"] = []
                p["last_group_pcts"] = {}
                p["last_group_buckets"] = {}
                p["last_min_pct"] = None
                p["last_short_pct"] = None
                p["last_weekly_pct"] = None
                p["last_balance"] = None
            p["last_checked_at"] = now

        elif engine == "codex":
            exe = find_codex_exe()
            if not exe:
                return p
            is_active = self._state["codex"]["active_id"] == profile_id
            acc_res: dict[str, Any] | None = None
            rl_res: dict[str, Any] | None = None

            if is_active and self.codex.is_running():
                acc_res, rl_res = await self.codex.read_account_and_limits()
            else:
                # Lightweight check first so brand-new empty profiles don't even spawn app-server
                rc_s, out_s, err_s = await self._run_cmd(
                    [*self._codex_cmd_prefix(exe, profile_id), "login", "status"], env=env, timeout=8.0
                )
                status_txt = (out_s + " " + err_s).lower()
                pdir = self._profile_dir("codex", profile_id)
                has_cfg = bool(pdir is None or (pdir / "auth.json").is_file() or (pdir / "config.toml").is_file())
                if rc_s == 0 or ("logged in" in status_txt) or has_cfg:
                    acc_res, rl_res = await self._probe_codex_rpc_oneshot(env, profile_id=profile_id, timeout=10.0)
                else:
                    acc_res, rl_res = None, None

            if acc_res is not None:
                acc_obj = acc_res.get("account") if isinstance(acc_res, dict) else None
                requires_auth = bool(acc_res.get("requiresOpenaiAuth", True)) if isinstance(acc_res, dict) else True
                rows, gpcts, gbuckets, min_pct, short_pct, weekly_pct, plan, balance = self._parse_codex_limits(rl_res)
                if isinstance(acc_obj, dict) and (acc_obj.get("email") or acc_obj.get("type")):
                    p["last_signed_in"] = True
                    p["last_email"] = str(acc_obj.get("email") or acc_obj.get("type") or "ChatGPT")
                    p["last_plan"] = plan or str(acc_obj.get("planType") or acc_obj.get("type") or "ChatGPT")
                elif not requires_auth:
                    p["last_signed_in"] = True
                    p["last_email"] = "API / 网关已连"
                    p["last_plan"] = plan or "API"
                else:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = ""
                p["last_usage"] = rows
                p["last_group_pcts"] = gpcts
                p["last_group_buckets"] = gbuckets
                p["last_min_pct"] = min_pct
                p["last_short_pct"] = short_pct
                p["last_weekly_pct"] = weekly_pct
                p["last_balance"] = balance
                p["last_balance_currency"] = "$"
                if self._evaluate_profile_health(engine, p)["healthy"]:
                    p["cooldown_until"] = 0.0
            else:
                p["last_signed_in"] = False
                p["last_email"] = ""
                p["last_plan"] = ""
                p["last_usage"] = []
                p["last_group_pcts"] = {}
                p["last_group_buckets"] = {}
                p["last_min_pct"] = None
                p["last_short_pct"] = None
                p["last_weekly_pct"] = None
                p["last_balance"] = None
            p["last_checked_at"] = now

        elif engine in EXTRA_POOL_ENGINES:
            spec = EXTRA_SPECS[engine]
            apicfg = self._read_api_config(engine, profile_id)
            if p.get("auth_type") == "api_key" or engine in ("deepseek", "doubao"):
                if apicfg and (apicfg.get("api_key") or "").strip():
                    k = apicfg["api_key"].strip()
                    base = str(apicfg.get("base_url") or spec["default_base_url"]).strip()
                    mdl = str(apicfg.get("model") or "").strip()
                    host = (urlparse(base).netloc or base).strip()
                    masked = f"{k[:5]}...{k[-4:]}" if len(k) > 10 else "已配密钥"
                    bal: float | None = None
                    sym = "¥" if engine in ("deepseek", "doubao") else "$"
                    if engine == "deepseek" or "api.deepseek.com" in base.lower():
                        bal, sym = await self._probe_deepseek_balance(k, base)
                    elif base != spec["default_base_url"]:
                        bal, sym = await self._probe_gateway_balance(base, k, str(apicfg.get("protocol") or spec["protocol"]))
                    p["auth_type"] = "api_key"
                    p["last_signed_in"] = True
                    p["last_email"] = f"{host} ({masked})" if host else f"API Key ({masked})"
                    p["last_plan"] = f"{ENGINE_FRIENDLY_NAMES.get(engine, engine)} 官方 API" + (f" · {mdl}" if mdl else "")
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = bal
                    p["last_balance_currency"] = sym
                    if bal is not None and bal > float(self._state[engine].get("api_balance_threshold", 1.0)):
                        p["cooldown_until"] = 0.0
                else:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = "待配置（点击「API Key」或「Sub2API / 中转」接入）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                p["last_checked_at"] = now

            elif engine == "claude":
                cli_exe = _find_cli(spec["cli_candidates"], "", engine="claude")
                pdir = self._profile_dir("claude", profile_id)
                # Fast-skip cold 11s `claude auth status` on brand-new empty isolated backup folders!
                empty_backup = False
                if pdir is not None:
                    non_meta = [
                        f for f in pdir.iterdir()
                        if f.name not in ("gateway.json", "api_config.json")
                    ]
                    empty_backup = len(non_meta) == 0
                if not cli_exe:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = "尚未安装 Claude Code CLI（上方可一键安装）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                elif empty_backup:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = "独立隔离目录（未登录，点击「Claude 官方登录」即可独立授权）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                else:
                    rc, out, _ = await self._run_cmd([cli_exe, "auth", "status"], env=env, timeout=25.0)
                    signed_in = False
                    email_val = ""
                    plan_val = ""
                    if out:
                        lb, rb = out.find("{"), out.rfind("}")
                        if lb >= 0 and rb > lb:
                            try:
                                d = json.loads(out[lb : rb + 1])
                                if isinstance(d, dict) and d.get("loggedIn"):
                                    signed_in = True
                                    email_val = str(d.get("email") or d.get("accountEmail") or "")
                                    sub_t = str(d.get("subscriptionType") or d.get("plan") or d.get("authMethod") or "OAuth")
                                    iso_tag = " · 独立目录隔离" if profile_id != "default" else ""
                                    plan_val = f"Claude 官方账号 ({sub_t}){iso_tag}"
                            except Exception:
                                pass
                    p["last_signed_in"] = signed_in
                    p["last_email"] = email_val or ("Claude OAuth 已登录" if signed_in else "")
                    p["last_plan"] = plan_val if signed_in else "未登录（点击「Claude 官方登录」授权）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                    if signed_in:
                        p["cooldown_until"] = 0.0
                p["last_checked_at"] = now

            elif engine == "muse":
                cli_exe = _find_cli(spec["cli_candidates"], "", engine="muse")
                pdir = self._profile_dir("muse", profile_id)
                empty_backup = bool(pdir is not None and not (pdir / "muse" / "auth.json").is_file())
                if not cli_exe:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = "尚未安装 Muse Code CLI（上方可一键安装）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                elif empty_backup:
                    p["last_signed_in"] = False
                    p["last_email"] = ""
                    p["last_plan"] = "独立隔离目录（未登录，点击「Meta 官方登录」即可独立授权）"
                    p["last_usage"] = []
                    p["last_group_pcts"] = {}
                    p["last_group_buckets"] = {}
                    p["last_min_pct"] = None
                    p["last_short_pct"] = None
                    p["last_weekly_pct"] = None
                    p["last_balance"] = None
                else:
                    rc, out, err = await self._run_cmd([cli_exe, "usage"], env=env, timeout=12.0)
                    comb = f"{out}\n{err}".strip()
                    low = comb.lower()
                    signed_in = rc == 0 and ("not logged in" not in low) and ("run muse login" not in low)
                    p["last_signed_in"] = signed_in
                    if signed_in:
                        rows, gpcts, gbuckets, min_pct, short_pct, weekly_pct, em = self._parse_muse_usage(comb)
                        iso_tag = " · 独立目录隔离" if profile_id != "default" else ""
                        p["last_email"] = em or "Meta 官方账号已登录"
                        p["last_plan"] = f"Meta Muse 官方账号{iso_tag}"
                        p["last_usage"] = rows
                        p["last_group_pcts"] = gpcts
                        p["last_group_buckets"] = gbuckets
                        p["last_min_pct"] = min_pct
                        p["last_short_pct"] = short_pct
                        p["last_weekly_pct"] = weekly_pct
                        p["last_balance"] = None
                        if self._evaluate_profile_health(engine, p)["healthy"]:
                            p["cooldown_until"] = 0.0
                    else:
                        p["last_email"] = ""
                        p["last_plan"] = "未登录（点击「Meta 官方登录」授权）"
                        p["last_usage"] = []
                        p["last_group_pcts"] = {}
                        p["last_group_buckets"] = {}
                        p["last_min_pct"] = None
                        p["last_short_pct"] = None
                        p["last_weekly_pct"] = None
                        p["last_balance"] = None
                p["last_checked_at"] = now

            if self._state[engine]["active_id"] == profile_id:
                self._sync_adapter_profile_config(engine)

        if save:
            self._save_state()
        return p

    async def refresh_all_profiles(self, engine: str) -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        pids = [p["id"] for p in self._state[engine]["profiles"]]
        await asyncio.gather(
            *(self.probe_profile(engine, pid, save=False) for pid in pids),
            return_exceptions=True,
        )
        self._save_state()
        await self._broadcast_pool(engine)
        try:
            await self.reconcile_auto_switch(engine)
        except Exception:
            pass
        return self.get_pool_view(engine)

    # ---------- Official Login / Logout per Profile ----------

    async def _watch_login_process(self, engine: str, profile_id: str, proc: subprocess.Popen[Any]) -> None:
        try:
            deadline = time.monotonic() + 300.0
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    break
                await asyncio.sleep(1.0)
            p = await self.probe_profile(engine, profile_id, save=True)
            await self._broadcast_pool(engine)
            if p and p.get("last_signed_in"):
                # If this is currently the active profile, restart/sync adapter to pick up fresh credentials
                if self._state[engine]["active_id"] == profile_id:
                    self._sync_adapter_profile_config(engine)
                    if engine == "antigravity":
                        await self.agy.restart()
                    elif engine == "codex":
                        await self.codex.restart()
                    elif engine in EXTRA_POOL_ENGINES:
                        await self.broadcast({"type": "engine_auth_updated", "engine": engine})
                await self.broadcast(
                    {
                        "type": "account_login_completed",
                        "engine": engine,
                        "profile_id": profile_id,
                        "label": p["label"],
                        "email": p.get("last_email") or "",
                        "min_pct": p.get("last_min_pct"),
                    }
                )
        except asyncio.CancelledError:
            pass
        except Exception:
            pass

    async def start_agy_wsl_login(self, profile_id: str) -> dict[str, Any]:
        """Start official Google OAuth login inside an isolated WSL 2 Linux user for ANY Antigravity slot
        (including 'default' if the user wants even the default slot 100% detached from Windows Desktop).
        NEVER touches Windows Credential Manager or external Antigravity Desktop."""
        p = self._find_profile("antigravity", profile_id)
        if not p:
            raise ValueError("未找到对应账号槽位")
        return await self.wsl_mgr.start_oauth_login(profile_id)

    async def submit_agy_wsl_login(self, profile_id: str, code: str) -> dict[str, Any]:
        """Finish official WSL 2 Google OAuth login by submitting the pasted authorization code/URL."""
        p = self._find_profile("antigravity", profile_id)
        if not p:
            raise ValueError("未找到对应账号槽位")
        res = await self.wsl_mgr.submit_oauth_code(profile_id, code)
        # Clear any old gateway / BYOK overrides on this slot
        gf = get_data_dir() / "profiles" / "antigravity" / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        pdir = self._profile_dir("antigravity", profile_id)
        if pdir and (pdir / "byok.json").is_file():
            (pdir / "byok.json").unlink(missing_ok=True)

        p["auth_type"] = "wsl_oauth"
        p["wsl_user"] = res["wsl_user"]
        p["cooldown_until"] = 0.0
        self._save_state()

        await self.probe_profile("antigravity", profile_id, save=True)
        if self._state["antigravity"]["active_id"] == profile_id:
            self._sync_adapter_profile_config("antigravity")
            await self.agy.restart()
        pool = self.get_pool_view("antigravity")
        await self._broadcast_pool("antigravity")
        if p.get("last_signed_in"):
            await self.broadcast(
                {
                    "type": "account_login_completed",
                    "engine": "antigravity",
                    "profile_id": profile_id,
                    "label": p["label"],
                    "email": p.get("last_email") or "",
                    "min_pct": p.get("last_min_pct"),
                }
            )
        return {
            "ok": True,
            "profile_id": profile_id,
            "email": p.get("last_email") or "",
            "min_pct": p.get("last_min_pct"),
            "pool": pool,
        }

    async def cancel_agy_wsl_login(self, profile_id: str) -> dict[str, Any]:
        await self.wsl_mgr.cancel_oauth_login(profile_id)
        return {"ok": True}

    async def follow_agy_desktop_default(self) -> dict[str, Any]:
        """Switch the 'default' Antigravity slot back to read-only reuse of the existing Windows Desktop login.
        NEVER launches a browser login flow and NEVER modifies Windows Credential Manager."""
        p = self._find_profile("antigravity", "default")
        if not p:
            raise ValueError("未找到系统默认槽位")
        await self.wsl_mgr.cancel_oauth_login("default")
        gf = get_data_dir() / "profiles" / "antigravity" / "default" / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        p["auth_type"] = "oauth"
        p["cooldown_until"] = 0.0
        self._save_state()

        await self.probe_profile("antigravity", "default", save=True)
        if self._state["antigravity"]["active_id"] == "default":
            self._sync_adapter_profile_config("antigravity")
            await self.agy.restart()
        pool = self.get_pool_view("antigravity")
        await self._broadcast_pool("antigravity")
        return {
            "ok": True,
            "signed_in": bool(p.get("last_signed_in")),
            "email": p.get("last_email") or "",
            "pool": pool,
        }

    async def login_agy_profile_api_key(self, profile_id: str, api_key: str) -> dict[str, Any]:
        """Configure an isolated BYOK Gemini API Key backup slot for Antigravity.
        Uses official `modelProvider: "gemini"` + `GEMINI_API_KEY` inside the isolated profile dir,
        NEVER touching Windows Credential Manager or external Antigravity Desktop."""
        if profile_id == "default":
            raise ValueError("主账号直接复用本机 Antigravity 登录态；请先添加一个独立备用槽再绑定 Gemini API Key")
        p = self._find_profile("antigravity", profile_id)
        if not p:
            raise ValueError("未找到对应备用槽")
        clean_key = (api_key or "").strip()
        if not clean_key:
            raise ValueError("请输入有效的 Gemini API Key")
        pdir = self._profile_dir("antigravity", profile_id)
        assert pdir is not None
        (pdir / "byok.json").write_text(
            json.dumps({"gemini_api_key": clean_key}, ensure_ascii=False), encoding="utf-8"
        )
        # Official Antigravity CLI BYOK settings file under isolated USERPROFILE
        settings_dir = pdir / ".gemini" / "antigravity-cli"
        settings_dir.mkdir(parents=True, exist_ok=True)
        settings_file = settings_dir / "settings.json"
        cur_cfg: dict[str, Any] = {}
        if settings_file.is_file():
            try:
                cur_cfg = json.loads(settings_file.read_text(encoding="utf-8"))
            except Exception:
                cur_cfg = {}
        cur_cfg["modelProvider"] = "gemini"
        settings_file.write_text(json.dumps(cur_cfg, ensure_ascii=False, indent=2), encoding="utf-8")
        # Clear any old gateway config on this slot so BYOK mode takes precedence cleanly
        gf = get_data_dir() / "profiles" / "antigravity" / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        p["auth_type"] = "api_key"
        p["cooldown_until"] = 0.0

        if self._state["antigravity"]["active_id"] == profile_id:
            self._sync_adapter_profile_config("antigravity")
            await self.agy.restart()
        await self.probe_profile("antigravity", profile_id, save=True)
        await self._broadcast_pool("antigravity")
        return {"ok": True, "pool": self.get_pool_view("antigravity")}

    async def configure_gateway_profile(
        self,
        engine: str,
        profile_id: str,
        *,
        base_url: str,
        api_key: str,
        protocol: str = "openai",
        model: str = "",
    ) -> dict[str, Any]:
        """Configure a Sub2API or third-party OpenAI/Gemini/Anthropic relay for ANY Antigravity or Codex slot.
        100% isolated from Windows Credential Manager and external desktop apps."""
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号槽位")
        clean_base = (base_url or "").strip().rstrip("/")
        saved_gw = self._read_gateway_config(engine, profile_id) or {}
        clean_key = (api_key or saved_gw.get("api_key") or "").strip()
        if not clean_base or not clean_key:
            raise ValueError("请填写中转网关地址（Base URL）与 API Key")
        if not clean_base.startswith(("http://", "https://")):
            clean_base = "https://" + clean_base
        proto = (protocol or "openai").strip().lower()
        if proto not in ("openai", "anthropic", "gemini"):
            proto = "openai"
        gf = self._gateway_file(engine, profile_id)
        gf.write_text(
            json.dumps(
                {
                    "base_url": clean_base,
                    "api_key": clean_key,
                    "protocol": proto,
                    "model": (model or "").strip(),
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        af = get_data_dir() / "profiles" / engine / profile_id / "api_config.json"
        if af.is_file():
            af.unlink(missing_ok=True)
        p["auth_type"] = "gateway"
        p["cooldown_until"] = 0.0
        await self.probe_profile(engine, profile_id, save=True)
        if self._state[engine]["active_id"] == profile_id:
            self._sync_adapter_profile_config(engine)
            if engine in EXTRA_POOL_ENGINES and self.extra is not None:
                await self.extra.refresh_remote_models_async(engine)
            await self.broadcast({"type": "engine_auth_updated", "engine": engine})
        await self._broadcast_pool(engine)
        return {"ok": True, "pool": self.get_pool_view(engine)}

    async def login_extra_profile_api_key(
        self,
        engine: str,
        profile_id: str,
        *,
        api_key: str,
        base_url: str = "",
        protocol: str = "",
        model: str = "",
    ) -> dict[str, Any]:
        """Configure an isolated official API Key profile for Claude / Muse / DeepSeek / Doubao."""
        if engine not in EXTRA_POOL_ENGINES:
            raise ValueError(f"Unsupported extra engine: {engine}")
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号槽位")
        spec = EXTRA_SPECS[engine]
        saved_api = self._read_api_config(engine, profile_id) or {}
        clean_key = (api_key or saved_api.get("api_key") or "").strip()
        if not clean_key:
            raise ValueError("请输入有效的 API Key")
        clean_base = (base_url or spec["default_base_url"]).strip().rstrip("/")
        if not clean_base.startswith(("http://", "https://")):
            clean_base = "https://" + clean_base
        proto = (protocol or spec["protocol"]).strip().lower()
        if proto not in ("openai", "anthropic"):
            proto = spec["protocol"]
        clean_model = (model or "").strip()

        # Smart diagnosis for UUID pasted into DeepSeek official URL
        is_uuid = bool(re.match(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", clean_key))
        if "api.deepseek.com" in clean_base.lower() and is_uuid:
            raise ValueError(
                "密钥格式不匹配：你填入的是 36 位 UUID（通常是火山方舟/豆包 API Key），"
                "而 DeepSeek 官方 Key 以 sk- 开头。若使用火山方舟托管 DeepSeek，请将地址改为 https://ark.cn-beijing.volces.com/api/v3。"
            )

        af = self._api_config_file(engine, profile_id)
        af.write_text(
            json.dumps(
                {
                    "api_key": clean_key,
                    "base_url": clean_base,
                    "protocol": proto,
                    "model": clean_model,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        gf = get_data_dir() / "profiles" / engine / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        p["auth_type"] = "api_key"
        p["cooldown_until"] = 0.0
        await self.probe_profile(engine, profile_id, save=True)
        if self._state[engine]["active_id"] == profile_id:
            self._sync_adapter_profile_config(engine)
            if engine in EXTRA_POOL_ENGINES and self.extra is not None:
                await self.extra.refresh_remote_models_async(engine)
            await self.broadcast({"type": "engine_auth_updated", "engine": engine})
        await self._broadcast_pool(engine)
        return {"ok": True, "pool": self.get_pool_view(engine)}

    async def test_profile_connection(
        self,
        engine: str,
        profile_id: str,
        *,
        mode: str = "gateway",
        base_url: str = "",
        api_key: str = "",
        protocol: str = "",
        model: str = "",
    ) -> dict[str, Any]:
        if mode == "api_key" and engine in EXTRA_POOL_ENGINES and self.extra is not None:
            saved = self._read_api_config(engine, profile_id) or {}
            spec = EXTRA_SPECS[engine]
            res = await self.extra.test_connection(
                engine,
                {
                    "api_key": (api_key or saved.get("api_key") or "").strip(),
                    "base_url": (base_url or saved.get("base_url") or spec["default_base_url"]).strip(),
                    "model": (model or saved.get("model") or spec["default_model"]).strip(),
                    "protocol": (protocol or saved.get("protocol") or spec["protocol"]).strip(),
                },
            )
            return {"ok": bool(res.get("ok")), "detail": str(res.get("message") or "")}
        return await self.test_gateway_profile(
            engine,
            profile_id,
            base_url=base_url,
            api_key=api_key,
            protocol=protocol or (EXTRA_SPECS[engine]["protocol"] if engine in EXTRA_SPECS else "openai"),
        )

    async def test_gateway_profile(
        self,
        engine: str,
        profile_id: str,
        *,
        base_url: str = "",
        api_key: str = "",
        protocol: str = "openai",
    ) -> dict[str, Any]:
        saved = self._read_gateway_config(engine, profile_id) or {}
        clean_base = (base_url or saved.get("base_url") or "").strip().rstrip("/")
        clean_key = (api_key or saved.get("api_key") or "").strip()
        proto = (protocol or saved.get("protocol") or "openai").strip().lower()
        if not clean_base or not clean_key:
            return {"ok": False, "detail": "请先填写中转网关 Base URL 与 API Key"}
        if not clean_base.startswith(("http://", "https://")):
            clean_base = "https://" + clean_base

        t0 = time.perf_counter()
        verify_ssl = not self._is_ip_or_local(clean_base)
        try:
            async with httpx.AsyncClient(timeout=12.0, verify=verify_ssl, trust_env=True) as client:
                if proto == "gemini":
                    url = f"{clean_base}/v1beta/models?key={clean_key}" if "/v1beta" not in clean_base else f"{clean_base}/models?key={clean_key}"
                    resp = await client.get(url)
                elif proto == "anthropic":
                    url = f"{clean_base}/v1/models" if not clean_base.endswith("/v1") else f"{clean_base}/models"
                    resp = await client.get(url, headers={"x-api-key": clean_key, "anthropic-version": "2023-06-01"})
                else:
                    url = f"{clean_base}/models" if clean_base.endswith("/v1") else f"{clean_base}/v1/models"
                    resp = await client.get(url, headers={"Authorization": f"Bearer {clean_key}"})
                ms = int((time.perf_counter() - t0) * 1000)
                if resp.status_code < 400:
                    cnt = 0
                    try:
                        d = resp.json()
                        cnt = len(d.get("data") or d.get("models") or [])
                    except Exception:
                        pass
                    return {"ok": True, "latency_ms": ms, "detail": f"网关连通正常（{ms}ms{f' · 发现 {cnt} 个模型' if cnt else ''}）"}
                err_txt = resp.text[:160].strip()
                return {"ok": False, "latency_ms": ms, "detail": f"HTTP {resp.status_code}: {err_txt}"}
        except Exception as exc:
            return {"ok": False, "detail": f"连接失败：{exc}"}

    async def send_gateway_turn(
        self,
        engine: str,
        *,
        prompt_text: str,
        attachments: list[dict[str, Any]],
        model: str,
        effort: str = "medium",
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        """Execute a live streaming turn through the active profile's Sub2API / relay gateway."""
        gw = self.get_active_gateway_config(engine)
        if not gw:
            raise RuntimeError("当前槽位未配置中转网关")
        base = gw["base_url"].rstrip("/")
        api_key = gw["api_key"].strip()
        proto = str(gw.get("protocol") or "openai").lower()
        use_model = (gw.get("model") or "").strip() or model

        full_text = prompt_text
        att_block = format_attachments_for_prompt(attachments)
        if att_block:
            full_text = f"{prompt_text}\n\n{att_block}"

        verify_ssl = not self._is_ip_or_local(base)
        text_buf: list[str] = []
        think_buf: list[str] = []
        focus_cleared = [False]

        async def _clear_wait_focus() -> None:
            if not focus_cleared[0] and on_progress:
                focus_cleared[0] = True
                await on_progress({"focus": ""})

        async def _emit_thinking(chunk_txt: str) -> None:
            await _clear_wait_focus()
            think_buf.append(chunk_txt)
            if on_thinking:
                await on_thinking(chunk_txt)

        if on_progress:
            await on_progress({"focus": f"正在等待 {use_model} 思考与响应…"})

        stream_timeout = httpx.Timeout(connect=30.0, read=None, write=60.0, pool=30.0)
        async with httpx.AsyncClient(timeout=stream_timeout, verify=verify_ssl, trust_env=True) as client:
            if proto == "gemini":
                root = base if "/v1beta" in base else f"{base}/v1beta"
                url = f"{root}/models/{use_model}:streamGenerateContent?alt=sse&key={api_key}"
                body = {"contents": [{"role": "user", "parts": [{"text": full_text}]}]}
                async with client.stream("POST", url, json=body) as resp:
                    if resp.status_code >= 400:
                        err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                        raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            chunk = json.loads(raw)
                        except Exception:
                            continue
                        for cand in chunk.get("candidates") or []:
                            for part in (cand.get("content") or {}).get("parts") or []:
                                txt = part.get("text") or ""
                                if not txt:
                                    continue
                                if part.get("thought"):
                                    await _emit_thinking(txt)
                                else:
                                    text_buf.append(txt)
                                    if on_text:
                                        await on_text(txt)

            elif proto == "anthropic":
                url = f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages"
                headers = {
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                }
                body = {
                    "model": use_model,
                    "max_tokens": 8192,
                    "stream": True,
                    "messages": [{"role": "user", "content": full_text}],
                }
                async with client.stream("POST", url, headers=headers, json=body) as resp:
                    if resp.status_code >= 400:
                        err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                        raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            ev = json.loads(raw)
                        except Exception:
                            continue
                        delta = ev.get("delta") or {}
                        if delta.get("type") == "thinking_delta" and delta.get("thinking"):
                            await _emit_thinking(delta["thinking"])
                        elif delta.get("type") == "text_delta" and delta.get("text"):
                            text_buf.append(delta["text"])
                            if on_text:
                                await on_text(delta["text"])

            else:
                url = (
                    base
                    if base.endswith("/chat/completions")
                    else (f"{base}/chat/completions" if base.endswith("/v1") else f"{base}/v1/chat/completions")
                )
                headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
                body = {
                    "model": use_model,
                    "messages": [{"role": "user", "content": full_text}],
                    "stream": True,
                }
                async with client.stream("POST", url, headers=headers, json=body) as resp:
                    if resp.status_code >= 400:
                        err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                        raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if not raw or raw == "[DONE]":
                            continue
                        try:
                            chunk = json.loads(raw)
                        except Exception:
                            continue
                        for ch in chunk.get("choices") or []:
                            delta = ch.get("delta") or {}
                            rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
                            if rc:
                                await _emit_thinking(rc)
                            ct = delta.get("content") or ""
                            if ct:
                                text_buf.append(ct)
                                if on_text:
                                    await on_text(ct)

        return {"text": "".join(text_buf).strip(), "thinking": "".join(think_buf).strip(), "status": "done"}

    async def start_profile_login(self, engine: str, profile_id: str) -> dict[str, Any]:
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号配置")
        if engine == "antigravity" and profile_id != "default":
            raise ValueError(
                "Antigravity 辅号请点击「🔒 独立登录 (WSL2)」「API Key」或「Sub2API / 中转」接入，"
                "避免覆盖本机 Antigravity 桌面版账号。"
            )
        # Switching this slot back to official OAuth mode: clear old gateway/byok overrides on this slot
        p["auth_type"] = "oauth"
        gf = get_data_dir() / "profiles" / engine / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        self._save_state()
        if self._state[engine]["active_id"] == profile_id:
            self._sync_adapter_profile_config(engine)

        env = self._build_env(engine, profile_id)
        if engine == "antigravity":
            exe = find_agy_exe()
            if not exe:
                raise RuntimeError("未在本机找到 agy.exe")
            proc = subprocess.Popen([exe, "login"], env=env)
            key = f"agy:{profile_id}"
            old = self._login_watchers.get(key)
            if old and not old.done():
                old.cancel()
            self._login_watchers[key] = asyncio.create_task(self._watch_login_process("antigravity", profile_id, proc))
            return {
                "ok": True,
                "profile_id": profile_id,
                "message": (
                    f"已为「{p['label']}」启动 Antigravity 官方 Google 登录。"
                    "提示：因 Windows 凭据管理器全局共享，直接 Google 登录会同步更新本机 Antigravity 桌面版；"
                    "若希望辅号完全不干扰桌面版，可改用「Sub2API / 中转」或「API Key」接入。"
                ),
            }
        if engine == "codex":
            exe = find_codex_exe()
            if not exe:
                raise RuntimeError("未在本机找到 codex.exe，请点击上方「一键安装官方 CLI」按钮完成安装。")
            proc = subprocess.Popen([*self._codex_cmd_prefix(exe, profile_id), "login"], env=env)
            key = f"codex:{profile_id}"
            old = self._login_watchers.get(key)
            if old and not old.done():
                old.cancel()
            self._login_watchers[key] = asyncio.create_task(self._watch_login_process("codex", profile_id, proc))
            return {
                "ok": True,
                "profile_id": profile_id,
                "message": f"已为「{p['label']}」启动 Codex 独立文件隔离登录（绝不影响 Codex 桌面端），请在浏览器中完成授权。",
            }
        if engine == "claude":
            exe = _find_cli(EXTRA_SPECS["claude"]["cli_candidates"], "", engine="claude")
            if not exe:
                raise RuntimeError("未在本机找到 claude.exe，请点击上方「一键安装官方 CLI」按钮完成安装。")
            af = get_data_dir() / "profiles" / "claude" / profile_id / "api_config.json"
            if af.is_file():
                af.unlink(missing_ok=True)
            proc = subprocess.Popen([exe, "auth", "login"], env=env)
            key = f"claude:{profile_id}"
            old = self._login_watchers.get(key)
            if old and not old.done():
                old.cancel()
            self._login_watchers[key] = asyncio.create_task(self._watch_login_process("claude", profile_id, proc))
            iso_note = "（独立 CLAUDE_CONFIG_DIR 目录隔离，不影响本机主号）" if profile_id != "default" else ""
            return {
                "ok": True,
                "profile_id": profile_id,
                "message": f"已为「{p['label']}」启动 Claude 官方账号 OAuth 登录{iso_note}，请在浏览器中完成授权。",
            }
        if engine == "muse":
            exe = _find_cli(EXTRA_SPECS["muse"]["cli_candidates"], "", engine="muse")
            if not exe:
                raise RuntimeError("未在本机找到 Muse Code CLI，请点击上方「一键安装官方 CLI」按钮完成安装。")
            af = get_data_dir() / "profiles" / "muse" / profile_id / "api_config.json"
            if af.is_file():
                af.unlink(missing_ok=True)
            proc = subprocess.Popen([exe, "login"], env=env)
            key = f"muse:{profile_id}"
            old = self._login_watchers.get(key)
            if old and not old.done():
                old.cancel()
            self._login_watchers[key] = asyncio.create_task(self._watch_login_process("muse", profile_id, proc))
            iso_note = "（独立 XDG_CONFIG_HOME / MUSE_AUTH_PATH 隔离，不影响本机主号）" if profile_id != "default" else ""
            return {
                "ok": True,
                "profile_id": profile_id,
                "message": f"已为「{p['label']}」启动 Meta 官方账号浏览器登录{iso_note}，请在弹出的窗口与浏览器中完成授权。",
            }
        if engine in ("deepseek", "doubao"):
            raise ValueError(f"{ENGINE_FRIENDLY_NAMES.get(engine, engine)} 暂未开放官方 OAuth 登录，请使用「API Key」或「Sub2API / 中转」接入。")
        raise ValueError(f"Unsupported engine: {engine}")

    async def login_codex_profile_api_key(self, profile_id: str, api_key: str) -> dict[str, Any]:
        p = self._find_profile("codex", profile_id)
        if not p:
            raise ValueError("未找到对应账号配置")
        exe = find_codex_exe()
        if not exe:
            raise RuntimeError("未在本机找到 codex.exe")
        gf = get_data_dir() / "profiles" / "codex" / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        p["auth_type"] = "api_key"
        env = self._build_env("codex", profile_id)
        rc, out, err = await self._run_cmd(
            [*self._codex_cmd_prefix(exe, profile_id), "login", "--with-api-key"],
            env=env,
            timeout=15.0,
            stdin_text=api_key.strip() + "\n",
        )
        if rc != 0:
            raise RuntimeError(err or out or "API Key 登录失败")
        if self._state["codex"]["active_id"] == profile_id:
            await self.codex.restart()
        await self.probe_profile("codex", profile_id, save=True)
        await self._broadcast_pool("codex")
        return {"ok": True, "pool": self.get_pool_view("codex")}

    async def logout_profile(self, engine: str, profile_id: str) -> dict[str, Any]:
        p = self._find_profile(engine, profile_id)
        if not p:
            raise ValueError("未找到对应账号配置")
        gf = get_data_dir() / "profiles" / engine / profile_id / "gateway.json"
        if gf.is_file():
            gf.unlink(missing_ok=True)
        af = get_data_dir() / "profiles" / engine / profile_id / "api_config.json"
        if af.is_file():
            af.unlink(missing_ok=True)
        was_gateway = p.get("auth_type") == "gateway"
        was_wsl = p.get("auth_type") == "wsl_oauth"
        was_api = p.get("auth_type") == "api_key"
        env = self._build_env(engine, profile_id)
        if not was_gateway:
            if engine == "antigravity":
                if was_wsl and p.get("wsl_user"):
                    await self.wsl_mgr.cancel_oauth_login(profile_id)
                    try:
                        await self.wsl_mgr.run_agy_cli(str(p["wsl_user"]), ["logout"], timeout=14.0)
                    except Exception:
                        pass
                elif was_api and profile_id != "default":
                    pdir = self._profile_dir("antigravity", profile_id)
                    if pdir and (pdir / "byok.json").is_file():
                        (pdir / "byok.json").unlink(missing_ok=True)
                else:
                    exe = find_agy_exe()
                    if exe:
                        await self._run_cmd([exe, "logout"], env=env, timeout=12.0)
            elif engine == "codex":
                exe = find_codex_exe()
                if exe:
                    await self._run_cmd([*self._codex_cmd_prefix(exe, profile_id), "logout"], env=env, timeout=12.0)
            elif engine == "claude" and not was_api:
                exe = _find_cli(EXTRA_SPECS["claude"]["cli_candidates"], "", engine="claude")
                if exe:
                    await self._run_cmd([exe, "auth", "logout"], env=env, timeout=15.0)
                if profile_id != "default":
                    pdir = self._profile_dir("claude", profile_id)
                    if pdir and pdir.is_dir():
                        for f in list(pdir.iterdir()):
                            if f.name not in ("gateway.json", "api_config.json"):
                                try:
                                    if f.is_dir():
                                        shutil.rmtree(f, ignore_errors=True)
                                    else:
                                        f.unlink(missing_ok=True)
                                except Exception:
                                    pass
            elif engine == "muse" and not was_api:
                exe = _find_cli(EXTRA_SPECS["muse"]["cli_candidates"], "", engine="muse")
                if exe:
                    await self._run_cmd([exe, "logout"], env=env, timeout=12.0)
                if profile_id != "default":
                    pdir = self._profile_dir("muse", profile_id)
                    if pdir and (pdir / "muse" / "auth.json").is_file():
                        (pdir / "muse" / "auth.json").unlink(missing_ok=True)
        p["auth_type"] = "wsl_oauth" if was_wsl else ("api_key" if engine in ("deepseek", "doubao") else "oauth")
        p["last_signed_in"] = False
        p["last_email"] = ""
        p["last_plan"] = ""
        p["last_usage"] = []
        p["last_group_pcts"] = {}
        p["last_group_buckets"] = {}
        p["last_min_pct"] = None
        p["last_short_pct"] = None
        p["last_weekly_pct"] = None
        p["last_balance"] = None
        p["cooldown_until"] = 0.0
        p["last_checked_at"] = time.time()
        self._save_state()
        if self._state[engine]["active_id"] == profile_id:
            self._sync_adapter_profile_config(engine)
            if engine == "antigravity" and not was_gateway:
                await self.agy.restart()
            elif engine == "codex" and not was_gateway:
                await self.codex.restart()
            elif engine in EXTRA_POOL_ENGINES:
                await self.broadcast({"type": "engine_auth_updated", "engine": engine})
        await self._broadcast_pool(engine)
        return self.get_pool_view(engine)

    # ---------- Seamless Hot-Switching & Quota Auto-Failover ----------

    def _effective_pct_for_model(self, engine: str, profile: dict[str, Any], model_id: str = "") -> int | None:
        gpcts = profile.get("last_group_pcts") or {}
        if engine == "antigravity":
            ml = (model_id or "").lower()
            if any(k in ml for k in ("claude", "gpt", "opus", "sonnet", "haiku", "o3", "o4")):
                if "third_party" in gpcts:
                    return int(gpcts["third_party"])
            if "gemini" in gpcts:
                return int(gpcts["gemini"])
        val = profile.get("last_min_pct")
        return int(val) if isinstance(val, (int, float)) else None

    async def switch_profile(
        self,
        engine: str,
        profile_id: str,
        *,
        reason: str = "manual",
    ) -> dict[str, Any]:
        if engine not in SUPPORTED_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        async with self._locks[engine]:
            target = self._find_profile(engine, profile_id)
            if not target:
                raise ValueError("未找到目标账号")
            prev_id = self._state[engine]["active_id"]
            prev = self._find_profile(engine, prev_id)
            self._state[engine]["active_id"] = profile_id
            self._save_state()
            self._last_switch_info[engine] = {
                "ts": time.time(),
                "from_id": prev_id,
                "from_label": prev["label"] if prev else "",
                "to_id": profile_id,
                "to_label": target["label"],
                "reason": reason,
            }

            # Always sync adapter profile config for extra engines (<5ms, zero process restart!).
            # For Antigravity & Codex, only restart child process when target uses native/WSL/BYOK CLI.
            if engine in EXTRA_POOL_ENGINES:
                self._sync_adapter_profile_config(engine)
                if self.extra is not None:
                    await self.extra.refresh_remote_models_async(engine)
            elif target.get("auth_type") != "gateway":
                self._sync_adapter_profile_config(engine)
                if engine == "antigravity":
                    await self.agy.restart()
                elif engine == "codex":
                    await self.codex.restart()

            # Refresh newly activated profile snapshot
            await self.probe_profile(engine, profile_id, save=True)
            pool = self.get_pool_view(engine)
            await self._broadcast_pool(engine)
            if engine in EXTRA_POOL_ENGINES:
                await self.broadcast({"type": "engine_auth_updated", "engine": engine})
            await self.broadcast(
                {
                    "type": "account_switched",
                    "engine": engine,
                    "from_id": prev_id,
                    "from_label": prev["label"] if prev else "",
                    "to_id": profile_id,
                    "to_label": target["label"],
                    "to_email": target.get("last_email") or "",
                    "to_min_pct": target.get("last_min_pct"),
                    "to_balance": target.get("last_balance"),
                    "to_balance_currency": target.get("last_balance_currency") or "$",
                    "reason": reason,
                }
            )
            return {
                "ok": True,
                "from_id": prev_id,
                "from_label": prev["label"] if prev else "",
                "to_id": profile_id,
                "to_label": target["label"],
                "to_email": target.get("last_email") or "",
                "to_min_pct": target.get("last_min_pct"),
                "pool": pool,
            }

    def get_recent_switch(self, engine: str, within_sec: float = 20.0) -> dict[str, Any] | None:
        """Check if `engine` just switched accounts (manual or automatic) so an interrupted
        in-flight turn can seamlessly resume on the new account without dropping work."""
        info = self._last_switch_info.get(engine)
        if not info:
            return None
        if (time.time() - float(info.get("ts") or 0.0)) <= within_sec:
            return dict(info)
        return None

    def _buckets_for_model(self, engine: str, profile: dict[str, Any], model_id: str = "") -> tuple[int | None, int | None]:
        gb = profile.get("last_group_buckets") or {}
        if engine == "antigravity" and gb:
            ml = (model_id or "").lower()
            if any(k in ml for k in ("claude", "gpt", "opus", "sonnet", "haiku", "o3", "o4")):
                if "third_party" in gb:
                    b = gb["third_party"]
                    return b.get("short"), b.get("weekly")
            if "gemini" in gb:
                b = gb["gemini"]
                return b.get("short"), b.get("weekly")
        if engine == "codex" and "codex" in gb:
            b = gb["codex"]
            return b.get("short"), b.get("weekly")
        return profile.get("last_short_pct"), profile.get("last_weekly_pct")

    def _evaluate_profile_health(
        self, engine: str, profile: dict[str, Any], model_id: str = "", *, strict_thresholds: bool = True
    ) -> dict[str, Any]:
        """Evaluate 5h/short quota, weekly/long quota, and API/relay balance independently.
        - Ultra/Team accounts without 5h limit only evaluate weekly quota;
        - Pro/Plus accounts evaluate BOTH 5h and weekly thresholds (whichever triggers first switches!);
        - API/Sub2API accounts evaluate balance threshold when balance is exposed."""
        st = self._state[engine]
        now = time.time()
        short_th = int(st.get("short_threshold_pct", st.get("threshold_pct", 10))) if strict_thresholds else 0
        weekly_th = int(st.get("weekly_threshold_pct", st.get("threshold_pct", 10))) if strict_thresholds else 0
        bal_th = float(st.get("api_balance_threshold", 1.0)) if strict_thresholds else 0.0

        short_pct, weekly_pct = self._buckets_for_model(engine, profile, model_id)
        if short_pct is None and weekly_pct is None:
            fallback_min = self._effective_pct_for_model(engine, profile, model_id)
            weekly_pct = fallback_min
        bal = profile.get("last_balance")
        sym = str(profile.get("last_balance_currency") or "$")
        signed_in = bool(profile.get("last_signed_in"))
        in_cooldown = float(profile.get("cooldown_until") or 0.0) > now

        breach_reason = ""
        healthy = True
        if not signed_in:
            healthy = False
            breach_reason = "账号未登录"
        elif in_cooldown:
            healthy = False
            breach_reason = "处于限流冷却期"
        else:
            if short_pct is not None and short_pct <= short_th:
                healthy = False
                breach_reason = f"5小时/短周期额度 {short_pct}% ≤ 下限 {short_th}%"
            elif weekly_pct is not None and weekly_pct <= weekly_th:
                healthy = False
                breach_reason = f"周/长周期额度 {weekly_pct}% ≤ 下限 {weekly_th}%"
            elif bal is not None and float(bal) <= bal_th:
                healthy = False
                breach_reason = f"API/中转余额 {sym}{float(bal):.2f} ≤ 下限 {sym}{bal_th:.2f}"

        pct_vals = [int(v) for v in (short_pct, weekly_pct) if v is not None]
        effective_pct = min(pct_vals) if pct_vals else None
        if not healthy:
            score = 0.0
        elif effective_pct is not None:
            score = float(effective_pct)
        elif bal is not None:
            score = 50.0 + min(49.0, float(bal))
        else:
            # Healthy API Key / relay whose upstream hides balance
            score = 80.0

        summary_parts = []
        if short_pct is not None:
            summary_parts.append(f"5h余{short_pct}%")
        if weekly_pct is not None:
            summary_parts.append(f"周余{weekly_pct}%")
        if bal is not None:
            summary_parts.append(f"余额{sym}{float(bal):.2f}")
        summary = " · ".join(summary_parts) if summary_parts else ("在线可用" if signed_in else "未登录")

        return {
            "healthy": healthy,
            "breach_reason": breach_reason,
            "short_pct": short_pct,
            "weekly_pct": weekly_pct,
            "effective_pct": effective_pct,
            "balance": float(bal) if bal is not None else None,
            "balance_currency": sym,
            "score": score,
            "summary": summary,
        }

    async def _pick_best_backup(
        self,
        engine: str,
        model_id: str,
        *,
        exclude_ids: set[str],
        exclude_emails: set[str] | None = None,
        strict_thresholds: bool = True,
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        now = time.time()
        primary_id = self._state[engine].get("primary_id") or "default"
        excl_em = {e.strip().lower() for e in (exclude_emails or set()) if e and e.strip()}
        candidates = [
            (idx, p)
            for idx, p in enumerate(self._state[engine]["profiles"])
            if p["id"] not in exclude_ids and float(p.get("cooldown_until") or 0.0) <= now
        ]
        if not candidates:
            return None, None

        # Refresh candidates whose snapshot is stale (> 45s) or unchecked
        stale = [p for _, p in candidates if (now - float(p.get("last_checked_at") or 0.0)) > 45.0]
        if stale:
            await asyncio.gather(
                *(self.probe_profile(engine, p["id"], save=False) for p in stale),
                return_exceptions=True,
            )
            self._save_state()

        ranked: list[tuple[float, int, int, dict[str, Any], dict[str, Any]]] = []
        for idx, p in candidates:
            em = str(p.get("last_email") or "").strip().lower()
            if em and em in excl_em:
                continue
            h = self._evaluate_profile_health(engine, p, model_id, strict_thresholds=strict_thresholds)
            if not h["healthy"]:
                continue
            # Exact priority: 1) Highest remaining quota/balance score first;
            # 2) If tied, user-designated Primary Account ALWAYS wins!
            is_prim = 1 if p["id"] == primary_id else 0
            ranked.append((h["score"], is_prim, -idx, p, h))
        if not ranked:
            return None, None
        ranked.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
        _, _, _, best_prof, best_health = ranked[0]
        return best_prof, best_health

    def _schedule_background_refresh(
        self, engine: str, profile_ids: list[str] | None = None, *, min_interval: float = 25.0
    ) -> None:
        """Fire-and-forget async quota refresh so turns NEVER block waiting on CLI probes."""
        if engine not in SUPPORTED_ENGINES:
            return
        now = time.time()
        if (now - self._bg_refresh_ts.get(engine, 0.0)) < min_interval:
            return
        self._bg_refresh_ts[engine] = now
        targets = list(dict.fromkeys(profile_ids or [self._state[engine]["active_id"]]))

        async def _job() -> None:
            try:
                await asyncio.gather(
                    *(self.probe_profile(engine, pid, save=False) for pid in targets),
                    return_exceptions=True,
                )
                self._save_state()
                await self._broadcast_pool(engine)
                await self.reconcile_auto_switch(engine)
            except Exception:
                pass

        try:
            asyncio.create_task(_job())
        except RuntimeError:
            pass

    async def ensure_healthy_before_turn(self, engine: str, model_id: str = "") -> dict[str, Any] | None:
        """Non-blocking pre-turn health check (<0.1ms on healthy turns!):
        - NEVER blocks on synchronous CLI quota probes before starting a turn when active is
          unchecked or cached-healthy; stale snapshots are refreshed asynchronously in background.
        - If cached state ALREADY shows active breached 5h/weekly/balance threshold, offline, or
          cooled down -> immediately switches to the highest-quota healthy backup.
        - If currently on a backup AND cached Primary state is healthy with score >= active ->
          automatically returns to Primary seamlessly!
        - Real-time 429/402 mid-turn limits are always caught by `failover_on_quota_error`."""
        if engine not in SUPPORTED_ENGINES:
            return None
        st = self._state[engine]
        if not st.get("auto_switch", True) or len(st["profiles"]) < 2:
            return None

        active_id = st["active_id"]
        primary_id = st.get("primary_id") or "default"
        active = self._find_profile(engine, active_id)
        if not active:
            return None
        now = time.time()

        active_checked = float(active.get("last_checked_at") or 0.0)
        in_cooldown = float(active.get("cooldown_until") or 0.0) > now

        # Never block on the very first turn before background warmup finishes probing
        if active_checked <= 0.0 and not in_cooldown:
            self._schedule_background_refresh(
                engine,
                [active_id] + ([primary_id] if active_id != primary_id else []),
                min_interval=15.0,
            )
            return None

        # Refresh stale snapshots asynchronously in background — NEVER block turn startup!
        stale_ids: list[str] = []
        if (now - active_checked) > 45.0:
            stale_ids.append(active_id)
        prim = self._find_profile(engine, primary_id) if active_id != primary_id else None
        if prim and (now - float(prim.get("last_checked_at") or 0.0)) > 45.0:
            stale_ids.append(primary_id)
        if stale_ids:
            self._schedule_background_refresh(engine, stale_ids, min_interval=25.0)

        active_h = self._evaluate_profile_health(engine, active, model_id, strict_thresholds=True)

        # Case A: Active account ALREADY breached threshold / offline / cooled down -> pick highest-quota healthy account
        if not active_h["healthy"]:
            active_em = str(active.get("last_email") or "").strip().lower()
            best, best_h = await self._pick_best_backup(
                engine,
                model_id,
                exclude_ids={active_id},
                exclude_emails={active_em} if active_em else None,
                strict_thresholds=True,
            )
            if not best or not best_h:
                return None
            from_label = active["label"]
            res = await self.switch_profile(engine, best["id"], reason="threshold")
            return {
                "switched": True,
                "reason": "threshold",
                "detail": active_h["breach_reason"],
                "from_id": active_id,
                "from_label": from_label,
                "from_pct": active_h["effective_pct"],
                "to_id": best["id"],
                "to_label": best["label"],
                "to_pct": best_h["effective_pct"] if best_h["effective_pct"] is not None else res.get("to_min_pct"),
                "to_summary": best_h["summary"],
            }

        # Case B: Active is a backup, check cached Primary snapshot (zero blocking!)
        if active_id != primary_id and prim:
            prim_checked = float(prim.get("last_checked_at") or 0.0)
            if prim_checked > 0.0 and float(prim.get("cooldown_until") or 0.0) <= now:
                prim_h = self._evaluate_profile_health(engine, prim, model_id, strict_thresholds=True)
                if prim_h["healthy"] and prim_h["score"] >= active_h["score"]:
                    from_label = active["label"]
                    res = await self.switch_profile(engine, prim["id"], reason="primary_prefer")
                    return {
                        "switched": True,
                        "reason": "primary_prefer",
                        "detail": f"主账号额度充足（{prim_h['summary']} ≥ 当前辅号 {active_h['summary']}）",
                        "from_id": active_id,
                        "from_label": from_label,
                        "from_pct": active_h["effective_pct"],
                        "to_id": prim["id"],
                        "to_label": prim["label"],
                        "to_pct": prim_h["effective_pct"] if prim_h["effective_pct"] is not None else res.get("to_min_pct"),
                        "to_summary": prim_h["summary"],
                    }

        return None

    async def failover_on_quota_error(
        self, engine: str, model_id: str, exclude_ids: set[str]
    ) -> dict[str, Any] | None:
        """Reactively switch to the healthiest backup account when an engine hits 429 / 402 / quota limit."""
        if engine not in SUPPORTED_ENGINES:
            return None
        st = self._state[engine]
        if not st.get("auto_switch", True) or len(st["profiles"]) < 2:
            return None

        active_id = st["active_id"]
        active = self._find_profile(engine, active_id)
        if active:
            active["cooldown_until"] = time.time() + 180.0
            if active.get("auth_type") == "gateway" or active.get("last_balance") is not None:
                active["last_balance"] = 0.0
            else:
                active["last_min_pct"] = 0
                if active.get("last_short_pct") is not None:
                    active["last_short_pct"] = 0
            self._save_state()
        excluded = set(exclude_ids) | {active_id}
        active_em = str(active.get("last_email") or "").strip().lower() if active else ""

        best, best_h = await self._pick_best_backup(
            engine,
            model_id,
            exclude_ids=excluded,
            exclude_emails={active_em} if active_em else None,
            strict_thresholds=False,
        )
        if not best or not best_h:
            await self._broadcast_pool(engine)
            return None

        from_label = active["label"] if active else active_id
        res = await self.switch_profile(engine, best["id"], reason="quota_error")
        return {
            "switched": True,
            "reason": "quota_error",
            "from_id": active_id,
            "from_label": from_label,
            "to_id": best["id"],
            "to_label": best["label"],
            "to_pct": best_h["effective_pct"] if best_h["effective_pct"] is not None else res.get("to_min_pct"),
            "to_summary": best_h["summary"],
        }

    async def reconcile_auto_switch(self, engine: str, model_id: str = "") -> dict[str, Any] | None:
        """Proactively switch accounts whenever the engine is IDLE and either:
        1) active account breached 5h / weekly / API balance threshold (e.g. 2% <= 10%), OR
        2) currently on a backup while the designated ★ Primary account is healthy with score >= active.
        Never interrupts an active in-flight turn."""
        if engine not in SUPPORTED_ENGINES:
            return None
        st = self._state[engine]
        if not st.get("auto_switch", True) or len(st["profiles"]) < 2:
            return None
        if self._is_busy(engine):
            return None

        active_id = st["active_id"]
        primary_id = st.get("primary_id") or "default"
        active = self._find_profile(engine, active_id)
        if not active:
            return None
        now = time.time()
        if float(active.get("last_checked_at") or 0.0) <= 0.0 and float(active.get("cooldown_until") or 0.0) <= now:
            return None

        active_h = self._evaluate_profile_health(engine, active, model_id, strict_thresholds=True)
        sw_result: dict[str, Any] | None = None

        if not active_h["healthy"]:
            active_em = str(active.get("last_email") or "").strip().lower()
            best, best_h = await self._pick_best_backup(
                engine,
                model_id,
                exclude_ids={active_id},
                exclude_emails={active_em} if active_em else None,
                strict_thresholds=True,
            )
            if best and best_h and not self._is_busy(engine):
                from_label = active["label"]
                res = await self.switch_profile(engine, best["id"], reason="threshold")
                sw_result = {
                    "switched": True,
                    "reason": "threshold",
                    "detail": active_h["breach_reason"],
                    "from_id": active_id,
                    "from_label": from_label,
                    "from_pct": active_h["effective_pct"],
                    "to_id": best["id"],
                    "to_label": best["label"],
                    "to_pct": best_h["effective_pct"] if best_h["effective_pct"] is not None else res.get("to_min_pct"),
                    "to_summary": best_h["summary"],
                }
        elif active_id != primary_id:
            prim = self._find_profile(engine, primary_id)
            if prim and float(prim.get("last_checked_at") or 0.0) > 0.0 and float(prim.get("cooldown_until") or 0.0) <= now:
                prim_h = self._evaluate_profile_health(engine, prim, model_id, strict_thresholds=True)
                if prim_h["healthy"] and prim_h["score"] >= active_h["score"] and not self._is_busy(engine):
                    from_label = active["label"]
                    res = await self.switch_profile(engine, prim["id"], reason="primary_prefer")
                    sw_result = {
                        "switched": True,
                        "reason": "primary_prefer",
                        "detail": f"主账号额度充足（{prim_h['summary']} ≥ 当前辅号 {active_h['summary']}）",
                        "from_id": active_id,
                        "from_label": from_label,
                        "from_pct": active_h["effective_pct"],
                        "to_id": prim["id"],
                        "to_label": prim["label"],
                        "to_pct": prim_h["effective_pct"] if prim_h["effective_pct"] is not None else res.get("to_min_pct"),
                        "to_summary": prim_h["summary"],
                    }

        if sw_result and sw_result.get("switched"):
            # Clear saved engine session IDs across all rooms so the next turn hands off full context cleanly
            try:
                for rm in self.store.list_rooms():
                    if engine == "antigravity" and rm.get("agy_session_id"):
                        self.store.update_room(rm["id"], agy_session_id=None, agy_last_seen_seq=0)
                    elif engine == "codex" and rm.get("codex_thread_id"):
                        self.store.update_room(rm["id"], codex_thread_id=None, codex_last_seen_seq=0)
            except Exception:
                pass
            cb = self._on_auto_switch_cb
            if cb is not None:
                try:
                    maybe_coro = cb(engine, sw_result)
                    if asyncio.iscoroutine(maybe_coro):
                        await maybe_coro
                except Exception:
                    pass
        return sw_result

    def schedule_post_turn_refresh(self, engine: str) -> None:
        """Quietly refresh active account (and primary when on backup) after a turn so UI & auto-switch fire immediately."""
        if engine not in SUPPORTED_ENGINES:
            return
        now = time.time()
        if (now - self._post_refresh_ts.get(engine, 0.0)) < 12.0:
            return
        self._post_refresh_ts[engine] = now

        async def _job() -> None:
            try:
                st = self._state[engine]
                pid = st["active_id"]
                prim_id = st.get("primary_id") or "default"
                ids = [pid] + ([prim_id] if prim_id != pid else [])
                await asyncio.gather(
                    *(self.probe_profile(engine, x, save=False) for x in ids),
                    return_exceptions=True,
                )
                self._save_state()
                await self._broadcast_pool(engine)
                await self.reconcile_auto_switch(engine)
            except Exception:
                pass

        try:
            asyncio.create_task(_job())
        except RuntimeError:
            pass
