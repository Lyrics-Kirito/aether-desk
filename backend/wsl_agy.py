"""WSL 2 Isolated Official Antigravity (`agy`) Sandbox & Zero-Firewall Proxy Bridge.

Enables running arbitrary numbers of official Google AI Pro / Ultra Antigravity accounts
inside a single lightweight Debian WSL 2 sandbox (`Aether-Sandbox`) stored directly under
`<AetherDataDir>/wsl/Aether-Sandbox` (keeping C: drive clean and uninstallable):

- Each backup account gets its own isolated Linux user (`aether_<profile_id>`) with an
  independent per-UID `XDG_RUNTIME_DIR`, D-Bus session, and `gnome-keyring` secret store.
- Runs 100% official Google Linux `agy` binary (`cli_linux_x64.tar.gz`, SHA512 verified)
  talking directly to Google — ZERO reverse proxy, ZERO Windows Credential Manager writes,
  ZERO interference with Windows Antigravity Desktop.
- Includes a single persistent multiplexed stdio TCP bridge (`WslProxyBridge`) so WSL NAT
  mode seamlessly reaches the host's Windows proxy (e.g. Clash 127.0.0.1:7890) without
  requiring admin rights, Windows Firewall rules, Clash TUN/Allow-LAN, or `.wslconfig` edits.
"""

from __future__ import annotations

import asyncio
import ctypes
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import time
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .codex_adapter import _get_windows_proxy_env
from .paths import get_data_dir

WSL_DISTRO_NAME = "Aether-Sandbox"
WSL_PROXY_PORT = 17890
AGY_LINUX_MANIFEST_URL = (
    "https://antigravity-cli-auto-updater-974169037036.us-central1.run.app/manifests/linux_amd64.json"
)
DEBIAN_ROOTFS_MIRRORS = (
    ("清华镜像站 (TUNA)", "https://mirrors.tuna.tsinghua.edu.cn/lxc-images/images/debian/bookworm/amd64/default/", False),
    ("北外镜像站 (BFSU)", "https://mirrors.bfsu.edu.cn/lxc-images/images/debian/bookworm/amd64/default/", False),
    ("LinuxContainers 官方", "https://images.linuxcontainers.org/images/debian/bookworm/amd64/default/", True),
)

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]

OAUTH_URL_RE = re.compile(r"https://accounts\.google\.com/[^\s<>\"']+", re.IGNORECASE)
WIN_DRIVE_RE = re.compile(r"^([A-Za-z]):[\\/](.*)$")
WSL_MNT_RE = re.compile(r"^/mnt/([a-z])(?:/(.*))?$")

# Binary mux protocol between Windows WslProxyBridge and Linux aether-proxy-mux
# Header: !BII => cmd (1 byte), conn_id (uint32), payload_len (uint32)
_HDR_FMT = "!BII"
_HDR_SIZE = struct.calcsize(_HDR_FMT)
_CMD_OPEN = 1
_CMD_DATA = 2
_CMD_CLOSE = 3
_CMD_OPEN_OK = 4
_CMD_OPEN_ERR = 5

KEYRING_WRAPPER_SCRIPT = """#!/usr/bin/env bash
set -euo pipefail
# Force per-UID runtime directory so UID 1001+ never collides with /mnt/wslg/runtime-dir
export XDG_RUNTIME_DIR="/tmp/aether-runtime-$(id -u)"
mkdir -p "$XDG_RUNTIME_DIR" "$HOME/.local/share/keyrings"
chmod 700 "$XDG_RUNTIME_DIR" "$HOME/.local/share/keyrings"

if [ ! -f "$HOME/.local/share/keyrings/default" ]; then
  printf "Default_keyring" > "$HOME/.local/share/keyrings/default"
fi
if [ ! -f "$HOME/.local/share/keyrings/Default_keyring.keyring" ]; then
  cat > "$HOME/.local/share/keyrings/Default_keyring.keyring" <<'KR'
[keyring]
display-name=Default keyring
ctime=0
mtime=0
lock-on-idle=false
lock-after=false
KR
  chmod 600 "$HOME/.local/share/keyrings/Default_keyring.keyring"
fi

exec dbus-run-session -- bash -c '
  eval "$(printf "\n" | gnome-keyring-daemon --start --unlock --components=secrets 2>/dev/null || true)"
  export GNOME_KEYRING_CONTROL
  exec "$@"
' -- "$@"
"""

PROXY_MUX_SCRIPT = r"""#!/usr/bin/env python3
import os
import socket
import struct
import sys
import threading

HDR_FMT = "!BII"
HDR_SIZE = struct.calcsize(HDR_FMT)
CMD_OPEN = 1
CMD_DATA = 2
CMD_CLOSE = 3
CMD_OPEN_OK = 4
CMD_OPEN_ERR = 5

stdin_fd = sys.stdin.buffer.fileno()
stdout_fd = sys.stdout.buffer.fileno()
write_lock = threading.Lock()
state_lock = threading.Lock()
next_cid = 1
clients = {}  # cid -> (sock, ready_event, [ok_bool])


def read_exact(fd: int, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = os.read(fd, n - len(buf))
        if not chunk:
            raise EOFError("stdin closed")
        buf.extend(chunk)
    return bytes(buf)


def send_frame(cmd: int, cid: int, payload: bytes = b"") -> None:
    frame = struct.pack(HDR_FMT, cmd, cid, len(payload)) + payload
    with write_lock:
        mv = memoryview(frame)
        sent = 0
        while sent < len(frame):
            n = os.write(stdout_fd, mv[sent:])
            if n <= 0:
                raise EOFError("stdout closed")
            sent += n


def handle_client(sock: socket.socket) -> None:
    global next_cid
    ev = threading.Event()
    res = [False]
    with state_lock:
        cid = next_cid
        next_cid += 1
        clients[cid] = (sock, ev, res)
    try:
        send_frame(CMD_OPEN, cid)
        if not ev.wait(timeout=12.0) or not res[0]:
            return
        while True:
            chunk = sock.recv(32768)
            if not chunk:
                break
            send_frame(CMD_DATA, cid, chunk)
    except Exception:
        pass
    finally:
        with state_lock:
            clients.pop(cid, None)
        try:
            send_frame(CMD_CLOSE, cid)
        except Exception:
            pass
        try:
            sock.close()
        except Exception:
            pass


def accept_loop(srv: socket.socket) -> None:
    while True:
        try:
            conn, _ = srv.accept()
            t = threading.Thread(target=handle_client, args=(conn,), daemon=True)
            t.start()
        except Exception:
            break


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 17890
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", port))
    srv.listen(64)

    t = threading.Thread(target=accept_loop, args=(srv,), daemon=True)
    t.start()

    sys.stderr.write(f"MUX_READY:{port}\n")
    sys.stderr.flush()

    try:
        while True:
            hdr = read_exact(stdin_fd, HDR_SIZE)
            cmd, cid, length = struct.unpack(HDR_FMT, hdr)
            payload = read_exact(stdin_fd, length) if length else b""
            with state_lock:
                entry = clients.get(cid)
            if not entry:
                continue
            sock, ev, res = entry
            if cmd == CMD_OPEN_OK:
                res[0] = True
                ev.set()
            elif cmd == CMD_OPEN_ERR:
                res[0] = False
                ev.set()
                with state_lock:
                    clients.pop(cid, None)
                try:
                    sock.close()
                except Exception:
                    pass
            elif cmd == CMD_DATA:
                try:
                    sock.sendall(payload)
                except Exception:
                    with state_lock:
                        clients.pop(cid, None)
                    try:
                        sock.close()
                    except Exception:
                        pass
            elif cmd == CMD_CLOSE:
                res[0] = False
                ev.set()
                with state_lock:
                    clients.pop(cid, None)
                try:
                    sock.close()
                except Exception:
                    pass
    except (EOFError, OSError):
        pass
    finally:
        try:
            srv.close()
        except Exception:
            pass


if __name__ == "__main__":
    main()
"""


def find_wsl_exe() -> str | None:
    p = shutil.which("wsl") or shutil.which("wsl.exe")
    if p:
        return p
    sys_wsl = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "wsl.exe"
    return str(sys_wsl) if sys_wsl.is_file() else None


def decode_wsl_bytes(raw: bytes) -> str:
    if not raw:
        return ""
    # wsl.exe stderr emits UTF-16LE (\r\0\n\0); readline() splits on \n leaving a stray leading \0 on the next UTF-8 line!
    if raw.startswith(b"\x00") and b"\x00" not in raw[1:]:
        raw = raw[1:]
    if b"\x00" in raw:
        # True UTF-16LE has many NUL bytes (typically on odd indices); otherwise strip stray NULs and decode UTF-8
        if len(raw) >= 4 and raw.count(0) >= len(raw) // 4:
            if len(raw) % 2 == 1:
                raw = raw + b"\x00"
            try:
                return raw.decode("utf-16-le", errors="replace").lstrip("\ufeff").strip()
            except Exception:
                pass
        raw = raw.replace(b"\x00", b"")
    return raw.decode("utf-8", errors="replace").lstrip("\ufeff").strip()


def win_to_wsl_path(path: str) -> str:
    s = (path or "").strip()
    if not s:
        return ""
    if s.startswith("/"):
        return s
    m = WIN_DRIVE_RE.match(s)
    if m:
        drive = m.group(1).lower()
        rest = m.group(2).replace("\\", "/").lstrip("/")
        return f"/mnt/{drive}/{rest}" if rest else f"/mnt/{drive}"
    if len(s) == 2 and s[1] == ":" and s[0].isalpha():
        return f"/mnt/{s[0].lower()}"
    return s.replace("\\", "/")


def wsl_to_win_path(path: str) -> str:
    s = (path or "").strip()
    if not s:
        return ""
    m = WSL_MNT_RE.match(s)
    if m:
        drive = m.group(1).upper()
        rest = (m.group(2) or "").replace("/", "\\")
        return f"{drive}:\\{rest}" if rest else f"{drive}:\\"
    return s


def sanitize_wsl_user(profile_id: str) -> str:
    clean = re.sub(r"[^a-z0-9_]", "_", (profile_id or "").lower()).strip("_")
    if not clean:
        clean = "slot"
    return f"aether_{clean}"[:28]


def detect_windows_proxy_host_port() -> tuple[str, int] | None:
    """Detect the currently configured Windows HTTP/HTTPS proxy (e.g. Clash 127.0.0.1:7890)."""
    env = _get_windows_proxy_env()
    for key in ("HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy"):
        raw = (env.get(key) or "").strip()
        if not raw:
            continue
        if "://" not in raw:
            raw = "http://" + raw
        try:
            u = urlparse(raw)
            if u.hostname and u.port:
                return u.hostname, int(u.port)
        except Exception:
            continue
    return None


class WslProxyBridge:
    """Single persistent multiplexed stdio bridge forwarding WSL 127.0.0.1:17890 -> Windows proxy."""

    def __init__(self, distro: str = WSL_DISTRO_NAME, port: int = WSL_PROXY_PORT) -> None:
        self.distro = distro
        self.port = port
        self._proc: asyncio.subprocess.Process | None = None
        self._reader_task: asyncio.Task[None] | None = None
        self._write_lock = asyncio.Lock()
        self._start_lock = asyncio.Lock()
        self._conns: dict[int, tuple[asyncio.StreamWriter, asyncio.Task[None]]] = {}
        self.last_error: str = ""

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.returncode is None

    async def _cleanup_stale_mux_unlocked(self) -> None:
        wsl = find_wsl_exe()
        if not wsl:
            return
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = await asyncio.create_subprocess_exec(
                wsl,
                "-d",
                self.distro,
                "-u",
                "root",
                "--",
                "sh",
                "-c",
                "pkill -f aether-proxy-mux 2>/dev/null || true",
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
                env={**os.environ, "WSL_UTF8": "1"},
                creationflags=creationflags,
            )
            await asyncio.wait_for(proc.wait(), timeout=6.0)
        except Exception:
            pass

    async def _start_once_unlocked(self, *, timeout: float = 28.0) -> tuple[bool, bool]:
        await self._stop_unlocked()
        wsl = find_wsl_exe()
        if not wsl:
            self.last_error = "未找到 wsl.exe"
            return False, False
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        wsl_env = {**os.environ, "WSL_UTF8": "1"}
        proc = await asyncio.create_subprocess_exec(
            wsl,
            "-d",
            self.distro,
            "-u",
            "root",
            "--",
            "/usr/bin/python3",
            "-u",
            "/usr/local/bin/aether-proxy-mux",
            str(self.port),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=wsl_env,
            creationflags=creationflags,
            limit=4 * 1024 * 1024,
        )
        self._proc = proc
        ready = False
        ready_marker = f"MUX_READY:{self.port}".encode("ascii")
        err_lines: list[str] = []
        deadline = time.monotonic() + timeout
        assert proc.stderr is not None
        while time.monotonic() < deadline:
            if proc.returncode is not None:
                break
            try:
                line = await asyncio.wait_for(proc.stderr.readline(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            if not line:
                break
            if ready_marker in line:
                ready = True
                break
            txt = decode_wsl_bytes(line)
            if f"MUX_READY:{self.port}" in txt:
                ready = True
                break
            if txt:
                err_lines.append(txt)
        if not ready:
            err_summary = " | ".join(err_lines[-6:])
            low = err_summary.lower()
            addr_in_use = ("address already in use" in low) or ("errno 98" in low)
            self.last_error = err_summary or (
                f"WSL 2 代理桥启动超时 ({int(timeout)}s)"
                if proc.returncode is None
                else f"rc={proc.returncode}"
            )
            await self._stop_unlocked()
            return False, addr_in_use
        self.last_error = ""
        self._reader_task = asyncio.create_task(self._read_loop(proc))
        return True, False

    async def ensure_running(self) -> bool:
        async with self._start_lock:
            if self.is_running():
                return True
            for attempt in range(2):
                ok, addr_in_use = await self._start_once_unlocked(
                    timeout=28.0 if attempt == 0 else 18.0
                )
                if ok:
                    return True
                if attempt == 0:
                    if addr_in_use:
                        await self._cleanup_stale_mux_unlocked()
                        await asyncio.sleep(0.3)
                    else:
                        await asyncio.sleep(0.5)
            return False

    async def _send_frame(self, proc: asyncio.subprocess.Process, cmd: int, cid: int, payload: bytes = b"") -> None:
        if not proc.stdin or proc.returncode is not None:
            return
        frame = struct.pack(_HDR_FMT, cmd, cid, len(payload)) + payload
        async with self._write_lock:
            if not proc.stdin or proc.returncode is not None:
                return
            proc.stdin.write(frame)
            await proc.stdin.drain()

    async def _open_host_conn(self, proc: asyncio.subprocess.Process, cid: int) -> None:
        hp = detect_windows_proxy_host_port()
        if not hp:
            await self._send_frame(proc, _CMD_OPEN_ERR, cid)
            return
        host, port = hp
        try:
            reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), timeout=8.0)
        except Exception:
            await self._send_frame(proc, _CMD_OPEN_ERR, cid)
            return

        async def _pump_from_proxy() -> None:
            try:
                while True:
                    chunk = await reader.read(32768)
                    if not chunk:
                        break
                    await self._send_frame(proc, _CMD_DATA, cid, chunk)
            except Exception:
                pass
            finally:
                self._conns.pop(cid, None)
                try:
                    await self._send_frame(proc, _CMD_CLOSE, cid)
                except Exception:
                    pass
                try:
                    writer.close()
                except Exception:
                    pass

        pump_task = asyncio.create_task(_pump_from_proxy())
        self._conns[cid] = (writer, pump_task)
        await self._send_frame(proc, _CMD_OPEN_OK, cid)

    async def _read_loop(self, proc: asyncio.subprocess.Process) -> None:
        assert proc.stdout is not None
        try:
            while True:
                hdr = await proc.stdout.readexactly(_HDR_SIZE)
                cmd, cid, length = struct.unpack(_HDR_FMT, hdr)
                payload = await proc.stdout.readexactly(length) if length else b""
                if cmd == _CMD_OPEN:
                    asyncio.create_task(self._open_host_conn(proc, cid))
                elif cmd == _CMD_DATA:
                    entry = self._conns.get(cid)
                    if entry:
                        writer, _ = entry
                        try:
                            writer.write(payload)
                            await writer.drain()
                        except Exception:
                            self._close_cid(cid)
                elif cmd == _CMD_CLOSE:
                    self._close_cid(cid)
        except (asyncio.IncompleteReadError, asyncio.CancelledError, EOFError):
            pass
        except Exception:
            pass
        finally:
            for cid in list(self._conns.keys()):
                self._close_cid(cid)
            if self._proc is proc and proc.returncode is None:
                try:
                    await asyncio.wait_for(proc.wait(), timeout=1.0)
                except Exception:
                    pass

    def _close_cid(self, cid: int) -> None:
        entry = self._conns.pop(cid, None)
        if not entry:
            return
        writer, task = entry
        if not task.done():
            task.cancel()
        try:
            writer.close()
        except Exception:
            pass

    async def _stop_unlocked(self) -> None:
        for cid in list(self._conns.keys()):
            self._close_cid(cid)
        if self._reader_task:
            self._reader_task.cancel()
            self._reader_task = None
        if self._proc:
            try:
                if self._proc.stdin:
                    self._proc.stdin.close()
            except Exception:
                pass
            if self._proc.returncode is None:
                try:
                    self._proc.terminate()
                    await asyncio.wait_for(self._proc.wait(), timeout=2.0)
                except Exception:
                    try:
                        self._proc.kill()
                    except Exception:
                        pass
            self._proc = None

    async def stop(self) -> None:
        async with self._start_lock:
            await self._stop_unlocked()


class WslAgyManager:
    """Manages the `Aether-Sandbox` WSL 2 distro, per-account Linux users, and official OAuth login."""

    def __init__(self, broadcast: BroadcastFn | None = None) -> None:
        self._broadcast = broadcast
        self.proxy_bridge = WslProxyBridge()
        self._init_lock = asyncio.Lock()
        self._init_task: asyncio.Task[None] | None = None
        self._init_state: dict[str, Any] = {
            "running": False,
            "stage": "idle",
            "pct": 0,
            "detail": "",
            "error": "",
        }
        self._status_cache: dict[str, Any] | None = None
        self._status_cache_ts: float = 0.0
        self._status_lock = asyncio.Lock()
        self._pending_logins: dict[str, dict[str, Any]] = {}

    def set_broadcast(self, broadcast: BroadcastFn) -> None:
        self._broadcast = broadcast

    def _wsl_root(self) -> Path:
        d = get_data_dir() / "wsl"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _sandbox_dir(self) -> Path:
        return self._wsl_root() / WSL_DISTRO_NAME

    def _cache_dir(self) -> Path:
        d = self._wsl_root() / "cache"
        d.mkdir(parents=True, exist_ok=True)
        return d

    async def _run_wsl(self, args: list[str], *, timeout: float = 20.0) -> tuple[int, str, str]:
        wsl = find_wsl_exe()
        if not wsl:
            return -1, "", "未找到 wsl.exe"
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        wsl_env = {**os.environ, "WSL_UTF8": "1"}
        proc = await asyncio.create_subprocess_exec(
            wsl,
            *args,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=wsl_env,
            creationflags=creationflags,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return int(proc.returncode or 0), decode_wsl_bytes(out), decode_wsl_bytes(err)
        except asyncio.TimeoutError:
            try:
                proc.kill()
            except Exception:
                pass
            return -1, "", "timeout"

    async def _emit_progress(
        self,
        *,
        running: bool,
        stage: str,
        pct: int,
        detail: str,
        error: str = "",
        sandbox_ready: bool | None = None,
        agy_version: str | None = None,
    ) -> None:
        self._init_state = {
            "running": running,
            "stage": stage,
            "pct": max(0, min(100, int(pct))),
            "detail": detail,
            "error": error,
        }
        if sandbox_ready is not None and self._status_cache is not None:
            self._status_cache["sandbox_ready"] = sandbox_ready
            if agy_version is not None:
                self._status_cache["agy_version"] = agy_version
        if self._broadcast:
            try:
                status_payload = dict(self._status_cache or {})
                status_payload["init"] = dict(self._init_state)
                if sandbox_ready is not None:
                    status_payload["sandbox_ready"] = sandbox_ready
                if agy_version is not None:
                    status_payload["agy_version"] = agy_version
                await self._broadcast({"type": "wsl_sandbox_progress", "status": status_payload})
            except Exception:
                pass

    async def get_status(self, *, force: bool = False) -> dict[str, Any]:
        now = time.time()
        if not force and self._status_cache and (now - self._status_cache_ts) < 12.0:
            res = dict(self._status_cache)
            res["init"] = dict(self._init_state)
            return res

        async with self._status_lock:
            now = time.time()
            if not force and self._status_cache and (now - self._status_cache_ts) < 12.0:
                res = dict(self._status_cache)
                res["init"] = dict(self._init_state)
                return res
            return await self._probe_status_locked(now)

    async def _probe_status_locked(self, now: float) -> dict[str, Any]:

        wsl = find_wsl_exe()
        wsl_available = False
        distro_exists = False
        sandbox_ready = False
        agy_version = ""
        wsl_hint = ""

        if not wsl:
            wsl_hint = "当前系统未检测到 wsl.exe，请先启用 Windows 子系统 (WSL 2)。"
        else:
            rc_st, out_st, err_st = await self._run_wsl(["--status"], timeout=6.0)
            rc_ls, out_ls, err_ls = await self._run_wsl(["--list", "-q"], timeout=6.0)
            combined_err = (out_st + "\n" + err_st + "\n" + err_ls).lower()
            if rc_st == 0 or rc_ls == 0 or ("wsl" in out_st.lower() and "0x8007" not in combined_err and "not installed" not in combined_err):
                wsl_available = True
            else:
                wsl_hint = "本机尚未启用 WSL 2（点击「一键启用 WSL 2」并在系统提示后重启电脑一次即可）。"

            if rc_ls == 0 and out_ls:
                names = [ln.strip() for ln in out_ls.splitlines() if ln.strip()]
                distro_exists = WSL_DISTRO_NAME in names

            if distro_exists:
                rc_chk, out_chk, _ = await self._run_wsl(
                    [
                        "-d",
                        WSL_DISTRO_NAME,
                        "-u",
                        "root",
                        "--",
                        "sh",
                        "-c",
                        "test -x /usr/local/bin/agy && test -x /usr/local/bin/aether-run-with-keyring && test -x /usr/local/bin/aether-proxy-mux && /usr/local/bin/agy --version",
                    ],
                    timeout=10.0,
                )
                if rc_chk == 0 and out_chk:
                    sandbox_ready = True
                    agy_version = out_chk.splitlines()[-1].strip()

        vhdx_path = self._sandbox_dir() / "ext4.vhdx"
        disk_mb = round(vhdx_path.stat().st_size / (1024 * 1024), 1) if vhdx_path.is_file() else 0.0

        info = {
            "wsl_exe": bool(wsl),
            "wsl_available": wsl_available,
            "distro_name": WSL_DISTRO_NAME,
            "distro_exists": distro_exists,
            "sandbox_ready": sandbox_ready,
            "agy_version": agy_version,
            "sandbox_dir": str(self._sandbox_dir()),
            "disk_mb": disk_mb,
            "proxy_detected": bool(detect_windows_proxy_host_port()),
            "hint": wsl_hint,
            "init": dict(self._init_state),
        }
        self._status_cache = dict(info)
        self._status_cache_ts = now
        return info

    def trigger_enable_wsl(self) -> dict[str, Any]:
        """Invoke Microsoft's official `wsl --install --no-distribution` via standard Windows UAC."""
        wsl = find_wsl_exe()
        if not wsl:
            raise RuntimeError("当前 Windows 版本未包含 wsl.exe，请先通过「启用或关闭 Windows 功能」或微软商店安装 WSL。")
        ret = ctypes.windll.shell32.ShellExecuteW(
            None, "runas", wsl, "--install --no-distribution", None, 1
        )
        if int(ret) <= 32:
            raise RuntimeError("管理员授权已取消或启动 WSL 安装失败，请在弹出的 UAC 窗口中点击「是」。")
        return {
            "ok": True,
            "message": "已调起 Windows 官方 WSL 2 启用程序。安装完成后若系统提示重启，请重启电脑一次，再回到星屿点击「一键初始化隔离环境」。",
        }

    async def start_init_sandbox(self) -> dict[str, Any]:
        if self._init_task and not self._init_task.done():
            return await self.get_status(force=False)
        st = await self.get_status(force=True)
        if not st["wsl_available"]:
            raise RuntimeError("本机尚未启用 WSL 2，请先点击「一键启用 WSL 2」并在完成后重启电脑。")
        self._init_task = asyncio.create_task(self._run_init_sandbox())
        return {**st, "init": dict(self._init_state)}

    async def _download_with_progress(
        self,
        url: str,
        dest: Path,
        *,
        use_proxy: bool,
        stage: str,
        pct_start: int,
        pct_end: int,
        label: str,
    ) -> None:
        tmp = dest.with_suffix(dest.suffix + ".part")
        env = _get_windows_proxy_env() if use_proxy else {}
        proxy_url = (env.get("HTTPS_PROXY") or env.get("HTTP_PROXY") or None) if use_proxy else None
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(connect=15.0, read=60.0, write=30.0, pool=15.0),
            follow_redirects=True,
            proxy=proxy_url,
            trust_env=False,
        ) as client:
            async with client.stream("GET", url) as resp:
                if resp.status_code >= 400:
                    raise RuntimeError(f"HTTP {resp.status_code}")
                total = int(resp.headers.get("content-length") or 0)
                done = 0
                last_emit = 0.0
                with open(tmp, "wb") as fh:
                    async for chunk in resp.aiter_bytes(131072):
                        if not chunk:
                            continue
                        fh.write(chunk)
                        done += len(chunk)
                        now = time.monotonic()
                        if now - last_emit >= 0.4:
                            last_emit = now
                            frac = min(1.0, done / total) if total > 0 else 0.3
                            pct = pct_start + int((pct_end - pct_start) * frac)
                            mb_done = done / (1024 * 1024)
                            mb_tot = total / (1024 * 1024) if total > 0 else 0
                            size_txt = f"{mb_done:.1f} / {mb_tot:.1f} MB" if mb_tot > 0 else f"{mb_done:.1f} MB"
                            await self._emit_progress(
                                running=True,
                                stage=stage,
                                pct=pct,
                                detail=f"{label}（{size_txt}）",
                            )
        tmp.replace(dest)

    async def _ensure_debian_rootfs(self) -> Path:
        dest = self._cache_dir() / "debian-rootfs.tar.xz"
        if dest.is_file() and dest.stat().st_size > 40 * 1024 * 1024:
            await self._emit_progress(
                running=True, stage="rootfs", pct=30, detail="复用已缓存的 Debian 12 精简镜像"
            )
            return dest

        last_err = ""
        for name, base_url, use_proxy in DEBIAN_ROOTFS_MIRRORS:
            try:
                await self._emit_progress(
                    running=True, stage="rootfs", pct=8, detail=f"正在从 {name} 获取 Debian 12 精简镜像…"
                )
                env = _get_windows_proxy_env() if use_proxy else {}
                proxy_url = (env.get("HTTPS_PROXY") or env.get("HTTP_PROXY") or None) if use_proxy else None
                async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, proxy=proxy_url, trust_env=False) as c:
                    r = await c.get(base_url)
                    if r.status_code >= 400:
                        raise RuntimeError(f"HTTP {r.status_code}")
                    builds = sorted(set(re.findall(r'href="([^"]*20\d{6}[^"]*/)"', r.text)))
                    if not builds:
                        raise RuntimeError("未找到镜像目录")
                    tar_url = f"{base_url}{builds[-1]}rootfs.tar.xz"
                await self._download_with_progress(
                    tar_url,
                    dest,
                    use_proxy=use_proxy,
                    stage="rootfs",
                    pct_start=10,
                    pct_end=32,
                    label=f"正在从 {name} 下载精简系统镜像",
                )
                if dest.is_file() and dest.stat().st_size > 30 * 1024 * 1024:
                    return dest
            except Exception as exc:
                last_err = f"{name}: {exc}"
        raise RuntimeError(f"下载精简 Debian 镜像失败：{last_err}")

    async def _ensure_linux_agy_tarball(self) -> tuple[Path, str]:
        await self._emit_progress(
            running=True, stage="agy_download", pct=60, detail="正在查询 Google 官方 Linux 版 agy 最新版本…"
        )
        env = _get_windows_proxy_env()
        proxy_url = env.get("HTTPS_PROXY") or env.get("HTTP_PROXY") or None
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, proxy=proxy_url, trust_env=False) as c:
            r = await c.get(AGY_LINUX_MANIFEST_URL)
            if r.status_code >= 400:
                raise RuntimeError(f"查询官方清单失败: HTTP {r.status_code}")
            manifest = r.json()
        ver = str(manifest.get("version") or "").strip()
        url = str(manifest.get("url") or "").strip()
        expected_sha = str(manifest.get("sha512") or "").strip().lower()
        if not url or not expected_sha:
            raise RuntimeError("官方 Linux agy 清单格式异常")

        dest = self._cache_dir() / f"agy_linux_{ver or 'latest'}.tar.gz"
        if dest.is_file():
            h = hashlib.sha512(dest.read_bytes()).hexdigest().lower()
            if h == expected_sha:
                await self._emit_progress(
                    running=True, stage="agy_download", pct=85, detail=f"已复用校验通过的官方 Linux agy v{ver}"
                )
                return dest, ver

        await self._download_with_progress(
            url,
            dest,
            use_proxy=True,
            stage="agy_download",
            pct_start=62,
            pct_end=86,
            label=f"正在下载官方 Linux agy v{ver}",
        )
        await self._emit_progress(
            running=True, stage="agy_verify", pct=87, detail="正在校验官方 SHA512 完整性…"
        )
        h = hashlib.sha512()
        with open(dest, "rb") as fh:
            for chunk in iter(lambda: fh.read(512 * 1024), b""):
                h.update(chunk)
        if h.hexdigest().lower() != expected_sha:
            dest.unlink(missing_ok=True)
            raise RuntimeError("官方 Linux agy 安装包 SHA512 校验不通过，请重试")
        return dest, ver

    async def _write_helper_scripts(self) -> None:
        helper_dir = self._cache_dir()
        kr_win = helper_dir / "aether-run-with-keyring"
        mux_win = helper_dir / "aether-proxy-mux"
        kr_win.write_text(KEYRING_WRAPPER_SCRIPT.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
        mux_win.write_text(PROXY_MUX_SCRIPT.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
        kr_wsl = win_to_wsl_path(str(kr_win))
        mux_wsl = win_to_wsl_path(str(mux_win))
        rc, _, err = await self._run_wsl(
            [
                "-d",
                WSL_DISTRO_NAME,
                "-u",
                "root",
                "--",
                "bash",
                "-c",
                f'cp "{kr_wsl}" /usr/local/bin/aether-run-with-keyring && '
                f'cp "{mux_wsl}" /usr/local/bin/aether-proxy-mux && '
                f'chmod 755 /usr/local/bin/aether-run-with-keyring /usr/local/bin/aether-proxy-mux',
            ],
            timeout=15.0,
        )
        if rc != 0:
            raise RuntimeError(f"写入沙盒辅助脚本失败：{err}")

    async def _run_init_sandbox(self) -> None:
        async with self._init_lock:
            try:
                await self._emit_progress(
                    running=True, stage="prepare", pct=4, detail="正在检查 WSL 2 隔离沙盒状态…"
                )
                rc_ls, out_ls, _ = await self._run_wsl(["--list", "-q"], timeout=8.0)
                names = [ln.strip() for ln in out_ls.splitlines() if ln.strip()] if rc_ls == 0 else []

                if WSL_DISTRO_NAME not in names:
                    rootfs = await self._ensure_debian_rootfs()
                    sdir = self._sandbox_dir()
                    sdir.mkdir(parents=True, exist_ok=True)
                    disk_note = "（不占 C 盘）" if not str(sdir).upper().startswith("C:") else "（位于星屿数据目录）"
                    await self._emit_progress(
                        running=True,
                        stage="import",
                        pct=34,
                        detail=f"正在导入精简沙盒到 {sdir}{disk_note}…",
                    )
                    rc_imp, out_imp, err_imp = await self._run_wsl(
                        ["--import", WSL_DISTRO_NAME, str(sdir), str(rootfs), "--version", "2"],
                        timeout=120.0,
                    )
                    if rc_imp != 0:
                        raise RuntimeError(f"导入 WSL 沙盒失败：{err_imp or out_imp}")

                await self._emit_progress(
                    running=True,
                    stage="apt",
                    pct=44,
                    detail="正在沙盒内安装独立密钥环组件（gnome-keyring / dbus / python3）…",
                )
                apt_script = self._cache_dir() / "install_deps.sh"
                apt_script.write_text(
                    (
                        "#!/usr/bin/env bash\n"
                        "set -euo pipefail\n"
                        "if command -v gnome-keyring-daemon >/dev/null 2>&1 && command -v python3 >/dev/null 2>&1 && command -v dbus-run-session >/dev/null 2>&1; then\n"
                        "  echo DEPS_ALREADY_OK\n"
                        "  exit 0\n"
                        "fi\n"
                        "if [ -f /etc/apt/sources.list.d/debian.sources ]; then\n"
                        "  sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g; s|security.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources\n"
                        "elif [ -f /etc/apt/sources.list ]; then\n"
                        "  sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g; s|security.debian.org|mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list\n"
                        "fi\n"
                        "DEBIAN_FRONTEND=noninteractive apt-get update -qq\n"
                        "DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends "
                        "ca-certificates gnome-keyring libsecret-tools dbus-x11 python3\n"
                        "apt-get clean\n"
                        "rm -rf /var/lib/apt/lists/*\n"
                        "echo DEPS_INSTALLED_OK\n"
                    ),
                    encoding="utf-8",
                    newline="\n",
                )
                rc_apt, _, err_apt = await self._run_wsl(
                    ["-d", WSL_DISTRO_NAME, "-u", "root", "--", "bash", win_to_wsl_path(str(apt_script))],
                    timeout=180.0,
                )
                if rc_apt != 0:
                    raise RuntimeError(f"安装密钥环组件失败：{err_apt}")

                # Check if official Linux agy is already installed
                rc_has_agy, cur_ver, _ = await self._run_wsl(
                    ["-d", WSL_DISTRO_NAME, "-u", "root", "--", "sh", "-c", "test -x /usr/local/bin/agy && /usr/local/bin/agy --version"],
                    timeout=10.0,
                )
                if rc_has_agy != 0 or not cur_ver:
                    agy_tar, ver = await self._ensure_linux_agy_tarball()
                    await self._emit_progress(
                        running=True, stage="agy_extract", pct=89, detail=f"正在解压安装官方 Linux agy v{ver}…"
                    )
                    tar_wsl = win_to_wsl_path(str(agy_tar))
                    rc_ex, _, err_ex = await self._run_wsl(
                        [
                            "-d",
                            WSL_DISTRO_NAME,
                            "-u",
                            "root",
                            "--",
                            "bash",
                            "-c",
                            f'tar -xzf "{tar_wsl}" -C /tmp antigravity && mv /tmp/antigravity /usr/local/bin/agy && chmod 755 /usr/local/bin/agy',
                        ],
                        timeout=40.0,
                    )
                    if rc_ex != 0:
                        raise RuntimeError(f"解压安装 Linux agy 失败：{err_ex}")
                else:
                    ver = cur_ver.splitlines()[-1].strip()

                await self._emit_progress(
                    running=True, stage="scripts", pct=94, detail="正在配置独立密钥环与免防火墙代理桥…"
                )
                await self._write_helper_scripts()

                rc_v, out_v, err_v = await self._run_wsl(
                    ["-d", WSL_DISTRO_NAME, "-u", "root", "--", "/usr/local/bin/agy", "--version"],
                    timeout=10.0,
                )
                if rc_v != 0:
                    raise RuntimeError(f"验证 Linux agy 运行失败：{err_v}")
                final_ver = out_v.splitlines()[-1].strip() or ver

                # Clean up cached installer tarballs only? Keep small scripts, remove large cache tarballs to save disk!
                for stale in (self._cache_dir() / "debian-rootfs.tar.xz",):
                    stale.unlink(missing_ok=True)
                for p in self._cache_dir().glob("agy_linux_*.tar.gz"):
                    p.unlink(missing_ok=True)

                self._status_cache_ts = 0.0
                await self.get_status(force=True)
                await self._emit_progress(
                    running=False,
                    stage="ready",
                    pct=100,
                    detail=f"WSL 2 独立隔离环境已就绪（官方 Linux agy v{final_ver}）",
                    sandbox_ready=True,
                    agy_version=final_ver,
                )
            except Exception as exc:
                await self._emit_progress(
                    running=False,
                    stage="error",
                    pct=0,
                    detail=f"初始化失败：{exc}",
                    error=str(exc),
                )

    async def ensure_user(self, profile_id: str) -> str:
        user = sanitize_wsl_user(profile_id)
        rc, _, err = await self._run_wsl(
            [
                "-d",
                WSL_DISTRO_NAME,
                "-u",
                "root",
                "--",
                "bash",
                "-c",
                f'id "{user}" >/dev/null 2>&1 || useradd -m -s /bin/bash "{user}"',
            ],
            timeout=15.0,
        )
        if rc != 0:
            raise RuntimeError(f"创建 WSL 隔离用户 {user} 失败：{err}")
        return user

    async def delete_user(self, wsl_user: str) -> None:
        user = (wsl_user or "").strip()
        if not user or not user.startswith("aether_"):
            return
        st = await self.get_status(force=False)
        if not st.get("distro_exists"):
            return
        await self._run_wsl(
            [
                "-d",
                WSL_DISTRO_NAME,
                "-u",
                "root",
                "--",
                "bash",
                "-c",
                f'pkill -u "{user}" 2>/dev/null || true; sleep 0.2; userdel -r "{user}" 2>/dev/null || true',
            ],
            timeout=15.0,
        )

    async def ensure_proxy_env(self) -> dict[str, str]:
        """If Windows has a local HTTP/HTTPS proxy (e.g. Clash 127.0.0.1:7890), ensure our
        persistent multiplexed stdio proxy bridge is running and return the WSL proxy env vars."""
        if not detect_windows_proxy_host_port():
            return {}
        ok = await self.proxy_bridge.ensure_running()
        if not ok:
            detail = self.proxy_bridge.last_error or "WSL 2 沙盒暂未响应"
            raise RuntimeError(f"WSL 2 代理桥启动失败：{detail}")
        url = f"http://127.0.0.1:{WSL_PROXY_PORT}"
        return {
            "HTTP_PROXY": url,
            "HTTPS_PROXY": url,
            "http_proxy": url,
            "https_proxy": url,
            "NO_PROXY": "localhost,127.0.0.1",
        }

    async def build_agy_cmd(self, wsl_user: str, agy_args: list[str]) -> list[str]:
        wsl = find_wsl_exe()
        if not wsl:
            raise RuntimeError("未找到 wsl.exe")
        proxy_env = await self.ensure_proxy_env()
        env_args = [f"{k}={v}" for k, v in proxy_env.items()]
        cmd = [wsl, "-d", WSL_DISTRO_NAME, "-u", wsl_user, "--"]
        if env_args:
            cmd.extend(["env", *env_args])
        cmd.extend(["/usr/local/bin/aether-run-with-keyring", "/usr/local/bin/agy", *agy_args])
        return cmd

    async def run_agy_cli(self, wsl_user: str, agy_args: list[str], *, timeout: float = 15.0) -> tuple[int, str, str]:
        cmd = await self.build_agy_cmd(wsl_user, agy_args)
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        wsl_env = {**os.environ, "WSL_UTF8": "1"}
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=wsl_env,
            creationflags=creationflags,
        )
        try:
            out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return (
                int(proc.returncode or 0),
                out.decode("utf-8", errors="replace").strip(),
                decode_wsl_bytes(err),
            )
        except asyncio.TimeoutError:
            try:
                proc.kill()
            except Exception:
                pass
            return -1, "", "timeout"

    async def start_oauth_login(self, profile_id: str) -> dict[str, Any]:
        """Launch official `agy login --no-browser` inside this slot's isolated WSL Linux user,
        capture the Google OAuth URL, open it in the Windows browser, and keep stdin ready."""
        st = await self.get_status(force=True)
        if not st.get("sandbox_ready"):
            raise RuntimeError("WSL 2 隔离环境尚未初始化，请先点击上方的「一键初始化隔离环境」。")

        await self.cancel_oauth_login(profile_id)
        wsl_user = await self.ensure_user(profile_id)
        cmd = await self.build_agy_cmd(wsl_user, ["login", "--no-browser"])
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        wsl_env = {**os.environ, "WSL_UTF8": "1"}
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env=wsl_env,
            creationflags=creationflags,
        )

        auth_url = ""
        lines: list[str] = []
        deadline = time.monotonic() + 20.0
        assert proc.stdout is not None
        while time.monotonic() < deadline:
            if proc.returncode is not None:
                break
            try:
                raw = await asyncio.wait_for(proc.stdout.readline(), timeout=1.5)
            except asyncio.TimeoutError:
                continue
            if not raw:
                break
            txt = raw.decode("utf-8", errors="replace").strip()
            if txt:
                lines.append(txt)
            m = OAUTH_URL_RE.search(txt)
            if m:
                auth_url = m.group(0).strip()
                break

        if not auth_url:
            try:
                proc.kill()
            except Exception:
                pass
            tail = " ".join(lines[-5:]) if lines else "未能获取官方登录链接"
            raise RuntimeError(f"启动 WSL 独立 Google 登录失败：{tail}")

        self._pending_logins[profile_id] = {
            "proc": proc,
            "wsl_user": wsl_user,
            "auth_url": auth_url,
            "started_at": time.time(),
        }

        # Open official Google OAuth page directly in the user's Windows browser
        try:
            os.startfile(auth_url)  # type: ignore[attr-defined]
        except Exception:
            pass

        return {
            "ok": True,
            "mode": "wsl_oauth",
            "profile_id": profile_id,
            "wsl_user": wsl_user,
            "auth_url": auth_url,
            "message": "已在浏览器打开官方 Google 授权页；授权后请复制回调页面显示的授权码（或完整回调 URL）粘贴到下方输入框并点击「完成登录」。",
        }

    async def submit_oauth_code(self, profile_id: str, code: str) -> dict[str, Any]:
        entry = self._pending_logins.get(profile_id)
        if not entry:
            raise RuntimeError("当前没有进行中的 WSL 登录会话，请重新点击「独立登录 (WSL2)」。")
        proc: asyncio.subprocess.Process = entry["proc"]
        wsl_user: str = entry["wsl_user"]
        clean_code = (code or "").strip()
        if not clean_code:
            raise RuntimeError("请粘贴授权码或回调链接")
        if proc.returncode is not None or not proc.stdin:
            self._pending_logins.pop(profile_id, None)
            raise RuntimeError("登录会话已过期，请重新点击「独立登录 (WSL2)」。")

        try:
            proc.stdin.write((clean_code + "\n").encode("utf-8"))
            await proc.stdin.drain()
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=40.0)
            txt = out.decode("utf-8", errors="replace").strip()
            rc = int(proc.returncode or 0)
            self._pending_logins.pop(profile_id, None)
            if rc != 0:
                raise RuntimeError(txt or f"登录校验失败 (code={rc})")
            return {"ok": True, "wsl_user": wsl_user, "output": txt}
        except asyncio.TimeoutError:
            await self.cancel_oauth_login(profile_id)
            raise RuntimeError("等待 Google OAuth 校验超时，请检查代理连通性后重试。")

    def reopen_oauth_url(self, profile_id: str) -> dict[str, Any]:
        entry = self._pending_logins.get(profile_id)
        if not entry or not entry.get("auth_url"):
            raise RuntimeError("当前没有进行中的 WSL 登录会话，请重新点击「独立登录 (WSL2)」。")
        os.startfile(entry["auth_url"])  # type: ignore[attr-defined]
        return {"ok": True, "auth_url": entry["auth_url"]}

    async def cancel_oauth_login(self, profile_id: str) -> None:
        entry = self._pending_logins.pop(profile_id, None)
        if not entry:
            return
        proc: asyncio.subprocess.Process = entry["proc"]
        if proc.returncode is None:
            try:
                proc.terminate()
                await asyncio.wait_for(proc.wait(), timeout=2.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass

    async def shutdown(self) -> None:
        for pid in list(self._pending_logins.keys()):
            await self.cancel_oauth_login(pid)
        await self.proxy_bridge.stop()
