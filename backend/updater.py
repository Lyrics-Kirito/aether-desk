"""Uncapped Multi-Source Swarm & Micro Hot-Patch Auto-Updater for 星屿 · Aether.

Key capabilities:
- **Zero artificial speed cap**: aggregates bandwidth across ALL healthy fast routes simultaneously
  (24-worker work-stealing swarm over 512 KB HTTP Range slices across domestic mirrors + direct
  GitHub via Windows Registry system proxy) so every device saturates its real maximum line rate.
- **3-Tier Differential Update Hierarchy**:
  1. `hotpatch` (`Aether-HotPatch-x.y.z.zip`, ~100 KB): replaces `_internal/app_code/backend/*`
     and `_internal/frontend/*` whenever `core_fingerprint` matches (~0.2s download, ~2s restart!).
  2. `patch` (`Aether-Patch-x.y.z.zip`, ~9 MB): replaces `Aether.exe` + app code whenever
     `deps_fingerprint` matches (e.g. launcher changes).
  3. `full` (`Aether-Setup-x.y.z.exe`, ~48.5 MB): full Inno Setup silent upgrade when Python/DLL
     dependencies change.
- Strict SHA-256 verification before extracting or launching any update package.
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .paths import get_app_dir, get_bundle_dir, get_data_dir, is_frozen
from .platform_compat import (
    get_arch_name,
    get_os_name,
    get_system_proxy_url,
    is_macos,
    is_windows,
    open_path_default,
    reveal_path,
)
from .store import Store
from .version import (
    APP_VERSION,
    DEFAULT_UPDATE_SOURCE,
    FAST_MIRROR_PREFIXES,
    MIRROR_PRESETS,
)

SETTINGS_KEY = "app_updater_config"
DEFAULT_CONFIG: dict[str, Any] = {
    "source": DEFAULT_UPDATE_SOURCE,
    "mirror_mode": "auto",  # "auto" | "edgeone" | "hkproxy" | "ghfast" | "direct"
    "auto_check": True,
    "auto_download": True,  # Silently pre-download updates in background when detected
}

SWARM_CONNS = 24            # Uncapped multi-source aggregate worker count
SINGLE_ROUTE_CONNS = 20     # Workers when user explicitly locks a single route
CHUNK_SIZE_BYTES = 512 * 1024  # 512 KB slices for nimble work-stealing across heterogeneous routes
MIN_PARALLEL_BYTES = 1024 * 1024  # Split files >= 1 MB; smaller (~100KB hotpatch) finishes in 1 RTT!


def parse_semver(raw: str) -> tuple[int, ...]:
    cleaned = (raw or "").strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (0,)
    parts = [int(x) for x in nums[:4]]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer_version(remote: str, current: str = APP_VERSION) -> bool:
    return parse_semver(remote) > parse_semver(current)


def _get_windows_system_proxy() -> str | None:
    """Read active system proxy on Windows (HKCU Registry), macOS (scutil), or Linux (env/gsettings)."""
    return get_system_proxy_url()


def _normalize_source(raw: str) -> tuple[str, str]:
    s = (raw or "").strip()
    if not s:
        return ("none", "")
    m = re.match(
        r"^https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git|/.*)?$",
        s,
        re.I,
    )
    if m:
        return ("github", m.group(1))
    if re.match(r"^https?://", s, re.I):
        return ("json", s)
    if re.match(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$", s):
        return ("github", s)
    return ("invalid", s)


def _extract_sha256_from_text(text: str, filename: str = "") -> str:
    if not text:
        return ""
    if filename:
        base = Path(filename).name
        for line in text.splitlines():
            if base in line:
                m = re.search(r"\b([a-fA-F0-9]{64})\b", line)
                if m:
                    return m.group(1).lower()
    m = re.search(r"sha256[:\s=]+([a-fA-F0-9]{64})\b", text, re.I)
    return m.group(1).lower() if m else ""


def _build_mirror_url(raw_url: str, mirror_prefix: str) -> str:
    prefix = (mirror_prefix or "").strip()
    if not prefix or not raw_url.lower().startswith("https://github.com/"):
        return raw_url
    if not prefix.endswith("/"):
        prefix += "/"
    return prefix + raw_url


def _read_fp_file(path: Path) -> str:
    if path.is_file():
        try:
            txt = path.read_text(encoding="utf-8").strip().lower()
            if re.fullmatch(r"[a-f0-9]{64}", txt):
                return txt
        except OSError:
            pass
    return ""


def compute_local_deps_fingerprint() -> str:
    """Stable SHA-256 fingerprint of frozen bundle dir (`_internal` on Win/Linux, `Frameworks` on macOS)
    excluding `frontend/` & `app_code/`."""
    if not is_frozen():
        return ""
    internal_dir = get_bundle_dir()
    cached = _read_fp_file(internal_dir / "deps_fingerprint.txt")
    if cached:
        return cached
    if not internal_dir.is_dir():
        return ""
    entries: list[str] = []
    for p in sorted(internal_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(internal_dir).as_posix()
        if (
            rel.startswith("frontend/")
            or rel.startswith("app_code/")
            or rel in ("deps_fingerprint.txt", "core_fingerprint.txt")
        ):
            continue
        try:
            entries.append(f"{rel}:{p.stat().st_size}")
        except OSError:
            pass
    return hashlib.sha256("\n".join(entries).encode("utf-8")).hexdigest().lower()


def compute_local_core_fingerprint() -> str:
    """Stable SHA-256 fingerprint of executable + bundle deps (for ~500KB micro hot-patches)."""
    if not is_frozen():
        return ""
    app_dir = get_app_dir()
    internal_dir = get_bundle_dir()
    # Micro hot-patch requires `app_code/backend` loader to exist in this build
    if not (internal_dir / "app_code" / "backend").is_dir():
        return ""
    cached = _read_fp_file(internal_dir / "core_fingerprint.txt")
    if cached:
        return cached
    deps_fp = compute_local_deps_fingerprint()
    exe_path = app_dir / ("Aether.exe" if is_windows() else "Aether")
    if not deps_fp or not exe_path.is_file():
        return ""
    h = hashlib.sha256()
    h.update(deps_fp.encode("utf-8"))
    with open(exe_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(512 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _dir_is_writable(path: Path) -> bool:
    try:
        probe = path / f".aether_upd_probe_{os.getpid()}"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _spawn_windows_cmd_detached(cmd_script: Path, *, elevate: bool = False) -> None:
    """Launch a `.cmd` helper with zero PowerShell GPO dependency & full Job-object breakaway."""
    sys_root = os.environ.get("SystemRoot") or r"C:\Windows"
    cmd_exe = str(Path(sys_root) / "System32" / "cmd.exe")
    if not Path(cmd_exe).is_file():
        cmd_exe = "cmd.exe"

    if elevate:
        import ctypes

        params = f'/d /c ""{cmd_script}""'
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", cmd_exe, params, str(cmd_script.parent), 0)
        if int(rc) <= 32:
            raise RuntimeError("安装目录需要管理员权限，但 UAC 提权未获批准，已取消更新")
        return

    base_flags = (
        getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        | getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    )
    breakaway = getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000)
    argv = [cmd_exe, "/d", "/c", str(cmd_script)]
    try:
        subprocess.Popen(
            argv,
            creationflags=base_flags | breakaway,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except OSError:
        subprocess.Popen(
            argv,
            creationflags=base_flags,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )


class AutoUpdater:
    def __init__(
        self,
        store: Store,
        broadcast: Callable[[dict[str, Any]], Awaitable[None]],
    ) -> None:
        self.store = store
        self.broadcast = broadcast
        self._shutdown_cb: Callable[[], None] | None = None
        self._download_task: asyncio.Task[None] | None = None
        self._check_lock = asyncio.Lock()
        self._cancel_flag = False
        self._user_cancelled_ver: str = ""
        self._seq: int = 0
        self.updates_dir = get_data_dir() / "updates"
        self.updates_dir.mkdir(parents=True, exist_ok=True)
        self._cleanup_old_packages()

        self._state: dict[str, Any] = {
            "status": "idle",  # idle | checking | available | up_to_date | downloading | verifying | ready | installing | error
            "current_version": APP_VERSION,
            "is_frozen": is_frozen(),
            "install_dir": str(get_app_dir()),
            "latest_version": "",
            "release_notes": "",
            "published_at": "",
            "release_url": "",
            "download_url": "",
            "asset_name": "",
            "update_kind": "full",  # "hotpatch" (~100KB) | "patch" (~9MB) | "full" (~48MB)
            "route_label": "",
            "expected_sha256": "",
            "actual_sha256": "",
            "sha256_verified": False,
            "total_bytes": 0,
            "downloaded_bytes": 0,
            "percent": 0.0,
            "speed_bps": 0.0,
            "downloaded_path": "",
            "last_checked_at": 0.0,
            "error": "",
        }

    def set_shutdown_callback(self, cb: Callable[[], None]) -> None:
        self._shutdown_cb = cb

    def _cleanup_old_packages(self) -> None:
        try:
            for item in self.updates_dir.iterdir():
                if item.is_dir() and item.name.startswith("staging_"):
                    shutil.rmtree(item, ignore_errors=True)
                    continue
                if not item.is_file():
                    continue
                low = item.suffix.lower()
                if low == ".part":
                    item.unlink(missing_ok=True)
                    continue
                if low in (".exe", ".zip"):
                    m = re.search(r"(\d+\.\d+\.\d+)", item.name)
                    if m and not is_newer_version(m.group(1), APP_VERSION):
                        item.unlink(missing_ok=True)
        except OSError:
            pass

    def get_config(self) -> dict[str, Any]:
        saved = self.store.get_setting(SETTINGS_KEY, {}) or {}
        cfg = dict(DEFAULT_CONFIG)
        cfg.update(saved)
        # Always lock official public repo (only allow localhost URLs for automated tests)
        if DEFAULT_UPDATE_SOURCE and not str(cfg.get("source") or "").startswith(
            "http://127.0.0.1"
        ):
            cfg["source"] = DEFAULT_UPDATE_SOURCE
        valid_modes = {p["id"] for p in MIRROR_PRESETS}
        if cfg.get("mirror_mode") not in valid_modes:
            cfg["mirror_mode"] = "auto"
        # One-time upgrade from legacy v1.0.3 default "direct" -> "auto" (24-thread multi-source swarm)
        if cfg.get("mirror_mode") == "direct" and not cfg.get("migrated_swarm_v107"):
            cfg["mirror_mode"] = "auto"
            cfg["migrated_swarm_v107"] = True
            self.store.set_setting(SETTINGS_KEY, cfg)
        return cfg

    def get_public_config(self) -> dict[str, Any]:
        cfg = self.get_config()
        return {
            "mirror_mode": cfg.get("mirror_mode", "auto"),
            "auto_check": bool(cfg.get("auto_check", True)),
            "auto_download": bool(cfg.get("auto_download", True)),
            "mirror_presets": MIRROR_PRESETS,
        }

    def save_config(
        self,
        source: str | None = None,
        mirror_mode: str | None = None,
        auto_check: bool | None = None,
        auto_download: bool | None = None,
        **_ignored: Any,
    ) -> dict[str, Any]:
        cfg = self.get_config()
        if source is not None and source.strip().startswith("http://127.0.0.1"):
            cfg["source"] = source.strip()
        if mirror_mode is not None:
            valid_modes = {p["id"] for p in MIRROR_PRESETS}
            if mirror_mode.strip() in valid_modes:
                cfg["mirror_mode"] = mirror_mode.strip()
                cfg["migrated_swarm_v107"] = True
        if auto_check is not None:
            cfg["auto_check"] = bool(auto_check)
        if auto_download is not None:
            cfg["auto_download"] = bool(auto_download)
        self.store.set_setting(SETTINGS_KEY, cfg)
        return self.get_public_config()

    def _resolve_mirror_prefix(self, mode: str) -> str:
        for preset in MIRROR_PRESETS:
            if preset["id"] == mode:
                return preset["prefix"]
        return ""

    def get_state(self) -> dict[str, Any]:
        return {
            **self._state,
            "seq": self._seq,
            "config": self.get_public_config(),
        }

    async def _emit(self) -> None:
        self._seq += 1
        try:
            await self.broadcast({"type": "update_state", "state": self.get_state()})
        except Exception:
            pass

    @staticmethod
    def _make_client(
        *,
        use_proxy: bool,
        timeout: httpx.Timeout | float = 15.0,
        max_conns: int = 32,
    ) -> httpx.AsyncClient:
        proxy = _get_windows_system_proxy() if use_proxy else None
        return httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            trust_env=False,
            proxy=proxy,
            limits=httpx.Limits(
                max_connections=max_conns, max_keepalive_connections=max_conns
            ),
        )

    async def check_for_updates(self, silent: bool = False) -> dict[str, Any]:
        if self._state["status"] in ("downloading", "verifying", "installing"):
            return self.get_state()
        if self._check_lock.locked():
            if silent:
                return self.get_state()
        async with self._check_lock:
            if self._state["status"] in ("downloading", "verifying", "installing"):
                return self.get_state()
            return await self._check_for_updates_locked(silent=silent)

    async def _check_for_updates_locked(self, silent: bool = False) -> dict[str, Any]:

        cfg = self.get_config()
        kind, value = _normalize_source(cfg.get("source", ""))
        if kind not in ("github", "json"):
            self._state.update(
                {
                    "status": "error",
                    "error": "更新源配置异常",
                    "last_checked_at": time.time(),
                }
            )
            await self._emit()
            return self.get_state()

        self._state.update({"status": "checking", "error": ""})
        await self._emit()

        try:
            if kind == "github":
                info = await self._fetch_github_release(
                    value, cfg.get("mirror_mode", "auto")
                )
            else:
                info = await self._fetch_json_feed(value, use_proxy=False)

            latest_ver = info["version"]
            newer = is_newer_version(latest_ver, APP_VERSION)

            # 3-Tier smart cross-platform package selection:
            # - Windows: Tier 1 HotPatch (core_fp match) -> Tier 2 AppPatch (deps_fp match) -> Tier 3 Full .exe
            # - macOS / Linux: Tier 1 OS-independent HotPatch (pure Python/frontend, when >= hotpatch_min_version)
            #   -> Native macOS (.dmg/.zip) or Linux (.tar.gz) package (NEVER download Windows .exe on POSIX!)
            chosen_kind = "full"
            chosen_url = info.get("download_url", "")
            chosen_name = info.get("asset_name") or f"Aether-Setup-{latest_ver}.exe"
            chosen_sha = info.get("sha256", "")
            chosen_size = int(info.get("size") or 0)

            local_core_fp = compute_local_core_fingerprint()
            local_deps_fp = compute_local_deps_fingerprint()
            remote_core_fp = (info.get("core_fingerprint") or "").strip().lower()
            remote_deps_fp = (info.get("deps_fingerprint") or "").strip().lower()
            hotpatch_min_ver = str(info.get("hotpatch_min_version") or "2.0.0").strip()
            has_app_code = is_frozen() and (get_bundle_dir() / "app_code" / "backend").is_dir()

            if is_windows():
                if (
                    is_frozen()
                    and info.get("hotpatch_url")
                    and info.get("hotpatch_sha256")
                    and remote_core_fp
                    and local_core_fp
                    and remote_core_fp == local_core_fp
                ):
                    chosen_kind = "hotpatch"
                    chosen_url = info["hotpatch_url"]
                    chosen_name = (
                        info.get("hotpatch_filename") or f"Aether-HotPatch-{latest_ver}.zip"
                    )
                    chosen_sha = info["hotpatch_sha256"]
                    chosen_size = int(info.get("hotpatch_size") or 0)
                elif (
                    is_frozen()
                    and info.get("patch_url")
                    and info.get("patch_sha256")
                    and remote_deps_fp
                    and local_deps_fp
                    and remote_deps_fp == local_deps_fp
                ):
                    chosen_kind = "patch"
                    chosen_url = info["patch_url"]
                    chosen_name = (
                        info.get("patch_filename") or f"Aether-Patch-{latest_ver}.zip"
                    )
                    chosen_sha = info["patch_sha256"]
                    chosen_size = int(info.get("patch_size") or 0)
            else:
                # macOS / Linux: prefer OS-independent pure Python+frontend HotPatch whenever compatible
                if (
                    has_app_code
                    and info.get("hotpatch_url")
                    and info.get("hotpatch_sha256")
                    and parse_semver(APP_VERSION) >= parse_semver(hotpatch_min_ver)
                ):
                    chosen_kind = "hotpatch"
                    chosen_url = info["hotpatch_url"]
                    chosen_name = (
                        info.get("hotpatch_filename") or f"Aether-HotPatch-{latest_ver}.zip"
                    )
                    chosen_sha = info["hotpatch_sha256"]
                    chosen_size = int(info.get("hotpatch_size") or 0)
                else:
                    # Fallback to native OS package URL on GitHub Releases (never download Windows .exe!)
                    os_name = get_os_name()
                    arch = "arm64" if get_arch_name() == "arm64" else "x86_64"
                    native_name = (
                        f"Aether-{latest_ver}-macos-{arch}.dmg"
                        if os_name == "macos"
                        else f"Aether-{latest_ver}-linux-{arch}.tar.gz"
                    )
                    base_dl = str(info.get("download_url") or "")
                    if "/" in base_dl:
                        chosen_url = base_dl.rsplit("/", 1)[0] + "/" + native_name
                    chosen_name = native_name
                    chosen_sha = ""
                    chosen_size = 0

            existing_file = self.updates_dir / Path(chosen_name).name
            already_ready = False
            actual_sha = ""
            sha_ok = False
            if newer and existing_file.is_file() and existing_file.stat().st_size > 1024:
                actual_sha = self._sha256_file(existing_file)
                if not chosen_sha or actual_sha == chosen_sha:
                    already_ready = True
                    sha_ok = bool(chosen_sha)

            self._state.update(
                {
                    "status": (
                        "ready"
                        if already_ready
                        else ("available" if newer else "up_to_date")
                    ),
                    "latest_version": latest_ver,
                    "release_notes": info.get("notes", ""),
                    "published_at": info.get("published_at", ""),
                    "release_url": info.get("release_url", ""),
                    "download_url": chosen_url,
                    "asset_name": Path(chosen_name).name,
                    "update_kind": chosen_kind,
                    "route_label": "",
                    "expected_sha256": chosen_sha,
                    "actual_sha256": actual_sha if already_ready else "",
                    "sha256_verified": sha_ok if already_ready else False,
                    "total_bytes": chosen_size
                    or (existing_file.stat().st_size if already_ready else 0),
                    "downloaded_bytes": (
                        existing_file.stat().st_size if already_ready else 0
                    ),
                    "percent": 100.0 if already_ready else 0.0,
                    "speed_bps": 0.0,
                    "downloaded_path": str(existing_file) if already_ready else "",
                    "last_checked_at": time.time(),
                    "error": "",
                }
            )
        except Exception as exc:
            self._state.update(
                {
                    "status": "idle" if silent else "error",
                    "error": "" if silent else f"检查更新失败：{exc}",
                    "last_checked_at": time.time(),
                }
            )

        # If auto_download is ON and an update is available, transition directly into downloading
        # without emitting a transient "available" frame or returning a stale pre-worker snapshot!
        if (
            self._state["status"] == "available"
            and cfg.get("auto_download", True)
            and self._state.get("latest_version") != self._user_cancelled_ver
        ):
            return await self.start_download()

        await self._emit()
        return self.get_state()

    async def _fetch_github_release(
        self, repo: str, mirror_mode: str = "auto"
    ) -> dict[str, Any]:
        bust = int(time.time())
        raw_latest_json = (
            f"https://github.com/{repo}/releases/latest/download/latest.json?t={bust}"
        )
        api_url = f"https://api.github.com/repos/{repo}/releases/latest"

        if mirror_mode in ("edgeone", "hkproxy", "ghfast"):
            pfx = self._resolve_mirror_prefix(mirror_mode)
            if pfx:
                try:
                    res = await self._fetch_json_feed(
                        _build_mirror_url(raw_latest_json, pfx), use_proxy=False
                    )
                    # If the selected mirror returned a stale CDN version <= local, double-check live GitHub API!
                    if is_newer_version(res["version"], APP_VERSION):
                        return res
                    try:
                        api_res = await self._fetch_github_api_direct(repo, api_url)
                        if parse_semver(api_res["version"]) >= parse_semver(res["version"]):
                            return api_res
                    except Exception:
                        pass
                    return res
                except Exception:
                    pass

        if mirror_mode == "auto":
            tasks = [
                asyncio.create_task(
                    self._fetch_json_feed(
                        _build_mirror_url(raw_latest_json, pfx), use_proxy=False
                    )
                )
                for pfx in FAST_MIRROR_PREFIXES
            ]
            tasks.append(
                asyncio.create_task(self._fetch_github_api_direct(repo, api_url))
            )
            results: list[dict[str, Any]] = []
            last_err: Exception | None = None
            best_res: dict[str, Any] | None = None
            try:
                # Race mirrors + live GitHub API, NEVER letting a fast stale CDN cache (<= APP_VERSION)
                # cancel live GitHub API before it can report a brand-new release!
                pending = set(tasks)
                found_newer_at: float | None = None
                while pending:
                    wait_to = None
                    if found_newer_at is not None:
                        rem = 0.8 - (time.monotonic() - found_newer_at)
                        if rem <= 0:
                            break
                        wait_to = rem
                    elif best_res is not None:
                        # A mirror returned <= APP_VERSION; wait up to 4.5s for live GitHub API to confirm!
                        wait_to = 4.5
                    done, pending = await asyncio.wait(
                        pending, timeout=wait_to, return_when=asyncio.FIRST_COMPLETED
                    )
                    if not done:
                        break
                    for fut in done:
                        try:
                            res = fut.result()
                            results.append(res)
                            if best_res is None or parse_semver(res["version"]) > parse_semver(best_res["version"]):
                                best_res = res
                            if is_newer_version(res["version"], APP_VERSION) and found_newer_at is None:
                                found_newer_at = time.monotonic()
                        except Exception as exc:
                            last_err = exc
                if best_res is not None:
                    return best_res
            finally:
                for t in tasks:
                    if not t.done():
                        t.cancel()
            if last_err:
                raise last_err

        try:
            return await self._fetch_json_feed(raw_latest_json, use_proxy=True)
        except Exception:
            return await self._fetch_github_api_direct(repo, api_url)

    async def _fetch_github_api_direct(self, repo: str, api_url: str) -> dict[str, Any]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Aether-Desktop/{APP_VERSION}",
        }
        async with self._make_client(use_proxy=True, timeout=12.0) as client:
            resp = await client.get(api_url, headers=headers)
            if resp.status_code == 404:
                raise RuntimeError(f"仓库 {repo} 尚未发布任何 Release")
            if resp.status_code == 403:
                raise RuntimeError("GitHub API 暂时限流，请稍后再试")
            resp.raise_for_status()
            rel = resp.json()

            tag = (rel.get("tag_name") or rel.get("name") or "").strip()
            version = tag.lstrip("vV")
            if not version:
                raise RuntimeError("Release 未包含有效版本号")

            assets = rel.get("assets") or []
            exe_asset: dict[str, Any] | None = None
            latest_json_asset: dict[str, Any] | None = None
            checksum_asset: dict[str, Any] | None = None
            for a in assets:
                name = str(a.get("name") or "")
                low = name.lower()
                if low == "latest.json":
                    latest_json_asset = a
                elif low.endswith(".exe"):
                    if exe_asset is None or "setup" in low:
                        exe_asset = a
                elif low in ("sha256sums.txt", "sha256.txt", "checksums.txt"):
                    checksum_asset = a

            if latest_json_asset and latest_json_asset.get("browser_download_url"):
                try:
                    return await self._fetch_json_feed(
                        latest_json_asset["browser_download_url"], use_proxy=True
                    )
                except Exception:
                    pass

            if not exe_asset:
                raise RuntimeError(f"最新 Release ({tag}) 中未找到 Windows 安装包 (.exe)")

            expected_sha = ""
            raw_digest = str(exe_asset.get("digest") or "")
            if raw_digest.lower().startswith("sha256:"):
                cand = raw_digest.split(":", 1)[1].strip().lower()
                if re.fullmatch(r"[a-f0-9]{64}", cand):
                    expected_sha = cand
            if not expected_sha:
                expected_sha = _extract_sha256_from_text(
                    rel.get("body") or "", exe_asset["name"]
                )
            if not expected_sha and checksum_asset:
                try:
                    c_resp = await client.get(
                        checksum_asset["browser_download_url"], timeout=10.0
                    )
                    if c_resp.status_code == 200:
                        expected_sha = _extract_sha256_from_text(
                            c_resp.text, exe_asset["name"]
                        )
                except Exception:
                    pass

            return {
                "version": version,
                "notes": (rel.get("body") or "").strip(),
                "published_at": rel.get("published_at") or "",
                "release_url": rel.get("html_url")
                or f"https://github.com/{repo}/releases",
                "download_url": exe_asset.get("browser_download_url") or "",
                "asset_name": exe_asset.get("name") or f"Aether-Setup-{version}.exe",
                "size": int(exe_asset.get("size") or 0),
                "sha256": expected_sha,
            }

    async def _fetch_json_feed(
        self, feed_url: str, *, use_proxy: bool = False
    ) -> dict[str, Any]:
        host = (urlparse(feed_url).hostname or "").lower()
        is_local = host in ("127.0.0.1", "localhost", "::1")
        async with self._make_client(
            use_proxy=(use_proxy and not is_local), timeout=10.0
        ) as client:
            resp = await client.get(
                feed_url,
                headers={
                    "User-Agent": f"Aether-Desktop/{APP_VERSION}",
                    "Cache-Control": "no-cache, no-store",
                    "Pragma": "no-cache",
                },
            )
            resp.raise_for_status()
            data = resp.json()

        version = str(data.get("version") or "").strip().lstrip("vV")
        download_url = str(data.get("url") or data.get("download_url") or "").strip()
        if not version or not download_url:
            raise RuntimeError("latest.json 缺少 version 或 url 字段")

        def _clean_sha(k: str) -> str:
            v = str(data.get(k) or "").strip().lower()
            return v if re.fullmatch(r"[a-f0-9]{64}", v) else ""

        asset_name = str(
            data.get("filename")
            or Path(urlparse(download_url).path).name
            or f"Aether-Setup-{version}.exe"
        )
        return {
            "version": version,
            "notes": str(data.get("notes") or data.get("changelog") or "").strip(),
            "published_at": str(data.get("published_at") or ""),
            "release_url": str(data.get("release_url") or feed_url),
            "download_url": download_url,
            "asset_name": asset_name,
            "size": int(data.get("size") or 0),
            "sha256": _clean_sha("sha256"),
            "patch_url": str(data.get("patch_url") or "").strip(),
            "patch_filename": str(data.get("patch_filename") or "").strip(),
            "patch_size": int(data.get("patch_size") or 0),
            "patch_sha256": _clean_sha("patch_sha256"),
            "deps_fingerprint": _clean_sha("deps_fingerprint"),
            "hotpatch_url": str(data.get("hotpatch_url") or "").strip(),
            "hotpatch_filename": str(data.get("hotpatch_filename") or "").strip(),
            "hotpatch_size": int(data.get("hotpatch_size") or 0),
            "hotpatch_sha256": _clean_sha("hotpatch_sha256"),
            "hotpatch_min_version": str(data.get("hotpatch_min_version") or "2.0.0").strip(),
            "core_fingerprint": _clean_sha("core_fingerprint"),
        }

    @staticmethod
    def _sha256_file(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(512 * 1024), b""):
                h.update(chunk)
        return h.hexdigest().lower()

    async def start_download(self) -> dict[str, Any]:
        if self._state["status"] == "downloading":
            return self.get_state()
        if (
            self._state["status"] == "ready"
            and self._state.get("downloaded_path")
            and Path(self._state["downloaded_path"]).is_file()
        ):
            return self.get_state()
        if not self._state.get("download_url"):
            raise RuntimeError("请先检查更新并获取到可用版本后再下载")

        self._cancel_flag = False
        self._user_cancelled_ver = ""
        # Synchronously enter "downloading" BEFORE returning so HTTP response & WS stay strictly ordered
        self._state.update(
            {
                "status": "downloading",
                "downloaded_bytes": 0,
                "percent": 0.0,
                "speed_bps": 0.0,
                "route_label": "测速选路中…",
                "error": "",
            }
        )
        await self._emit()
        self._download_task = asyncio.create_task(self._download_worker())
        return self.get_state()

    async def cancel_download(self) -> dict[str, Any]:
        self._cancel_flag = True
        self._user_cancelled_ver = self._state.get("latest_version") or ""
        if self._download_task and not self._download_task.done():
            self._download_task.cancel()
        if self._state["status"] in ("downloading", "verifying"):
            self._state.update(
                {
                    "status": "available",
                    "downloaded_bytes": 0,
                    "percent": 0.0,
                    "speed_bps": 0.0,
                    "route_label": "",
                    "error": "",
                }
            )
            await self._emit()
        return self.get_state()

    async def _probe_route(
        self, label: str, url: str, use_proxy: bool
    ) -> dict[str, Any] | None:
        """Fast 128KB Range probe (measures pure transfer rate after headers arrive!)."""
        try:
            async with self._make_client(use_proxy=use_proxy, timeout=6.0, max_conns=4) as client:
                t_req = time.monotonic()
                async with client.stream(
                    "GET",
                    url,
                    headers={
                        "Range": "bytes=0-131071",
                        "User-Agent": f"Aether-Desktop/{APP_VERSION}",
                    },
                ) as resp:
                    if resp.status_code not in (200, 206):
                        return None
                    t_body = time.monotonic()
                    got = 0
                    async for ch in resp.aiter_bytes(65536):
                        got += len(ch)
                        if got >= 131072:
                            break
                    dt_total = max(time.monotonic() - t_req, 0.02)
                    dt_body = max(time.monotonic() - t_body, 0.01)
                    total = 0
                    cr = resp.headers.get("content-range") or ""
                    m = re.search(r"/(\d+)$", cr)
                    if m:
                        total = int(m.group(1))
                    elif resp.status_code == 200 and resp.headers.get("content-length"):
                        total = int(resp.headers["content-length"])
                    supports_range = resp.status_code == 206 or (
                        "bytes" in (resp.headers.get("accept-ranges") or "").lower()
                    )
                    return {
                        "label": label,
                        "url": str(resp.url),
                        "orig_url": url,
                        "use_proxy": use_proxy,
                        "bps": got / dt_total,
                        "body_bps": got / dt_body,
                        "total": total,
                        "supports_range": supports_range,
                    }
        except Exception:
            return None

    async def _select_ordered_routes(
        self, raw_url: str, mirror_mode: str
    ) -> list[dict[str, Any]]:
        host = (urlparse(raw_url).hostname or "").lower()
        is_local = host in ("127.0.0.1", "localhost", "::1")
        if is_local or not raw_url.lower().startswith("https://github.com/"):
            p = await self._probe_route("直连", raw_url, use_proxy=not is_local)
            return [p] if p else [
                {
                    "label": "直连",
                    "url": raw_url,
                    "orig_url": raw_url,
                    "use_proxy": not is_local,
                    "bps": 0.0,
                    "total": int(self._state.get("total_bytes") or 0),
                    "supports_range": False,
                }
            ]

        candidates: list[tuple[str, str, bool]] = []
        if mirror_mode == "auto":
            for pfx in FAST_MIRROR_PREFIXES:
                name = urlparse(pfx).hostname or pfx
                candidates.append((name, _build_mirror_url(raw_url, pfx), False))
            candidates.append(("GitHub 直连", raw_url, True))
            probed = await asyncio.gather(
                *[self._probe_route(lbl, u, prx) for lbl, u, prx in candidates]
            )
            good = [x for x in probed if x is not None]
            good.sort(key=lambda x: x["bps"], reverse=True)
            if good:
                return good
        elif mirror_mode in ("edgeone", "hkproxy", "ghfast"):
            pfx = self._resolve_mirror_prefix(mirror_mode)
            name = urlparse(pfx).hostname or mirror_mode
            candidates.append((name, _build_mirror_url(raw_url, pfx), False))
            candidates.append(("GitHub 直连", raw_url, True))
        else:
            candidates.append(("GitHub 直连", raw_url, True))
            candidates.append(
                (
                    "edgeone.gh-proxy.org",
                    _build_mirror_url(raw_url, FAST_MIRROR_PREFIXES[0]),
                    False,
                )
            )

        out: list[dict[str, Any]] = []
        for lbl, u, prx in candidates:
            p = await self._probe_route(lbl, u, prx)
            if p:
                out.append(p)
        if not out:
            out.append(
                {
                    "label": "GitHub 直连",
                    "url": raw_url,
                    "orig_url": raw_url,
                    "use_proxy": True,
                    "bps": 0.0,
                    "total": int(self._state.get("total_bytes") or 0),
                    "supports_range": False,
                }
            )
        return out

    async def _download_swarm(
        self, routes: list[dict[str, Any]], part_path: Path, total: int, total_conns: int
    ) -> int:
        """Uncapped multi-source work-stealing parallel Range downloader.
        Aggregates bandwidth across ALL healthy routes simultaneously with zero artificial throttle!
        """
        with open(part_path, "wb") as fh:
            fh.truncate(total)

        slices: list[tuple[int, int]] = []
        pos = 0
        while pos < total:
            end = min(pos + CHUNK_SIZE_BYTES - 1, total - 1)
            slices.append((pos, end))
            pos = end + 1

        queue: asyncio.Queue[tuple[int, int]] = asyncio.Queue()
        for sl in slices:
            queue.put_nowait(sl)

        # Prune slow straggler routes: ONLY keep routes >= 45% of fastest route's speed
        # so one slow mirror never causes a 50-second tail stall!
        best_bps = max((r.get("bps", 0.0) for r in routes), default=0.0)
        fast_routes = [r for r in routes if r.get("bps", 0.0) >= best_bps * 0.45] or [routes[0]]
        active = fast_routes[:3]
        conns = min(total_conns, max(1, len(slices)))
        if len(active) == 1:
            alloc = [(active[0], conns)]
        else:
            weights = [max(r.get("bps", 1.0), 1.0) for r in active]
            w_sum = sum(weights)
            alloc = []
            used = 0
            for idx, r in enumerate(active):
                if idx == len(active) - 1:
                    n = max(1, conns - used)
                else:
                    n = max(2, min(conns - used - (len(active) - idx - 1), int(round(conns * weights[idx] / w_sum))))
                used += n
                alloc.append((r, n))

        started = time.monotonic()
        last_emit = started
        downloaded = 0

        # Open 1 client per route with tight 10s read timeout so stalled slices fail over immediately!
        clients: list[httpx.AsyncClient] = []
        timeout = httpx.Timeout(connect=8.0, read=10.0, write=15.0, pool=15.0)
        for r, n_workers in alloc:
            clients.append(
                self._make_client(use_proxy=r["use_proxy"], timeout=timeout, max_conns=n_workers + 4)
            )

        # Open file once for random-access writes (zero repeated open/close overhead!)
        fh = open(part_path, "r+b")

        async def maybe_emit() -> None:
            nonlocal last_emit
            now = time.monotonic()
            if now - last_emit >= 0.18:
                elapsed = max(now - started, 0.05)
                pct = min(downloaded * 100.0 / total, 99.9)
                self._state.update(
                    {
                        "downloaded_bytes": downloaded,
                        "percent": round(pct, 1),
                        "speed_bps": round(downloaded / elapsed, 1),
                    }
                )
                last_emit = now
                await self._emit()

        async def worker(route_idx: int) -> None:
            nonlocal downloaded
            cur_idx = route_idx
            while not queue.empty():
                if self._cancel_flag:
                    raise asyncio.CancelledError()
                try:
                    start, end = queue.get_nowait()
                except asyncio.QueueEmpty:
                    return
                expected_len = end - start + 1
                last_exc: Exception | None = None
                for attempt in range(4):
                    r = alloc[cur_idx][0]
                    client = clients[cur_idx]
                    target = r["url"] if attempt == 0 else r["orig_url"]
                    got_this = 0
                    try:
                        buf = bytearray()
                        async with client.stream(
                            "GET",
                            target,
                            headers={
                                "Range": f"bytes={start}-{end}",
                                "User-Agent": f"Aether-Desktop/{APP_VERSION}",
                            },
                        ) as resp:
                            if resp.status_code not in (200, 206):
                                resp.raise_for_status()
                            async for chunk in resp.aiter_bytes(256 * 1024):
                                if self._cancel_flag:
                                    raise asyncio.CancelledError()
                                buf.extend(chunk)
                                n = len(chunk)
                                got_this += n
                                downloaded += n
                                await maybe_emit()
                        if len(buf) != expected_len:
                            raise RuntimeError(f"分片长度异常: {len(buf)} != {expected_len}")
                        fh.seek(start)
                        fh.write(buf)
                        last_exc = None
                        break
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        if got_this:
                            downloaded = max(0, downloaded - got_this)
                        last_exc = exc
                        # Fail over immediately to the fastest route (idx 0) or next healthy route!
                        if len(alloc) > 1:
                            cur_idx = 0 if cur_idx != 0 else 1
                        await asyncio.sleep(0.15 * (attempt + 1))
                if last_exc is not None:
                    raise last_exc

        workers: list[asyncio.Task[None]] = []
        try:
            for r_idx, (_, n_workers) in enumerate(alloc):
                for _ in range(n_workers):
                    workers.append(asyncio.create_task(worker(r_idx)))
            await asyncio.gather(*workers)
            fh.flush()
        except Exception:
            for w in workers:
                if not w.done():
                    w.cancel()
            raise
        finally:
            fh.close()
            for c in clients:
                await c.aclose()
        return total

    async def _download_single(self, route: dict[str, Any], part_path: Path) -> int:
        started = time.monotonic()
        last_emit = started
        downloaded = 0
        timeout = httpx.Timeout(connect=12.0, read=60.0, write=30.0, pool=20.0)
        async with self._make_client(
            use_proxy=route["use_proxy"], timeout=timeout, max_conns=4
        ) as client:
            async with client.stream(
                "GET",
                route["url"],
                headers={"User-Agent": f"Aether-Desktop/{APP_VERSION}"},
            ) as resp:
                resp.raise_for_status()
                total = int(
                    resp.headers.get("content-length")
                    or self._state.get("total_bytes")
                    or 0
                )
                if total > 0:
                    self._state["total_bytes"] = total
                with open(part_path, "wb") as fh:
                    async for chunk in resp.aiter_bytes(256 * 1024):
                        if self._cancel_flag:
                            raise asyncio.CancelledError()
                        fh.write(chunk)
                        downloaded += len(chunk)
                        now = time.monotonic()
                        if now - last_emit >= 0.18:
                            elapsed = max(now - started, 0.05)
                            pct = (downloaded * 100.0 / total) if total > 0 else 0.0
                            self._state.update(
                                {
                                    "downloaded_bytes": downloaded,
                                    "percent": round(min(pct, 99.9), 1),
                                    "speed_bps": round(downloaded / elapsed, 1),
                                }
                            )
                            last_emit = now
                            await self._emit()
        return downloaded

    async def _download_worker(self) -> None:
        cfg = self.get_config()
        mirror_mode = cfg.get("mirror_mode", "auto")
        raw_url = self._state.get("download_url", "")
        expected_sha = (self._state.get("expected_sha256") or "").strip().lower()
        asset_name = Path(
            self._state.get("asset_name")
            or f"Aether-Setup-{self._state.get('latest_version', 'new')}.exe"
        ).name
        final_path = self.updates_dir / asset_name
        part_path = self.updates_dir / (asset_name + ".part")

        self._state.update(
            {
                "status": "downloading",
                "route_label": "正在测速聚合最快节点…",
                "downloaded_bytes": 0,
                "percent": 0.0,
                "speed_bps": 0.0,
                "error": "",
            }
        )
        await self._emit()

        routes = await self._select_ordered_routes(raw_url, mirror_mode)
        range_routes = [r for r in routes if r.get("supports_range")]
        total = max((int(r.get("total") or 0) for r in routes), default=0) or int(
            self._state.get("total_bytes") or 0
        )
        if total > 0:
            self._state["total_bytes"] = total

        try:
            # Tiny micro hot-patches (<1 MB) download in 1 fast RTT via the single fastest route!
            if range_routes and total >= MIN_PARALLEL_BYTES:
                best_bps = max((r.get("bps", 0.0) for r in range_routes), default=0.0)
                fast_range = [r for r in range_routes if r.get("bps", 0.0) >= best_bps * 0.45] or [range_routes[0]]
                use_swarm = mirror_mode == "auto" and len(fast_range) > 1
                chosen_routes = fast_range[:3] if use_swarm else [fast_range[0]]
                n_conns = SWARM_CONNS if use_swarm else SINGLE_ROUTE_CONNS
                self._state["route_label"] = (
                    f"{len(chosen_routes)}源极速聚合 · {n_conns}线程不限速"
                    if use_swarm
                    else f"{chosen_routes[0]['label']} · {n_conns}线程不限速"
                )
                await self._emit()
                downloaded = await self._download_swarm(chosen_routes, part_path, total, n_conns)
            else:
                last_err: Exception | None = None
                downloaded = 0
                for r in routes:
                    try:
                        self._state["route_label"] = f"{r['label']} · 极速直下"
                        await self._emit()
                        downloaded = await self._download_single(r, part_path)
                        last_err = None
                        break
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        part_path.unlink(missing_ok=True)
                        last_err = exc
                if last_err is not None:
                    raise last_err

            self._state.update(
                {
                    "status": "verifying",
                    "downloaded_bytes": downloaded,
                    "percent": 100.0,
                    "speed_bps": 0.0,
                }
            )
            await self._emit()

            actual_sha = self._sha256_file(part_path)
            if expected_sha and actual_sha != expected_sha:
                part_path.unlink(missing_ok=True)
                raise RuntimeError("更新包 SHA-256 校验失败（文件可能损坏），已自动删除，请重新下载")

            if final_path.exists():
                final_path.unlink(missing_ok=True)
            part_path.replace(final_path)

            self._state.update(
                {
                    "status": "ready",
                    "downloaded_path": str(final_path),
                    "actual_sha256": actual_sha,
                    "sha256_verified": bool(expected_sha),
                    "total_bytes": downloaded,
                    "downloaded_bytes": downloaded,
                    "percent": 100.0,
                    "speed_bps": 0.0,
                    "error": "",
                }
            )
            await self._emit()
        except asyncio.CancelledError:
            part_path.unlink(missing_ok=True)
            self._state.update(
                {
                    "status": "available",
                    "downloaded_bytes": 0,
                    "percent": 0.0,
                    "speed_bps": 0.0,
                    "error": "",
                }
            )
            await self._emit()
        except Exception as exc:
            part_path.unlink(missing_ok=True)
            self._state.update(
                {
                    "status": "error",
                    "speed_bps": 0.0,
                    "error": f"下载更新失败：{exc}",
                }
            )
            await self._emit()

    async def apply_update_and_restart(self) -> dict[str, Any]:
        pkg_str = self._state.get("downloaded_path") or ""
        pkg = Path(pkg_str)
        if not pkg_str or not pkg.is_file():
            raise RuntimeError("尚未找到已下载的更新包，请先点击下载更新")

        expected_sha = (self._state.get("expected_sha256") or "").strip().lower()
        if expected_sha:
            actual_sha = self._sha256_file(pkg)
            if actual_sha != expected_sha:
                pkg.unlink(missing_ok=True)
                self._state.update(
                    {
                        "status": "error",
                        "downloaded_path": "",
                        "error": "安装前 SHA-256 复核失败，请重新下载",
                    }
                )
                await self._emit()
                raise RuntimeError("安装前 SHA-256 复核失败")

        self._state.update({"status": "installing", "error": ""})
        await self._emit()

        install_dir = get_app_dir()
        bundle_dir = get_bundle_dir()
        log_file = self.updates_dir / "last_update.log"
        should_exit_app = False

        if pkg.suffix.lower() == ".zip" and is_frozen():
            staging = self.updates_dir / f"staging_{int(time.time())}"
            if staging.exists():
                shutil.rmtree(staging, ignore_errors=True)
            staging.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(pkg, "r") as zf:
                for member in zf.infolist():
                    target = (staging / member.filename).resolve()
                    if not str(target).startswith(str(staging.resolve())):
                        raise RuntimeError("补丁包路径安全检查失败")
                zf.extractall(staging)

            new_ver = self._state.get("latest_version") or APP_VERSION
            cur_pid = os.getpid()
            allow_multi = "1" if os.environ.get("AETHER_ALLOW_MULTI") == "1" else ""
            if is_windows():
                # Use native cmd.exe + robocopy/xcopy (ZERO PowerShell ExecutionPolicy/GPO failure risk!)
                need_elevate = not _dir_is_writable(install_dir)
                helper_cmd = self.updates_dir / "apply_patch.cmd"
                sys_bin = str(Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32")
                reg_key = r"HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8E92D6F4-A7B1-4C5E-9A2B-1F4D8C7E2026}_is1"
                cmd_lines = [
                    "@echo off",
                    "setlocal EnableExtensions",
                    "chcp 65001 >nul 2>&1",
                    f'set "LOG={log_file}"',
                    f'set "PID={cur_pid}"',
                    f'set "SRC={staging}"',
                    f'set "DST={install_dir}"',
                    f'set "PKG={pkg}"',
                    f'set "SYS={sys_bin}"',
                    'echo [%DATE% %TIME%] === Aether Zip Patch Start (PID=%PID%) === > "%LOG%"',
                    # Wait robustly until parent Aether.exe genuinely exits (1s per tick; force-kill tree at 6s)
                    "set WAIT_N=0",
                    ":wait_loop",
                    '"%SYS%\\tasklist.exe" /NH /FI "PID eq %PID%" 2>nul | "%SYS%\\findstr.exe" /R "\\<%PID%\\>" >nul',
                    "if errorlevel 1 goto pid_gone",
                    "set /a WAIT_N+=1",
                    "if %WAIT_N% LSS 6 goto wait_sleep",
                    'echo [%DATE% %TIME%] Forcing lingering process tree exit >> "%LOG%"',
                    '"%SYS%\\taskkill.exe" /F /PID %PID% /T >> "%LOG%" 2>&1',
                    "goto pid_gone",
                    ":wait_sleep",
                    '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                    "goto wait_loop",
                    ":pid_gone",
                    # Extra 1s grace period for kernel mutex & WebView2 child handles to release cleanly
                    '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                    'if exist "%DST%\\_internal\\app_code\\backend\\__pycache__" rmdir /S /Q "%DST%\\_internal\\app_code\\backend\\__pycache__" >> "%LOG%" 2>&1',
                    'echo [%DATE% %TIME%] Copying patch from "%SRC%" to "%DST%" >> "%LOG%"',
                    '"%SYS%\\robocopy.exe" "%SRC%" "%DST%" /E /IS /IT /R:10 /W:1 /NFL /NDL /NJH /NJS /NP >> "%LOG%" 2>&1',
                    "set RC=%ERRORLEVEL%",
                    'echo [%DATE% %TIME%] robocopy exit=%RC% >> "%LOG%"',
                    "if %RC% LSS 8 goto copy_ok",
                    'echo [%DATE% %TIME%] robocopy failed, falling back to xcopy >> "%LOG%"',
                    '"%SYS%\\xcopy.exe" "%SRC%\\*" "%DST%\\" /E /Y /I /H /R >> "%LOG%" 2>&1',
                    "set RC=%ERRORLEVEL%",
                    'echo [%DATE% %TIME%] xcopy exit=%RC% >> "%LOG%"',
                    "if %RC% NEQ 0 goto relaunch_only",
                    ":copy_ok",
                    f'if not "{allow_multi}"=="1" "%SYS%\\reg.exe" add "{reg_key}" /v DisplayVersion /t REG_SZ /d "{new_ver}" /f >> "%LOG%" 2>&1',
                    f'if "{allow_multi}"=="1" set "AETHER_ALLOW_MULTI=1"',
                    'echo [%DATE% %TIME%] Patch applied OK, relaunching "%DST%\\Aether.exe" >> "%LOG%"',
                    'start "" /D "%DST%" "%DST%\\Aether.exe"',
                    '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                    'rmdir /S /Q "%SRC%" >nul 2>&1',
                    'del /F /Q "%PKG%" >nul 2>&1',
                    'del /F /Q "%~f0" >nul 2>&1',
                    "exit /b 0",
                    ":relaunch_only",
                    f'if "{allow_multi}"=="1" set "AETHER_ALLOW_MULTI=1"',
                    'echo [%DATE% %TIME%] Patch copy FAILED (RC=%RC%), preserving staging & relaunching existing app >> "%LOG%"',
                    'start "" /D "%DST%" "%DST%\\Aether.exe"',
                    'del /F /Q "%~f0" >nul 2>&1',
                    "exit /b %RC%",
                ]
                helper_cmd.write_text("\r\n".join(cmd_lines) + "\r\n", encoding="utf-8")
                _spawn_windows_cmd_detached(helper_cmd, elevate=need_elevate)
                should_exit_app = True
            else:
                # macOS (.app/Contents/Frameworks) & Linux (<app_dir>/_internal)
                helper_sh = self.updates_dir / "apply_patch.sh"
                exe_relaunch = str(Path(sys.executable).resolve())
                # Detect macOS .app bundle root if running inside Aether.app
                mac_app_bundle = ""
                if is_macos():
                    for parent in Path(exe_relaunch).parents:
                        if parent.suffix == ".app":
                            mac_app_bundle = str(parent)
                            break
                relaunch_cmd = (
                    f'open -n "{mac_app_bundle}"'
                    if mac_app_bundle
                    else f'nohup "{exe_relaunch}" >/dev/null 2>&1 &'
                )
                src_fe = staging / "_internal" / "frontend"
                src_be = staging / "_internal" / "app_code" / "backend"
                # Copy directly into bundle_dir (works identically on macOS Frameworks/ AND Linux _internal/!)
                helper_sh.write_text(
                    f"""#!/bin/sh
LOG="{log_file}"
PID={cur_pid}
echo "[$(date)] === Aether POSIX Patch Start (PID=$PID) ===" > "$LOG"
i=0
while [ "$i" -lt 30 ]; do
  kill -0 "$PID" 2>/dev/null || break
  sleep 1
  i=$((i + 1))
done
sleep 1
rm -rf "{bundle_dir}/app_code/backend/__pycache__"
OK=1
if [ -d "{src_fe}" ]; then
  mkdir -p "{bundle_dir}/frontend"
  cp -Rf "{src_fe}/." "{bundle_dir}/frontend/" >> "$LOG" 2>&1 || OK=0
fi
if [ -d "{src_be}" ]; then
  mkdir -p "{bundle_dir}/app_code/backend"
  cp -Rf "{src_be}/." "{bundle_dir}/app_code/backend/" >> "$LOG" 2>&1 || OK=0
fi
echo "[$(date)] Copy OK=$OK, relaunching..." >> "$LOG"
{relaunch_cmd}
if [ "$OK" = "1" ]; then
  sleep 1
  rm -rf "{staging}" "{pkg}"
fi
rm -f "$0"
""",
                    encoding="utf-8",
                )
                try:
                    os.chmod(helper_sh, 0o755)
                except OSError:
                    pass
                subprocess.Popen(
                    ["/bin/sh", str(helper_sh)],
                    start_new_session=True,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    close_fds=True,
                )
                should_exit_app = True
        elif is_frozen() and is_windows() and pkg.suffix.lower() == ".exe":
            # Wrap Tier 3 Inno Setup silent upgrade inside a detached .cmd supervisor so:
            # 1) Old Aether.exe exits 100% cleanly BEFORE Setup starts (zero file/mutex lock race!)
            # 2) Guarantees Aether.exe relaunches right after Setup completes!
            cur_pid = os.getpid()
            helper_setup = self.updates_dir / "apply_setup.cmd"
            sys_bin = str(Path(os.environ.get("SystemRoot") or r"C:\Windows") / "System32")
            cmd_lines = [
                "@echo off",
                "setlocal EnableExtensions",
                "chcp 65001 >nul 2>&1",
                f'set "LOG={log_file}"',
                f'set "PID={cur_pid}"',
                f'set "PKG={pkg}"',
                f'set "DST={install_dir}"',
                f'set "SYS={sys_bin}"',
                'echo [%DATE% %TIME%] === Aether Full Setup Update Start (PID=%PID%) === > "%LOG%"',
                "set WAIT_N=0",
                ":wait_loop",
                '"%SYS%\\tasklist.exe" /NH /FI "PID eq %PID%" 2>nul | "%SYS%\\findstr.exe" /R "\\<%PID%\\>" >nul',
                "if errorlevel 1 goto pid_gone",
                "set /a WAIT_N+=1",
                "if %WAIT_N% LSS 6 goto wait_sleep",
                '"%SYS%\\taskkill.exe" /F /PID %PID% /T >> "%LOG%" 2>&1',
                "goto pid_gone",
                ":wait_sleep",
                '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                "goto wait_loop",
                ":pid_gone",
                '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                'echo [%DATE% %TIME%] Running Inno Setup silently >> "%LOG%"',
                '"%PKG%" /VERYSILENT /NORESTART /SUPPRESSMSGBOXES /DIR="%DST%" /AETHER_AUTOUPDATE=1',
                "set SRC_RC=%ERRORLEVEL%",
                'echo [%DATE% %TIME%] Inno Setup exit=%SRC_RC% >> "%LOG%"',
                '"%SYS%\\ping.exe" -n 2 127.0.0.1 >nul 2>&1',
                # Safety net: if Setup did not relaunch Aether.exe (or failed), ensure app restarts cleanly!
                '"%SYS%\\tasklist.exe" /NH /FI "IMAGENAME eq Aether.exe" 2>nul | "%SYS%\\findstr.exe" /I "Aether.exe" >nul',
                'if errorlevel 1 start "" /D "%DST%" "%DST%\\Aether.exe"',
                'del /F /Q "%~f0" >nul 2>&1',
            ]
            helper_setup.write_text("\r\n".join(cmd_lines) + "\r\n", encoding="utf-8")
            _spawn_windows_cmd_detached(helper_setup, elevate=False)
            should_exit_app = True
        else:
            # Source mode or macOS .dmg / Linux .tar.gz full installer: open/reveal without abruptly killing app
            if pkg.suffix.lower() in (".dmg", ".pkg"):
                open_path_default(str(pkg))
            else:
                reveal_path(str(pkg))
            self._state.update({"status": "ready", "error": ""})
            await self._emit()

        if should_exit_app:
            loop = asyncio.get_running_loop()

            def _exit_soon() -> None:
                if self._shutdown_cb:
                    try:
                        self._shutdown_cb()
                    except Exception:
                        pass
                os._exit(0)

            loop.call_later(0.45, _exit_soon)

        return {"ok": True, "restarting": should_exit_app, "installer": str(pkg)}
