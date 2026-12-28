"""Unified In-App Official CLI Installer with Real-Time Byte Progress, Speed & ETA.

Supports all 4 official OAuth CLI runtimes on Windows:
- Antigravity (`agy.exe`): official Google Cloud Run manifest + SHA-512 verification
- Codex (`codex.exe`): official GitHub `openai/codex` latest release zip extraction
- Claude Code (`claude.exe`): official `downloads.claude.ai` manifest + SHA-256 + `claude.exe install`
- Muse (`muse-bin-*.exe` + `muse.cmd`): official `api.meta.ai/muse-code` manifest + SHA-256 + launcher shim

Streams all downloads via `httpx` (auto-honoring Windows system proxy) and broadcasts
throttled `cli_install_progress` WebSocket events (~120ms) with exact downloaded/total bytes,
percentage, speed (B/s), and estimated remaining seconds (ETA).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .platform_compat import (
    get_arch_name,
    get_os_name,
    get_subprocess_kwargs,
    get_system_proxy_env,
    get_system_proxy_url,
    is_windows,
)
from .version import FAST_MIRROR_PREFIXES

CLI_SWARM_CONNS = 16
CLI_CHUNK_BYTES = 512 * 1024  # 512 KB HTTP Range slices
CLI_MIN_PARALLEL_BYTES = 2 * 1024 * 1024  # Split binaries >= 2 MB into parallel Range slices

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]
BeforeReplaceFn = Callable[[str], Awaitable[None]]
AfterInstalledFn = Callable[[str, str, bool, str], Awaitable[None]]

INSTALLABLE_CLI_ENGINES = ("antigravity", "codex", "claude", "muse")

CLI_INSTALL_META: dict[str, dict[str, str]] = {
    "antigravity": {
        "name": "Antigravity CLI",
        "binary": "agy.exe",
        "account_label": "Google 官方账号",
        "official_url": "https://antigravity.google/",
    },
    "codex": {
        "name": "Codex CLI",
        "binary": "codex.exe",
        "account_label": "ChatGPT 官方账号",
        "official_url": "https://github.com/openai/codex/releases",
    },
    "claude": {
        "name": "Claude Code CLI",
        "binary": "claude.exe",
        "account_label": "Claude 官方账号",
        "official_url": "https://claude.ai/login",
    },
    "muse": {
        "name": "Muse Code CLI",
        "binary": "muse.cmd",
        "account_label": "Meta 官方账号",
        "official_url": "https://dev.meta.ai/",
    },
}


def _is_arm64() -> bool:
    return platform.machine().lower() in ("arm64", "aarch64")


def _get_proxy_url() -> str | None:
    return get_system_proxy_url()


def _add_dir_to_user_path(dir_path: Path) -> None:
    """Safely append `dir_path` to current process PATH and HKCU\\Environment\\Path."""
    target = str(dir_path.resolve()).rstrip("\\/")
    if not target:
        return
    # Update current process PATH right away so shutil.which works immediately
    cur_proc = os.environ.get("PATH", "")
    proc_parts = [p.rstrip("\\/").lower() for p in cur_proc.split(os.pathsep) if p.strip()]
    if target.lower() not in proc_parts:
        os.environ["PATH"] = f"{target}{os.pathsep}{cur_proc}" if cur_proc else target

    if os.name != "nt":
        return
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            "Environment",
            0,
            winreg.KEY_READ | winreg.KEY_WRITE,
        ) as key:
            try:
                cur_reg, reg_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                cur_reg, reg_type = "", winreg.REG_EXPAND_SZ
            parts = [p for p in str(cur_reg).split(";") if p.strip()]
            norm = {p.rstrip("\\/").lower() for p in parts}
            if target.lower() not in norm:
                parts.append(target)
                winreg.SetValueEx(
                    key,
                    "Path",
                    0,
                    reg_type if reg_type in (winreg.REG_SZ, winreg.REG_EXPAND_SZ) else winreg.REG_EXPAND_SZ,
                    ";".join(parts),
                )
    except Exception:
        pass


def _default_cli_state(engine: str) -> dict[str, Any]:
    return {
        "engine": engine,
        "stage": "idle",  # idle | resolving | downloading | verifying | installing | done | error | cancelled
        "version": "",
        "downloaded_bytes": 0,
        "total_bytes": 0,
        "percent": 0.0,
        "speed_bps": 0,
        "eta_sec": None,
        "message": "",
        "error": "",
        "cli_exe": "",
        "sha_verified": False,
        "seq": 0,
        "updated_at": 0.0,
    }


class CliInstallerManager:
    """Coordinates live byte-progress downloads & installations for Antigravity / Codex / Claude / Muse CLIs."""

    def __init__(
        self,
        broadcast: BroadcastFn,
        *,
        on_before_replace: BeforeReplaceFn | None = None,
        on_installed: AfterInstalledFn | None = None,
    ) -> None:
        self.broadcast = broadcast
        self._on_before_replace = on_before_replace
        self._on_installed = on_installed
        self._states: dict[str, dict[str, Any]] = {
            eng: _default_cli_state(eng) for eng in INSTALLABLE_CLI_ENGINES
        }
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._last_broadcast_ts: dict[str, float] = {}

    def get_state(self, engine: str) -> dict[str, Any]:
        if engine not in self._states:
            raise ValueError(f"Unsupported CLI installer engine: {engine}")
        return dict(self._states[engine])

    def get_all_states(self) -> dict[str, dict[str, Any]]:
        return {eng: dict(st) for eng, st in self._states.items()}

    def is_running(self, engine: str) -> bool:
        t = self._tasks.get(engine)
        return bool(t and not t.done())

    async def _emit(self, engine: str, *, force: bool = False, **updates: Any) -> dict[str, Any]:
        st = self._states[engine]
        prev_stage = st["stage"]
        st.update(updates)
        st["updated_at"] = time.time()
        now = time.monotonic()
        stage_changed = st["stage"] != prev_stage
        if force or stage_changed or (now - self._last_broadcast_ts.get(engine, 0.0)) >= 0.12:
            st["seq"] = int(st.get("seq", 0)) + 1
            self._last_broadcast_ts[engine] = now
            snap = dict(st)
            try:
                await self.broadcast(
                    {
                        "type": "cli_install_progress",
                        "engine": engine,
                        "state": snap,
                    }
                )
            except Exception:
                pass
            return snap
        return dict(st)

    async def start_install(
        self,
        engine: str,
        *,
        auto_login: bool = True,
        profile_id: str = "default",
    ) -> dict[str, Any]:
        if engine not in INSTALLABLE_CLI_ENGINES:
            raise ValueError(f"引擎 {engine} 不支持一键安装官方 CLI")
        if self.is_running(engine):
            return {"ok": True, "already_running": True, "state": self.get_state(engine)}

        st = await self._emit(
            engine,
            force=True,
            stage="resolving",
            version="",
            downloaded_bytes=0,
            total_bytes=0,
            percent=0.0,
            speed_bps=0,
            eta_sec=None,
            message=f"正在获取 {CLI_INSTALL_META[engine]['name']} 官方最新版本信息…",
            error="",
            cli_exe="",
            sha_verified=False,
        )
        task = asyncio.create_task(
            self._run_install_job(engine, auto_login=auto_login, profile_id=profile_id)
        )
        self._tasks[engine] = task
        return {"ok": True, "already_running": False, "state": st}

    async def cancel_install(self, engine: str) -> dict[str, Any]:
        if engine not in INSTALLABLE_CLI_ENGINES:
            raise ValueError(f"Unsupported engine: {engine}")
        t = self._tasks.get(engine)
        if t and not t.done():
            t.cancel()
            try:
                await asyncio.wait_for(asyncio.shield(t), timeout=2.0)
            except Exception:
                pass
        st = await self._emit(
            engine,
            force=True,
            stage="cancelled",
            speed_bps=0,
            eta_sec=None,
            message="已取消下载安装",
            error="",
        )
        return {"ok": True, "state": st}

    async def _probe_download_route(
        self, label: str, url: str, proxy_url: str | None, headers: dict[str, str]
    ) -> dict[str, Any] | None:
        """Fast 128 KB Range probe to detect Range support, total size, and real link throughput."""
        timeout = httpx.Timeout(connect=10.0, read=12.0, write=10.0, pool=10.0)
        try:
            async with httpx.AsyncClient(
                proxy=proxy_url,
                follow_redirects=True,
                timeout=timeout,
                limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
            ) as probe_client:
                t0 = time.monotonic()
                async with probe_client.stream(
                    "GET",
                    url,
                    headers={**headers, "Range": "bytes=0-131071"},
                ) as resp:
                    if resp.status_code not in (200, 206):
                        return None
                    got = 0
                    async for ch in resp.aiter_bytes(65536):
                        got += len(ch)
                        if got >= 131072:
                            break
                    dt = max(time.monotonic() - t0, 0.02)
                    total = 0
                    cr = resp.headers.get("content-range") or ""
                    m = re.search(r"/(\d+)$", cr)
                    if m:
                        total = int(m.group(1))
                    elif resp.status_code == 200 and (resp.headers.get("content-length") or "").isdigit():
                        total = int(resp.headers["content-length"])
                    supports_range = resp.status_code == 206 or (
                        "bytes" in (resp.headers.get("accept-ranges") or "").lower()
                    )
                    return {
                        "label": label,
                        "url": str(resp.url),
                        "orig_url": url,
                        "proxy_url": proxy_url,
                        "bps": got / dt,
                        "total": total,
                        "supports_range": supports_range,
                    }
        except Exception:
            return None

    async def _parallel_range_download(
        self,
        routes: list[dict[str, Any]],
        tmp_path: Path,
        total: int,
        engine: str,
        *,
        headers: dict[str, str],
        version: str = "",
    ) -> None:
        """16-worker work-stealing HTTP Range downloader across one or more healthy routes."""
        slices: list[tuple[int, int]] = []
        pos = 0
        while pos < total:
            end = min(total - 1, pos + CLI_CHUNK_BYTES - 1)
            slices.append((pos, end))
            pos = end + 1

        queue: asyncio.Queue[tuple[int, int]] = asyncio.Queue()
        for sl in slices:
            queue.put_nowait(sl)

        with tmp_path.open("wb") as fp:
            fp.truncate(total)

        fh = tmp_path.open("r+b")
        write_lock = threading.Lock()
        downloaded = 0
        t_start = time.monotonic()
        win_t = t_start
        win_b = 0
        smooth_bps = 0.0
        n_workers = min(CLI_SWARM_CONNS, len(slices))
        route_note = (
            f"多线 {n_workers} 线程加速（{len(routes)} 线路）"
            if len(routes) > 1
            else f"{routes[0]['label']} · {n_workers} 线程加速"
        )
        await self._emit(
            engine,
            force=True,
            stage="downloading",
            version=version,
            downloaded_bytes=0,
            total_bytes=total,
            percent=0.0,
            speed_bps=0,
            eta_sec=None,
            message=f"正在下载 {CLI_INSTALL_META[engine]['name']}"
            + (f" v{version}" if version else "")
            + f"（{route_note}）…",
        )

        # Build one pooled client per distinct route proxy configuration
        route_clients: list[tuple[dict[str, Any], httpx.AsyncClient]] = []
        timeout = httpx.Timeout(connect=20.0, read=45.0, write=20.0, pool=20.0)
        for rt in routes:
            c = httpx.AsyncClient(
                proxy=rt["proxy_url"],
                follow_redirects=True,
                timeout=timeout,
                limits=httpx.Limits(max_connections=CLI_SWARM_CONNS + 4, max_keepalive_connections=CLI_SWARM_CONNS),
            )
            route_clients.append((rt, c))

        first_error: list[BaseException] = []

        async def _worker(wid: int) -> None:
            nonlocal downloaded, win_t, win_b, smooth_bps
            primary_idx = wid % len(route_clients)
            while True:
                if first_error:
                    return
                try:
                    start, end = queue.get_nowait()
                except asyncio.QueueEmpty:
                    return
                expected_len = end - start + 1
                ok = False
                last_exc: Exception | None = None
                for attempt in range(3):
                    rt, cli = route_clients[(primary_idx + attempt) % len(route_clients)]
                    req_url = rt["url"] if attempt == 0 else rt["orig_url"]
                    got_in_attempt = 0
                    try:
                        async with cli.stream(
                            "GET",
                            req_url,
                            headers={**headers, "Range": f"bytes={start}-{end}"},
                        ) as resp:
                            if resp.status_code != 206:
                                raise RuntimeError(f"Range HTTP {resp.status_code}")
                            buf = bytearray()
                            async for chunk in resp.aiter_bytes(131072):
                                if not chunk:
                                    continue
                                buf.extend(chunk)
                                n = len(chunk)
                                got_in_attempt += n
                                downloaded += n
                                win_b += n
                                now = time.monotonic()
                                dt = now - win_t
                                if dt >= 0.25:
                                    inst_bps = win_b / dt
                                    smooth_bps = inst_bps if smooth_bps <= 0 else (smooth_bps * 0.65 + inst_bps * 0.35)
                                    win_t = now
                                    win_b = 0
                                elif smooth_bps <= 0 and (now - t_start) > 0.08:
                                    smooth_bps = downloaded / max(0.08, now - t_start)
                                pct = round(min(99.9, (downloaded / total) * 100.0), 1)
                                eta = (
                                    max(0, int(round((total - downloaded) / smooth_bps)))
                                    if smooth_bps > 1024
                                    else None
                                )
                                await self._emit(
                                    engine,
                                    force=False,
                                    stage="downloading",
                                    version=version,
                                    downloaded_bytes=min(downloaded, total),
                                    total_bytes=total,
                                    percent=pct,
                                    speed_bps=int(smooth_bps),
                                    eta_sec=eta,
                                )
                            if len(buf) != expected_len:
                                raise RuntimeError(f"分片长度不完整 ({len(buf)}/{expected_len})")
                            with write_lock:
                                fh.seek(start)
                                fh.write(buf)
                            ok = True
                            break
                    except asyncio.CancelledError:
                        raise
                    except Exception as exc:
                        if got_in_attempt:
                            downloaded = max(0, downloaded - got_in_attempt)
                        last_exc = exc
                        await asyncio.sleep(0.25 * (attempt + 1))
                if not ok:
                    first_error.append(last_exc or RuntimeError("分片下载失败"))
                    return

        try:
            tasks = [asyncio.create_task(_worker(i)) for i in range(n_workers)]
            try:
                await asyncio.gather(*tasks)
            except BaseException:
                for t in tasks:
                    if not t.done():
                        t.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
                raise
            if first_error:
                raise first_error[0]
        finally:
            try:
                fh.close()
            except Exception:
                pass
            await asyncio.gather(*(c.aclose() for _, c in route_clients), return_exceptions=True)

    @staticmethod
    def _hash_file_sync(path: Path, algo: str) -> str:
        h = hashlib.new(algo)
        with path.open("rb") as fp:
            for chunk in iter(lambda: fp.read(512 * 1024), b""):
                h.update(chunk)
        return h.hexdigest().lower()

    async def _stream_download(
        self,
        client: httpx.AsyncClient,
        url: str,
        dest_path: Path,
        engine: str,
        *,
        expected_total: int = 0,
        hash_algo: str = "",
        expected_hash: str = "",
        version: str = "",
    ) -> bool:
        """Download a CLI binary via 16-connection HTTP Range acceleration (plus GitHub mirror racing for Codex)
        with transparent fallback to single-stream download, real-time progress, and SHA verification."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        headers = {"User-Agent": "Aether-Desk-Installer/1.6"}
        proxy_url = _get_proxy_url()
        total = max(0, int(expected_total or 0))
        is_local = (urlparse(url).hostname or "").lower() in ("127.0.0.1", "localhost", "::1")

        try:
            # 1. For binaries >= 2MB (or unknown size), probe Range support & race fastest route(s)
            chosen_routes: list[dict[str, Any]] = []
            if total == 0 or total >= CLI_MIN_PARALLEL_BYTES:
                candidates: list[tuple[str, str, str | None]] = []
                if is_local:
                    candidates.append(("本地源", url, None))
                elif url.lower().startswith("https://github.com/"):
                    # Codex GitHub Release: race domestic GitHub CDN mirrors + proxy/direct GitHub!
                    for pfx in FAST_MIRROR_PREFIXES:
                        host = urlparse(pfx).hostname or pfx
                        m_url = pfx.rstrip("/") + "/" + url
                        candidates.append((host, m_url, None))
                    candidates.append(("GitHub 官方源", url, proxy_url))
                else:
                    candidates.append(("官方代理源" if proxy_url else "官方直连", url, proxy_url))
                    if proxy_url:
                        candidates.append(("官方直连", url, None))

                probed = await asyncio.gather(
                    *(self._probe_download_route(lbl, u, prx, headers) for lbl, u, prx in candidates)
                )
                good = [r for r in probed if r is not None]
                good.sort(key=lambda r: r["bps"], reverse=True)
                if good:
                    if good[0]["total"] > 0:
                        total = good[0]["total"]
                    range_routes = [r for r in good if r["supports_range"]]
                    if range_routes and total >= CLI_MIN_PARALLEL_BYTES:
                        # Keep top 3 healthy fast routes (within 25% of top route speed) for aggregate swarm
                        top_bps = range_routes[0]["bps"]
                        chosen_routes = [
                            r for r in range_routes[:3] if r["bps"] >= top_bps * 0.25
                        ] or [range_routes[0]]

            used_parallel = False
            if chosen_routes and total >= CLI_MIN_PARALLEL_BYTES:
                try:
                    await self._parallel_range_download(
                        chosen_routes,
                        tmp_path,
                        total,
                        engine,
                        headers=headers,
                        version=version,
                    )
                    used_parallel = True
                except asyncio.CancelledError:
                    raise
                except Exception:
                    # Seamless fallback to single stream if any upstream CDN rejects Range mid-flight
                    used_parallel = False
                    if tmp_path.exists():
                        try:
                            tmp_path.unlink()
                        except Exception:
                            pass

            downloaded = total if used_parallel else 0
            hasher = hashlib.new(hash_algo) if (hash_algo and not used_parallel) else None

            if not used_parallel:
                t_start = time.monotonic()
                win_t = t_start
                win_b = 0
                smooth_bps = 0.0
                async with client.stream("GET", url, headers=headers) as resp:
                    if resp.status_code >= 400:
                        body = (await resp.aread()).decode("utf-8", errors="replace")[:200]
                        raise RuntimeError(f"下载失败 (HTTP {resp.status_code}): {body}")
                    cl = resp.headers.get("content-length")
                    if cl and cl.isdigit():
                        total = int(cl)
                    await self._emit(
                        engine,
                        force=True,
                        stage="downloading",
                        version=version,
                        downloaded_bytes=0,
                        total_bytes=total,
                        percent=0.0,
                        speed_bps=0,
                        eta_sec=None,
                        message=f"正在下载 {CLI_INSTALL_META[engine]['name']}" + (f" v{version}" if version else "") + "…",
                    )
                    with tmp_path.open("wb") as fp:
                        async for chunk in resp.aiter_bytes(chunk_size=131072):
                            if not chunk:
                                continue
                            fp.write(chunk)
                            if hasher is not None:
                                hasher.update(chunk)
                            n = len(chunk)
                            downloaded += n
                            win_b += n
                            now = time.monotonic()
                            dt = now - win_t
                            if dt >= 0.25:
                                inst_bps = win_b / dt
                                smooth_bps = inst_bps if smooth_bps <= 0 else (smooth_bps * 0.65 + inst_bps * 0.35)
                                win_t = now
                                win_b = 0
                            elif smooth_bps <= 0 and (now - t_start) > 0.08:
                                smooth_bps = downloaded / max(0.08, now - t_start)
                            pct = round(min(99.9, (downloaded / total) * 100.0), 1) if total > 0 else 0.0
                            eta = (
                                max(0, int(round((total - downloaded) / smooth_bps)))
                                if (total > 0 and smooth_bps > 1024)
                                else None
                            )
                            await self._emit(
                                engine,
                                force=False,
                                stage="downloading",
                                version=version,
                                downloaded_bytes=downloaded,
                                total_bytes=total,
                                percent=pct,
                                speed_bps=int(smooth_bps),
                                eta_sec=eta,
                            )

            final_total = total or downloaded
            sha_ok = False
            if hash_algo and expected_hash:
                await self._emit(
                    engine,
                    force=True,
                    stage="verifying",
                    downloaded_bytes=final_total,
                    total_bytes=final_total,
                    percent=100.0,
                    speed_bps=0,
                    eta_sec=0,
                    message=f"正在校验 {hash_algo.upper()} 文件完整性…",
                )
                actual = (
                    hasher.hexdigest().lower()
                    if hasher is not None
                    else await asyncio.to_thread(self._hash_file_sync, tmp_path, hash_algo)
                )
                if actual != expected_hash.strip().lower():
                    raise RuntimeError(f"{hash_algo.upper()} 校验不匹配（下载文件可能已损坏），请重试。")
                sha_ok = True
            os.replace(tmp_path, dest_path)
            return sha_ok
        except BaseException:
            if tmp_path.exists():
                try:
                    tmp_path.unlink()
                except Exception:
                    pass
            raise

    async def _run_install_job(self, engine: str, *, auto_login: bool, profile_id: str) -> None:
        proxy_url = _get_proxy_url()
        timeout = httpx.Timeout(connect=25.0, read=60.0, write=30.0, pool=25.0)
        try:
            async with httpx.AsyncClient(
                proxy=proxy_url,
                follow_redirects=True,
                timeout=timeout,
            ) as client:
                if engine == "antigravity":
                    cli_exe, version, sha_ok = await self._install_antigravity(client)
                elif engine == "codex":
                    cli_exe, version, sha_ok = await self._install_codex(client)
                elif engine == "claude":
                    cli_exe, version, sha_ok = await self._install_claude(client)
                elif engine == "muse":
                    cli_exe, version, sha_ok = await self._install_muse(client)
                else:
                    raise ValueError(f"Unsupported engine: {engine}")

            await self._emit(
                engine,
                force=True,
                stage="done",
                version=version,
                percent=100.0,
                speed_bps=0,
                eta_sec=0,
                cli_exe=cli_exe,
                sha_verified=sha_ok,
                message=(
                    f"{CLI_INSTALL_META[engine]['name']}"
                    + (f" v{version}" if version else "")
                    + (" 安装完成！正在拉起官方账号登录…" if auto_login else " 安装完成！")
                ),
                error="",
            )
            if self._on_installed:
                try:
                    await self._on_installed(engine, cli_exe, auto_login, profile_id)
                except Exception:
                    pass
        except asyncio.CancelledError:
            await self._emit(
                engine,
                force=True,
                stage="cancelled",
                speed_bps=0,
                eta_sec=None,
                message="下载安装已取消",
                error="",
            )
        except Exception as exc:
            err_txt = str(exc) or type(exc).__name__
            if not proxy_url and any(k in err_txt.lower() for k in ("timeout", "connect", "ssl", "reset", "eof")):
                err_txt = f"{err_txt}（提示：未检测到系统代理，官方海外源建议开启代理后重试）"
            await self._emit(
                engine,
                force=True,
                stage="error",
                speed_bps=0,
                eta_sec=None,
                error=err_txt[:340],
                message=f"安装失败：{err_txt[:240]}",
            )

    # ---------- Per-Engine Official Installers ----------

    async def _install_antigravity(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        os_name = get_os_name()
        arch = "arm64" if _is_arm64() else "amd64"
        plat_prefix = "windows" if os_name == "windows" else ("darwin" if os_name == "macos" else "linux")
        plat = f"{plat_prefix}_{arch}"
        manifest_url = f"https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/{plat}.json"
        r = await client.get(manifest_url, headers={"User-Agent": "Aether-Desk-Installer/2.0"})
        r.raise_for_status()
        meta = r.json()
        version = str(meta.get("version") or "").strip()
        dl_url = str(meta.get("url") or "").strip()
        sha512 = str(meta.get("sha512") or "").strip()
        if not dl_url:
            raise RuntimeError("未能从 Antigravity 官方清单解析下载地址")

        if is_windows():
            local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
            bin_dir = Path(local_app) / "agy" / "bin"
            bin_name = "agy.exe"
        else:
            bin_dir = Path.home() / ".local" / "bin"
            bin_name = "agy"
        bin_dir.mkdir(parents=True, exist_ok=True)
        staged = bin_dir / f"{bin_name}.new"
        target = bin_dir / bin_name

        sha_ok = await self._stream_download(
            client,
            dl_url,
            staged,
            "antigravity",
            hash_algo="sha512" if sha512 else "",
            expected_hash=sha512,
            version=version,
        )
        await self._emit(
            "antigravity",
            force=True,
            stage="installing",
            message="正在写入 Antigravity CLI 并配置系统 PATH…",
        )
        if self._on_before_replace:
            await self._on_before_replace("antigravity")
        if not is_windows():
            os.chmod(staged, 0o755)
        os.replace(staged, target)
        _add_dir_to_user_path(bin_dir)
        return str(target), version, sha_ok

    async def _install_codex(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        api_url = "https://api.github.com/repos/openai/codex/releases/latest"
        r = await client.get(
            api_url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "Aether-Desk-Installer/2.0",
            },
        )
        r.raise_for_status()
        rel = r.json()
        version = str(rel.get("tag_name") or "").lstrip("vrust-").strip() or str(rel.get("name") or "")
        assets = rel.get("assets") or []
        os_name = get_os_name()
        if os_name == "windows":
            arch_tag = "aarch64-pc-windows-msvc" if _is_arm64() else "x86_64-pc-windows-msvc"
            preferred_names = [f"codex-{arch_tag}.exe.zip", f"codex-{arch_tag}.exe"]
        elif os_name == "macos":
            arch_tag = "aarch64-apple-darwin" if _is_arm64() else "x86_64-apple-darwin"
            preferred_names = [f"codex-{arch_tag}.tar.gz", f"codex-{arch_tag}"]
        else:
            arch_tag = "aarch64-unknown-linux-musl" if _is_arm64() else "x86_64-unknown-linux-musl"
            preferred_names = [
                f"codex-{arch_tag}.tar.gz",
                f"codex-{'aarch64' if _is_arm64() else 'x86_64'}-unknown-linux-gnu.tar.gz",
            ]
        chosen = None
        for pname in preferred_names:
            for a in assets:
                if str(a.get("name") or "").lower() == pname.lower():
                    chosen = a
                    break
            if chosen:
                break
        if not chosen:
            os_kw = "windows" if os_name == "windows" else ("darwin" if os_name == "macos" else "linux")
            arch_kw = "aarch64" if _is_arm64() else "x86_64"
            for a in assets:
                nm = str(a.get("name") or "").lower()
                if os_kw in nm and arch_kw in nm and (nm.endswith(".zip") or nm.endswith(".tar.gz") or nm.endswith(".exe")):
                    chosen = a
                    break
        if not chosen or not chosen.get("browser_download_url"):
            raise RuntimeError(f"未能从 GitHub openai/codex 最新版本找到 {os_name} ({get_arch_name()}) 可执行文件")

        dl_url = str(chosen["browser_download_url"])
        asset_name = str(chosen.get("name") or "codex.bin")
        asset_size = int(chosen.get("size") or 0)

        if is_windows():
            local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
            bin_dir = Path(local_app) / "OpenAI" / "Codex" / "bin"
            bin_name = "codex.exe"
        else:
            bin_dir = Path.home() / ".local" / "bin"
            bin_name = "codex"
        bin_dir.mkdir(parents=True, exist_ok=True)
        target = bin_dir / bin_name

        tmp_dir = Path(tempfile.mkdtemp(prefix="aether_codex_"))
        try:
            dl_file = tmp_dir / asset_name
            await self._stream_download(
                client,
                dl_url,
                dl_file,
                "codex",
                expected_total=asset_size,
                version=version,
            )
            await self._emit(
                "codex",
                force=True,
                stage="installing",
                message="正在解压并安装 Codex CLI…",
            )
            staged = bin_dir / f"{bin_name}.new"
            if asset_name.lower().endswith(".zip"):
                with zipfile.ZipFile(dl_file, "r") as zf:
                    exe_member = next(
                        (n for n in zf.namelist() if n.lower().endswith(".exe") or "codex" in Path(n).name.lower()),
                        None,
                    )
                    if not exe_member:
                        raise RuntimeError("Codex 官方压缩包中未找到可执行文件")
                    with zf.open(exe_member) as src, staged.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
            elif asset_name.lower().endswith(".tar.gz"):
                with tarfile.open(dl_file, "r:gz") as tf:
                    member = next(
                        (m for m in tf.getmembers() if m.isfile() and "codex" in Path(m.name).name.lower()),
                        None,
                    )
                    if not member:
                        raise RuntimeError("Codex 官方归档中未找到可执行文件")
                    src = tf.extractfile(member)
                    assert src is not None
                    with staged.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
            else:
                shutil.copy2(dl_file, staged)
            if self._on_before_replace:
                await self._on_before_replace("codex")
            if not is_windows():
                os.chmod(staged, 0o755)
            os.replace(staged, target)
            _add_dir_to_user_path(bin_dir)
            return str(target), version, False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    async def _install_claude(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        base = "https://downloads.claude.ai/claude-code-releases"
        ver_r = await client.get(f"{base}/latest", headers={"User-Agent": "Aether-Desk-Installer/2.0"})
        ver_r.raise_for_status()
        version = ver_r.text.strip()
        if not version:
            raise RuntimeError("未能获取 Claude Code 最新版本号")

        man_r = await client.get(
            f"{base}/{version}/manifest.json",
            headers={"User-Agent": "Aether-Desk-Installer/2.0"},
        )
        man_r.raise_for_status()
        manifest = man_r.json()
        os_name = get_os_name()
        arch = "arm64" if _is_arm64() else "x64"
        plat = f"{'win32' if os_name == 'windows' else ('darwin' if os_name == 'macos' else 'linux')}-{arch}"
        plat_info = (manifest.get("platforms") or {}).get(plat) or {}
        sha256 = str(plat_info.get("checksum") or "").strip()
        expected_size = int(plat_info.get("size") or 0)
        bin_name = "claude.exe" if is_windows() else "claude"
        dl_url = f"{base}/{version}/{plat}/{bin_name}"

        tmp_dir = Path(tempfile.mkdtemp(prefix="aether_claude_"))
        try:
            tmp_exe = tmp_dir / bin_name
            sha_ok = await self._stream_download(
                client,
                dl_url,
                tmp_exe,
                "claude",
                expected_total=expected_size,
                hash_algo="sha256" if sha256 else "",
                expected_hash=sha256,
                version=version,
            )
            if not is_windows():
                os.chmod(tmp_exe, 0o755)
            await self._emit(
                "claude",
                force=True,
                stage="installing",
                message="正在执行官方注册并配置 Claude Code CLI 环境…",
            )
            env = {**os.environ, **get_system_proxy_env()}
            proc = await asyncio.create_subprocess_exec(
                str(tmp_exe),
                "install",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                **get_subprocess_kwargs(hidden=True),
            )
            try:
                await asyncio.wait_for(proc.communicate(), timeout=90.0)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass

            from .extra_engines import EXTRA_SPECS, _find_cli

            installed = _find_cli(EXTRA_SPECS["claude"]["cli_candidates"], "", engine="claude")
            if not installed:
                if is_windows():
                    local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
                    fb_dir = Path(local_app) / "Programs" / "claude-code"
                else:
                    fb_dir = Path.home() / ".local" / "bin"
                fb_dir.mkdir(parents=True, exist_ok=True)
                fb_exe = fb_dir / bin_name
                shutil.copy2(tmp_exe, fb_exe)
                if not is_windows():
                    os.chmod(fb_exe, 0o755)
                _add_dir_to_user_path(fb_dir)
                installed = str(fb_exe)
            return installed, version, sha_ok
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    async def _install_muse(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        chan_r = await client.get(
            "https://api.meta.ai/muse-code/channels/muse-stable",
            headers={"User-Agent": "Aether-Desk-Installer/2.0"},
        )
        chan_r.raise_for_status()
        chan = chan_r.json()
        version = str(chan.get("version") or "").strip()
        manifest_url = str(chan.get("manifest_url") or "").strip()
        if not version or not manifest_url:
            raise RuntimeError("未能解析 Meta Muse 官方发布频道信息")

        man_r = await client.get(manifest_url, headers={"User-Agent": "Aether-Desk-Installer/2.0"})
        man_r.raise_for_status()
        manifest = man_r.json()
        os_name = get_os_name()
        os_sfx = "windows" if os_name == "windows" else ("darwin" if os_name == "macos" else "linux")
        arch_key = f"{'aarch64' if _is_arm64() else 'x86'}_{os_sfx}"
        art = (manifest.get("artifacts") or {}).get(arch_key) or {}
        dl_url = str(art.get("url") or "").strip()
        sha256 = str(art.get("checksum") or "").strip()
        expected_size = int(art.get("size") or 0)
        if not dl_url:
            raise RuntimeError(f"未能从 Muse 清单获取 {arch_key} 下载地址")

        if not is_windows():
            bin_dir = Path.home() / ".local" / "bin"
            bin_dir.mkdir(parents=True, exist_ok=True)
            target_bin = bin_dir / "muse"
            sha_ok = await self._stream_download(
                client,
                dl_url,
                target_bin,
                "muse",
                expected_total=expected_size,
                hash_algo="sha256" if sha256 else "",
                expected_hash=sha256,
                version=version,
            )
            os.chmod(target_bin, 0o755)
            _add_dir_to_user_path(bin_dir)
            return str(target_bin), version, sha_ok

        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        install_dir = Path(local_app) / "Programs" / "muse"
        install_dir.mkdir(parents=True, exist_ok=True)
        bin_name = f"muse-bin-{version}.exe"
        target_bin = install_dir / bin_name

        sha_ok = await self._stream_download(
            client,
            dl_url,
            target_bin,
            "muse",
            expected_total=expected_size,
            hash_algo="sha256" if sha256 else "",
            expected_hash=sha256,
            version=version,
        )
        await self._emit(
            "muse",
            force=True,
            stage="installing",
            message="正在写入 Muse 启动脚本并配置系统 PATH…",
        )
        # Best-effort download of official launcher.ps1 so `muse` CLI auto-updates stay compatible
        launcher_ps1 = install_dir / ".muse-launcher.ps1"
        has_launcher = False
        try:
            lr = await client.get(
                "https://api.meta.ai/muse-launcher.ps1",
                headers={"User-Agent": "Aether-Desk-Installer/1.6"},
            )
            if lr.status_code == 200 and lr.text.strip():
                launcher_ps1.write_text(lr.text, encoding="utf-8")
                has_launcher = True
        except Exception:
            has_launcher = launcher_ps1.is_file()

        try:
            (install_dir / ".muse-channel").write_text("muse-stable\n", encoding="utf-8")
            (install_dir / ".muse-version").write_text(f"{version}\n", encoding="utf-8")
            (install_dir / ".muse-release-info.json").write_text(
                json.dumps({"channel": "muse-stable", "version": version, "manifest_url": manifest_url}, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

        shim = install_dir / "muse.cmd"
        if has_launcher:
            shim_body = (
                "@echo off\r\n"
                "setlocal\r\n"
                f'if exist "%~dp0{bin_name}" (\r\n'
                f'  "%~dp0{bin_name}" %*\r\n'
                "  exit /b %ERRORLEVEL%\r\n"
                ")\r\n"
                'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0.muse-launcher.ps1" %*\r\n'
            )
        else:
            shim_body = f'@echo off\r\n"%~dp0{bin_name}" %*\r\n'
        shim.write_text(shim_body, encoding="utf-8")
        _add_dir_to_user_path(install_dir)
        return str(target_bin), version, sha_ok
