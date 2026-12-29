"""Concurrent Multi-Route Public HTTPS Tunnel Manager for 星屿 · Aether.

Supports running multiple independent public HTTPS routes SIMULTANEOUSLY on the same host
without interfering with each other:
  - Ephemeral routes (单次固定 · 重开会变):
      * `serveo_free`: Zero-config Serveo SSH tunnel (`*.serveousercontent.com`)
      * `tunnl_gg`: Zero-config Tunnl.gg SSH tunnel (`*.tunnl.gg`)
  - Permanent fixed-domain routes (永久固定 · 重开不变):
      * `serveo_fixed`: User's bound Serveo subdomain (`<sub >.serveo.net`)
      * `ngrok`: User's ngrok v3 static domain (`*.ngrok-free.app` / `.dev`)
      * `cloudflare_token`: User's Cloudflare Zero Trust Named Tunnel

Each route maintains its own process, PID entry in `tunnels_pids.json`, health keepalive,
auto-reconnect watchdog, and QR payload. Switching which route is viewed in the UI never
auto-starts or interrupts other active routes.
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
from dataclasses import dataclass, field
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

PUBLIC_ROUTE_IDS = (
    "serveo_free",
    "tunnl_gg",
    "serveo_fixed",
    "ngrok",
    "cloudflare_token",
)
EPHEMERAL_ROUTE_IDS = ("serveo_free", "tunnl_gg")
FIXED_ROUTE_IDS = ("serveo_fixed", "ngrok", "cloudflare_token")

PROVIDER_LABELS = {
    "auto": "智能选择（Serveo / 固定公网）",
    "serveo": "Serveo 临时网址（单次固定）",
    "serveo_free": "Serveo 临时网址（免配置 · 单次固定）",
    "tunnl_gg": "Tunnl.gg 临时网址（免配置 · 单次固定）",
    "serveo_fixed": "Serveo 固定子域名（永久固定）",
    "ngrok": "ngrok 固定静态域名（永久固定）",
    "cloudflare_token": "Cloudflare 固定隧道（永久固定）",
}

ROUTE_SHORT_LABELS = {
    "serveo_free": "Serveo 临时",
    "tunnl_gg": "Tunnl.gg",
    "serveo_fixed": "Serveo 固定",
    "ngrok": "ngrok 固定",
    "cloudflare_token": "CF 固定",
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


def _extract_meaningful_error(lines: list[str], route_id: str, serveo_subdomain: str = "") -> str:
    """Parse provider errors cleanly into concise, actionable Chinese messages."""
    joined_all = "\n".join(lines)
    if route_id == "ngrok":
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
            return "免费版 ngrok 同一账号同时只支持 1 台电脑在线，请先关闭另一台电脑的 ngrok 或改用其他公网线路"
        if err_msgs:
            clean = err_msgs[-1].replace("\r", " ").replace("\n", " ").strip()
            return f"ngrok 连接失败：{clean[:160]}"
    if route_id in ("serveo_free", "serveo_fixed", "serveo") and "remote port forwarding failed" in joined_all.lower():
        if route_id == "serveo_fixed" and serveo_subdomain:
            return f"Serveo 固定子域名「{serveo_subdomain}.serveo.net」已被占用，或上次刚断开正在服务端释放（请等 5~10 秒重试，或换一个更独特的前缀）"
        return "Serveo 节点暂时繁忙（端口转发失败），请稍后重试"
    if route_id == "tunnl_gg" and "remote port forwarding failed" in joined_all.lower():
        return "Tunnl.gg 节点暂时繁忙，请稍后重试"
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


@dataclass
class _TunnelSlot:
    route_id: str
    proc: subprocess.Popen[str] | None = None
    reader_thread: threading.Thread | None = None
    reconnect_thread: threading.Thread | None = None
    health_thread: threading.Thread | None = None
    health_stop: threading.Event = field(default_factory=threading.Event)
    cancel_event: threading.Event = field(default_factory=threading.Event)
    state: str = "idle"  # idle | downloading | starting | running | error
    public_url: str = ""
    error: str = ""
    started_at: float = 0.0
    last_health_ok_at: float = 0.0
    want_running: bool = False
    reconnect_attempt: int = 0
    download_downloaded: int = 0
    download_total: int = 0
    download_speed_bps: float = 0.0
    download_stage: str = ""
    serveo_subdomain_status: str = ""  # active | needs_key_register | taken | ""
    serveo_register_url: str = ""
    serveo_notice: str = ""

    @property
    def is_running(self) -> bool:
        return (
            self.state == "running"
            and bool(self.public_url)
            and self.proc is not None
            and self.proc.poll() is None
        )


class PublicTunnelManager:
    """Manages multiple concurrent on-demand public HTTPS tunnel routes independently."""

    def __init__(
        self,
        on_change: Callable[[], None] | None = None,
        on_auto_healed: Callable[[str], None] | None = None,
    ) -> None:
        self._lock = threading.RLock()
        self._pid_lock = threading.RLock()
        self._on_change = on_change
        self._on_auto_healed = on_auto_healed
        self._slots: dict[str, _TunnelSlot] = {rid: _TunnelSlot(route_id=rid) for rid in PUBLIC_ROUTE_IDS}
        self._active_route: str = "serveo_free"
        self._local_port: int = 0
        self._serveo_subdomain: str = ""
        self._cf_tunnel_token: str = ""
        self._cf_fixed_url: str = ""
        self._ngrok_authtoken: str = ""
        self._ngrok_domain: str = ""
        self._cleanup_stale_managed_tunnels(route_id=None)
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

    def resolve_route_id(self, provider: str | None) -> str:
        raw = (provider or "auto").strip().lower()
        if raw in self._slots:
            return raw
        if raw == "serveo":
            return "serveo_fixed" if self._serveo_subdomain else "serveo_free"
        # "auto" or unrecognized -> pick user's configured fixed route if present, else serveo_free
        if self._cf_tunnel_token and self._cf_fixed_url:
            return "cloudflare_token"
        if self._ngrok_authtoken and validate_ngrok_authtoken(self._ngrok_authtoken) is None:
            return "ngrok"
        if self._serveo_subdomain:
            return "serveo_fixed"
        return "serveo_free"

    @property
    def is_running(self) -> bool:
        with self._lock:
            return any(slot.is_running for slot in self._slots.values())

    def get_running_routes(self) -> list[str]:
        with self._lock:
            return [rid for rid in PUBLIC_ROUTE_IDS if self._slots[rid].is_running]

    @property
    def public_url(self) -> str:
        with self._lock:
            primary = self._pick_primary_slot_locked()
            return primary.public_url if primary.is_running else ""

    def _pick_primary_slot_locked(self) -> _TunnelSlot:
        act = self._slots.get(self._active_route)
        if act and (act.is_running or act.state in ("downloading", "starting")):
            return act
        for rid in PUBLIC_ROUTE_IDS:
            if self._slots[rid].is_running:
                return self._slots[rid]
        for rid in PUBLIC_ROUTE_IDS:
            if self._slots[rid].state in ("downloading", "starting"):
                return self._slots[rid]
        return act or self._slots["serveo_free"]

    def _route_configured_locked(self, rid: str) -> bool:
        if rid in ("serveo_free", "tunnl_gg"):
            return True
        if rid == "serveo_fixed":
            return bool(self._serveo_subdomain)
        if rid == "ngrok":
            return bool(self._ngrok_authtoken)
        if rid == "cloudflare_token":
            return bool(self._cf_tunnel_token and self._cf_fixed_url)
        return False

    def _route_is_fixed_locked(self, slot: _TunnelSlot) -> bool:
        if slot.route_id == "cloudflare_token":
            return True
        if slot.route_id == "ngrok":
            return bool(self._ngrok_domain)
        if slot.route_id == "serveo_fixed":
            if slot.is_running:
                return bool(self._serveo_subdomain) and slot.serveo_subdomain_status == "active"
            return True
        return False

    def _serialize_slot_locked(self, slot: _TunnelSlot, ssh_avail: bool) -> dict[str, Any]:
        if slot.proc is not None and slot.proc.poll() is not None and slot.state == "running":
            slot.state = "error"
            slot.public_url = ""
            if not slot.error:
                slot.error = "公网穿透连接已断开，请重新开启"
        pct = 0.0
        if slot.download_total > 0:
            pct = min(100.0, round(slot.download_downloaded * 100.0 / slot.download_total, 1))
        running = slot.is_running
        is_fixed = self._route_is_fixed_locked(slot)
        kind = "fixed" if slot.route_id in FIXED_ROUTE_IDS else "ephemeral"
        return {
            "id": slot.route_id,
            "label": PROVIDER_LABELS.get(slot.route_id, slot.route_id),
            "short_label": ROUTE_SHORT_LABELS.get(slot.route_id, slot.route_id),
            "kind": kind,
            "configured": self._route_configured_locked(slot.route_id),
            "state": slot.state,
            "running": running,
            "public_url": slot.public_url if running else "",
            "is_fixed_24h": bool(running and is_fixed),
            "error": slot.error,
            "started_at": slot.started_at if running else 0.0,
            "last_health_ok_at": slot.last_health_ok_at if running else 0.0,
            "serveo_subdomain_status": slot.serveo_subdomain_status if (running and slot.route_id == "serveo_fixed") else "",
            "serveo_notice": slot.serveo_notice if (running and slot.route_id == "serveo_fixed") else "",
            "serveo_register_url": slot.serveo_register_url or (get_serveo_register_url() if ssh_avail else ""),
            "download": {
                "downloaded": slot.download_downloaded,
                "total": slot.download_total,
                "percent": pct,
                "speed_bps": round(slot.download_speed_bps, 1),
                "stage": slot.download_stage,
            },
        }

    def get_state(self) -> dict[str, Any]:
        with self._lock:
            bin_path = find_cloudflared_binary()
            ssh_path = find_ssh_binary()
            ssh_avail = ssh_path is not None
            routes_map: dict[str, dict[str, Any]] = {}
            for rid in PUBLIC_ROUTE_IDS:
                routes_map[rid] = self._serialize_slot_locked(self._slots[rid], ssh_avail)

            running_routes = [rid for rid in PUBLIC_ROUTE_IDS if routes_map[rid]["running"]]
            primary_slot = self._pick_primary_slot_locked()
            primary_data = routes_map[primary_slot.route_id]
            any_running = bool(running_routes)
            top_state = primary_data["state"]
            if any_running and top_state not in ("running", "starting", "downloading"):
                top_state = "running"

            return {
                "state": top_state,
                "running": any_running,
                "provider": primary_slot.route_id,
                "provider_label": primary_data["label"] if primary_data["running"] else "",
                "preferred_provider": self._active_route,
                "active_route": primary_slot.route_id,
                "running_routes": running_routes,
                "routes": routes_map,
                "public_url": primary_data["public_url"],
                "error": primary_data["error"],
                "bin_installed": bin_path is not None,
                "ssh_available": ssh_avail,
                "started_at": primary_data["started_at"],
                "last_health_ok_at": primary_data["last_health_ok_at"],
                "serveo_subdomain": self._serveo_subdomain,
                "serveo_subdomain_status": routes_map["serveo_fixed"]["serveo_subdomain_status"],
                "serveo_register_url": routes_map["serveo_fixed"]["serveo_register_url"],
                "serveo_notice": routes_map["serveo_fixed"]["serveo_notice"],
                "ssh_public_key": get_tunnel_ssh_public_key() if ssh_avail else "",
                "cf_tunnel_configured": bool(self._cf_tunnel_token and self._cf_fixed_url),
                "cf_fixed_url": self._cf_fixed_url,
                "ngrok_configured": bool(self._ngrok_authtoken),
                "ngrok_domain": self._ngrok_domain,
                "ngrok_installed": find_ngrok_binary() is not None,
                "is_fixed_24h": bool(primary_data["is_fixed_24h"]),
                "download": primary_data["download"],
            }

    # ---------- Process & PID Bookkeeping ----------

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

    @staticmethod
    def _kill_pid(pid: int) -> bool:
        if pid <= 0 or pid == os.getpid():
            return False
        try:
            if is_windows():
                subprocess.run(
                    ["taskkill", "/PID", str(pid), "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
                )
            else:
                import signal
                os.kill(pid, signal.SIGTERM)
            return True
        except Exception:
            return False

    def _pids_json_path(self) -> Path:
        return get_data_dir() / "tools" / "tunnels_pids.json"

    def _read_pids_map_locked(self) -> dict[str, int]:
        p = self._pids_json_path()
        if not p.is_file():
            return {}
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return {str(k): int(v) for k, v in raw.items() if isinstance(v, int) and v > 0}
        except Exception:
            pass
        return {}

    def _write_pids_map_locked(self, data: dict[str, int]) -> None:
        p = self._pids_json_path()
        try:
            if not data:
                p.unlink(missing_ok=True)
                return
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _save_managed_pid(self, route_id: str, pid: int) -> None:
        with self._pid_lock:
            m = self._read_pids_map_locked()
            m[route_id] = int(pid)
            self._write_pids_map_locked(m)

    def _remove_managed_pid(self, route_id: str) -> None:
        with self._pid_lock:
            m = self._read_pids_map_locked()
            if route_id in m:
                m.pop(route_id, None)
                self._write_pids_map_locked(m)

    def _cleanup_stale_managed_tunnels(self, route_id: str | None = None) -> None:
        """Terminate orphaned tunnel children left behind by a prior restart or abrupt exit.
        When `route_id` is specified, ONLY cleans that specific route so other concurrent
        routes stay untouched!"""
        tools_dir = get_data_dir() / "tools"
        killed_any = False
        with self._pid_lock:
            m = self._read_pids_map_locked()
            if route_id is None:
                for rid, pid in list(m.items()):
                    if self._kill_pid(pid):
                        killed_any = True
                self._write_pids_map_locked({})
                # Also clean legacy single-PID files from pre-v2.14.0 builds
                for name in ("tunnel.pid", "ngrok.pid"):
                    pf = tools_dir / name
                    if pf.is_file():
                        try:
                            raw_pid = int(pf.read_text(encoding="utf-8").strip())
                            pf.unlink(missing_ok=True)
                            if self._kill_pid(raw_pid):
                                killed_any = True
                        except Exception:
                            try:
                                pf.unlink(missing_ok=True)
                            except Exception:
                                pass
            else:
                pid = m.pop(route_id, 0)
                if pid:
                    self._write_pids_map_locked(m)
                    if self._kill_pid(pid):
                        killed_any = True
        if killed_any:
            time.sleep(0.4)

    # ---------- Binary Download Helpers ----------

    def _ensure_cloudflared_binary(self, slot: _TunnelSlot) -> Path:
        existing = find_cloudflared_binary()
        if existing is not None:
            return existing

        asset, is_tgz = _cloudflared_asset_name()
        origin_url = f"{_CF_RELEASE_BASE}/{asset}"
        sys_proxy = get_system_proxy_url()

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
            if slot.cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
            with self._lock:
                slot.state = "downloading"
                slot.download_downloaded = 0
                slot.download_total = 0
                slot.download_speed_bps = 0.0
                slot.download_stage = label
                slot.error = ""
            self._emit_change()

            try:
                tmp_path.unlink(missing_ok=True)
                client_kwargs: dict[str, Any] = {
                    "follow_redirects": True,
                    "timeout": httpx.Timeout(connect=10.0, read=20.0, write=10.0, pool=10.0),
                    "trust_env": False,
                    "headers": {"User-Agent": "AetherMobile-TunnelClient/2.14"},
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
                                if slot.cancel_event.is_set():
                                    raise RuntimeError("已取消开启公网穿透")
                                if not chunk:
                                    continue
                                fh.write(chunk)
                                downloaded += len(chunk)
                                now = time.monotonic()
                                if now - last_emit >= 0.25:
                                    elapsed = max(0.05, now - t0)
                                    with self._lock:
                                        slot.download_downloaded = downloaded
                                        slot.download_total = total
                                        slot.download_speed_bps = downloaded / elapsed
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
                if slot.cancel_event.is_set():
                    raise

        raise RuntimeError(f"下载 cloudflared 失败（{last_err}）")

    def _ensure_ngrok_binary(self, slot: _TunnelSlot) -> Path:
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
            if slot.cancel_event.is_set():
                raise RuntimeError("已取消开启公网穿透")
            with self._lock:
                slot.state = "downloading"
                slot.download_downloaded = 0
                slot.download_total = 0
                slot.download_speed_bps = 0.0
                slot.download_stage = "正在下载 ngrok 稳定穿透组件…"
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
                                if slot.cancel_event.is_set():
                                    raise RuntimeError("已取消开启公网穿透")
                                if not chunk:
                                    continue
                                fh.write(chunk)
                                dl += len(chunk)
                                with self._lock:
                                    slot.download_downloaded = dl
                                    slot.download_total = total
                                    slot.download_speed_bps = dl / max(0.05, time.monotonic() - t0)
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

    # ---------- Per-Route Spawners ----------

    def _spawn_ssh_slot(
        self,
        slot: _TunnelSlot,
        local_port: int,
    ) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        ssh = find_ssh_binary()
        if not ssh:
            return None, "", ["当前系统未安装 OpenSSH 客户端 (ssh)"]
        self._cleanup_stale_managed_tunnels(route_id=slot.route_id)
        key_path = ensure_tunnel_ssh_key()
        null_hosts = "NUL" if is_windows() else "/dev/null"

        if slot.route_id == "serveo_fixed":
            if not self._serveo_subdomain:
                raise RuntimeError("请先在下方「固定公网网址设置」填写 Serveo 子域名前缀后再开启")
            bind_spec = f"{self._serveo_subdomain}:80:127.0.0.1:{local_port}"
            host_arg = "serveo.net"
            url_re = _SERVEO_RE
        elif slot.route_id == "serveo_free":
            bind_spec = f"80:127.0.0.1:{local_port}"
            host_arg = "serveo.net"
            url_re = _SERVEO_RE
        elif slot.route_id == "tunnl_gg":
            bind_spec = f"80:127.0.0.1:{local_port}"
            host_arg = "proxy.tunnl.gg"
            url_re = _TUNNL_RE
        else:
            return None, "", [f"未知 SSH 穿透线路：{slot.route_id}"]

        cmd = [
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
            "-R", bind_spec,
            host_arg,
        ]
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
        self._save_managed_pid(slot.route_id, proc.pid)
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
                    if slot.proc is proc and slot.state == "running":
                        slot.proc = None
                        slot.public_url = ""
                        if slot.want_running and not slot.cancel_event.is_set():
                            slot.state = "starting"
                            slot.error = ""
                            slot.download_stage = "检测到链路波动，正在自动重连此线路…"
                            should_heal = True
                        else:
                            slot.state = "error"
                            slot.error = "公网隧道连接已中断，请重新开启"
                        self._emit_change()
                if should_heal:
                    self._schedule_auto_reconnect(slot)

        th = threading.Thread(target=_reader, name=f"aether-{slot.route_id}-reader", daemon=True)
        th.start()

        deadline = time.monotonic() + 14.0
        while time.monotonic() < deadline:
            if slot.cancel_event.is_set():
                self._terminate_proc(proc)
                self._remove_managed_pid(slot.route_id)
                raise RuntimeError("已取消开启公网穿透")
            if found_url:
                time.sleep(0.5)
                if proc.poll() is None:
                    slot.reader_thread = th
                    return proc, found_url, tail_lines
                break
            if proc.poll() is not None:
                break
            found_evt.wait(0.2)

        self._terminate_proc(proc)
        self._remove_managed_pid(slot.route_id)
        return None, "", tail_lines

    def _spawn_cloudflare_named(
        self, slot: _TunnelSlot, local_port: int
    ) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        token = self._cf_tunnel_token.strip()
        fixed_url = self._cf_fixed_url.strip().rstrip("/")
        if not token or not fixed_url:
            raise RuntimeError("请先填写 Cloudflare 永久固定隧道 Token 与绑定的专属域名")
        bin_path = self._ensure_cloudflared_binary(slot)
        self._cleanup_stale_managed_tunnels(route_id=slot.route_id)
        with self._lock:
            slot.state = "starting"
            slot.download_stage = "正在启动 Cloudflare 固定隧道…"
        self._emit_change()

        has_proxy = bool(get_system_proxy_url())
        attempts = [False, True] if has_proxy else [False]
        last_tail: list[str] = []

        for use_proxy in attempts:
            if slot.cancel_event.is_set():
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
            self._save_managed_pid(slot.route_id, proc.pid)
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
                        if slot.proc is p and slot.state == "running":
                            slot.proc = None
                            slot.public_url = ""
                            if slot.want_running and not slot.cancel_event.is_set():
                                slot.state = "starting"
                                slot.error = ""
                                slot.download_stage = "检测到 Cloudflare 固定隧道波动，正在自动重连…"
                                should_heal = True
                            else:
                                slot.state = "error"
                                slot.error = "Cloudflare 固定隧道已断开，请重新开启"
                            self._emit_change()
                    if should_heal:
                        self._schedule_auto_reconnect(slot)

            th = threading.Thread(target=_reader, name="aether-cf-named-reader", daemon=True)
            th.start()

            deadline = time.monotonic() + 16.0
            while time.monotonic() < deadline:
                if slot.cancel_event.is_set():
                    self._terminate_proc(proc)
                    self._remove_managed_pid(slot.route_id)
                    raise RuntimeError("已取消开启公网穿透")
                if ready_evt.is_set() and proc.poll() is None:
                    slot.reader_thread = th
                    return proc, fixed_url, tail_lines
                if proc.poll() is not None:
                    break
                ready_evt.wait(0.25)

            self._terminate_proc(proc)
            self._remove_managed_pid(slot.route_id)
            last_tail = tail_lines
        return None, "", last_tail

    def _spawn_ngrok(
        self, slot: _TunnelSlot, local_port: int
    ) -> tuple[subprocess.Popen[str] | None, str, list[str]]:
        token = sanitize_ngrok_authtoken(self._ngrok_authtoken)
        tok_err = validate_ngrok_authtoken(token)
        if tok_err:
            raise RuntimeError(tok_err)
        bin_path = self._ensure_ngrok_binary(slot)
        self._cleanup_stale_managed_tunnels(route_id=slot.route_id)
        domain = sanitize_ngrok_domain(self._ngrok_domain)
        with self._lock:
            slot.state = "starting"
            slot.download_stage = "正在建立 ngrok 连接…"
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
        self._save_managed_pid(slot.route_id, proc.pid)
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
                    if slot.proc is proc and slot.state == "running":
                        slot.proc = None
                        slot.public_url = ""
                        if slot.want_running and not slot.cancel_event.is_set():
                            slot.state = "starting"
                            slot.error = ""
                            slot.download_stage = "检测到 ngrok 隧道波动，正在自动重连…"
                            should_heal = True
                        else:
                            slot.state = "error"
                            slot.error = "ngrok 公网隧道已断开，请重新开启"
                        self._emit_change()
                if should_heal:
                    self._schedule_auto_reconnect(slot)

        th = threading.Thread(target=_reader, name="aether-ngrok-reader", daemon=True)
        th.start()

        deadline = time.monotonic() + 15.0
        while time.monotonic() < deadline:
            if slot.cancel_event.is_set():
                self._terminate_proc(proc)
                self._remove_managed_pid(slot.route_id)
                raise RuntimeError("已取消开启公网穿透")
            if found_url:
                time.sleep(0.5)
                if proc.poll() is None:
                    slot.reader_thread = th
                    return proc, found_url, tail_lines
                break
            if proc.poll() is not None:
                break
            found_evt.wait(0.2)

        self._terminate_proc(proc)
        self._remove_managed_pid(slot.route_id)
        return None, "", tail_lines

    # ---------- Readiness, Keepalive & Per-Route Self-Heal ----------

    def _wait_tunnel_externally_ready(self, slot: _TunnelSlot, proc: subprocess.Popen[str], public_url: str) -> None:
        probe_url = f"{public_url.rstrip('/')}/api/remote/ping"
        headers = {
            "Accept": "application/json",
            "serveo-skip-browser-warning": "true",
            "tunnl-skip-browser-warning": "true",
            "ngrok-skip-browser-warning": "true",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "AetherTunnelWarmup/2.14",
        }
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if slot.cancel_event.is_set() or proc.poll() is not None:
                return
            try:
                with httpx.Client(timeout=2.5, follow_redirects=True, trust_env=False) as cli:
                    r = cli.get(probe_url, headers=headers)
                    if r.status_code in (200, 302, 401):
                        return
            except Exception:
                pass
            time.sleep(0.55)

    def _start_health_monitor(self, slot: _TunnelSlot, proc: subprocess.Popen[str], public_url: str) -> None:
        slot.health_stop.set()
        stop_evt = threading.Event()
        slot.health_stop = stop_evt
        probe_url = f"{public_url.rstrip('/')}/api/remote/ping"
        headers = {
            "Accept": "application/json",
            "serveo-skip-browser-warning": "true",
            "tunnl-skip-browser-warning": "true",
            "ngrok-skip-browser-warning": "true",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "AetherTunnelKeepalive/2.14",
        }

        def _monitor() -> None:
            confirmed_dead_streak = 0
            while not stop_evt.wait(55.0):
                with self._lock:
                    if not slot.want_running or slot.proc is not proc or slot.state != "running":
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
                    continue

                if got_alive:
                    confirmed_dead_streak = 0
                    with self._lock:
                        slot.last_health_ok_at = time.time()
                    continue
                if got_confirmed_dead:
                    confirmed_dead_streak += 1
                    if confirmed_dead_streak >= 3:
                        should_heal = False
                        with self._lock:
                            if slot.proc is proc and slot.want_running and not slot.cancel_event.is_set():
                                slot.proc = None
                                slot.public_url = ""
                                slot.state = "starting"
                                slot.download_stage = "检测到此通道已失效，正在重连…"
                                should_heal = True
                                self._emit_change()
                        self._terminate_proc(proc)
                        self._remove_managed_pid(slot.route_id)
                        if should_heal:
                            self._schedule_auto_reconnect(slot)
                        return

        th = threading.Thread(target=_monitor, name=f"aether-{slot.route_id}-health", daemon=True)
        slot.health_thread = th
        th.start()

    def _schedule_auto_reconnect(self, slot: _TunnelSlot) -> None:
        with self._lock:
            if not slot.want_running or slot.cancel_event.is_set():
                return
            if slot.reconnect_thread is not None and slot.reconnect_thread.is_alive():
                return
            local_port = self._local_port
            rid = slot.route_id

            def _heal() -> None:
                delays = (2.0, 4.0, 6.0, 10.0, 15.0, 25.0)
                for idx, wait_s in enumerate(delays, 1):
                    if slot.cancel_event.wait(wait_s):
                        return
                    with self._lock:
                        if not slot.want_running or slot.cancel_event.is_set() or slot.is_running:
                            return
                        slot.reconnect_attempt = idx
                        slot.state = "starting"
                        slot.download_stage = f"线路自动重连中（第 {idx}/{len(delays)} 次）…"
                    self._emit_change()
                    try:
                        st = self.start(local_port, provider=rid, _auto_heal=True)
                        new_url = str(((st.get("routes") or {}).get(rid) or {}).get("public_url") or "")
                        if new_url and self._on_auto_healed:
                            try:
                                self._on_auto_healed(new_url)
                            except Exception:
                                pass
                        return
                    except Exception:
                        continue
                with self._lock:
                    if slot.want_running and not slot.cancel_event.is_set() and not slot.is_running:
                        slot.want_running = False
                        slot.state = "error"
                        slot.error = "该公网线路多次自动重连失败，请手动重新开启或改用其他线路"
                        slot.download_stage = ""
                self._emit_change()

            th = threading.Thread(target=_heal, name=f"aether-{rid}-heal", daemon=True)
            slot.reconnect_thread = th
            th.start()

    # ---------- Public Start / Stop API ----------

    def start(
        self,
        local_port: int,
        provider: str = "auto",
        *,
        _auto_heal: bool = False,
        force_restart: bool = False,
    ) -> dict[str, Any]:
        route_id = self.resolve_route_id(provider)
        slot = self._slots[route_id]

        with self._lock:
            self._local_port = int(local_port)
            self._active_route = route_id
            if not force_restart and slot.is_running:
                return self.get_state()
            slot.health_stop.set()
            old_proc = slot.proc
            slot.proc = None
            slot.public_url = ""
            slot.serveo_subdomain_status = ""
            slot.serveo_notice = ""
            slot.cancel_event.clear()
            slot.want_running = True
            if not _auto_heal:
                slot.reconnect_attempt = 0
            slot.error = ""
            slot.state = "starting"
            slot.download_stage = "正在建立公网连接…"
        self._terminate_proc(old_proc)
        self._remove_managed_pid(route_id)
        self._emit_change()

        max_tries = 3 if route_id in ("serveo_free", "serveo_fixed") else (2 if route_id in ("ngrok", "tunnl_gg") else 1)
        last_err = ""
        try:
            for attempt in range(1, max_tries + 1):
                if slot.cancel_event.is_set():
                    raise RuntimeError("已取消开启公网穿透")
                if attempt > 1:
                    wait_s = 2.2 if route_id == "ngrok" else 1.5
                    with self._lock:
                        slot.state = "starting"
                        slot.download_stage = f"正在重试建立连接（第 {attempt}/{max_tries} 次）…"
                    self._emit_change()
                    if slot.cancel_event.wait(wait_s):
                        raise RuntimeError("已取消开启公网穿透")

                try:
                    if route_id in ("serveo_free", "serveo_fixed", "tunnl_gg"):
                        proc, url, tail = self._spawn_ssh_slot(slot, int(local_port))
                    elif route_id == "cloudflare_token":
                        proc, url, tail = self._spawn_cloudflare_named(slot, int(local_port))
                    elif route_id == "ngrok":
                        proc, url, tail = self._spawn_ngrok(slot, int(local_port))
                    else:
                        raise RuntimeError(f"不支持的公网线路：{route_id}")
                except Exception as exc:
                    if slot.cancel_event.is_set():
                        raise
                    last_err = str(exc)
                    break

                if proc is not None and url and proc.poll() is None:
                    sub_status = ""
                    sub_notice = ""
                    reg_url = ""
                    if route_id == "serveo_fixed" and self._serveo_subdomain:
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
                        slot.download_stage = "正在确认连接就绪…"
                    self._emit_change()
                    self._wait_tunnel_externally_ready(slot, proc, url)
                    with self._lock:
                        if slot.cancel_event.is_set() or proc.poll() is not None:
                            self._terminate_proc(proc)
                            self._remove_managed_pid(route_id)
                            if slot.cancel_event.is_set():
                                raise RuntimeError("已取消开启公网穿透")
                            last_err = "公网隧道建立后意外中断，请重试"
                            continue
                        slot.proc = proc
                        slot.public_url = url
                        slot.serveo_subdomain_status = sub_status
                        slot.serveo_notice = sub_notice
                        if reg_url:
                            slot.serveo_register_url = reg_url
                        slot.state = "running"
                        slot.error = ""
                        slot.started_at = time.time()
                        slot.last_health_ok_at = slot.started_at
                        slot.download_stage = ""
                    self._start_health_monitor(slot, proc, url)
                    self._emit_change()
                    return self.get_state()

                last_err = _extract_meaningful_error(tail, route_id, serveo_subdomain=self._serveo_subdomain)
                if route_id == "ngrok" and "另一处运行" not in last_err:
                    break

            raise RuntimeError(f"未能建立公网隧道（{last_err or '节点暂不可用'}）。")
        except Exception as exc:
            with self._lock:
                slot.state = "error" if not slot.cancel_event.is_set() else "idle"
                slot.public_url = ""
                slot.error = "" if slot.cancel_event.is_set() else str(exc)
                slot.download_stage = ""
            self._emit_change()
            raise

    def _stop_slot(self, slot: _TunnelSlot) -> None:
        slot.want_running = False
        slot.cancel_event.set()
        slot.health_stop.set()
        with self._lock:
            proc = slot.proc
            slot.proc = None
            slot.public_url = ""
            slot.state = "idle"
            slot.error = ""
            slot.download_stage = ""
            slot.started_at = 0.0
            slot.last_health_ok_at = 0.0
            slot.reconnect_attempt = 0
            slot.serveo_subdomain_status = ""
            slot.serveo_notice = ""
        self._terminate_proc(proc)
        self._remove_managed_pid(slot.route_id)

    def stop(self, provider: str | None = None) -> dict[str, Any]:
        raw = (provider or "").strip().lower()
        if not raw or raw == "all":
            for rid in PUBLIC_ROUTE_IDS:
                self._stop_slot(self._slots[rid])
            with self._pid_lock:
                self._write_pids_map_locked({})
            for fn in ("tunnel.pid", "ngrok.pid"):
                try:
                    (get_data_dir() / "tools" / fn).unlink(missing_ok=True)
                except Exception:
                    pass
        else:
            rid = self.resolve_route_id(raw)
            self._stop_slot(self._slots[rid])
            with self._lock:
                running = [r for r in PUBLIC_ROUTE_IDS if self._slots[r].is_running]
                if running and self._active_route == rid:
                    self._active_route = running[0]
        self._emit_change()
        return self.get_state()
