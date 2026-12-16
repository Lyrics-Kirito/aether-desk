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
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any, Awaitable, Callable

import httpx

from .codex_adapter import _get_windows_proxy_env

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
    env = _get_windows_proxy_env()
    return (
        env.get("HTTPS_PROXY")
        or env.get("https_proxy")
        or env.get("HTTP_PROXY")
        or env.get("http_proxy")
        or None
    )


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
        """Stream a file to `dest_path` while updating exact bytes, %, rolling speed, and ETA."""
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
        hasher = hashlib.new(hash_algo) if hash_algo else None
        headers = {"User-Agent": "Aether-Desk-Installer/1.6"}
        downloaded = 0
        total = max(0, int(expected_total or 0))
        t_start = time.monotonic()
        win_t = t_start
        win_b = 0
        smooth_bps = 0.0

        try:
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
            if hasher is not None and expected_hash:
                await self._emit(
                    engine,
                    force=True,
                    stage="verifying",
                    downloaded_bytes=downloaded,
                    total_bytes=final_total,
                    percent=100.0,
                    speed_bps=0,
                    eta_sec=0,
                    message=f"正在校验 {hash_algo.upper()} 文件完整性…",
                )
                actual = hasher.hexdigest().lower()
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
            await self._emit(
                engine,
                force=True,
                stage="error",
                speed_bps=0,
                eta_sec=None,
                error=str(exc)[:320],
                message=f"安装失败：{str(exc)[:220]}",
            )

    # ---------- Per-Engine Official Installers ----------

    async def _install_antigravity(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        plat = "windows_arm64" if _is_arm64() else "windows_amd64"
        manifest_url = f"https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/{plat}.json"
        r = await client.get(manifest_url, headers={"User-Agent": "Aether-Desk-Installer/1.6"})
        r.raise_for_status()
        meta = r.json()
        version = str(meta.get("version") or "").strip()
        dl_url = str(meta.get("url") or "").strip()
        sha512 = str(meta.get("sha512") or "").strip()
        if not dl_url:
            raise RuntimeError("未能从 Antigravity 官方清单解析下载地址")

        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        bin_dir = Path(local_app) / "agy" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        staged = bin_dir / "agy.exe.new"
        target = bin_dir / "agy.exe"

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
        os.replace(staged, target)
        _add_dir_to_user_path(bin_dir)
        return str(target), version, sha_ok

    async def _install_codex(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        api_url = "https://api.github.com/repos/openai/codex/releases/latest"
        r = await client.get(
            api_url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "Aether-Desk-Installer/1.6",
            },
        )
        r.raise_for_status()
        rel = r.json()
        version = str(rel.get("tag_name") or "").lstrip("vrust-").strip() or str(rel.get("name") or "")
        assets = rel.get("assets") or []
        arch_tag = "aarch64-pc-windows-msvc" if _is_arm64() else "x86_64-pc-windows-msvc"
        preferred_names = [
            f"codex-{arch_tag}.exe.zip",
            f"codex-{arch_tag}.exe",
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
            for a in assets:
                nm = str(a.get("name") or "").lower()
                if "windows" in nm and (nm.endswith(".exe.zip") or nm.endswith(".exe")) and "x86_64" in nm:
                    chosen = a
                    break
        if not chosen or not chosen.get("browser_download_url"):
            raise RuntimeError("未能从 GitHub openai/codex 最新版本找到 Windows 可执行文件")

        dl_url = str(chosen["browser_download_url"])
        asset_name = str(chosen.get("name") or "codex.exe.zip")
        asset_size = int(chosen.get("size") or 0)

        local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        bin_dir = Path(local_app) / "OpenAI" / "Codex" / "bin"
        bin_dir.mkdir(parents=True, exist_ok=True)
        target = bin_dir / "codex.exe"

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
            staged = bin_dir / "codex.exe.new"
            if asset_name.lower().endswith(".zip"):
                with zipfile.ZipFile(dl_file, "r") as zf:
                    exe_member = next(
                        (n for n in zf.namelist() if n.lower().endswith(".exe")),
                        None,
                    )
                    if not exe_member:
                        raise RuntimeError("Codex 官方压缩包中未找到 .exe 文件")
                    with zf.open(exe_member) as src, staged.open("wb") as dst:
                        shutil.copyfileobj(src, dst)
            else:
                shutil.copy2(dl_file, staged)
            if self._on_before_replace:
                await self._on_before_replace("codex")
            os.replace(staged, target)
            _add_dir_to_user_path(bin_dir)
            return str(target), version, False
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    async def _install_claude(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        base = "https://downloads.claude.ai/claude-code-releases"
        ver_r = await client.get(f"{base}/latest", headers={"User-Agent": "Aether-Desk-Installer/1.6"})
        ver_r.raise_for_status()
        version = ver_r.text.strip()
        if not version:
            raise RuntimeError("未能获取 Claude Code 最新版本号")

        man_r = await client.get(
            f"{base}/{version}/manifest.json",
            headers={"User-Agent": "Aether-Desk-Installer/1.6"},
        )
        man_r.raise_for_status()
        manifest = man_r.json()
        plat = "win32-arm64" if _is_arm64() else "win32-x64"
        plat_info = (manifest.get("platforms") or {}).get(plat) or {}
        sha256 = str(plat_info.get("checksum") or "").strip()
        expected_size = int(plat_info.get("size") or 0)
        dl_url = f"{base}/{version}/{plat}/claude.exe"

        tmp_dir = Path(tempfile.mkdtemp(prefix="aether_claude_"))
        try:
            tmp_exe = tmp_dir / "claude.exe"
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
            await self._emit(
                "claude",
                force=True,
                stage="installing",
                message="正在执行官方注册并配置 Claude Code CLI 环境…",
            )
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            env = _get_windows_proxy_env()
            proc = await asyncio.create_subprocess_exec(
                str(tmp_exe),
                "install",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env,
                creationflags=creationflags,
            )
            try:
                await asyncio.wait_for(proc.communicate(), timeout=90.0)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass

            # Locate where `claude.exe install` placed the binary; fallback to LocalAppData if needed
            from .extra_engines import EXTRA_SPECS, _find_cli

            installed = _find_cli(EXTRA_SPECS["claude"]["cli_candidates"], "", engine="claude")
            if not installed:
                local_app = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
                fb_dir = Path(local_app) / "Programs" / "claude-code"
                fb_dir.mkdir(parents=True, exist_ok=True)
                fb_exe = fb_dir / "claude.exe"
                shutil.copy2(tmp_exe, fb_exe)
                _add_dir_to_user_path(fb_dir)
                installed = str(fb_exe)
            return installed, version, sha_ok
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

    async def _install_muse(self, client: httpx.AsyncClient) -> tuple[str, str, bool]:
        chan_r = await client.get(
            "https://api.meta.ai/muse-code/channels/muse-stable",
            headers={"User-Agent": "Aether-Desk-Installer/1.6"},
        )
        chan_r.raise_for_status()
        chan = chan_r.json()
        version = str(chan.get("version") or "").strip()
        manifest_url = str(chan.get("manifest_url") or "").strip()
        if not version or not manifest_url:
            raise RuntimeError("未能解析 Meta Muse 官方发布频道信息")

        man_r = await client.get(manifest_url, headers={"User-Agent": "Aether-Desk-Installer/1.6"})
        man_r.raise_for_status()
        manifest = man_r.json()
        arch_key = "aarch64_windows" if _is_arm64() else "x86_windows"
        art = (manifest.get("artifacts") or {}).get(arch_key) or {}
        dl_url = str(art.get("url") or "").strip()
        sha256 = str(art.get("checksum") or "").strip()
        expected_size = int(art.get("size") or 0)
        if not dl_url:
            raise RuntimeError(f"未能从 Muse 清单获取 {arch_key} 下载地址")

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
