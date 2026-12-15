"""In-App Online Auto-Updater for 星屿 · Aether.

Supports:
- GitHub Releases (`owner/repo` or full `https://github.com/owner/repo`, public or private via PAT)
- Custom JSON update feed (`https://.../latest.json` or local HTTP URL)
- Optional China mainland mirror acceleration with automatic direct fallback
- Streaming download with live WebSocket progress + SHA-256 integrity verification
- Detached silent in-place upgrade (`/VERYSILENT /AETHER_AUTOUPDATE=1`) with auto-relaunch
"""

from __future__ import annotations

import asyncio
import hashlib
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .paths import get_app_dir, get_data_dir, is_frozen
from .store import Store
from .version import APP_VERSION, DEFAULT_UPDATE_SOURCE, FALLBACK_MIRROR_PREFIXES, MIRROR_PRESETS

SETTINGS_KEY = "app_updater_config"
DEFAULT_CONFIG: dict[str, Any] = {
    "source": DEFAULT_UPDATE_SOURCE,  # Locked to official repo unless explicitly overridden via API
    "mirror_mode": "auto",            # "auto" | "direct" | "ghfast" | "ghproxy"
    "custom_mirror": "",
    "github_token": "",
    "auto_check": True,
}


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


def _normalize_source(raw: str) -> tuple[str, str]:
    """Classify source into ('github', 'owner/repo') or ('json', 'https://...') or ('none', '')."""
    s = (raw or "").strip()
    if not s:
        return ("none", "")
    # Full GitHub URL like https://github.com/owner/repo(.git)
    m = re.match(r"^https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git|/.*)?$", s, re.I)
    if m:
        return ("github", m.group(1))
    # Explicit HTTP(S) JSON feed URL
    if re.match(r"^https?://", s, re.I):
        return ("json", s)
    # Shorthand owner/repo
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
        self._cancel_flag = False
        self.updates_dir = get_data_dir() / "updates"
        self.updates_dir.mkdir(parents=True, exist_ok=True)
        self._cleanup_old_installers()

        self._state: dict[str, Any] = {
            "status": "idle",  # idle | checking | available | up_to_date | downloading | verifying | ready | installing | error | unconfigured
            "current_version": APP_VERSION,
            "is_frozen": is_frozen(),
            "install_dir": str(get_app_dir()),
            "latest_version": "",
            "release_notes": "",
            "published_at": "",
            "release_url": "",
            "download_url": "",
            "asset_api_url": "",
            "asset_name": "",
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

    def _cleanup_old_installers(self) -> None:
        """Delete previously downloaded installers that are <= current APP_VERSION."""
        try:
            for item in self.updates_dir.iterdir():
                if not item.is_file():
                    continue
                if item.suffix.lower() == ".part":
                    item.unlink(missing_ok=True)
                    continue
                if item.suffix.lower() == ".exe":
                    m = re.search(r"(\d+\.\d+\.\d+)", item.name)
                    if m and not is_newer_version(m.group(1), APP_VERSION):
                        item.unlink(missing_ok=True)
        except OSError:
            pass

    def get_config(self) -> dict[str, Any]:
        saved = self.store.get_setting(SETTINGS_KEY, {}) or {}
        cfg = dict(DEFAULT_CONFIG)
        cfg.update(saved)
        # Always lock official public repo so users never accidentally break auto-update
        # (only permit localhost URLs for automated tests)
        if DEFAULT_UPDATE_SOURCE and not str(cfg.get("source") or "").startswith("http://127.0.0.1"):
            cfg["source"] = DEFAULT_UPDATE_SOURCE
        if cfg.get("mirror_mode") not in ("auto", "direct", "ghfast", "ghproxy", "custom"):
            cfg["mirror_mode"] = "auto"
        return cfg

    def get_public_config(self) -> dict[str, Any]:
        cfg = self.get_config()
        return {
            "mirror_mode": cfg.get("mirror_mode", "auto"),
            "auto_check": bool(cfg.get("auto_check", True)),
            "mirror_presets": MIRROR_PRESETS,
        }

    def save_config(
        self,
        source: str | None = None,
        mirror_mode: str | None = None,
        custom_mirror: str | None = None,
        github_token: str | None = None,
        clear_token: bool = False,
        auto_check: bool | None = None,
    ) -> dict[str, Any]:
        cfg = self.get_config()
        if source is not None:
            cfg["source"] = source.strip()
        if mirror_mode is not None:
            cfg["mirror_mode"] = mirror_mode.strip() or "direct"
        if custom_mirror is not None:
            cfg["custom_mirror"] = custom_mirror.strip()
        if clear_token:
            cfg["github_token"] = ""
        elif github_token is not None and github_token.strip():
            cfg["github_token"] = github_token.strip()
        if auto_check is not None:
            cfg["auto_check"] = bool(auto_check)
        self.store.set_setting(SETTINGS_KEY, cfg)
        return self.get_public_config()

    def _resolve_mirror_prefix(self, cfg: dict[str, Any]) -> str:
        mode = cfg.get("mirror_mode", "direct")
        if mode == "custom":
            return (cfg.get("custom_mirror") or "").strip()
        for preset in MIRROR_PRESETS:
            if preset["id"] == mode:
                return preset["prefix"]
        return ""

    def get_state(self) -> dict[str, Any]:
        return {
            **self._state,
            "config": self.get_public_config(),
        }

    async def _emit(self) -> None:
        try:
            await self.broadcast({"type": "update_state", "state": self.get_state()})
        except Exception:
            pass

    async def check_for_updates(self, silent: bool = False) -> dict[str, Any]:
        if self._state["status"] in ("downloading", "verifying", "installing"):
            return self.get_state()

        cfg = self.get_config()
        kind, value = _normalize_source(cfg.get("source", ""))
        if kind == "none":
            self._state.update(
                {
                    "status": "unconfigured",
                    "error": "" if silent else "尚未配置 GitHub 仓库或更新源地址，请在下方「更新源设置」中填写（如 用户名/仓库名）。",
                    "last_checked_at": time.time(),
                }
            )
            await self._emit()
            return self.get_state()

        if kind == "invalid":
            self._state.update(
                {
                    "status": "error",
                    "error": f"更新源格式无法识别：{value}（请填写 GitHub 仓库名如 owner/repo，或完整的 latest.json 网址）",
                    "last_checked_at": time.time(),
                }
            )
            await self._emit()
            return self.get_state()

        self._state.update({"status": "checking", "error": ""})
        await self._emit()

        try:
            if kind == "github":
                info = await self._fetch_github_release(value, cfg.get("github_token", ""), cfg.get("mirror_mode", "auto"))
            else:
                info = await self._fetch_json_feed(value)

            latest_ver = info["version"]
            newer = is_newer_version(latest_ver, APP_VERSION)

            # Check if this exact version is already downloaded and verified locally
            asset_name = info.get("asset_name") or f"Aether-Setup-{latest_ver}.exe"
            existing_file = self.updates_dir / Path(asset_name).name
            already_ready = False
            actual_sha = ""
            sha_ok = False
            if newer and existing_file.is_file() and existing_file.stat().st_size > 1024:
                actual_sha = self._sha256_file(existing_file)
                exp = info.get("sha256", "")
                if not exp or actual_sha == exp:
                    already_ready = True
                    sha_ok = bool(exp)

            self._state.update(
                {
                    "status": "ready" if already_ready else ("available" if newer else "up_to_date"),
                    "latest_version": latest_ver,
                    "release_notes": info.get("notes", ""),
                    "published_at": info.get("published_at", ""),
                    "release_url": info.get("release_url", ""),
                    "download_url": info.get("download_url", ""),
                    "asset_api_url": info.get("asset_api_url", ""),
                    "asset_name": Path(asset_name).name,
                    "expected_sha256": info.get("sha256", ""),
                    "actual_sha256": actual_sha if already_ready else "",
                    "sha256_verified": sha_ok if already_ready else False,
                    "total_bytes": int(info.get("size") or (existing_file.stat().st_size if already_ready else 0)),
                    "downloaded_bytes": existing_file.stat().st_size if already_ready else 0,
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

        await self._emit()
        return self.get_state()

    async def _fetch_github_release(self, repo: str, token: str, mirror_mode: str = "auto") -> dict[str, Any]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": f"Aether-Desktop/{APP_VERSION}",
        }
        if token.strip():
            headers["Authorization"] = f"Bearer {token.strip()}"

        # If user selected a China mainland mirror explicitly, try mirrored latest.json first
        raw_latest_json = f"https://github.com/{repo}/releases/latest/download/latest.json"
        if not token.strip() and mirror_mode in ("ghfast", "ghproxy"):
            prefix = self._resolve_mirror_prefix({"mirror_mode": mirror_mode})
            if prefix:
                try:
                    return await self._fetch_json_feed(_build_mirror_url(raw_latest_json, prefix))
                except Exception:
                    pass

        api_url = f"https://api.github.com/repos/{repo}/releases/latest"
        try:
            return await self._fetch_github_api_direct(repo, api_url, headers, token)
        except Exception as direct_err:
            # In auto/mirror mode for public repos, gracefully fall back to mirrored latest.json!
            if not token.strip() and mirror_mode in ("auto", "ghfast", "ghproxy"):
                for prefix in FALLBACK_MIRROR_PREFIXES:
                    try:
                        return await self._fetch_json_feed(_build_mirror_url(raw_latest_json, prefix))
                    except Exception:
                        continue
            raise direct_err

    async def _fetch_github_api_direct(self, repo: str, api_url: str, headers: dict[str, str], token: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            resp = await client.get(api_url, headers=headers)
            if resp.status_code == 404:
                raise RuntimeError(f"仓库 {repo} 不存在或尚未发布任何 Release")
            if resp.status_code == 401:
                raise RuntimeError("GitHub 认证失效")
            if resp.status_code == 403:
                raise RuntimeError("GitHub API 暂时达到频率限制，请稍后再试")
            resp.raise_for_status()
            rel = resp.json()

            tag = (rel.get("tag_name") or rel.get("name") or "").strip()
            version = tag.lstrip("vV")
            if not version:
                raise RuntimeError("Release 未包含有效版本号")

            assets = rel.get("assets") or []
            exe_asset: dict[str, Any] | None = None
            checksum_asset: dict[str, Any] | None = None
            for a in assets:
                name = str(a.get("name") or "")
                low = name.lower()
                if low.endswith(".exe"):
                    if exe_asset is None or "setup" in low:
                        exe_asset = a
                elif low in ("sha256sums.txt", "sha256.txt", "checksums.txt", "latest.json"):
                    checksum_asset = a

            if not exe_asset:
                raise RuntimeError(f"最新 Release ({tag}) 中未找到 Windows 安装包 (.exe)")

            # Resolve SHA-256 from GitHub native asset digest, release notes, or checksum asset
            expected_sha = ""
            raw_digest = str(exe_asset.get("digest") or "")
            if raw_digest.lower().startswith("sha256:"):
                cand = raw_digest.split(":", 1)[1].strip().lower()
                if re.fullmatch(r"[a-f0-9]{64}", cand):
                    expected_sha = cand

            if not expected_sha:
                expected_sha = _extract_sha256_from_text(rel.get("body") or "", exe_asset["name"])

            if not expected_sha and checksum_asset:
                try:
                    c_url = checksum_asset.get("url") if token.strip() else checksum_asset.get("browser_download_url")
                    c_headers = dict(headers)
                    if token.strip():
                        c_headers["Accept"] = "application/octet-stream"
                    c_resp = await client.get(c_url, headers=c_headers, timeout=12.0)
                    if c_resp.status_code == 200:
                        if str(checksum_asset.get("name", "")).lower().endswith(".json"):
                            j = c_resp.json()
                            cand = str(j.get("sha256") or "").strip().lower()
                            if re.fullmatch(r"[a-f0-9]{64}", cand):
                                expected_sha = cand
                        else:
                            expected_sha = _extract_sha256_from_text(c_resp.text, exe_asset["name"])
                except Exception:
                    pass

            return {
                "version": version,
                "notes": (rel.get("body") or "").strip(),
                "published_at": rel.get("published_at") or "",
                "release_url": rel.get("html_url") or f"https://github.com/{repo}/releases",
                "download_url": exe_asset.get("browser_download_url") or "",
                "asset_api_url": exe_asset.get("url") or "",
                "asset_name": exe_asset.get("name") or f"Aether-Setup-{version}.exe",
                "size": int(exe_asset.get("size") or 0),
                "sha256": expected_sha,
            }

    async def _fetch_json_feed(self, feed_url: str) -> dict[str, Any]:
        # Bypass proxy for localhost test/LAN feeds
        host = (urlparse(feed_url).hostname or "").lower()
        is_local = host in ("127.0.0.1", "localhost", "::1")
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, trust_env=not is_local) as client:
            resp = await client.get(feed_url, headers={"User-Agent": f"Aether-Desktop/{APP_VERSION}"})
            resp.raise_for_status()
            data = resp.json()

        version = str(data.get("version") or "").strip().lstrip("vV")
        download_url = str(data.get("url") or data.get("download_url") or "").strip()
        if not version or not download_url:
            raise RuntimeError("latest.json 缺少 version 或 url 字段")

        asset_name = str(data.get("filename") or Path(urlparse(download_url).path).name or f"Aether-Setup-{version}.exe")
        sha = str(data.get("sha256") or "").strip().lower()
        if sha and not re.fullmatch(r"[a-f0-9]{64}", sha):
            sha = ""

        return {
            "version": version,
            "notes": str(data.get("notes") or data.get("changelog") or "").strip(),
            "published_at": str(data.get("published_at") or ""),
            "release_url": str(data.get("release_url") or feed_url),
            "download_url": download_url,
            "asset_api_url": "",
            "asset_name": asset_name,
            "size": int(data.get("size") or 0),
            "sha256": sha,
        }

    @staticmethod
    def _sha256_file(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(256 * 1024), b""):
                h.update(chunk)
        return h.hexdigest().lower()

    async def start_download(self) -> dict[str, Any]:
        if self._state["status"] == "downloading":
            return self.get_state()
        if self._state["status"] == "ready" and self._state.get("downloaded_path") and Path(self._state["downloaded_path"]).is_file():
            return self.get_state()
        if not self._state.get("download_url") and not self._state.get("asset_api_url"):
            raise RuntimeError("请先检查更新并获取到可用版本后再下载")

        self._cancel_flag = False
        self._download_task = asyncio.create_task(self._download_worker())
        return self.get_state()

    async def cancel_download(self) -> dict[str, Any]:
        self._cancel_flag = True
        if self._download_task and not self._download_task.done():
            self._download_task.cancel()
        if self._state["status"] == "downloading":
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
        return self.get_state()

    async def _download_worker(self) -> None:
        cfg = self.get_config()
        token = (cfg.get("github_token") or "").strip()
        mirror_prefix = self._resolve_mirror_prefix(cfg)

        raw_url = self._state.get("download_url", "")
        api_url = self._state.get("asset_api_url", "")
        asset_name = Path(self._state.get("asset_name") or f"Aether-Setup-{self._state.get('latest_version', 'new')}.exe").name
        final_path = self.updates_dir / asset_name
        part_path = self.updates_dir / (asset_name + ".part")

        # Build ordered candidate URLs:
        # - auto: direct first, then China mainland mirror fallbacks automatically!
        # - ghfast / ghproxy / custom: chosen mirror first, then direct fallback
        candidates: list[tuple[str, dict[str, str]]] = []
        base_headers = {"User-Agent": f"Aether-Desktop/{APP_VERSION}"}
        mirror_mode = cfg.get("mirror_mode", "auto")
        if token and api_url:
            candidates.append(
                (api_url, {**base_headers, "Authorization": f"Bearer {token}", "Accept": "application/octet-stream"})
            )
        elif mirror_mode == "auto":
            if raw_url:
                candidates.append((raw_url, base_headers))
                if raw_url.lower().startswith("https://github.com/"):
                    for pfx in FALLBACK_MIRROR_PREFIXES:
                        candidates.append((_build_mirror_url(raw_url, pfx), base_headers))
        else:
            if mirror_prefix and raw_url.lower().startswith("https://github.com/"):
                candidates.append((_build_mirror_url(raw_url, mirror_prefix), base_headers))
            if raw_url:
                candidates.append((raw_url, base_headers))

        self._state.update(
            {
                "status": "downloading",
                "downloaded_bytes": 0,
                "percent": 0.0,
                "speed_bps": 0.0,
                "error": "",
            }
        )
        await self._emit()

        last_err: Exception | None = None
        for idx, (url, headers) in enumerate(candidates):
            try:
                host = (urlparse(url).hostname or "").lower()
                is_local = host in ("127.0.0.1", "localhost", "::1")
                hasher = hashlib.sha256()
                started = time.monotonic()
                last_emit = started
                downloaded = 0

                async with httpx.AsyncClient(
                    timeout=httpx.Timeout(connect=20.0, read=60.0, write=30.0, pool=20.0),
                    follow_redirects=True,
                    trust_env=not is_local,
                ) as client:
                    async with client.stream("GET", url, headers=headers) as resp:
                        resp.raise_for_status()
                        total = int(resp.headers.get("content-length") or self._state.get("total_bytes") or 0)
                        if total > 0:
                            self._state["total_bytes"] = total

                        with open(part_path, "wb") as fh:
                            async for chunk in resp.aiter_bytes(chunk_size=128 * 1024):
                                if self._cancel_flag:
                                    raise asyncio.CancelledError()
                                fh.write(chunk)
                                hasher.update(chunk)
                                downloaded += len(chunk)
                                now = time.monotonic()
                                if now - last_emit >= 0.25:
                                    elapsed = max(now - started, 0.05)
                                    pct = (downloaded * 100.0 / total) if total > 0 else 0.0
                                    self._state.update(
                                        {
                                            "downloaded_bytes": downloaded,
                                            "percent": round(min(pct, 99.9), 1),
                                            "speed_bps": round(downloaded / elapsed, 1),
                                        }
                                    )
                                    await self._emit()
                                    last_emit = now

                # Verify SHA-256
                self._state.update(
                    {
                        "status": "verifying",
                        "downloaded_bytes": downloaded,
                        "percent": 100.0,
                        "speed_bps": 0.0,
                    }
                )
                await self._emit()

                actual_sha = hasher.hexdigest().lower()
                expected_sha = (self._state.get("expected_sha256") or "").strip().lower()
                if expected_sha and actual_sha != expected_sha:
                    part_path.unlink(missing_ok=True)
                    raise RuntimeError(f"安装包 SHA-256 校验失败（文件可能损坏），已自动删除，请重新下载")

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
                return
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
                return
            except Exception as exc:
                part_path.unlink(missing_ok=True)
                last_err = exc
                if idx + 1 < len(candidates):
                    continue

        self._state.update(
            {
                "status": "error",
                "speed_bps": 0.0,
                "error": f"下载更新失败：{last_err}",
            }
        )
        await self._emit()

    async def apply_update_and_restart(self) -> dict[str, Any]:
        installer_str = self._state.get("downloaded_path") or ""
        installer = Path(installer_str)
        if not installer_str or not installer.is_file():
            raise RuntimeError("尚未找到已下载的安装包，请先点击下载更新")

        # Re-verify SHA-256 right before execution if expected hash is known
        expected_sha = (self._state.get("expected_sha256") or "").strip().lower()
        if expected_sha:
            actual_sha = self._sha256_file(installer)
            if actual_sha != expected_sha:
                installer.unlink(missing_ok=True)
                self._state.update({"status": "error", "downloaded_path": "", "error": "安装前 SHA-256 复核失败，请重新下载"})
                await self._emit()
                raise RuntimeError("安装前 SHA-256 复核失败")

        self._state.update({"status": "installing", "error": ""})
        await self._emit()

        install_dir = str(get_app_dir())
        creation_flags = (
            getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        )

        if is_frozen():
            cmd = [
                str(installer),
                "/VERYSILENT",
                "/NORESTART",
                "/SUPPRESSMSGBOXES",
                f"/DIR={install_dir}",
                "/AETHER_AUTOUPDATE=1",
            ]
        else:
            # Source/dev mode: open installer wizard normally so dev workspace isn't killed unexpectedly
            cmd = [str(installer)]

        subprocess.Popen(cmd, creationflags=creation_flags, close_fds=True)

        if is_frozen():
            loop = asyncio.get_running_loop()

            def _exit_soon() -> None:
                if self._shutdown_cb:
                    try:
                        self._shutdown_cb()
                    except Exception:
                        pass
                os._exit(0)

            loop.call_later(0.6, _exit_soon)

        return {"ok": True, "restarting": is_frozen(), "installer": str(installer)}
