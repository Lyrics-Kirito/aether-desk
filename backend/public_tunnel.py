"""Zero-config Public HTTPS Tunnel (Cloudflare Quick Tunnel) for 星屿 · Aether.

Allows accessing the local Aether workspace from ANY network (mobile 5G, remote Wi-Fi,
another PC's browser anywhere in the world) without buying a VPS, registering an account,
or configuring router port forwarding — while keeping 100% of code, rooms, and credentials
strictly on your local host behind Aether's 32-char pairing token authentication.
"""

from __future__ import annotations

import atexit
import os
import re
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path
from typing import Any, Callable

import httpx

from .paths import get_data_dir
from .platform_compat import (
    get_arch_name,
    get_os_name,
    get_system_proxy_url,
    is_macos,
    is_windows,
)

_CF_RELEASE_BASE = "https://github.com/cloudflare/cloudflared/releases/latest/download"
_GH_MIRRORS = (
    "https://edgeone.gh-proxy.org/",
    "https://hk.gh-proxy.org/",
    "https://ghfast.top/",
    "https://gh-proxy.com/",
)
_TRYCF_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com", re.I)


def _cloudflared_asset_name() -> tuple[str, bool]:
    """Return `(github_release_filename, is_tgz)` for the current OS & CPU arch."""
    os_name = get_os_name()
    arch = get_arch_name()
    if os_name == "windows":
        return "cloudflared-windows-amd64.exe", False
    if os_name == "macos":
        if arch == "arm64":
            return "cloudflared-darwin-arm64.tgz", True
        return "cloudflared-darwin-amd64.tgz", True
    if arch == "arm64":
        return "cloudflared-linux-arm64", False
    return "cloudflared-linux-amd64", False


def get_cloudflared_install_path() -> Path:
    tools_dir = get_data_dir() / "tools"
    name = "cloudflared.exe" if is_windows() else "cloudflared"
    return tools_dir / name


def find_cloudflared_binary() -> Path | None:
    local = get_cloudflared_install_path()
    if local.is_file() and local.stat().st_size > 1_000_000:
        return local
    found = shutil.which("cloudflared")
    if found:
        p = Path(found)
        if p.is_file():
            return p
    return None


class PublicTunnelManager:
    """Manages the on-demand `cloudflared` quick HTTPS tunnel subprocess."""

    def __init__(self, on_change: Callable[[], None] | None = None) -> None:
        self._lock = threading.RLock()
        self._on_change = on_change
        self._proc: subprocess.Popen[str] | None = None
        self._reader_thread: threading.Thread | None = None
        self._state: str = "idle"  # idle | downloading | starting | running | error
        self._public_url: str = ""
        self._local_port: int = 0
        self._error: str = ""
        self._download_downloaded: int = 0
        self._download_total: int = 0
        self._download_speed_bps: float = 0.0
        self._download_stage: str = ""
        self._started_at: float = 0.0
        self._cancel_event = threading.Event()
        atexit.register(self.stop)

    def set_on_change(self, cb: Callable[[], None] | None) -> None:
        self._on_change = cb

    def _emit_change(self) -> None:
        cb = self._on_change
        if cb:
            try:
                cb()
            except Exception:
                pass

    @property
    def is_running(self) -> bool:
        with self._lock:
            return (
                self._state == "running"
                and bool(self._public_url)
                and self._proc is not None
                and self._proc.poll() is None
            )

    @property
    def public_url(self) -> str:
        with self._lock:
            return self._public_url if self.is_running else ""

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            # Reconcile if process died unexpectedly
            if self._proc is not None and self._proc.poll() is not None and self._state == "running":
                self._state = "error"
                self._public_url = ""
                if not self._error:
                    self._error = "公网穿透进程已意外退出，请重新开启"
            bin_path = find_cloudflared_binary()
            pct = 0.0
            if self._download_total > 0:
                pct = min(100.0, round(self._download_downloaded * 100.0 / self._download_total, 1))
            return {
                "state": self._state,
                "running": self.is_running,
                "public_url": self._public_url if self._state == "running" else "",
                "error": self._error,
                "bin_installed": bin_path is not None,
                "bin_path": str(bin_path) if bin_path else "",
                "started_at": self._started_at if self._state == "running" else 0.0,
                "download": {
                    "downloaded": self._download_downloaded,
                    "total": self._download_total,
                    "percent": pct,
                    "speed_bps": round(self._download_speed_bps, 1),
                    "stage": self._download_stage,
                },
            }

    def _ensure_binary(self) -> Path:
        existing = find_cloudflared_binary()
        if existing is not None:
            return existing

        asset, is_tgz = _cloudflared_asset_name()
        origin_url = f"{_CF_RELEASE_BASE}/{asset}"
        sys_proxy = get_system_proxy_url()

        candidates: list[tuple[str, str | None, str]] = []
        if sys_proxy:
            candidates.append((origin_url, sys_proxy, "通过系统代理从 GitHub 官方源下载"))
        for mirror in _GH_MIRRORS:
            candidates.append((f"{mirror}{origin_url}", None, f"通过高速节点 {mirror.split('/')[2]} 下载"))
        if not sys_proxy:
            candidates.append((origin_url, None, "从 GitHub 官方源直连下载"))

        target = get_cloudflared_install_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_suffix(target.suffix + ".download.tmp")

        last_err = "所有下载线路均失败"
        for url, proxy_url, label in candidates:
            if self._cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
            with self._lock:
                self._state = "downloading"
                self._download_downloaded = 0
                self._download_total = 0
                self._download_speed_bps = 0.0
                self._download_stage = label
                self._error = ""
            self._emit_change()

            try:
                tmp_path.unlink(missing_ok=True)
                client_kwargs: dict[str, Any] = {
                    "follow_redirects": True,
                    "timeout": httpx.Timeout(connect=12.0, read=25.0, write=10.0, pool=10.0),
                    "trust_env": False,
                    "headers": {"User-Agent": "AetherDesk-TunnelInstaller/2.2"},
                }
                if proxy_url:
                    client_kwargs["proxy"] = proxy_url

                with httpx.Client(**client_kwargs) as client:
                    with client.stream("GET", url) as resp:
                        if resp.status_code != 200:
                            last_err = f"{label} 返回 HTTP {resp.status_code}"
                            continue
                        total = int(resp.headers.get("content-length") or 0)
                        downloaded = 0
                        t0 = time.monotonic()
                        last_emit = t0
                        with tmp_path.open("wb") as fh:
                            for chunk in resp.iter_bytes(chunk_size=131072):
                                if self._cancel_event.is_set():
                                    raise RuntimeError("已取消开启公网穿透")
                                if not chunk:
                                    continue
                                fh.write(chunk)
                                downloaded += len(chunk)
                                now = time.monotonic()
                                if now - last_emit >= 0.25:
                                    elapsed = max(0.05, now - t0)
                                    with self._lock:
                                        self._download_downloaded = downloaded
                                        self._download_total = total
                                        self._download_speed_bps = downloaded / elapsed
                                    self._emit_change()
                                    last_emit = now

                if downloaded < 1_000_000:
                    last_err = f"{label} 文件体积异常（{downloaded} bytes）"
                    tmp_path.unlink(missing_ok=True)
                    continue

                if is_tgz:
                    with tarfile.open(tmp_path, "r:gz") as tf:
                        member = next(
                            (m for m in tf.getmembers() if m.isfile() and os.path.basename(m.name) == "cloudflared"),
                            None,
                        )
                        if member is None:
                            last_err = "压缩包中未找到 cloudflared 可执行文件"
                            tmp_path.unlink(missing_ok=True)
                            continue
                        src = tf.extractfile(member)
                        if src is None:
                            raise RuntimeError("解压 cloudflared 失败")
                        ext_tmp = target.with_suffix(".extract.tmp")
                        with ext_tmp.open("wb") as out:
                            shutil.copyfileobj(src, out)
                        os.chmod(ext_tmp, 0o755)
                        ext_tmp.replace(target)
                    tmp_path.unlink(missing_ok=True)
                else:
                    if not is_windows():
                        os.chmod(tmp_path, 0o755)
                    tmp_path.replace(target)

                with self._lock:
                    self._download_downloaded = downloaded
                    self._download_total = max(total, downloaded)
                    self._download_stage = "组件下载完成"
                self._emit_change()
                return target
            except Exception as exc:
                tmp_path.unlink(missing_ok=True)
                last_err = str(exc)
                if self._cancel_event.is_set():
                    raise

        raise RuntimeError(f"下载 cloudflared 失败（{last_err}）。请检查网络或代理设置后重试。")

    def _spawn_attempt(self, bin_path: Path, local_port: int, *, use_proxy: bool) -> tuple[subprocess.Popen[str], str, list[str]]:
        cmd = [
            str(bin_path),
            "tunnel",
            "--no-autoupdate",
            "--protocol",
            "http2",
            "--url",
            f"http://127.0.0.1:{local_port}",
        ]
        env = os.environ.copy()
        # Ensure local loopback origin traffic NEVER goes through a proxy
        env["NO_PROXY"] = "127.0.0.1,localhost,::1"
        env["no_proxy"] = "127.0.0.1,localhost,::1"
        if use_proxy:
            sys_proxy = get_system_proxy_url()
            if sys_proxy:
                env["HTTP_PROXY"] = sys_proxy
                env["HTTPS_PROXY"] = sys_proxy
                env["http_proxy"] = sys_proxy
                env["https_proxy"] = sys_proxy
        else:
            for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
                env.pop(k, None)

        popen_kwargs: dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "stdin": subprocess.DEVNULL,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
            "env": env,
        }
        if is_windows():
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        proc = subprocess.Popen(cmd, **popen_kwargs)
        found_url = ""
        found_evt = threading.Event()
        tail_lines: list[str] = []

        def _reader() -> None:
            nonlocal found_url
            try:
                assert proc.stdout is not None
                for raw in proc.stdout:
                    line = raw.strip()
                    if line:
                        tail_lines.append(line)
                        if len(tail_lines) > 25:
                            del tail_lines[0]
                        if not found_url:
                            m = _TRYCF_RE.search(line)
                            if m:
                                found_url = m.group(0).rstrip("/")
                                found_evt.set()
            except Exception:
                pass
            finally:
                found_evt.set()
                # If this was our live tunnel process and it exited unexpectedly, update state
                with self._lock:
                    if self._proc is proc and self._state == "running":
                        self._state = "error"
                        self._public_url = ""
                        self._error = "公网隧道连接已中断，请重新开启"
                        self._proc = None
                        self._emit_change()

        th = threading.Thread(target=_reader, name="aether-cf-tunnel-reader", daemon=True)
        th.start()

        deadline = time.monotonic() + 18.0
        while time.monotonic() < deadline:
            if self._cancel_event.is_set():
                self._terminate_proc(proc)
                raise RuntimeError("已取消开启公网穿透")
            if found_url:
                # Wait briefly (~1.0s) for Cloudflare edge route registration to settle
                time.sleep(1.0)
                if proc.poll() is None:
                    self._reader_thread = th
                    return proc, found_url, tail_lines
                break
            if proc.poll() is not None:
                break
            found_evt.wait(0.25)

        self._terminate_proc(proc)
        return proc, "", tail_lines

    @staticmethod
    def _terminate_proc(proc: subprocess.Popen[str] | None) -> None:
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3.0)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=2.0)
        except Exception:
            pass
        try:
            if proc.stdout:
                proc.stdout.close()
        except Exception:
            pass

    def start(self, local_port: int) -> dict[str, Any]:
        with self._lock:
            if self.is_running and self._local_port == local_port:
                return self.get_state()
            self._cancel_event.clear()
            self._error = ""
            self._local_port = int(local_port)

        try:
            bin_path = self._ensure_binary()
            with self._lock:
                self._state = "starting"
                self._download_stage = "正在建立 Cloudflare 加密 HTTPS 公网隧道…"
            self._emit_change()

            has_proxy = bool(get_system_proxy_url())
            # Try with system proxy first if configured, then automatic direct fallback (or vice versa)
            attempts = [True, False] if has_proxy else [False]
            last_tail: list[str] = []
            for use_proxy in attempts:
                if self._cancel_event.is_set():
                    raise RuntimeError("已取消开启公网穿透")
                proc, url, tail = self._spawn_attempt(bin_path, int(local_port), use_proxy=use_proxy)
                last_tail = tail
                if url and proc.poll() is None:
                    with self._lock:
                        if self._cancel_event.is_set():
                            self._terminate_proc(proc)
                            raise RuntimeError("已取消开启公网穿透")
                        self._terminate_proc(self._proc)
                        self._proc = proc
                        self._public_url = url
                        self._state = "running"
                        self._error = ""
                        self._started_at = time.time()
                        self._download_stage = ""
                    self._emit_change()
                    return self.get_state()

            err_hint = " | ".join(last_tail[-3:]) if last_tail else "连接 Cloudflare 边缘节点超时"
            raise RuntimeError(f"未能建立公网隧道（{err_hint[:180]}）。可检查代理是否放行 7844/443 端口，或改用「异地组网 / 自定义地址」。")
        except Exception as exc:
            with self._lock:
                self._state = "error" if not self._cancel_event.is_set() else "idle"
                self._public_url = ""
                self._error = "" if self._cancel_event.is_set() else str(exc)
                self._download_stage = ""
            self._emit_change()
            raise

    def stop(self) -> dict[str, Any]:
        self._cancel_event.set()
        with self._lock:
            proc = self._proc
            self._proc = None
            self._public_url = ""
            self._state = "idle"
            self._error = ""
            self._download_stage = ""
            self._started_at = 0.0
        self._terminate_proc(proc)
        self._emit_change()
        return self.get_state()
