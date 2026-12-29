"""Multi-Provider Zero-Config Public HTTPS Tunnel for 星屿 · Aether.

Supports automatic failover across 3 zero-registration, free HTTPS tunnel providers so
mobile 5G and remote browsers work reliably worldwide (including China direct 5G!):
  1. `localhost.run` (Primary): Uses built-in OpenSSH (`ssh`) + dedicated local Ed25519 key
     in `<data_dir>/tools/`. Zero 50MB download, zero 429 rate limits, zero interstitial
     warning page, connects in ~3-5s directly over domestic 5G!
  2. `cloudflare` (`cloudflared` Quick Tunnel): Auto-downloads official `cloudflared` via
     fast domestic mirrors / system proxy and establishes an HTTP/2 TLS tunnel.
  3. `serveo` (`serveo.net`): Uses built-in OpenSSH + dedicated Ed25519 key as a 3-second
     tertiary fallback.

All traffic enters the host's dedicated LAN listener port behind Aether's 4-gate anti-bypass
authentication (`RemoteAccessManager.classify_request`) requiring the 32-char pairing token.
"""

from __future__ import annotations

import atexit
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote, urlsplit

import httpx

from .paths import get_data_dir
from .platform_compat import (
    get_arch_name,
    get_os_name,
    get_system_proxy_url,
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
_LHR_RE = re.compile(r"https://[a-z0-9.-]+\.lhr\.life", re.I)
_SERVEO_RE = re.compile(r"https://[a-z0-9.-]+\.(?:serveo\.net|serveousercontent\.com)", re.I)
_TUNNL_RE = re.compile(r"https://[a-z0-9.-]+\.tunnl\.gg", re.I)
_NGROK_RE = re.compile(r"https://[a-z0-9.-]+\.(?:ngrok-free\.app|ngrok-free\.dev|ngrok\.app|ngrok\.io)", re.I)

PROVIDER_LABELS = {
    "auto": "智能自动（优先固定域名 / Serveo）",
    "serveo": "Serveo（免注册 · 国内直连快）",
    "tunnl_gg": "Tunnl.gg（免注册 · 无 10 分钟限制）",
    "ngrok": "ngrok 固定静态域名（最快）",
    "cloudflare_token": "Cloudflare 固定隧道",
}


def sanitize_ngrok_authtoken(raw: str) -> str:
    """Clean user-pasted ngrok Authtoken (even if they pasted `ngrok config add-authtoken <tok>`!)."""
    s = (raw or "").strip().strip('"').strip("'")
    if not s:
        return ""
    m = re.search(r"add-authtoken\s+([^\s\"']+)", s, re.I)
    if m:
        s = m.group(1).strip()
    elif re.match(r"^authtoken\s*[:=]\s*", s, re.I):
        s = re.sub(r"^authtoken\s*[:=]\s*", "", s, flags=re.I).strip()
    return s.strip('"').strip("'")


def sanitize_ngrok_domain(raw: str) -> str:
    """Clean user-pasted ngrok static domain (strips `https://`, `--url=`, path, spaces)."""
    s = (raw or "").strip().strip('"').strip("'")
    if not s:
        return ""
    m = re.search(r"--(?:url|domain)=([^\s\"']+)", s, re.I)
    if m:
        s = m.group(1).strip()
    s = re.sub(r"^https?://", "", s, flags=re.I).split("/", 1)[0].split("?", 1)[0].strip().lower()
    return s


def validate_ngrok_authtoken(token: str) -> str | None:
    """Return a friendly Chinese error message if token is clearly invalid, else None."""
    t = sanitize_ngrok_authtoken(token)
    if not t:
        return "请先填写 ngrok Authtoken（点击「📖 详细配置教程」查看复制位置）"
    low = t.lower()
    if low.startswith(("http://", "https://")) or ".ngrok" in low or ".serveo" in low:
        return "你把网址/域名填进了 Authtoken 输入框！Authtoken 是一串约 49 位的密钥，请点「📖 详细配置教程」查看位置"
    if any(ch.isspace() for ch in t) or len(t) < 20:
        return "填入的内容不是有效的 ngrok Authtoken（不是账号 ID 也不是邮箱，而是控制台左侧 Your Authtoken 里的长密钥）"
    return None


def _ngrok_download_url() -> tuple[str, bool]:
    """Return `(url, is_zip)` for official ngrok v3 standalone binary."""
    os_name = get_os_name()
    arch = get_arch_name()
    if os_name == "windows":
        return "https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-windows-amd64.zip", True
    if os_name == "macos":
        a = "arm64" if arch == "arm64" else "amd64"
        return f"https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-darwin-{a}.zip", True
    a = "arm64" if arch == "arm64" else "amd64"
    return f"https://bin.equinox.io/c/bNyj1mQVY4c/ngrok-v3-stable-linux-{a}.tgz", False


def get_ngrok_install_path() -> Path:
    tools_dir = get_data_dir() / "tools"
    return tools_dir / ("ngrok.exe" if is_windows() else "ngrok")


def find_ngrok_binary() -> Path | None:
    local = get_ngrok_install_path()
    if local.is_file() and local.stat().st_size > 1_000_000:
        return local
    found = shutil.which("ngrok")
    if found and Path(found).is_file():
        return Path(found)
    if is_windows():
        winget_dir = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
        if winget_dir.is_dir():
            for p in winget_dir.glob("Ngrok.Ngrok*"):
                cand = p / "ngrok.exe"
                if cand.is_file():
                    return cand
    return None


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


def find_ssh_binary() -> Path | None:
    found = shutil.which("ssh")
    if found:
        return Path(found)
    if is_windows():
        win_ssh = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh.exe"
        if win_ssh.is_file():
            return win_ssh
    return None


def ensure_tunnel_ssh_key() -> Path:
    """Create a dedicated passphrase-less Ed25519 key in `<data_dir>/tools/` (never touches user ~/.ssh)."""
    tools_dir = get_data_dir() / "tools"
    tools_dir.mkdir(parents=True, exist_ok=True)
    key_path = tools_dir / "aether_tunnel_ed25519"
    if key_path.is_file() and key_path.stat().st_size > 100:
        return key_path
    keygen = shutil.which("ssh-keygen")
    if not keygen and is_windows():
        cand = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "OpenSSH" / "ssh-keygen.exe"
        if cand.is_file():
            keygen = str(cand)
    if not keygen:
        raise RuntimeError("系统未找到 ssh-keygen，无法初始化 SSH 公网隧道密钥")
    kwargs: dict[str, Any] = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL, "timeout": 10}
    if is_windows():
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
    subprocess.run([keygen, "-t", "ed25519", "-N", "", "-f", str(key_path), "-q"], check=True, **kwargs)
    if not is_windows():
        try:
            os.chmod(key_path, 0o600)
        except Exception:
            pass
    return key_path


def get_tunnel_ssh_public_key() -> str:
    """Return the OpenSSH `.pub` string for our dedicated tunnel key (for free fixed Serveo subdomains)."""
    try:
        key_path = ensure_tunnel_ssh_key()
        pub_path = Path(str(key_path) + ".pub")
        if pub_path.is_file():
            return pub_path.read_text(encoding="utf-8", errors="ignore").strip()
    except Exception:
        pass
    return ""


def get_serveo_register_url() -> str:
    """Compute Serveo's exact 1-click SSH key registration URL (`console.serveo.net/ssh/keys?add=SHA256:...`)."""
    try:
        pub = get_tunnel_ssh_public_key()
        parts = pub.split()
        if len(parts) >= 2:
            blob = base64.b64decode(parts[1])
            fp = "SHA256:" + base64.b64encode(hashlib.sha256(blob).digest()).decode("ascii").rstrip("=")
            return f"https://console.serveo.net/ssh/keys?add={quote(fp, safe='')}"
    except Exception:
        pass
    return "https://console.serveo.net/ssh/keys"


def _extract_meaningful_error(lines: list[str], provider: str, serveo_subdomain: str = "") -> str:
    """Parse provider errors cleanly into concise, actionable Chinese messages."""
    joined_all = "\n".join(lines)
    if provider == "ngrok":
        err_msgs: list[str] = []
        for ln in lines:
            if not ln.startswith("{"):
                continue
            try:
                obj = json.loads(ln)
                e = str(obj.get("err") or "").strip()
                if e and e != "<nil>":
                    err_msgs.append(e)
            except Exception:
                pass
        all_err = "\n".join(err_msgs) + "\n" + joined_all
        low_err = all_err.lower()
        if "err_ngrok_334" in low_err or "already online" in low_err:
            return "你的 ngrok 静态域名正在另一处运行（例如另一台电脑、命令行窗口或刚关闭尚未释放）。请先关闭另一处的 ngrok（或打开 dashboard.ngrok.com/endpoints 停止旧会话）后再点开启"
        if "err_ngrok_105" in low_err or "authentication failed" in low_err or "not a valid authtoken" in low_err or "invalid authtoken" in low_err:
            return "ngrok Authtoken 无效（不是账号 ID 也不是域名）。请点「📖 详细配置教程」按步骤复制控制台左侧 Your Authtoken 中的密钥"
        if any(k in low_err for k in ("err_ngrok_313", "err_ngrok_3200", "err_ngrok_322", "not bound to your account", "failed to bind domain", "invalid domain")):
            return "填写的 ngrok 静态域名与当前账号不匹配或格式有误，请在 ngrok 控制台 Domains 页面复制专属域名（或留空使用默认域名）"
        if "err_ngrok_108" in low_err or "simultaneous ngrok agent sessions" in low_err:
            return "免费版 ngrok 同一账号同时只支持 1 台电脑在线，请先关闭另一台电脑的 ngrok 或改用 Serveo"
        if err_msgs:
            clean = err_msgs[-1].replace("\r", " ").replace("\n", " ").strip()
            return f"ngrok 连接失败：{clean[:160]}"
    if provider == "serveo" and "remote port forwarding failed" in joined_all.lower():
        if serveo_subdomain:
            return f"Serveo 子域名「{serveo_subdomain}.serveo.net」已被占用，或上次刚断开正在服务端释放（请等 5~10 秒重试，或换一个更独特的前缀；清空前缀即可自动分配）"
        return "Serveo 节点暂时繁忙（端口转发失败），请稍后重试"
    if "429" in joined_all and provider == "cloudflare":
        return "Cloudflare 匿名隧道对当前网络触发了限流，建议改用 Serveo 或配置固定隧道"
    filtered = [
        ln
        for ln in lines
        if ln
        and "Thank you for trying Cloudflare Tunnel" not in ln
        and "Welcome to localhost.run" not in ln
        and "=======" not in ln
        and '"msg":"no more state changes"' not in ln
        and not ln.startswith("Warning: Permanently added")
    ]
    if filtered:
        return " | ".join(filtered[-2:])[:200]
    return "连接公网穿透节点超时，请检查网络连接"


class PublicTunnelManager:
    """Manages on-demand public HTTPS tunnels with multi-provider automatic failover."""

    def __init__(
        self,
        on_change: Callable[[], None] | None = None,
        on_auto_healed: Callable[[str], None] | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self._on_change = on_change
        self._on_auto_healed = on_auto_healed
        self._proc: subprocess.Popen[str] | None = None
        self._reader_thread: threading.Thread | None = None
        self._state: str = "idle"  # idle | downloading | starting | running | error
        self._provider: str = ""  # active provider: localhost_run | cloudflare | cloudflare_token | serveo
        self._preferred_provider: str = "auto"
        self._public_url: str = ""
        self._local_port: int = 0
        self._error: str = ""
        self._download_downloaded: int = 0
        self._download_total: int = 0
        self._download_speed_bps: float = 0.0
        self._download_stage: str = ""
        self._started_at: float = 0.0
        self._last_health_ok_at: float = 0.0
        self._serveo_subdomain: str = ""
        self._serveo_subdomain_status: str = ""  # active | needs_key_register | taken | ""
        self._serveo_register_url: str = ""
        self._serveo_notice: str = ""
        self._cf_tunnel_token: str = ""
        self._cf_fixed_url: str = ""
        self._ngrok_authtoken: str = ""
        self._ngrok_domain: str = ""
        self._want_running: bool = False
        self._reconnect_attempt: int = 0
        self._reconnect_thread: threading.Thread | None = None
        self._health_thread: threading.Thread | None = None
        self._health_stop = threading.Event()
        self._cancel_event = threading.Event()
        self._cleanup_stale_managed_tunnels()
        atexit.register(self.stop)

    def set_on_change(self, cb: Callable[[], None] | None) -> None:
        self._on_change = cb

    def set_on_auto_healed(self, cb: Callable[[str], None] | None) -> None:
        self._on_auto_healed = cb

    def configure_persistent(
        self,
        *,
        serveo_subdomain: str | None = None,
        cf_tunnel_token: str | None = None,
        cf_fixed_url: str | None = None,
        ngrok_authtoken: str | None = None,
        ngrok_domain: str | None = None,
    ) -> None:
        with self._lock:
            if serveo_subdomain is not None:
                clean_sub = re.sub(r"[^a-zA-Z0-9-]", "", serveo_subdomain.strip().lower())[:32]
                self._serveo_subdomain = clean_sub
            if cf_tunnel_token is not None:
                self._cf_tunnel_token = cf_tunnel_token.strip()
            if cf_fixed_url is not None:
                u = cf_fixed_url.strip().rstrip("/")
                if u and not re.match(r"^https?://", u, re.I):
                    u = "https://" + u
                self._cf_fixed_url = u
            if ngrok_authtoken is not None:
                self._ngrok_authtoken = sanitize_ngrok_authtoken(ngrok_authtoken)
            if ngrok_domain is not None:
                self._ngrok_domain = sanitize_ngrok_domain(ngrok_domain)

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
            if self._proc is not None and self._proc.poll() is not None and self._state == "running":
                self._state = "error"
                self._public_url = ""
                if not self._error:
                    self._error = "公网穿透连接已断开，请重新开启"
            bin_path = find_cloudflared_binary()
            ssh_path = find_ssh_binary()
            pct = 0.0
            if self._download_total > 0:
                pct = min(100.0, round(self._download_downloaded * 100.0 / self._download_total, 1))
            return {
                "state": self._state,
                "running": self.is_running,
                "provider": self._provider if self._state == "running" else self._preferred_provider,
                "provider_label": PROVIDER_LABELS.get(self._provider, "") if self._state == "running" else "",
                "preferred_provider": self._preferred_provider,
                "public_url": self._public_url if self._state == "running" else "",
                "error": self._error,
                "bin_installed": bin_path is not None,
                "ssh_available": ssh_path is not None,
                "started_at": self._started_at if self.is_running else 0.0,
                "last_health_ok_at": self._last_health_ok_at if self.is_running else 0.0,
                "serveo_subdomain": self._serveo_subdomain,
                "serveo_subdomain_status": self._serveo_subdomain_status if (self.is_running and self._provider == "serveo") else "",
                "serveo_register_url": self._serveo_register_url or (get_serveo_register_url() if ssh_path is not None else ""),
                "serveo_notice": self._serveo_notice if (self.is_running and self._provider == "serveo") else "",
                "ssh_public_key": get_tunnel_ssh_public_key() if ssh_path is not None else "",
                "cf_tunnel_configured": bool(self._cf_tunnel_token and self._cf_fixed_url),
                "cf_fixed_url": self._cf_fixed_url,
                "ngrok_configured": bool(self._ngrok_authtoken),
                "ngrok_domain": self._ngrok_domain,
                "ngrok_installed": find_ngrok_binary() is not None,
                "is_fixed_24h": bool(
                    self.is_running
                    and (
                        self._provider == "cloudflare_token"
                        or (self._provider == "ngrok" and bool(self._ngrok_domain))
                        or (self._provider == "serveo" and bool(self._serveo_subdomain) and self._serveo_subdomain_status == "active")
                    )
                ),
                "download": {
                    "downloaded": self._download_downloaded,
                    "total": self._download_total,
                    "percent": pct,
                    "speed_bps": round(self._download_speed_bps, 1),
                    "stage": self._download_stage,
                },
            }

    @staticmethod
    def _terminate_proc(proc: subprocess.Popen[str] | None) -> None:
        if proc is None:
            return
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2.5)
                except Exception:
                    proc.kill()
                    proc.wait(timeout=2.0)
        except Exception:
            pass
        for stream in (getattr(proc, "stdout", None), getattr(proc, "stdin", None)):
            if stream:
                try:
                    stream.close()
                except Exception:
                    pass

    def _ensure_cloudflared_binary(self) -> Path:
        existing = find_cloudflared_binary()
        if existing is not None:
            return existing

        asset, is_tgz = _cloudflared_asset_name()
        origin_url = f"{_CF_RELEASE_BASE}/{asset}"
        sys_proxy = get_system_proxy_url()

        # Domestic fast mirrors FIRST (10+ MB/s in China), then proxy/direct GitHub fallback!
        candidates: list[tuple[str, str | None, str]] = []
        for mirror in _GH_MIRRORS:
            candidates.append((f"{mirror}{origin_url}", None, f"通过高速节点 {mirror.split('/')[2]} 下载"))
        if sys_proxy:
            candidates.append((origin_url, sys_proxy, "通过系统代理从 GitHub 官方源下载"))
        else:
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
                    "timeout": httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=10.0),
                    "trust_env": False,
                    "headers": {"User-Agent": "AetherMobile-TunnelClient/2.2"},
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
                            last_err = "压缩包中未找到 cloudflared"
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

                return target
            except Exception as exc:
                tmp_path.unlink(missing_ok=True)
                last_err = str(exc)
                if self._cancel_event.is_set():
                    raise

        raise RuntimeError(f"下载 cloudflared 失败（{last_err}）")

    def _spawn_ssh_provider(
        self,
        provider: str,
        local_port: int,
    ) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        ssh = find_ssh_binary()
        if not ssh:
            return None, "", ["当前系统未安装 OpenSSH 客户端 (ssh)"]
        self._cleanup_stale_managed_tunnels()
        key_path = ensure_tunnel_ssh_key()
        null_hosts = "NUL" if is_windows() else "/dev/null"

        serveo_bind = (
            f"{self._serveo_subdomain}:80:127.0.0.1:{local_port}"
            if (provider == "serveo" and self._serveo_subdomain)
            else f"80:127.0.0.1:{local_port}"
        )
        base_opts = [
            str(ssh),
            "-T",
            "-o", "StrictHostKeyChecking=no",
            "-o", f"UserKnownHostsFile={null_hosts}",
            "-o", "TCPKeepAlive=yes",
            "-o", "ServerAliveInterval=10",
            "-o", "ServerAliveCountMax=6",
            "-o", "ConnectTimeout=10",
            "-o", "ExitOnForwardFailure=yes",
            "-o", "IdentitiesOnly=yes",
            "-i", str(key_path),
            "-R", serveo_bind,
        ]
        if provider == "localhost_run":
            cmd = [*base_opts, "nokey@localhost.run", "--", "--output", "json"]
            url_re = _LHR_RE
        elif provider == "serveo":
            cmd = [*base_opts, "serveo.net"]
            url_re = _SERVEO_RE
        elif provider == "tunnl_gg":
            cmd = [*base_opts, "proxy.tunnl.gg"]
            url_re = _TUNNL_RE
        else:
            return None, "", [f"未知 SSH 穿透线路：{provider}"]

        popen_kwargs: dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "stdin": subprocess.PIPE,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
        }
        if is_windows():
            popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        proc = subprocess.Popen(cmd, **popen_kwargs)
        self._save_managed_pid(proc.pid)
        found_url = ""
        found_evt = threading.Event()
        tail_lines: list[str] = []

        def _reader() -> None:
            nonlocal found_url
            try:
                assert proc.stdout is not None
                for raw in proc.stdout:
                    line = raw.strip()
                    if not line:
                        continue
                    tail_lines.append(line)
                    if len(tail_lines) > 25:
                        del tail_lines[0]
                    if not found_url:
                        if provider == "localhost_run" and ('"address"' in line or '"subject"' in line):
                            try:
                                obj = json.loads(line)
                                addr = str(obj.get("address") or obj.get("subject") or "").strip()
                                if addr and "." in addr and "localhost.run" not in addr:
                                    found_url = (addr if addr.startswith("http") else f"https://{addr}").rstrip("/")
                                    found_evt.set()
                                    continue
                            except Exception:
                                pass
                        m = url_re.search(line)
                        if m:
                            found_url = m.group(0).rstrip("/")
                            found_evt.set()
            except Exception:
                pass
            finally:
                found_evt.set()
                should_heal = False
                with self._lock:
                    if self._proc is proc and self._state == "running":
                        self._proc = None
                        self._public_url = ""
                        if self._want_running and not self._cancel_event.is_set():
                            self._state = "starting"
                            self._error = ""
                            self._download_stage = "检测到公网链路波动，正在自动重连隧道…"
                            should_heal = True
                        else:
                            self._state = "error"
                            self._error = "公网隧道连接已中断，请重新开启"
                        self._emit_change()
                if should_heal:
                    self._schedule_auto_reconnect()

        th = threading.Thread(target=_reader, name=f"aether-{provider}-reader", daemon=True)
        th.start()

        deadline = time.monotonic() + 14.0
        while time.monotonic() < deadline:
            if self._cancel_event.is_set():
                self._terminate_proc(proc)
                raise RuntimeError("已取消开启公网穿透")
            if found_url:
                time.sleep(0.5)
                if proc.poll() is None:
                    self._reader_thread = th
                    return proc, found_url, tail_lines
                break
            if proc.poll() is not None:
                break
            found_evt.wait(0.2)

        self._terminate_proc(proc)
        return None, "", tail_lines

    def _spawn_cloudflare(self, local_port: int) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        bin_path = self._ensure_cloudflared_binary()
        with self._lock:
            self._state = "starting"
            self._download_stage = "正在连接 Cloudflare 加密 HTTPS 边缘节点…"
        self._emit_change()

        has_proxy = bool(get_system_proxy_url())
        attempts = [False, True] if has_proxy else [False]
        last_tail: list[str] = []

        for use_proxy in attempts:
            if self._cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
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

            def _reader(p=proc, lines=tail_lines, evt=found_evt) -> None:
                nonlocal found_url
                try:
                    assert p.stdout is not None
                    for raw in p.stdout:
                        line = raw.strip()
                        if line:
                            lines.append(line)
                            if len(lines) > 25:
                                del lines[0]
                            if not found_url:
                                m = _TRYCF_RE.search(line)
                                if m:
                                    found_url = m.group(0).rstrip("/")
                                    evt.set()
                except Exception:
                    pass
                finally:
                    evt.set()
                    should_heal = False
                    with self._lock:
                        if self._proc is p and self._state == "running":
                            self._proc = None
                            self._public_url = ""
                            if self._want_running and not self._cancel_event.is_set():
                                self._state = "starting"
                                self._error = ""
                                self._download_stage = "检测到 Cloudflare 隧道波动，正在自动重连…"
                                should_heal = True
                            else:
                                self._state = "error"
                                self._error = "Cloudflare 公网隧道连接已中断，请重新开启"
                            self._emit_change()
                    if should_heal:
                        self._schedule_auto_reconnect()

            th = threading.Thread(target=_reader, name="aether-cf-tunnel-reader", daemon=True)
            th.start()

            deadline = time.monotonic() + 14.0
            while time.monotonic() < deadline:
                if self._cancel_event.is_set():
                    self._terminate_proc(proc)
                    raise RuntimeError("已取消开启公网穿透")
                if found_url:
                    time.sleep(0.9)
                    if proc.poll() is None:
                        self._reader_thread = th
                        return proc, found_url, tail_lines
                    break
                if proc.poll() is not None:
                    break
                found_evt.wait(0.2)

            self._terminate_proc(proc)
            last_tail = tail_lines
            # If Cloudflare returned 429 on direct, trying proxy may hit a different exit IP; continue loop!

        return None, "", last_tail

    def _spawn_cloudflare_named(
        self, local_port: int
    ) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        """Run an authenticated Cloudflare Zero Trust Named Tunnel (100% free, 24/7 zero-drop fixed HTTPS URL!)."""
        token = self._cf_tunnel_token.strip()
        fixed_url = self._cf_fixed_url.strip().rstrip("/")
        if not token or not fixed_url:
            raise RuntimeError("请先填写 Cloudflare 永久固定隧道 Token 与绑定的专属域名")
        bin_path = self._ensure_cloudflared_binary()
        with self._lock:
            self._state = "starting"
            self._download_stage = "正在启动 Cloudflare 永久固定隧道（24h 零掉线）…"
        self._emit_change()

        has_proxy = bool(get_system_proxy_url())
        attempts = [False, True] if has_proxy else [False]
        last_tail: list[str] = []

        for use_proxy in attempts:
            if self._cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
            cmd = [
                str(bin_path),
                "tunnel",
                "--no-autoupdate",
                "--protocol",
                "http2",
                "run",
                "--token",
                token,
            ]
            env = os.environ.copy()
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
            self._save_managed_pid(proc.pid)
            ready_evt = threading.Event()
            tail_lines: list[str] = []

            def _reader(p=proc, lines=tail_lines, evt=ready_evt) -> None:
                try:
                    assert p.stdout is not None
                    for raw in p.stdout:
                        line = raw.strip()
                        if line:
                            lines.append(line)
                            if len(lines) > 25:
                                del lines[0]
                            low = line.lower()
                            if "registered tunnel connection" in low or "connection registered" in low:
                                evt.set()
                except Exception:
                    pass
                finally:
                    evt.set()
                    should_heal = False
                    with self._lock:
                        if self._proc is p and self._state == "running":
                            self._proc = None
                            self._public_url = ""
                            if self._want_running and not self._cancel_event.is_set():
                                self._state = "starting"
                                self._error = ""
                                self._download_stage = "检测到 Cloudflare 固定隧道波动，正在自动重连…"
                                should_heal = True
                            else:
                                self._state = "error"
                                self._error = "Cloudflare 固定隧道已断开，请重新开启"
                            self._emit_change()
                    if should_heal:
                        self._schedule_auto_reconnect()

            th = threading.Thread(target=_reader, name="aether-cf-named-reader", daemon=True)
            th.start()

            deadline = time.monotonic() + 16.0
            while time.monotonic() < deadline:
                if self._cancel_event.is_set():
                    self._terminate_proc(proc)
                    raise RuntimeError("已取消开启公网穿透")
                if ready_evt.is_set() and proc.poll() is None:
                    self._reader_thread = th
                    return proc, fixed_url, tail_lines
                if proc.poll() is not None:
                    break
                ready_evt.wait(0.25)

            self._terminate_proc(proc)
            last_tail = tail_lines
        return None, "", last_tail

    def _ensure_ngrok_binary(self) -> Path:
        import zipfile

        existing = find_ngrok_binary()
        if existing is not None:
            return existing
        url, is_zip = _ngrok_download_url()
        target = get_ngrok_install_path()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = target.with_suffix(".download.tmp")
        sys_proxy = get_system_proxy_url()
        last_err = "下载 ngrok 失败"
        for px in ([None, sys_proxy] if sys_proxy else [None]):
            if self._cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
            with self._lock:
                self._state = "downloading"
                self._download_downloaded = 0
                self._download_total = 0
                self._download_speed_bps = 0.0
                self._download_stage = "正在下载 ngrok 稳定穿透组件…"
            self._emit_change()
            try:
                tmp_path.unlink(missing_ok=True)
                kw: dict[str, Any] = {
                    "follow_redirects": True,
                    "timeout": httpx.Timeout(connect=10.0, read=25.0, write=10.0, pool=10.0),
                    "trust_env": False,
                }
                if px:
                    kw["proxy"] = px
                with httpx.Client(**kw) as cli:
                    with cli.stream("GET", url) as resp:
                        if resp.status_code != 200:
                            last_err = f"HTTP {resp.status_code}"
                            continue
                        total = int(resp.headers.get("content-length") or 0)
                        dl = 0
                        t0 = time.monotonic()
                        with tmp_path.open("wb") as fh:
                            for chunk in resp.iter_bytes(chunk_size=131072):
                                if self._cancel_event.is_set():
                                    raise RuntimeError("已取消开启公网穿透")
                                if not chunk:
                                    continue
                                fh.write(chunk)
                                dl += len(chunk)
                                with self._lock:
                                    self._download_downloaded = dl
                                    self._download_total = total
                                    self._download_speed_bps = dl / max(0.05, time.monotonic() - t0)
                if is_zip:
                    with zipfile.ZipFile(tmp_path, "r") as zf:
                        member = next((m for m in zf.namelist() if m.endswith("ngrok.exe") or m.endswith("/ngrok") or m == "ngrok"), None)
                        if not member:
                            raise RuntimeError("ngrok 压缩包内缺少可执行文件")
                        with zf.open(member) as src, target.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                else:
                    with tarfile.open(tmp_path, "r:gz") as tf:
                        member = next((m for m in tf.getmembers() if m.name.endswith("ngrok")), None)
                        if not member:
                            raise RuntimeError("ngrok 压缩包内缺少可执行文件")
                        src = tf.extractfile(member)
                        assert src is not None
                        with target.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                tmp_path.unlink(missing_ok=True)
                if not is_windows():
                    os.chmod(target, 0o755)
                return target
            except Exception as exc:
                tmp_path.unlink(missing_ok=True)
                last_err = str(exc)
        raise RuntimeError(f"自动下载 ngrok 失败（{last_err}）")

    def _save_managed_pid(self, pid: int) -> None:
        try:
            pid_file = get_data_dir() / "tools" / "tunnel.pid"
            pid_file.parent.mkdir(parents=True, exist_ok=True)
            pid_file.write_text(str(int(pid)), encoding="utf-8")
        except Exception:
            pass

    def _cleanup_stale_managed_tunnels(self) -> None:
        """Terminate any orphaned tunnel child (`ssh`/`ngrok`/`cloudflared`) left behind by a previous
        hot-patch update restart or abrupt exit so fixed Serveo/ngrok domains are NEVER blocked!"""
        tools_dir = get_data_dir() / "tools"
        killed_any = False
        for name in ("tunnel.pid", "ngrok.pid"):
            pid_file = tools_dir / name
            if not pid_file.is_file():
                continue
            try:
                raw_pid = int(pid_file.read_text(encoding="utf-8").strip())
                pid_file.unlink(missing_ok=True)
                if raw_pid <= 0 or raw_pid == os.getpid():
                    continue
                if is_windows():
                    subprocess.run(
                        ["taskkill", "/PID", str(raw_pid), "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        timeout=3,
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
                    )
                else:
                    import signal
                    os.kill(raw_pid, signal.SIGTERM)
                killed_any = True
            except Exception:
                try:
                    pid_file.unlink(missing_ok=True)
                except Exception:
                    pass
        if killed_any:
            time.sleep(0.45)

    def _spawn_ngrok(self, local_port: int) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        """Run ngrok v3 HTTP tunnel with user's free authtoken & optional free permanent static domain (24h zero-drop!)."""
        token = sanitize_ngrok_authtoken(self._ngrok_authtoken)
        tok_err = validate_ngrok_authtoken(token)
        if tok_err:
            raise RuntimeError(tok_err)
        bin_path = self._ensure_ngrok_binary()
        self._cleanup_stale_managed_tunnels()
        domain = sanitize_ngrok_domain(self._ngrok_domain)
        with self._lock:
            self._state = "starting"
            self._download_stage = "正在建立公网连接…"
        self._emit_change()

        cmd = [
            str(bin_path),
            "http",
            f"127.0.0.1:{local_port}",
            "--authtoken",
            token,
            "--log=stdout",
            "--log-format=json",
        ]
        if domain:
            cmd.extend(["--url", f"https://{domain}"])

        env = os.environ.copy()
        env["NO_PROXY"] = "127.0.0.1,localhost,::1"
        env["no_proxy"] = "127.0.0.1,localhost,::1"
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
        self._save_managed_pid(proc.pid)
        found_url = ""
        found_evt = threading.Event()
        tail_lines: list[str] = []

        def _reader() -> None:
            nonlocal found_url
            try:
                assert proc.stdout is not None
                for raw in proc.stdout:
                    line = raw.strip()
                    if not line:
                        continue
                    tail_lines.append(line)
                    if len(tail_lines) > 25:
                        del tail_lines[0]
                    if not found_url:
                        try:
                            obj = json.loads(line)
                            u = str(obj.get("url") or "").strip()
                            if u.startswith("https://"):
                                found_url = u.rstrip("/")
                                found_evt.set()
                                continue
                        except Exception:
                            pass
                        m = _NGROK_RE.search(line)
                        if m:
                            found_url = m.group(0).rstrip("/")
                            found_evt.set()
            except Exception:
                pass
            finally:
                found_evt.set()
                should_heal = False
                with self._lock:
                    if self._proc is proc and self._state == "running":
                        self._proc = None
                        self._public_url = ""
                        if self._want_running and not self._cancel_event.is_set():
                            self._state = "starting"
                            self._error = ""
                            self._download_stage = "检测到 ngrok 隧道波动，正在自动重连…"
                            should_heal = True
                        else:
                            self._state = "error"
                            self._error = "ngrok 公网隧道已断开，请重新开启"
                        self._emit_change()
                if should_heal:
                    self._schedule_auto_reconnect()

        th = threading.Thread(target=_reader, name="aether-ngrok-reader", daemon=True)
        th.start()

        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            if self._cancel_event.is_set():
                self._terminate_proc(proc)
                raise RuntimeError("已取消开启公网穿透")
            if found_url:
                time.sleep(0.5)
                if proc.poll() is None:
                    self._reader_thread = th
                    return proc, found_url, tail_lines
                break
            if proc.poll() is not None:
                break
            found_evt.wait(0.2)

        self._terminate_proc(proc)
        return None, "", tail_lines

    def _wait_tunnel_externally_ready(self, proc: subprocess.Popen[str], public_url: str) -> None:
        """Brief DNS/TLS readiness warm-up (up to 5s) before publishing the QR code so scanning
        works instantaneously on the VERY FIRST try instead of saying 'unable to connect'!"""
        probe_url = f"{public_url.rstrip('/')}/api/remote/ping"
        headers = {
            "Accept": "application/json",
            "serveo-skip-browser-warning": "true",
            "tunnl-skip-browser-warning": "true",
            "ngrok-skip-browser-warning": "true",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "AetherTunnelWarmup/2.13",
        }
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if self._cancel_event.is_set() or proc.poll() is not None:
                return
            try:
                with httpx.Client(timeout=2.5, follow_redirects=True, trust_env=False) as cli:
                    r = cli.get(probe_url, headers=headers)
                    if r.status_code in (200, 302, 401):
                        return
            except Exception:
                pass
            time.sleep(0.55)

    def _start_health_monitor(self, proc: subprocess.Popen[str], public_url: str) -> None:
        """Gentle 55-second HTTP keepalive warmer & strict confirmed-dead detector.
        CRITICAL STABILITY GUARANTEE:
        - Sends HEADER-ONLY skip flags (`follow_redirects=True`, NO `?serveo-skip-browser-warning=true` query!)
        - NEVER false-positive kills a healthy tunnel on 302/401/transient local network timeouts!
        - ONLY triggers auto-reconnect if the tunnel process exited OR 3 consecutive checks (~3 min)
          return explicit dead-tunnel HTTP 404/502/503/504!"""
        self._health_stop.set()
        stop_evt = threading.Event()
        self._health_stop = stop_evt
        probe_url = f"{public_url.rstrip('/')}/api/remote/ping"
        headers = {
            "Accept": "application/json",
            "serveo-skip-browser-warning": "true",
            "tunnl-skip-browser-warning": "true",
            "ngrok-skip-browser-warning": "true",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "AetherTunnelKeepalive/2.13",
        }

        def _monitor() -> None:
            confirmed_dead_streak = 0
            while not stop_evt.wait(55.0):
                with self._lock:
                    if not self._want_running or self._proc is not proc or self._state != "running":
                        return
                got_confirmed_dead = False
                got_alive = False
                try:
                    with httpx.Client(timeout=8.0, follow_redirects=True, trust_env=False) as cli:
                        r = cli.get(probe_url, headers=headers)
                        if r.status_code in (200, 301, 302, 401):
                            got_alive = True
                        elif r.status_code in (404, 502, 503, 504):
                            got_confirmed_dead = True
                except Exception:
                    # Transient local network blip -> NEVER kill a running tunnel!
                    continue

                if got_alive:
                    confirmed_dead_streak = 0
                    with self._lock:
                        self._last_health_ok_at = time.time()
                    continue
                if got_confirmed_dead:
                    confirmed_dead_streak += 1
                    if confirmed_dead_streak >= 3:
                        should_heal = False
                        with self._lock:
                            if self._proc is proc and self._want_running and not self._cancel_event.is_set():
                                self._proc = None
                                self._public_url = ""
                                self._state = "starting"
                                self._download_stage = "检测到公网通道已彻底失效，正在重建连接…"
                                should_heal = True
                                self._emit_change()
                        self._terminate_proc(proc)
                        if should_heal:
                            self._schedule_auto_reconnect()
                        return

        th = threading.Thread(target=_monitor, name="aether-tunnel-health", daemon=True)
        self._health_thread = th
        th.start()

    def _schedule_auto_reconnect(self) -> None:
        """Self-healing background reconnect watchdog when free tunnel nodes recycle SSH/HTTP2 sockets."""
        with self._lock:
            if not self._want_running or self._cancel_event.is_set():
                return
            if self._reconnect_thread is not None and self._reconnect_thread.is_alive():
                return
            local_port = self._local_port
            pref_prov = self._preferred_provider or "auto"

            def _heal() -> None:
                delays = (2.0, 4.0, 6.0, 10.0, 15.0, 25.0)
                for idx, wait_s in enumerate(delays, 1):
                    if self._cancel_event.wait(wait_s):
                        return
                    with self._lock:
                        if not self._want_running or self._cancel_event.is_set() or self.is_running:
                            return
                        self._reconnect_attempt = idx
                        self._state = "starting"
                        self._download_stage = f"公网隧道自动重连中（第 {idx}/{len(delays)} 次）…"
                    self._emit_change()
                    try:
                        st = self.start(local_port, provider=pref_prov, _auto_heal=True)
                        new_url = str(st.get("public_url") or "")
                        if new_url and self._on_auto_healed:
                            try:
                                self._on_auto_healed(new_url)
                            except Exception:
                                pass
                        return
                    except Exception:
                        continue
                with self._lock:
                    if self._want_running and not self._cancel_event.is_set() and not self.is_running:
                        self._want_running = False
                        self._state = "error"
                        self._error = "公网隧道多次自动重连失败（免费节点可能波动），请手动重新开启或改用「🔗 组网 / 自定义」稳定直连"
                        self._download_stage = ""
                self._emit_change()

            th = threading.Thread(target=_heal, name="aether-tunnel-heal", daemon=True)
            self._reconnect_thread = th
            th.start()

    def start(
        self,
        local_port: int,
        provider: str = "auto",
        *,
        _auto_heal: bool = False,
        force_restart: bool = False,
    ) -> dict[str, Any]:
        req_provider = (provider or "auto").strip().lower()
        if req_provider not in ("auto", "serveo", "tunnl_gg", "ngrok", "cloudflare_token"):
            req_provider = "auto"

        with self._lock:
            if (
                not force_restart
                and self.is_running
                and self._local_port == local_port
                and (req_provider in ("auto", self._provider))
            ):
                return self.get_state()
            self._health_stop.set()
            self._terminate_proc(self._proc)
            self._proc = None
            self._public_url = ""
            self._serveo_subdomain_status = ""
            self._serveo_notice = ""
            self._cancel_event.clear()
            self._want_running = True
            if not _auto_heal:
                self._reconnect_attempt = 0
            self._error = ""
            self._local_port = int(local_port)
            self._preferred_provider = req_provider

        if req_provider == "auto":
            # Prefer user's configured 24h fixed lines first (Cloudflare Fixed -> valid ngrok),
            # then Serveo (fast ~3.5s connect on domestic 4G/5G; removed slow lhr.life & 429 quick cloudflare!).
            plan: list[str] = []
            if self._cf_tunnel_token and self._cf_fixed_url:
                plan.append("cloudflare_token")
            if self._ngrok_authtoken and validate_ngrok_authtoken(self._ngrok_authtoken) is None:
                plan.append("ngrok")
            if "serveo" not in plan:
                plan.append("serveo")
        else:
            plan = [req_provider]

        errors: list[str] = []
        try:
            for cand in plan:
                if self._cancel_event.is_set():
                    raise RuntimeError("已取消开启公网穿透")
                max_tries = 3 if cand == "serveo" else (2 if cand in ("ngrok", "tunnl_gg") else 1)
                last_cand_err = ""
                for attempt in range(1, max_tries + 1):
                    if self._cancel_event.is_set():
                        raise RuntimeError("已取消开启公网穿透")
                    if attempt > 1:
                        wait_s = 2.2 if cand == "ngrok" else 1.5
                        with self._lock:
                            self._state = "starting"
                            self._download_stage = f"正在重试建立公网连接（第 {attempt}/{max_tries} 次）…"
                        self._emit_change()
                        if self._cancel_event.wait(wait_s):
                            raise RuntimeError("已取消开启公网穿透")
                    else:
                        with self._lock:
                            self._state = "starting"
                            self._download_stage = "正在建立公网连接…"
                        self._emit_change()

                    try:
                        if cand in ("localhost_run", "serveo", "tunnl_gg"):
                            proc, url, tail = self._spawn_ssh_provider(cand, int(local_port))
                        elif cand == "cloudflare_token":
                            proc, url, tail = self._spawn_cloudflare_named(int(local_port))
                        elif cand == "ngrok":
                            proc, url, tail = self._spawn_ngrok(int(local_port))
                        else:
                            proc, url, tail = self._spawn_cloudflare(int(local_port))
                    except Exception as exc:
                        if self._cancel_event.is_set():
                            raise
                        last_cand_err = str(exc)
                        break

                    if proc is not None and url and proc.poll() is None:
                        sub_status = ""
                        sub_notice = ""
                        reg_url = ""
                        if cand == "serveo" and self._serveo_subdomain:
                            joined_tail = "\n".join(tail)
                            assigned_host = (urlsplit(url).hostname or "").lower()
                            expected_prefix = f"{self._serveo_subdomain.lower()}."
                            m_reg = re.search(r"https://console\.serveo\.net/ssh/keys\?add=[^\s]+", joined_tail)
                            if m_reg:
                                reg_url = m_reg.group(0).strip()
                            if assigned_host.startswith(expected_prefix):
                                sub_status = "active"
                            elif "register your ssh public key" in joined_tail.lower() or m_reg:
                                sub_status = "needs_key_register"
                                if not reg_url:
                                    reg_url = get_serveo_register_url()
                                sub_notice = f"本机密钥尚未在 Serveo 绑定，当前暂用临时网址。点击下方按钮绑定一次后即可启用 {self._serveo_subdomain}.serveo.net"
                            else:
                                sub_status = "taken"
                                sub_notice = f"子域名「{self._serveo_subdomain}」已被他人占用，当前暂用临时网址，请换一个更独特的名称（例如加上数字）"

                        with self._lock:
                            self._download_stage = "正在确认连接就绪…"
                        self._emit_change()
                        self._wait_tunnel_externally_ready(proc, url)
                        with self._lock:
                            if self._cancel_event.is_set() or proc.poll() is not None:
                                self._terminate_proc(proc)
                                if self._cancel_event.is_set():
                                    raise RuntimeError("已取消开启公网穿透")
                                last_cand_err = "公网隧道建立后意外中断，请重试"
                                continue
                            self._proc = proc
                            self._provider = cand
                            self._public_url = url
                            self._serveo_subdomain_status = sub_status
                            self._serveo_notice = sub_notice
                            if reg_url:
                                self._serveo_register_url = reg_url
                            self._state = "running"
                            self._error = ""
                            self._started_at = time.time()
                            self._last_health_ok_at = self._started_at
                            self._download_stage = ""
                        self._start_health_monitor(proc, url)
                        self._emit_change()
                        return self.get_state()

                    last_cand_err = _extract_meaningful_error(tail, cand, serveo_subdomain=self._serveo_subdomain)
                    # Only retry ngrok on transient `already online` (freshly-closed endpoint releasing in cloud)
                    if cand == "ngrok" and "另一处运行" not in last_cand_err:
                        break
                if last_cand_err:
                    errors.append(last_cand_err)

            msg = "；".join(e for e in errors if e) or "所有公网穿透线路均暂不可用"
            raise RuntimeError(f"未能建立公网隧道（{msg}）。")
        except Exception as exc:
            with self._lock:
                self._state = "error" if not self._cancel_event.is_set() else "idle"
                self._public_url = ""
                self._error = "" if self._cancel_event.is_set() else str(exc)
                self._download_stage = ""
            self._emit_change()
            raise

    def stop(self) -> dict[str, Any]:
        self._want_running = False
        self._cancel_event.set()
        self._health_stop.set()
        with self._lock:
            proc = self._proc
            self._proc = None
            self._public_url = ""
            self._provider = ""
            self._state = "idle"
            self._error = ""
            self._download_stage = ""
            self._started_at = 0.0
            self._last_health_ok_at = 0.0
            self._reconnect_attempt = 0
        self._terminate_proc(proc)
        for fn in ("tunnel.pid", "ngrok.pid"):
            try:
                (get_data_dir() / "tools" / fn).unlink(missing_ok=True)
            except Exception:
                pass
        self._emit_change()
        return self.get_state()
