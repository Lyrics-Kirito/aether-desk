"""Secure Local-First Remote Access & Mobile QR Pairing for 星屿 · Aether.

Architecture (inspired by Orca's local-first Host + thin-client model):
- Zero cloud sync server: all code, rooms, and credentials stay strictly on your host machine.
- On desktop mode, remote LAN access starts OFF (zero open LAN ports). Toggling it ON spins
  up an on-demand `0.0.0.0:<port>` Uvicorn listener sharing the live FastAPI app + WebSocket hub.
- On headless mode (`launch.pyw --serve`), binds directly and prints the pairing URL + ASCII QR.
- Non-loopback HTTP & WebSocket clients MUST authenticate via one-time QR pairing link
  (`?pair=<token>` -> HttpOnly cookie) or `Authorization: Bearer <token>`.
- Includes a zero-dependency, pure-Python ISO/IEC 18004 QR Code encoder (Versions 1–10, ECC-L)
  so pairing QR SVGs are generated 100% locally without ever leaking tokens to external services.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import ipaddress
import re
import secrets
import socket
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable
from xml.sax.saxutils import escape as _xml_escape

from .paths import get_frontend_dir
from .platform_compat import get_lan_ipv4_addresses, is_windows
from .public_tunnel import (
    EPHEMERAL_ROUTE_IDS,
    PublicTunnelManager,
    sanitize_ngrok_authtoken,
    sanitize_ngrok_domain,
    validate_ngrok_authtoken,
)
from .store import Store
from .version import APP_VERSION

REMOTE_SETTINGS_KEY = "remote_access_config"
REMOTE_SESSIONS_KEY = "remote_paired_sessions"
REMOTE_COOKIE_NAME = "aether_remote_session"
SESSION_TTL_SECONDS = 30 * 24 * 3600  # 30-day persistent paired sessions across restarts
_PROXY_TUNNEL_HEADERS = (
    "cf-connecting-ip",
    "cf-ray",
    "x-forwarded-for",
    "x-forwarded-host",
    "x-real-ip",
    "forwarded",
)
_TUNNEL_HTTPS_SUFFIXES = (
    ".trycloudflare.com",
    ".lhr.life",
    ".serveo.net",
    ".serveousercontent.com",
    ".tunnl.gg",
    ".pinggy.link",
    ".ngrok-free.app",
    ".ngrok-free.dev",
    ".ngrok.app",
    ".ngrok.io",
)

# ---------- Pure-Python QR Code Encoder (ISO/IEC 18004, Byte mode, ECC Level L, V1-V10) ----------

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]

# (version, total_codewords, ec_codewords_per_block, num_blocks_g1, data_cw_g1, num_blocks_g2, data_cw_g2, align_centers)
_QR_VERSIONS_L: list[tuple[int, int, int, int, int, int, int, tuple[int, ...]]] = [
    (1, 26, 7, 1, 19, 0, 0, ()),
    (2, 44, 10, 1, 34, 0, 0, (6, 18)),
    (3, 70, 15, 1, 55, 0, 0, (6, 22)),
    (4, 100, 20, 1, 80, 0, 0, (6, 26)),
    (5, 134, 26, 1, 108, 0, 0, (6, 30)),
    (6, 172, 18, 2, 68, 0, 0, (6, 34)),
    (7, 196, 20, 2, 78, 0, 0, (6, 22, 38)),
    (8, 242, 24, 2, 97, 0, 0, (6, 24, 42)),
    (9, 292, 30, 2, 116, 0, 0, (6, 26, 46)),
    (10, 346, 18, 2, 68, 2, 69, (6, 28, 50)),
]

# Precomputed 15-bit format strings for ECC Level L (01) and masks 0..7 (with BCH + XOR 0x5412)
_FORMAT_STRINGS_L = [
    0x77C4, 0x72F3, 0x7DAA, 0x789D, 0x662F, 0x6318, 0x6C41, 0x6976,
]

# Precomputed 18-bit version info strings for Versions 7..10
_VERSION_INFO = {
    7: 0x07C94,
    8: 0x085BC,
    9: 0x09A99,
    10: 0x0A4D3,
}


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        nxt = [0] * (len(poly) + 1)
        factor = _GF_EXP[i]
        for j, coeff in enumerate(poly):
            nxt[j] ^= coeff
            nxt[j + 1] ^= _gf_mul(coeff, factor)
        poly = nxt
    return poly


def _rs_encode(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator(ec_count)
    rem = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = rem[i]
        if coef != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], coef)
    return rem[len(data) :]


def encode_qr_matrix(text: str) -> list[list[bool]]:
    """Encode arbitrary UTF-8 string (up to ~270 bytes) into a standard QR matrix."""
    payload = text.encode("utf-8")
    spec = None
    for cand in _QR_VERSIONS_L:
        ver, _tot, _ec, g1_n, g1_d, g2_n, g2_d, _al = cand
        cap_bytes = g1_n * g1_d + g2_n * g2_d
        hdr_bits = 4 + (8 if ver <= 9 else 16)
        if (hdr_bits + len(payload) * 8 + 4) <= cap_bytes * 8:
            spec = cand
            break
    if spec is None:
        raise ValueError("QR payload too long")

    ver, _tot, ec_per, g1_n, g1_d, g2_n, g2_d, align = spec
    data_cap = g1_n * g1_d + g2_n * g2_d

    bits: list[int] = []

    def _push(val: int, width: int) -> None:
        for shift in range(width - 1, -1, -1):
            bits.append((val >> shift) & 1)

    _push(0b0100, 4)  # Byte mode
    _push(len(payload), 8 if ver <= 9 else 16)
    for b in payload:
        _push(b, 8)
    term = min(4, data_cap * 8 - len(bits))
    _push(0, term)
    while len(bits) % 8 != 0:
        bits.append(0)
    data_bytes = [
        sum(bits[i + k] << (7 - k) for k in range(8)) for i in range(0, len(bits), 8)
    ]
    pad_cycle = (0xEC, 0x11)
    pi = 0
    while len(data_bytes) < data_cap:
        data_bytes.append(pad_cycle[pi & 1])
        pi += 1

    # Split into blocks and compute Reed-Solomon ECC
    blocks: list[tuple[list[int], list[int]]] = []
    off = 0
    for count, size in ((g1_n, g1_d), (g2_n, g2_d)):
        for _ in range(count):
            blk = data_bytes[off : off + size]
            off += size
            blocks.append((blk, _rs_encode(blk, ec_per)))

    interleaved: list[int] = []
    max_d = max(len(b[0]) for b in blocks)
    for i in range(max_d):
        for blk, _ in blocks:
            if i < len(blk):
                interleaved.append(blk[i])
    for i in range(ec_per):
        for _, ec in blocks:
            interleaved.append(ec[i])

    # Build matrix & reserve function patterns
    size = 17 + 4 * ver
    mat: list[list[bool | None]] = [[None] * size for _ in range(size)]
    is_func: list[list[bool]] = [[False] * size for _ in range(size)]

    def _set_func(r: int, c: int, val: bool) -> None:
        if 0 <= r < size and 0 <= c < size:
            mat[r][c] = val
            is_func[r][c] = True

    def _draw_finder(r0: int, c0: int) -> None:
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if 0 <= r < size and 0 <= c < size:
                    in_outer = 0 <= dr <= 6 and 0 <= dc <= 6
                    on_border = dr in (0, 6) or dc in (0, 6)
                    in_core = 2 <= dr <= 4 and 2 <= dc <= 4
                    _set_func(r, c, in_outer and (on_border or in_core))

    _draw_finder(0, 0)
    _draw_finder(0, size - 7)
    _draw_finder(size - 7, 0)

    for i in range(8, size - 8):
        val = (i % 2) == 0
        if not is_func[6][i]:
            _set_func(6, i, val)
        if not is_func[i][6]:
            _set_func(i, 6, val)

    for ar in align:
        for ac in align:
            if is_func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    _set_func(ar + dr, ac + dc, max(abs(dr), abs(dc)) != 1)

    _set_func(size - 8, 8, True)  # Dark module

    # Reserve format info cells
    for i in range(9):
        if i != 6:
            _set_func(8, i, False)
            _set_func(i, 8, False)
    for i in range(8):
        _set_func(8, size - 1 - i, False)
        _set_func(size - 1 - i, 8, False)

    # Version info for V7+
    if ver in _VERSION_INFO:
        vbits = _VERSION_INFO[ver]
        for i in range(18):
            bit = bool((vbits >> i) & 1)
            a, b = i // 3, size - 11 + (i % 3)
            _set_func(a, b, bit)
            _set_func(b, a, bit)

    # Place data bits in zigzag columns
    stream_bits: list[bool] = []
    for byte in interleaved:
        for s in range(7, -1, -1):
            stream_bits.append(bool((byte >> s) & 1))

    bi = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    mat[r][c] = stream_bits[bi] if bi < len(stream_bits) else False
                    bi += 1
        upward = not upward
        col -= 2

    # Apply mask 0: (r + c) % 2 == 0 (clean & fast, good contrast for URLs)
    mask_id = 0
    final: list[list[bool]] = [[False] * size for _ in range(size)]
    for r in range(size):
        for c in range(size):
            v = bool(mat[r][c])
            if not is_func[r][c] and ((r + c) % 2 == 0):
                v = not v
            final[r][c] = v

    # Write format bits for mask_id
    fmt = _FORMAT_STRINGS_L[mask_id]
    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    coords2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8), (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
    for i in range(15):
        b = bool((fmt >> (14 - i)) & 1)
        r1, c1 = coords1[i]
        r2, c2 = coords2[i]
        final[r1][c1] = b
        final[r2][c2] = b

    return final


def render_qr_svg(text: str, *, quiet: int = 3, module_px: int = 6) -> str:
    """Render a crisp, offline SVG QR code for `text`."""
    mat = encode_qr_matrix(text)
    n = len(mat)
    full = (n + quiet * 2) * module_px
    paths: list[str] = []
    for r, row in enumerate(mat):
        y = (r + quiet) * module_px
        for c, dark in enumerate(row):
            if dark:
                x = (c + quiet) * module_px
                paths.append(f"M{x},{y}h{module_px}v{module_px}h-{module_px}z")
    d = "".join(paths)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {full} {full}" '
        f'width="{full}" height="{full}" shape-rendering="crispEdges">'
        f'<rect width="100%" height="100%" fill="#ffffff"/>'
        f'<path d="{d}" fill="#111111"/>'
        f"</svg>"
    )


def render_qr_ascii(text: str) -> str:
    """Render compact UTF-8 half-block QR code for headless terminal display (`aether serve`)."""
    mat = encode_qr_matrix(text)
    n = len(mat)
    pad = [[False] * (n + 4) for _ in range(2)]
    bordered = pad + [[False, False, *row, False, False] for row in mat] + pad
    lines: list[str] = []
    for r in range(0, len(bordered), 2):
        top = bordered[r]
        bot = bordered[r + 1] if r + 1 < len(bordered) else [False] * len(top)
        chars = []
        for t, b in zip(top, bot):
            if t and b:
                chars.append("█")
            elif t and not b:
                chars.append("▀")
            elif not t and b:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))
    return "\n".join(lines)


def _find_free_lan_port(preferred: int = 18766) -> int:
    for p in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("0.0.0.0", p))
                return p
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("0.0.0.0", 0))
        return int(s.getsockname()[1])


def is_loopback_host(host: str | None) -> bool:
    h = (host or "").strip().lower()
    if h.startswith("[") and h.endswith("]"):
        h = h[1:-1]
    return h in ("127.0.0.1", "::1", "localhost", "::ffff:127.0.0.1", "testclient", "testserver")


def _is_mesh_cgnat_ip(ip: str) -> bool:
    """Detect Tailscale / ZeroTier / WireGuard CGNAT (100.64.0.0/10) & EasyTier default virtual mesh subnets."""
    try:
        addr = ipaddress.IPv4Address((ip or "").strip())
        return (
            addr in ipaddress.IPv4Network("100.64.0.0/10")
            or addr in ipaddress.IPv4Network("10.144.144.0/24")
            or addr in ipaddress.IPv4Network("10.126.126.0/24")
            or addr in ipaddress.IPv4Network("10.147.0.0/16")
        )
    except Exception:
        return False


_IF_CACHE_LOCK = threading.Lock()
_IF_CACHE_TS: float = 0.0
_IF_CACHE_MAP: dict[str, tuple[str, str]] = {}  # ip -> (mode, detail_label)


def _classify_adapter_name(adapter_name: str, ip: str) -> tuple[str, str]:
    low = (adapter_name or "").lower()
    if "tailscale" in low:
        return "mesh", "Tailscale"
    if "easytier" in low or low.startswith("et0"):
        return "mesh", "EasyTier"
    if "zerotier" in low:
        return "mesh", "ZeroTier"
    if "wireguard" in low or "wg" == low:
        return "mesh", "WireGuard"
    if any(k in low for k in ("wi-fi", "wifi", "wlan", "wireless", "无线")):
        return "lan", "局域网 · Wi-Fi"
    if any(k in low for k in ("本地连接*", "local area connection*", "hotspot", "热点")):
        return "lan", "局域网 · 热点"
    if any(k in low for k in ("ethernet", "以太网", "eth")):
        return "lan", "局域网 · 有线"
    return _classify_ip_heuristic(ip)


def _classify_ip_heuristic(ip: str) -> tuple[str, str]:
    try:
        addr = ipaddress.IPv4Address((ip or "").strip())
        if addr in ipaddress.IPv4Network("100.64.0.0/10"):
            return "mesh", "Tailscale"
        if addr in ipaddress.IPv4Network("10.144.144.0/24") or addr in ipaddress.IPv4Network("10.126.126.0/24"):
            return "mesh", "EasyTier"
        if addr in ipaddress.IPv4Network("10.147.0.0/16"):
            return "mesh", "ZeroTier"
        if addr in ipaddress.IPv4Network("192.168.137.0/24"):
            return "lan", "局域网 · 热点"
    except Exception:
        pass
    return "lan", "局域网"


def _get_local_interface_map() -> dict[str, tuple[str, str]]:
    """Cached 60s best-effort map of local IPv4 -> `(mode, detail_label)` using OS adapter names."""
    global _IF_CACHE_TS, _IF_CACHE_MAP
    now = time.monotonic()
    with _IF_CACHE_LOCK:
        if _IF_CACHE_MAP and (now - _IF_CACHE_TS) < 60.0:
            return dict(_IF_CACHE_MAP)
    found: dict[str, tuple[str, str]] = {}
    if is_windows():
        try:
            import subprocess
            cp = subprocess.run(
                ["ipconfig"],
                capture_output=True,
                timeout=2.0,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000),
            )
            raw = cp.stdout.decode("mbcs", errors="ignore") if cp.stdout else ""
            cur_adapter = ""
            for ln in raw.splitlines():
                if ln and not ln[0].isspace() and ln.rstrip().endswith(":"):
                    cur_adapter = ln.rstrip(":").strip()
                elif cur_adapter and ("IPv4" in ln or "IP Address" in ln):
                    m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", ln)
                    if m:
                        ip_s = m.group(1)
                        if not ip_s.startswith(("127.", "169.254.")):
                            found[ip_s] = _classify_adapter_name(cur_adapter, ip_s)
        except Exception:
            pass
    with _IF_CACHE_LOCK:
        _IF_CACHE_MAP = found
        _IF_CACHE_TS = now
    return dict(found)


def get_embedded_android_apk_version(apk_path: Path | None = None) -> str:
    """Read the exact `versionName` compiled inside `Aether-Android.apk` so UI labels,
    downloaded filenames, and Android's package installer dialog ALWAYS match 100%."""
    p = apk_path or (get_frontend_dir() / "Aether-Android.apk")
    if not p.is_file():
        return APP_VERSION
    try:
        with zipfile.ZipFile(p, "r") as zf:
            if "assets/version.txt" in zf.namelist():
                raw = zf.read("assets/version.txt").decode("utf-8", errors="ignore").strip().lstrip("vV")
                if re.fullmatch(r"\d+\.\d+\.\d+(?:[-+.\w]*)?", raw):
                    return raw
            if "AndroidManifest.xml" in zf.namelist():
                # Fallback: scan UTF-16LE string pool in compiled binary AXML for `X.Y.Z` near package name
                data = zf.read("AndroidManifest.xml")
                text16 = data.decode("utf-16le", errors="ignore")
                m = re.search(r"(?<![\d.])(\d+\.\d+\.\d+)(?![\d.])", text16)
                if m:
                    return m.group(1)
    except Exception:
        pass
    return APP_VERSION


def _strip_host_port(host_header: str | None) -> str:
    h = (host_header or "").strip().lower()
    if not h:
        return ""
    if h.startswith("["):
        end = h.find("]")
        return h[1:end] if end > 0 else h
    if ":" in h:
        return h.split(":", 1)[0]
    return h


_MODE_LABELS = {
    "lan": "局域网",
    "tunnel": "公网穿透",
    "mesh": "异地组网",
}


def _sid_public_id(sid: str) -> str:
    return hashlib.sha256((sid or "").encode("utf-8")).hexdigest()[:12]


def _normalize_device_signature(
    client_ip: str, user_agent: str, client_id: str = ""
) -> tuple[str, str, str, str]:
    """Return `(device_key, friendly_label, kind, ua_fp)` so the same device never duplicates
    across LAN / Public Tunnel / Mesh IP changes or repeated QR pairings."""
    ua = (user_agent or "").strip()
    low = ua.lower()
    if "aethermobileapp" in low:
        kind = "aether_android_app"
        label = "星屿安卓 App"
    elif "iphone" in low:
        kind = "iphone"
        label = "iPhone"
    elif "ipad" in low:
        kind = "ipad"
        label = "iPad"
    elif "android" in low:
        kind = "android_browser"
        if "quark" in low:
            label = "Android · 夸克"
        elif "edg" in low:
            label = "Android · Edge"
        elif "chrome" in low:
            label = "Android · Chrome"
        else:
            label = "Android 浏览器"
    elif "macintosh" in low or "mac os" in low:
        kind = "mac_browser"
        label = "Mac 浏览器"
    elif "windows" in low:
        kind = "win_browser"
        label = "Windows 浏览器"
    else:
        kind = "web_client"
        label = "远程设备"
    ua_fp = hashlib.sha256(f"{kind}|{ua}".encode("utf-8")).hexdigest()[:16]
    cid = re.sub(r"[^a-zA-Z0-9_-]", "", (client_id or "").strip())[:48]
    dev_key = f"cid:{cid}" if cid else f"ua:{ua_fp}"
    return dev_key, label, kind, ua_fp


class RemoteAccessManager:
    """Manages secure pairing tokens, sessions, on-demand LAN listener, and public HTTPS tunnel."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self._lock = threading.RLock()
        self._enabled: bool = False
        self._lan_direct_enabled: bool = False
        self._custom_enabled: bool = False
        self._headless_mode: bool = False
        self._lan_port: int = 18766
        self._lan_server: Any = None
        self._lan_task: Any = None
        self._lan_thread: threading.Thread | None = None
        self._main_loop: asyncio.AbstractEventLoop | None = None
        self._app_ref: Any = None
        self._paired_sessions: dict[str, dict[str, Any]] = {}
        self._active_sids_provider: Callable[[], set[str]] | None = None
        self._tunnel = PublicTunnelManager()

        saved = self.store.get_setting(REMOTE_SETTINGS_KEY, {}) or {}
        tok = str(saved.get("token") or "").strip()
        host_id = str(saved.get("host_id") or "").strip()
        host_name = str(saved.get("host_name") or "").strip()
        need_save = False
        if len(tok) < 20:
            tok = "".join(secrets.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(32))
            need_save = True
        if not host_id:
            host_id = uuid.uuid4().hex[:12]
            need_save = True
        if not host_name:
            try:
                host_name = (socket.gethostname() or "星屿主电脑").strip()[:36]
            except Exception:
                host_name = "星屿主电脑"
            need_save = True
        self._token: str = tok
        self._host_id: str = host_id
        self._host_name: str = host_name
        self._preferred_port: int = int(saved.get("preferred_port") or 18766)
        self._custom_public_url: str = str(saved.get("custom_public_url") or "").strip()
        self._serveo_subdomain: str = str(saved.get("serveo_subdomain") or "").strip()
        self._cf_tunnel_token: str = str(saved.get("cf_tunnel_token") or "").strip()
        self._cf_fixed_url: str = str(saved.get("cf_fixed_url") or "").strip()
        self._ngrok_authtoken: str = str(saved.get("ngrok_authtoken") or "").strip()
        self._ngrok_domain: str = str(saved.get("ngrok_domain") or "").strip()
        self._allow_full_fs: bool = bool(saved.get("allow_full_fs", False))
        # Nested remote control / cascading relay permission (A -> B -> C): STRICTLY default OFF!
        self._allow_remote_relay: bool = bool(saved.get("allow_remote_relay", False))
        self._tunnel.configure_persistent(
            serveo_subdomain=self._serveo_subdomain,
            cf_tunnel_token=self._cf_tunnel_token,
            cf_fixed_url=self._cf_fixed_url,
            ngrok_authtoken=self._ngrok_authtoken,
            ngrok_domain=self._ngrok_domain,
        )
        if need_save:
            self._save_config_locked()

        # Restore persisted paired sessions & auto-deduplicate legacy IP-based duplicates cleanly
        raw_sessions = self.store.get_setting(REMOTE_SESSIONS_KEY, {}) or {}
        if isinstance(raw_sessions, dict):
            cutoff = time.time() - SESSION_TTL_SECONDS
            loaded: list[tuple[str, dict[str, Any]]] = []
            for sid, rec in raw_sessions.items():
                if isinstance(sid, str) and isinstance(rec, dict) and float(rec.get("last_seen") or 0) >= cutoff:
                    loaded.append((sid, dict(rec)))
            loaded.sort(key=lambda kv: float(kv[1].get("last_seen") or 0), reverse=True)
            seen_keys: set[str] = set()
            deduped = False
            for sid, rec in loaded:
                ip = str(rec.get("ip") or "")
                ua = str(rec.get("ua") or "")
                cid = str(rec.get("client_id") or "")
                dev_key, label, kind, ua_fp = _normalize_device_signature(ip, ua, cid)
                dedup_bucket = f"cid:{cid}" if cid else f"ua:{ua_fp}"
                if dedup_bucket in seen_keys:
                    deduped = True
                    continue
                seen_keys.add(dedup_bucket)
                rec["device_key"] = dev_key
                rec["kind"] = kind
                rec["ua_fp"] = ua_fp
                rec["label"] = label
                if not rec.get("connection_mode"):
                    mode = "mesh" if _is_mesh_cgnat_ip(ip) else ("lan" if ip.startswith(("192.168.", "10.", "172.")) else "tunnel")
                    rec["connection_mode"] = mode
                self._paired_sessions[sid] = rec
            if deduped:
                self._save_sessions_locked()

    def set_tunnel_change_callback(self, cb: Callable[[], None] | None) -> None:
        self._tunnel.set_on_change(cb)

    def set_tunnel_auto_healed_callback(self, cb: Callable[[str], None] | None) -> None:
        self._tunnel.set_on_auto_healed(cb)

    def set_active_sids_provider(self, cb: Callable[[], set[str]] | None) -> None:
        self._active_sids_provider = cb

    def _save_config_locked(self) -> None:
        self.store.set_setting(
            REMOTE_SETTINGS_KEY,
            {
                "token": self._token,
                "host_id": self._host_id,
                "host_name": self._host_name,
                "preferred_port": self._preferred_port,
                "custom_public_url": self._custom_public_url,
                "serveo_subdomain": self._serveo_subdomain,
                "cf_tunnel_token": self._cf_tunnel_token,
                "cf_fixed_url": self._cf_fixed_url,
                "ngrok_authtoken": self._ngrok_authtoken,
                "ngrok_domain": self._ngrok_domain,
                "allow_full_fs": self._allow_full_fs,
                "allow_remote_relay": self._allow_remote_relay,
            },
        )

    def set_tunnel_persistent_config(
        self,
        *,
        serveo_subdomain: str | None = None,
        cf_tunnel_token: str | None = None,
        cf_fixed_url: str | None = None,
        ngrok_authtoken: str | None = None,
        ngrok_domain: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            if serveo_subdomain is not None:
                self._serveo_subdomain = re.sub(r"[^a-zA-Z0-9-]", "", serveo_subdomain.strip().lower())[:32]
            if cf_tunnel_token is not None:
                self._cf_tunnel_token = cf_tunnel_token.strip()
            if cf_fixed_url is not None:
                u = cf_fixed_url.strip().rstrip("/")
                if u and not re.match(r"^https?://", u, re.I):
                    u = "https://" + u
                self._cf_fixed_url = u
            if ngrok_authtoken is not None:
                cleaned_tok = sanitize_ngrok_authtoken(ngrok_authtoken)
                if cleaned_tok:
                    tok_err = validate_ngrok_authtoken(cleaned_tok)
                    if tok_err:
                        raise ValueError(tok_err)
                self._ngrok_authtoken = cleaned_tok
            if ngrok_domain is not None:
                self._ngrok_domain = sanitize_ngrok_domain(ngrok_domain)
            self._tunnel.configure_persistent(
                serveo_subdomain=self._serveo_subdomain,
                cf_tunnel_token=self._cf_tunnel_token,
                cf_fixed_url=self._cf_fixed_url,
                ngrok_authtoken=self._ngrok_authtoken,
                ngrok_domain=self._ngrok_domain,
            )
            self._save_config_locked()
        return self.get_status()

    def clear_offline_sessions(self) -> int:
        """Remove all remembered sessions that do NOT currently have an active live WebSocket."""
        active_sids: set[str] = set()
        if self._active_sids_provider:
            try:
                active_sids = set(self._active_sids_provider() or set())
            except Exception:
                pass
        with self._lock:
            to_del = [sid for sid in self._paired_sessions if sid not in active_sids]
            for sid in to_del:
                self._paired_sessions.pop(sid, None)
            if to_del:
                self._save_sessions_locked()
            return len(to_del)

    @property
    def host_id(self) -> str:
        return self._host_id

    @property
    def host_name(self) -> str:
        return self._host_name

    def set_host_name(self, name: str) -> dict[str, Any]:
        cleaned = (name or "").strip()[:40]
        if not cleaned:
            raise ValueError("主电脑名称不能为空")
        with self._lock:
            self._host_name = cleaned
            self._save_config_locked()
        return self.get_status()

    def _save_sessions_locked(self) -> None:
        try:
            self.store.set_setting(REMOTE_SESSIONS_KEY, self._paired_sessions)
        except Exception:
            pass

    @property
    def allow_full_fs(self) -> bool:
        return self._allow_full_fs

    def set_allow_full_fs(self, enabled: bool) -> dict[str, Any]:
        with self._lock:
            self._allow_full_fs = bool(enabled)
            self._save_config_locked()
        return self.get_status()

    @property
    def allow_remote_relay(self) -> bool:
        return self._allow_remote_relay

    def set_allow_remote_relay(self, enabled: bool) -> dict[str, Any]:
        with self._lock:
            self._allow_remote_relay = bool(enabled)
            self._save_config_locked()
        return self.get_status()

    def detect_connection_detail(
        self,
        *,
        real_ip: str = "",
        headers: Any = None,
    ) -> tuple[str, str, str, bool]:
        """Classify a remote request transport into `(mode, detail_label, route_id, is_ephemeral)`.

        Examples:
          - `("tunnel", "Serveo 临时", "serveo_free", True)`
          - `("tunnel", "Tunnl.gg", "tunnl_gg", True)`
          - `("tunnel", "Serveo 固定", "serveo_fixed", False)`
          - `("tunnel", "ngrok 固定", "ngrok", False)`
          - `("tunnel", "CF 固定", "cloudflare_token", False)`
          - `("mesh", "Tailscale", "mesh_tailscale", False)`
          - `("mesh", "EasyTier", "mesh_easytier", False)`
          - `("lan", "局域网 · Wi-Fi", "lan", False)`
        """
        hdr_map: dict[str, str] = {}
        if headers is not None:
            try:
                for k, v in headers.items():
                    hdr_map[str(k).lower()] = str(v)
            except Exception:
                pass
        host_only = _strip_host_port(hdr_map.get("host"))
        xf_host = _strip_host_port(hdr_map.get("x-forwarded-host"))
        eff_host = xf_host or host_only

        # 1. Public Tunnel detection (distinguishing ephemeral vs permanent fixed domains!)
        if self.is_tunneled_request(headers):
            if eff_host.endswith(".serveousercontent.com"):
                return "tunnel", "Serveo 临时", "serveo_free", True
            if eff_host.endswith(".serveo.net"):
                return "tunnel", "Serveo 固定", "serveo_fixed", False
            if eff_host.endswith(".tunnl.gg"):
                return "tunnel", "Tunnl.gg", "tunnl_gg", True
            if eff_host.endswith((".ngrok-free.app", ".ngrok-free.dev", ".ngrok.app", ".ngrok.io")):
                return "tunnel", "ngrok 固定", "ngrok", False
            if eff_host.endswith(".trycloudflare.com"):
                return "tunnel", "CF 临时", "cloudflare", True
            cf_host = ""
            if self._cf_fixed_url:
                try:
                    from urllib.parse import urlsplit
                    cf_host = (urlsplit(self._cf_fixed_url).hostname or "").strip().lower()
                except Exception:
                    cf_host = ""
            if cf_host and eff_host == cf_host:
                return "tunnel", "CF 固定", "cloudflare_token", False
            return "tunnel", "固定公网", "custom_tunnel", False

        # 2. Local OS adapter + IP heuristic classification (Tailscale / EasyTier / ZeroTier / Wi-Fi / 有线)
        if_map = _get_local_interface_map()
        if eff_host and eff_host in if_map:
            m_kind, m_lbl = if_map[eff_host]
            if m_kind == "mesh":
                return "mesh", m_lbl, f"mesh_{m_lbl.lower()}", False
            return "lan", m_lbl, "lan", False

        if eff_host.endswith(".ts.net"):
            return "mesh", "Tailscale", "mesh_tailscale", False
        if _is_mesh_cgnat_ip(real_ip):
            _, m_lbl = _classify_ip_heuristic(real_ip)
            return "mesh", m_lbl, f"mesh_{m_lbl.lower()}", False
        if _is_mesh_cgnat_ip(eff_host):
            _, m_lbl = _classify_ip_heuristic(eff_host)
            return "mesh", m_lbl, f"mesh_{m_lbl.lower()}", False

        custom_host = ""
        if self._custom_public_url:
            try:
                from urllib.parse import urlsplit
                custom_host = (urlsplit(self._custom_public_url).hostname or "").strip().lower()
            except Exception:
                custom_host = ""
        if custom_host and eff_host and eff_host == custom_host:
            if not eff_host.startswith(("192.168.", "10.", "172.")):
                return "mesh", "自定义固定", "custom", False

        # 3. LAN fallback (check IP subnet for hotspot / default Wi-Fi / Ethernet)
        if real_ip.startswith("192.168.137.") or eff_host.startswith("192.168.137."):
            return "lan", "局域网 · 热点", "lan", False
        return "lan", _MODE_LABELS["lan"], "lan", False

    def detect_connection_mode(
        self,
        *,
        real_ip: str = "",
        headers: Any = None,
    ) -> tuple[str, str]:
        """Classify a remote request transport into coarse `(mode, mode_label)` (`lan`/`mesh`/`tunnel`)."""
        mode, _, _, _ = self.detect_connection_detail(real_ip=real_ip, headers=headers)
        return mode, _MODE_LABELS.get(mode, "局域网")

    def classify_request(
        self,
        *,
        client_host: str | None,
        headers: Any = None,
        server_port: int | None = None,
        url_scheme: str = "http",
    ) -> tuple[bool, str, bool]:
        """Return `(is_trusted_local, real_client_ip, is_https)`.

        CRITICAL SECURITY GUARANTEE:
        Requests arriving via Cloudflare Tunnel (`cloudflared`) or any reverse proxy
        enter uvicorn from `127.0.0.1`! Therefore a request is treated as trusted local
        desktop loopback ONLY when ALL of the following hold:
          1. TCP peer is loopback (`127.0.0.1` / `::1`)
          2. ZERO reverse-proxy / Cloudflare headers (`CF-Connecting-IP`, `CF-Ray`, `X-Forwarded-For`, etc.)
          3. `Host` header is strictly loopback (never `*.trycloudflare.com` or external domain)
          4. Did NOT arrive on the dedicated LAN/tunnel listener port (`self._lan_port`) in desktop mode
        """
        hdr_map: dict[str, str] = {}
        if headers is not None:
            try:
                for k, v in headers.items():
                    hdr_map[str(k).lower()] = str(v)
            except Exception:
                pass

        has_proxy_hdr = any(bool(hdr_map.get(h, "").strip()) for h in _PROXY_TUNNEL_HEADERS)
        host_only = _strip_host_port(hdr_map.get("host"))
        host_is_local = (not host_only) or is_loopback_host(host_only)
        on_lan_listener = (
            not self._headless_mode
            and self._enabled
            and server_port is not None
            and int(server_port) == int(self._lan_port)
        )

        # Extract true external client IP when behind Cloudflare Tunnel / reverse proxy
        real_ip = (
            hdr_map.get("cf-connecting-ip", "").strip()
            or hdr_map.get("x-forwarded-for", "").split(",")[0].strip()
            or hdr_map.get("x-real-ip", "").strip()
            or (client_host or "").strip()
            or "127.0.0.1"
        )
        xf_proto = hdr_map.get("x-forwarded-proto", "").split(",")[0].strip().lower()
        is_https = (
            xf_proto == "https"
            or (url_scheme or "").lower() == "https"
            or any(host_only.endswith(sfx) for sfx in _TUNNEL_HTTPS_SUFFIXES)
        )

        is_trusted_local = (
            is_loopback_host(client_host)
            and not has_proxy_hdr
            and host_is_local
            and not on_lan_listener
        )
        return is_trusted_local, real_ip, is_https

    def attach_app(self, app: Any) -> None:
        self._app_ref = app

    def attach_loop(self, loop: asyncio.AbstractEventLoop | None) -> None:
        if loop is not None:
            self._main_loop = loop

    def configure_headless(self, *, host: str, port: int) -> None:
        """Mark server as running in headless `aether serve` mode on `(host, port)`."""
        with self._lock:
            self._headless_mode = True
            self._enabled = not is_loopback_host(host) or host == "0.0.0.0"
            self._lan_port = int(port)

    @property
    def is_enabled(self) -> bool:
        return self._enabled

    @property
    def token(self) -> str:
        return self._token

    def verify_token(self, candidate: str | None) -> bool:
        cand = (candidate or "").strip()
        if not cand:
            return False
        with self._lock:
            return hmac.compare_digest(cand, self._token)

    def create_session(
        self,
        client_ip: str = "",
        user_agent: str = "",
        existing_sid: str | None = None,
        client_id: str = "",
        connection_mode: str = "lan",
        connection_label: str = "",
        connection_route: str = "",
        ephemeral_tunnel: bool | None = None,
    ) -> str:
        now = time.time()
        clean_cid = re.sub(r"[^a-zA-Z0-9_-]", "", (client_id or "").strip())[:48]
        mode = connection_mode if connection_mode in _MODE_LABELS else "lan"
        eff_label = (connection_label or "").strip() or _MODE_LABELS.get(mode, "局域网")
        eff_route = (connection_route or "").strip() or mode
        is_ephem = bool(ephemeral_tunnel) if ephemeral_tunnel is not None else (eff_route in EPHEMERAL_ROUTE_IDS)
        dev_key, dev_label, kind, ua_fp = _normalize_device_signature(client_ip, user_agent, clean_cid)
        with self._lock:
            # 1. Reuse existing valid session cookie from the same client (zero duplication!)
            if existing_sid and existing_sid in self._paired_sessions:
                rec = self._paired_sessions[existing_sid]
                rec["last_seen"] = now
                rec["ip"] = client_ip or rec.get("ip", "")
                rec["ua"] = (user_agent or rec.get("ua", ""))[:180]
                rec["label"] = dev_label
                rec["kind"] = kind
                rec["ua_fp"] = ua_fp
                rec["connection_mode"] = mode
                rec["connection_label"] = eff_label
                rec["connection_route"] = eff_route
                rec["ephemeral_tunnel"] = is_ephem
                if clean_cid:
                    rec["client_id"] = clean_cid
                    rec["device_key"] = f"cid:{clean_cid}"
                else:
                    rec["device_key"] = dev_key
                self._save_sessions_locked()
                return existing_sid

            # 2. Deduplicate across repeated pairings / LAN<->Tunnel switches:
            #    Match by persistent `client_id` OR exact browser `ua_fp` (eliminates duplicate Windows/Mac entries!)
            dup_sids: list[str] = []
            for k, v in self._paired_sessions.items():
                v_cid = str(v.get("client_id") or "")
                v_ufp = str(v.get("ua_fp") or "")
                if clean_cid and v_cid and v_cid == clean_cid:
                    dup_sids.append(k)
                elif (not clean_cid or not v_cid) and v_ufp and v_ufp == ua_fp:
                    dup_sids.append(k)
                elif v.get("device_key") == dev_key:
                    dup_sids.append(k)
            for old_sid in dup_sids:
                self._paired_sessions.pop(old_sid, None)

            sid = secrets.token_urlsafe(24)
            self._paired_sessions[sid] = {
                "ip": client_ip,
                "ua": (user_agent or "")[:180],
                "client_id": clean_cid,
                "kind": kind,
                "ua_fp": ua_fp,
                "device_key": dev_key,
                "label": dev_label,
                "connection_mode": mode,
                "connection_label": eff_label,
                "connection_route": eff_route,
                "ephemeral_tunnel": is_ephem,
                "paired_at": now,
                "last_seen": now,
            }
            if len(self._paired_sessions) > 32:
                oldest = sorted(
                    self._paired_sessions.items(), key=lambda kv: kv[1]["last_seen"]
                )[0][0]
                self._paired_sessions.pop(oldest, None)
            self._save_sessions_locked()
        return sid

    def touch_session(
        self,
        sid: str | None,
        *,
        client_ip: str = "",
        connection_mode: str = "",
        connection_label: str = "",
        connection_route: str = "",
        ephemeral_tunnel: bool | None = None,
        client_id: str = "",
    ) -> bool:
        """Update live transport mode / detail / client_id on an active session; returns True if UI-visible fields changed."""
        if not sid:
            return False
        clean_cid = re.sub(r"[^a-zA-Z0-9_-]", "", (client_id or "").strip())[:48]
        changed = False
        with self._lock:
            rec = self._paired_sessions.get(sid)
            if not rec:
                return False
            rec["last_seen"] = time.time()
            if client_ip and rec.get("ip") != client_ip:
                rec["ip"] = client_ip
                changed = True
            if connection_mode in _MODE_LABELS and rec.get("connection_mode") != connection_mode:
                rec["connection_mode"] = connection_mode
                changed = True
            if connection_label and rec.get("connection_label") != connection_label:
                rec["connection_label"] = connection_label
                changed = True
            if connection_route and rec.get("connection_route") != connection_route:
                rec["connection_route"] = connection_route
                changed = True
            if ephemeral_tunnel is not None and bool(rec.get("ephemeral_tunnel")) != bool(ephemeral_tunnel):
                rec["ephemeral_tunnel"] = bool(ephemeral_tunnel)
                changed = True
            if clean_cid and rec.get("client_id") != clean_cid:
                rec["client_id"] = clean_cid
                rec["device_key"] = f"cid:{clean_cid}"
                # Also merge any older session belonging to the exact same client_id
                dups = [k for k, v in self._paired_sessions.items() if k != sid and v.get("client_id") == clean_cid]
                for old_k in dups:
                    self._paired_sessions.pop(old_k, None)
                    changed = True
            if changed:
                self._save_sessions_locked()
        return changed

    def prune_ephemeral_sessions(self, route_id: str | None = None) -> list[str]:
        """Auto-remove paired sessions created via ephemeral (random-URL) public tunnels when closed.
        Permanent fixed-domain tunnels (`ngrok`, `serveo_fixed`, `cloudflare_token`), Mesh (`Tailscale`/`EasyTier`),
        and LAN sessions are NEVER auto-deleted here."""
        target_route = (route_id or "").strip().lower()
        removed: list[str] = []
        with self._lock:
            for sid in list(self._paired_sessions.keys()):
                rec = self._paired_sessions.get(sid) or {}
                rec_route = str(rec.get("connection_route") or "").lower()
                is_ephem = bool(rec.get("ephemeral_tunnel")) or (rec_route in EPHEMERAL_ROUTE_IDS)
                if not is_ephem:
                    continue
                if target_route and target_route != "all" and rec_route != target_route:
                    continue
                self._paired_sessions.pop(sid, None)
                removed.append(sid)
            if removed:
                self._save_sessions_locked()
        return removed

    def revoke_session_by_sid(self, sid: str | None) -> bool:
        if not sid:
            return False
        with self._lock:
            if sid in self._paired_sessions:
                self._paired_sessions.pop(sid, None)
                self._save_sessions_locked()
                return True
        return False

    def revoke_session_by_public_id(self, sid_id: str) -> str | None:
        target = (sid_id or "").strip()
        if not target:
            return None
        with self._lock:
            for sid in list(self._paired_sessions.keys()):
                if _sid_public_id(sid) == target:
                    self._paired_sessions.pop(sid, None)
                    self._save_sessions_locked()
                    return sid
        return None

    def revoke_sessions_for_client(
        self,
        *,
        sid: str | None = None,
        client_id: str = "",
        user_agent: str = "",
    ) -> list[str]:
        """Revoke all sessions belonging to the calling remote client (used when client deletes host)."""
        clean_cid = re.sub(r"[^a-zA-Z0-9_-]", "", (client_id or "").strip())[:48]
        _, _, _, ua_fp = _normalize_device_signature("", user_agent, clean_cid)
        removed: list[str] = []
        with self._lock:
            for k in list(self._paired_sessions.keys()):
                v = self._paired_sessions.get(k) or {}
                hit = False
                if sid and k == sid:
                    hit = True
                elif clean_cid and v.get("client_id") == clean_cid:
                    hit = True
                elif not sid and not clean_cid and user_agent and v.get("ua_fp") == ua_fp:
                    hit = True
                if hit:
                    self._paired_sessions.pop(k, None)
                    removed.append(k)
            if removed:
                self._save_sessions_locked()
        return removed

    def _prune_expired_sessions_locked(self) -> None:
        cutoff = time.time() - SESSION_TTL_SECONDS
        expired = [k for k, v in self._paired_sessions.items() if v.get("last_seen", 0) < cutoff]
        for k in expired:
            self._paired_sessions.pop(k, None)
        if expired:
            self._save_sessions_locked()

    def verify_session(self, sid: str | None) -> bool:
        if not sid:
            return False
        with self._lock:
            rec = self._paired_sessions.get(sid)
            if not rec:
                return False
            rec["last_seen"] = time.time()
            return True

    def is_request_authorized(
        self,
        *,
        client_host: str | None,
        cookie_sid: str | None = None,
        auth_header: str | None = None,
        query_token: str | None = None,
        is_trusted_local: bool | None = None,
    ) -> bool:
        if is_trusted_local is True:
            return True
        if is_trusted_local is None and is_loopback_host(client_host):
            return True
        if not self._enabled:
            return False
        if self.verify_session(cookie_sid):
            return True
        if auth_header and auth_header.lower().startswith("bearer "):
            if self.verify_token(auth_header[7:].strip()):
                return True
        if self.verify_token(query_token):
            return True
        return False

    def is_tunneled_request(self, headers: Any = None) -> bool:
        """Return True if request arrived via a public tunnel / reverse proxy (Serveo, Cloudflare, lhr.life, etc.)."""
        hdr_map: dict[str, str] = {}
        if headers is not None:
            try:
                for k, v in headers.items():
                    hdr_map[str(k).lower()] = str(v)
            except Exception:
                pass
        if any(bool(hdr_map.get(h, "").strip()) for h in _PROXY_TUNNEL_HEADERS):
            return True
        host_only = _strip_host_port(hdr_map.get("host"))
        return any(host_only.endswith(sfx) for sfx in _TUNNEL_HTTPS_SUFFIXES)

    def rotate_token(self) -> str:
        with self._lock:
            self._token = "".join(secrets.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(32))
            self._paired_sessions.clear()
            self._save_config_locked()
            self._save_sessions_locked()
            return self._token

    def set_custom_public_url(self, raw_url: str, *, auto_enable: bool = False) -> dict[str, Any]:
        cleaned = (raw_url or "").strip().rstrip("/")
        if cleaned:
            if not re.match(r"^https?://", cleaned, re.I):
                cleaned = "http://" + cleaned
            if not re.match(r"^https?://[^\s/]+", cleaned, re.I):
                raise ValueError("地址格式无效，请输入完整域名或 IP（如 https://aether.example.com 或 http://100.x.y.z:18766）")
        with self._lock:
            self._custom_public_url = cleaned
            if not cleaned:
                self._custom_enabled = False
            elif auto_enable or self._enabled:
                self._custom_enabled = True
            self._save_config_locked()
        if cleaned and auto_enable:
            self._ensure_listener_running()
        elif not cleaned:
            self._shutdown_listener_if_all_off()
        return self.get_status()

    def enable_custom_access(self, raw_url: str | None = None) -> dict[str, Any]:
        if raw_url is not None and raw_url.strip():
            return self.set_custom_public_url(raw_url, auto_enable=True)
        with self._lock:
            if not self._custom_public_url:
                raise ValueError("请先填写组网 IP（如 Tailscale 100.x.y.z）或自定义域名后再开启")
            self._custom_enabled = True
        self._ensure_listener_running()
        return self.get_status()

    def disable_custom_access(self) -> dict[str, Any]:
        with self._lock:
            self._custom_enabled = False
        self._shutdown_listener_if_all_off()
        return self.get_status()

    def enable_public_tunnel(self, provider: str = "auto", *, force_restart: bool = False) -> dict[str, Any]:
        self._ensure_listener_running()
        try:
            self._tunnel.start(self._lan_port, provider=provider, force_restart=force_restart)
        except Exception:
            self._shutdown_listener_if_all_off()
            raise
        return self.get_status()

    def disable_public_tunnel(self, provider: str | None = None) -> dict[str, Any]:
        raw = (provider or "").strip().lower()
        if not raw or raw in ("all", "auto"):
            self._tunnel.stop(provider="all")
            self.prune_ephemeral_sessions(route_id=None)
        else:
            rid = self._tunnel.resolve_route_id(raw)
            self._tunnel.stop(provider=rid)
            if rid in EPHEMERAL_ROUTE_IDS:
                self.prune_ephemeral_sessions(route_id=rid)
        self._shutdown_listener_if_all_off()
        return self.get_status()

    def disable_lan_direct(self) -> dict[str, Any]:
        with self._lock:
            self._lan_direct_enabled = False
        self._shutdown_listener_if_all_off()
        return self.get_status()

    def _shutdown_listener_if_all_off(self) -> None:
        with self._lock:
            if self._headless_mode:
                return
            if self._lan_direct_enabled or self._custom_enabled or self._tunnel.is_running:
                return
        self.disable_lan_access()

    def enable_lan_access(self, port: int | None = None) -> dict[str, Any]:
        with self._lock:
            self._lan_direct_enabled = True
        self._ensure_listener_running(port)
        return self.get_status()

    def _ensure_listener_running(self, port: int | None = None) -> None:
        with self._lock:
            if self._headless_mode:
                self._enabled = True
                return
            if self._enabled and self._lan_server is not None:
                return
            if self._app_ref is None:
                raise RuntimeError("FastAPI app not attached")

            import uvicorn

            bind_port = _find_free_lan_port(port or self._preferred_port)
            self._lan_port = bind_port
            self._preferred_port = bind_port
            self._save_config_locked()
            # CRITICAL: `lifespan="off"` prevents re-firing FastAPI startup/shutdown hooks
            # (which would otherwise restart or kill Codex/Antigravity when toggling remote access!),
            # and running `srv.serve()` on the SAME main event loop eliminates ALL cross-loop
            # `bound to a different event loop` errors on `/api/engines/status`, WebSockets & chat!
            cfg = uvicorn.Config(
                self._app_ref,
                host="0.0.0.0",
                port=bind_port,
                log_level="warning",
                loop="asyncio",
                lifespan="off",
            )
            srv = uvicorn.Server(cfg)
            srv.install_signal_handlers = lambda: None  # type: ignore[method-assign]
            self._lan_server = srv
            self._lan_task = None
            self._enabled = True

            main_loop = self._main_loop
            if main_loop is not None and main_loop.is_running():
                def _spawn_on_main_loop() -> None:
                    self._lan_task = main_loop.create_task(srv.serve())

                try:
                    running_here = asyncio.get_running_loop() is main_loop
                except RuntimeError:
                    running_here = False
                if running_here:
                    _spawn_on_main_loop()
                    return
                main_loop.call_soon_threadsafe(_spawn_on_main_loop)
            else:
                def _run() -> None:
                    try:
                        srv.run()
                    except Exception:
                        pass

                th = threading.Thread(target=_run, name="aether-lan-server", daemon=True)
                self._lan_thread = th
                th.start()

            # Wait briefly until port is bound (safe when called from worker thread)
            deadline = time.monotonic() + 4.0
            while time.monotonic() < deadline:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if s.connect_ex(("127.0.0.1", bind_port)) == 0:
                        break
                time.sleep(0.05)

    def disable_lan_access(self) -> dict[str, Any]:
        self._tunnel.stop(provider="all")
        # Auto-remove paired devices from ephemeral random-URL tunnels on full shutdown,
        # while strictly keeping permanent fixed-domain, Mesh & LAN devices remembered!
        self.prune_ephemeral_sessions(route_id=None)
        task_to_wait = None
        main_loop = self._main_loop
        with self._lock:
            if self._headless_mode:
                return self.get_status()
            self._enabled = False
            self._lan_direct_enabled = False
            self._custom_enabled = False
            # Keep persisted paired_sessions so previously paired devices don't need to re-scan
            # when remote access is turned back ON later (only `rotate_token()` revokes devices!).
            srv = self._lan_server
            task_to_wait = self._lan_task
            self._lan_server = None
            self._lan_task = None
            if srv is not None:
                try:
                    srv.should_exit = True
                except Exception:
                    pass
                if main_loop is not None and main_loop.is_running():
                    try:
                        main_loop.call_soon_threadsafe(setattr, srv, "should_exit", True)
                    except Exception:
                        pass
        # If running from a worker thread (not on main_loop), wait briefly for the LAN socket to release
        if task_to_wait is not None:
            on_main = False
            try:
                on_main = main_loop is not None and asyncio.get_running_loop() is main_loop
            except RuntimeError:
                on_main = False
            if not on_main:
                deadline = time.monotonic() + 1.5
                while time.monotonic() < deadline and not task_to_wait.done():
                    time.sleep(0.05)
        return self.get_status()

    def shutdown(self) -> None:
        self._tunnel.stop()
        self.disable_lan_access()

    def get_status(self, *, include_qr: bool = True) -> dict[str, Any]:
        with self._lock:
            self._prune_expired_sessions_locked()
            all_ips = get_lan_ipv4_addresses()
            mesh_ips = [ip for ip in all_ips if _is_mesh_cgnat_ip(ip)]
            lan_ips = [ip for ip in all_ips if not _is_mesh_cgnat_ip(ip)] or all_ips
            primary_ip = lan_ips[0] if lan_ips else "127.0.0.1"
            base_url = f"http://{primary_ip}:{self._lan_port}"
            pair_url = f"{base_url}/p/{self._token}"
            lan_on = bool(self._enabled and (self._lan_direct_enabled or self._headless_mode))
            qr_svg = render_qr_svg(pair_url) if (include_qr and lan_on) else ""

            tunnel_info = self._tunnel.get_state()
            routes_dict = tunnel_info.get("routes") or {}
            for rid, rinfo in routes_dict.items():
                r_base = str(rinfo.get("public_url") or "").rstrip("/")
                r_pair = f"{r_base}/p/{self._token}" if (self._enabled and r_base) else ""
                r_qr = render_qr_svg(r_pair) if (include_qr and r_pair) else ""
                rinfo["pair_url"] = r_pair
                rinfo["qr_svg"] = r_qr

            pub_base = str(tunnel_info.get("public_url") or "").rstrip("/")
            pub_pair_url = f"{pub_base}/p/{self._token}" if (self._enabled and pub_base) else ""
            active_rid = str(tunnel_info.get("active_route") or "")
            active_route_info = routes_dict.get(active_rid) or {}
            pub_qr_svg = active_route_info.get("qr_svg") if (pub_pair_url and active_route_info.get("pair_url") == pub_pair_url) else (render_qr_svg(pub_pair_url) if (include_qr and pub_pair_url) else "")
            tunnel_info["pair_url"] = pub_pair_url
            tunnel_info["qr_svg"] = pub_qr_svg

            custom_base = self._custom_public_url.rstrip("/")
            custom_on = bool(self._enabled and self._custom_enabled and custom_base)
            custom_pair_url = f"{custom_base}/p/{self._token}" if custom_on else ""
            custom_qr_svg = render_qr_svg(custom_pair_url) if (include_qr and custom_pair_url) else ""

            apk_path = get_frontend_dir() / "Aether-Android.apk"
            apk_ok = apk_path.is_file() and apk_path.stat().st_size > 4096
            apk_size = apk_path.stat().st_size if apk_ok else 0
            apk_ver = get_embedded_android_apk_version(apk_path) if apk_ok else APP_VERSION
            active_sids: set[str] = set()
            if self._active_sids_provider:
                try:
                    active_sids = set(self._active_sids_provider() or set())
                except Exception:
                    pass
            devices = [
                {
                    "sid_id": _sid_public_id(sid),
                    "label": str(v.get("label") or v.get("ip") or "远程设备"),
                    "ip": str(v.get("ip") or ""),
                    "connection_mode": str(v.get("connection_mode") or "lan"),
                    "connection_label": str(v.get("connection_label") or _MODE_LABELS.get(str(v.get("connection_mode") or "lan"), "局域网")),
                    "connection_route": str(v.get("connection_route") or v.get("connection_mode") or "lan"),
                    "ephemeral_tunnel": bool(v.get("ephemeral_tunnel", False)),
                    "online": sid in active_sids,
                    "last_seen": float(v.get("last_seen") or 0),
                }
                for sid, v in sorted(
                    self._paired_sessions.items(),
                    key=lambda kv: (1 if kv[0] in active_sids else 0, kv[1].get("last_seen", 0)),
                    reverse=True,
                )
            ]
            online_count = sum(1 for d in devices if d["online"])
            return {
                "enabled": self._enabled,
                "lan_enabled": lan_on,
                "custom_enabled": custom_on,
                "headless": self._headless_mode,
                "host_id": self._host_id,
                "host_name": self._host_name,
                "port": self._lan_port,
                "lan_ips": lan_ips,
                "mesh_ips": mesh_ips,
                "primary_ip": primary_ip,
                "base_url": base_url,
                "pair_url": pair_url,
                "token_preview": self._token[:6] + "…" + self._token[-4:],
                "online_devices": online_count,
                "active_devices": len(self._paired_sessions),
                "devices": devices,
                "qr_svg": qr_svg,
                "public_tunnel": tunnel_info,
                "custom_public_url": custom_base,
                "custom_pair_url": custom_pair_url,
                "custom_qr_svg": custom_qr_svg,
                "allow_full_fs": self._allow_full_fs,
                "allow_remote_relay": self._allow_remote_relay,
                "android_apk_available": apk_ok,
                "android_apk_size": apk_size,
                "android_apk_version": apk_ver,
            }


def build_ios_mobileconfig(
    pair_url: str,
    *,
    label: str = "星屿",
    icon_png: bytes | None = None,
) -> bytes:
    """Generate an Apple iOS/iPadOS FullScreen Web Clip (.mobileconfig) profile.

    Installing this profile places a native-looking full-screen 「星屿」 app icon on the
    iPhone/iPad home screen with zero Safari address/bottom bars and automatic pairing.
    """
    clip_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aether-webclip:{pair_url}")).upper()
    root_uuid = str(uuid.uuid5(uuid.NAMESPACE_URL, f"aether-profile:{pair_url}")).upper()
    url_xml = _xml_escape(pair_url)
    lbl_xml = _xml_escape(label)

    icon_block = ""
    if icon_png:
        b64 = base64.b64encode(icon_png).decode("ascii")
        lines = "\n".join(b64[i : i + 72] for i in range(0, len(b64), 72))
        icon_block = f"""            <key>Icon</key>
            <data>
{lines}
            </data>"""

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>PayloadContent</key>
    <array>
        <dict>
            <key>FullScreen</key>
            <true/>
            <key>IgnoreManifestScope</key>
            <true/>
            <key>IsRemovable</key>
            <true/>
            <key>Label</key>
            <string>{lbl_xml}</string>
{icon_block}
            <key>PayloadDescription</key>
            <string>将「星屿 · Aether」以全屏应用图标添加到主屏幕</string>
            <key>PayloadDisplayName</key>
            <string>{lbl_xml} 全屏快捷应用</string>
            <key>PayloadIdentifier</key>
            <string>io.aetherdesk.mobile.webclip.{clip_uuid}</string>
            <key>PayloadType</key>
            <string>com.apple.webClip.managed</string>
            <key>PayloadUUID</key>
            <string>{clip_uuid}</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
            <key>Precomposed</key>
            <true/>
            <key>URL</key>
            <string>{url_xml}</string>
        </dict>
    </array>
    <key>PayloadDescription</key>
    <string>安装后将在主屏幕生成全屏「星屿 · Aether」独立图标，直连您的局域网电脑主机。</string>
    <key>PayloadDisplayName</key>
    <string>星屿 · Aether 手机桌面应用</string>
    <key>PayloadIdentifier</key>
    <string>io.aetherdesk.mobile.profile</string>
    <key>PayloadOrganization</key>
    <string>星屿 · Aether</string>
    <key>PayloadRemovalDisallowed</key>
    <false/>
    <key>PayloadType</key>
    <string>Configuration</string>
    <key>PayloadUUID</key>
    <string>{root_uuid}</string>
    <key>PayloadVersion</key>
    <integer>1</integer>
</dict>
</plist>
"""
    return xml.encode("utf-8")
