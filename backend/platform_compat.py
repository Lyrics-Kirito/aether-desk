"""Cross-platform OS compatibility layer for Windows, macOS, and Linux.

Centralizes OS-specific behaviors (system proxy detection, file explorer reveal/open,
subprocess window hiding, data paths, LAN IP discovery, and shell execution) so the
rest of Aether's FastAPI/SQLite/Coordinator backend runs identically across all 3 OSes.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from pathlib import Path
from typing import Any


def get_os_name() -> str:
    """Return normalized OS identifier: 'windows' | 'macos' | 'linux'."""
    p = sys.platform.lower()
    if p.startswith("win"):
        return "windows"
    if p == "darwin":
        return "macos"
    return "linux"


def get_arch_name() -> str:
    """Return normalized CPU architecture: 'arm64' | 'x64'."""
    m = platform.machine().lower()
    if m in ("arm64", "aarch64"):
        return "arm64"
    return "x64"


def get_platform_tag() -> str:
    return f"{get_os_name()}-{get_arch_name()}"


def is_windows() -> bool:
    return get_os_name() == "windows"


def is_macos() -> bool:
    return get_os_name() == "macos"


def is_linux() -> bool:
    return get_os_name() == "linux"


def get_subprocess_kwargs(*, hidden: bool = True) -> dict[str, Any]:
    """Return OS-safe subprocess kwargs that suppress console windows on Windows."""
    if hidden and is_windows():
        return {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)}
    return {}


def get_user_data_base(app_name: str = "Aether") -> Path:
    """Return standard per-OS user application data directory."""
    if is_windows():
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / app_name
    if is_macos():
        return Path.home() / "Library" / "Application Support" / app_name
    xdg = os.environ.get("XDG_DATA_HOME", "").strip()
    base = Path(xdg) if xdg else (Path.home() / ".local" / "share")
    return base / app_name.lower()


def _normalize_proxy_url(raw: str) -> str | None:
    s = (raw or "").strip()
    if not s:
        return None
    if "=" in s and not re.match(r"^(?:https?|socks5h?)://", s, re.I):
        parts = dict(p.split("=", 1) for p in s.split(";") if "=" in p)
        s = (parts.get("https") or parts.get("http") or parts.get("socks") or "").strip()
    if not s:
        return None
    if not re.match(r"^(?:https?|socks5h?)://", s, re.I):
        s = f"http://{s}"
    return s


def get_system_proxy_url() -> str | None:
    """Detect active system HTTP(S) proxy on Windows, macOS, or Linux."""
    for k in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy", "ALL_PROXY", "all_proxy"):
        v = _normalize_proxy_url(os.environ.get(k, ""))
        if v:
            return v

    if is_windows():
        try:
            import winreg

            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
            ) as key:
                enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
                if int(enabled) == 1:
                    server, _ = winreg.QueryValueEx(key, "ProxyServer")
                    return _normalize_proxy_url(str(server or ""))
        except Exception:
            pass
        return None

    if is_macos():
        try:
            res = subprocess.run(
                ["scutil", "--proxy"],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if res.returncode == 0:
                kv: dict[str, str] = {}
                for line in res.stdout.splitlines():
                    m = re.match(r"^\s*([A-Za-z0-9_]+)\s*:\s*(.+?)\s*$", line)
                    if m:
                        kv[m.group(1)] = m.group(2)
                if kv.get("HTTPSEnable") == "1" and kv.get("HTTPSProxy"):
                    port = kv.get("HTTPSPort", "")
                    return _normalize_proxy_url(f"http://{kv['HTTPSProxy']}" + (f":{port}" if port else ""))
                if kv.get("HTTPEnable") == "1" and kv.get("HTTPProxy"):
                    port = kv.get("HTTPPort", "")
                    return _normalize_proxy_url(f"http://{kv['HTTPProxy']}" + (f":{port}" if port else ""))
                if kv.get("SOCKSEnable") == "1" and kv.get("SOCKSProxy"):
                    port = kv.get("SOCKSPort", "")
                    return _normalize_proxy_url(f"socks5://{kv['SOCKSProxy']}" + (f":{port}" if port else ""))
        except Exception:
            pass
        return None

    # Linux: GNOME gsettings fallback
    if shutil.which("gsettings"):
        try:
            mode = subprocess.run(
                ["gsettings", "get", "org.gnome.system.proxy", "mode"],
                capture_output=True,
                text=True,
                timeout=2,
            ).stdout.strip().strip("'\"")
            if mode == "manual":
                for proto in ("https", "http"):
                    host = subprocess.run(
                        ["gsettings", "get", f"org.gnome.system.proxy.{proto}", "host"],
                        capture_output=True,
                        text=True,
                        timeout=2,
                    ).stdout.strip().strip("'\"")
                    port = subprocess.run(
                        ["gsettings", "get", f"org.gnome.system.proxy.{proto}", "port"],
                        capture_output=True,
                        text=True,
                        timeout=2,
                    ).stdout.strip()
                    if host:
                        p = int(port) if port.isdigit() and int(port) > 0 else 0
                        return _normalize_proxy_url(f"http://{host}" + (f":{p}" if p else ""))
        except Exception:
            pass
    return None


def get_system_proxy_env() -> dict[str, str]:
    proxy = get_system_proxy_url()
    if not proxy:
        return {}
    return {
        "HTTP_PROXY": proxy,
        "HTTPS_PROXY": proxy,
        "http_proxy": proxy,
        "https_proxy": proxy,
    }


def reveal_path(raw_path: str) -> bool:
    """Reveal a file or directory in Windows Explorer / macOS Finder / Linux file manager."""
    p = Path(raw_path).expanduser().resolve()
    target = p if p.exists() else p.parent
    if not target.exists():
        return False
    try:
        if is_windows():
            if p.exists() and not p.is_dir():
                subprocess.Popen(["explorer.exe", f"/select,{p}"])
            else:
                subprocess.Popen(["explorer.exe", str(target)])
            return True
        if is_macos():
            if p.exists() and not p.is_dir():
                subprocess.Popen(["open", "-R", str(p)])
            else:
                subprocess.Popen(["open", str(target)])
            return True
        opener = shutil.which("xdg-open")
        if opener:
            subprocess.Popen([opener, str(target if target.is_dir() else target.parent)])
            return True
    except Exception:
        pass
    return False


def open_path_default(raw_path: str) -> bool:
    """Open a file/directory/URL with the OS default application."""
    p = Path(raw_path).expanduser().resolve()
    if not p.exists():
        return False
    try:
        if is_windows():
            os.startfile(str(p))  # type: ignore[attr-defined]
            return True
        if is_macos():
            subprocess.Popen(["open", str(p)])
            return True
        opener = shutil.which("xdg-open")
        if opener:
            subprocess.Popen([opener, str(p)])
            return True
    except Exception:
        pass
    return False


def get_lan_ipv4_addresses() -> list[str]:
    """Return non-loopback LAN IPv4 addresses sorted with the default route first."""
    found: list[str] = []

    def _add(ip: str) -> None:
        s = (ip or "").strip()
        if not s or s.startswith("127.") or s.startswith("169.254.") or s == "0.0.0.0":
            return
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", s) and s not in found:
            found.append(s)

    # 1. Primary default-route LAN IP via non-transmitting UDP socket connect
    for probe_ip in ("192.0.2.1", "8.8.8.8"):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.settimeout(0.5)
                s.connect((probe_ip, 80))
                _add(s.getsockname()[0])
                break
        except Exception:
            pass

    # 2. Local hostname resolution fallback
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            _add(str(info[4][0]))
    except Exception:
        pass

    return found


def build_shell_command(command: str) -> list[str]:
    """Build an OS-native shell invocation for executing a user terminal command."""
    if is_windows():
        ps = shutil.which("pwsh") or shutil.which("powershell.exe") or "powershell.exe"
        utf8_prefix = (
            "[Console]::OutputEncoding=[System.Text.Encoding]::UTF8; "
            "$OutputEncoding=[System.Text.Encoding]::UTF8; "
        )
        return [ps, "-NoProfile", "-NonInteractive", "-Command", utf8_prefix + command]
    shell = os.environ.get("SHELL") or shutil.which("bash") or shutil.which("zsh") or "/bin/sh"
    return [shell, "-lc", command]
