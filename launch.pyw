"""Standalone Cross-Platform Desktop & Headless Server Launcher for 星屿 · Aether.

- Windows: Frameless Win32 DWM animated window + Edge WebView2 (HiDPI Per-Monitor V2)
- macOS: Native Cocoa WKWebView desktop window
- Linux: Native WebKitGTK window (with automatic browser fallback if GUI unavailable)
- All OSes Headless Server: `Aether --serve [--host 0.0.0.0] [--port 18765]` with QR pairing
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"
_POSIX_LOCK_FD: Any = None

APP_TITLE = "星屿 · Aether"
APP_USER_MODEL_ID = "Aether.StarIsle.Desktop.1"
SINGLE_INSTANCE_MUTEX = "Local\\AetherStarIsleSingleInstance_8E92D6F4"
MIN_WIN_W = 920
MIN_WIN_H = 600
DEFAULT_LOGICAL_W = 1440
DEFAULT_LOGICAL_H = 900
WINDOW_STATE_DPI_VER = 2

_ICON_HANDLES: list[int] = []
_MUTEX_HANDLE: int = 0
_OWN_HWND: int = 0
_WINDOW_POSITIONED: bool = False
_LAST_NORMAL_BOUNDS: tuple[int, int, int, int] | None = None
_SAVE_TIMER_LOCK = threading.Lock()
_SAVE_TIMER: threading.Timer | None = None
_EXIT_STARTED = threading.Event()
_SUBCLASSED_HWND: int = 0
_OLD_WNDPROC: int = 0
_WNDPROC_CB: Any = None


def _enable_dpi_awareness() -> None:
    """Use Per-Monitor V2 DPI awareness so Win32 rects & work-area coords are exact physical pixels."""
    if not IS_WIN:
        return
    try:
        u32 = ctypes.windll.user32
        u32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        u32.SetProcessDpiAwarenessContext.restype = ctypes.c_bool
        if u32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):  # PER_MONITOR_AWARE_V2
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


_enable_dpi_awareness()


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class _MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint32),
        ("rcMonitor", _RECT),
        ("rcWork", _RECT),
        ("dwFlags", ctypes.c_uint32),
    ]


class _WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint32),
        ("flags", ctypes.c_uint32),
        ("showCmd", ctypes.c_uint32),
        ("ptMinPosition", _POINT),
        ("ptMaxPosition", _POINT),
        ("rcNormalPosition", _RECT),
    ]


def _find_window_by_title(*, own_pid_only: bool = False, other_pid_only: bool = False, visible_only: bool = False) -> int:
    """Locate an Aether top-level window filtered by PID and visibility."""
    try:
        user32 = ctypes.windll.user32
        my_pid = os.getpid()
        found = 0

        def _cb(hwnd: int, _lparam: int) -> bool:
            nonlocal found
            pid = ctypes.c_uint32(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if own_pid_only and pid.value != my_pid:
                return True
            if other_pid_only and pid.value == my_pid:
                return True
            if visible_only and not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd)
            if length <= 0 or length > 128:
                return True
            buf = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buf, length + 1)
            if buf.value == APP_TITLE:
                found = int(hwnd)
                return False
            return True

        cb_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32.EnumWindows(cb_type(_cb), 0)
        return found
    except Exception:
        return 0


def _get_hwnd() -> int:
    """Return this process's own main window HWND (immune to title collisions)."""
    global _OWN_HWND
    user32 = ctypes.windll.user32
    if _OWN_HWND and user32.IsWindow(_OWN_HWND):
        return _OWN_HWND
    hwnd = _find_window_by_title(own_pid_only=True)
    if hwnd:
        _OWN_HWND = hwnd
        return hwnd
    try:
        return int(user32.FindWindowW(None, APP_TITLE) or 0)
    except Exception:
        return 0


def _focus_hwnd(hwnd: int) -> None:
    try:
        user32 = ctypes.windll.user32
        if user32.IsIconic(hwnd):
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        else:
            user32.ShowWindow(hwnd, 5)  # SW_SHOW
        user32.SetForegroundWindow(hwnd)
    except Exception:
        pass


def _release_single_instance_mutex() -> None:
    """Release the single-instance mutex immediately on close so rapid relaunches never block."""
    global _MUTEX_HANDLE
    h = _MUTEX_HANDLE
    if h:
        _MUTEX_HANDLE = 0
        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
            kernel32.CloseHandle.restype = ctypes.c_bool
            kernel32.CloseHandle(ctypes.c_void_p(h))
        except Exception:
            pass


def _acquire_single_instance() -> bool:
    """Ensure only one Aether desktop window runs at a time without EVER swallowing rapid relaunches."""
    global _MUTEX_HANDLE
    if os.environ.get("AETHER_ALLOW_MULTI") == "1":
        return True
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        kernel32.CloseHandle.restype = ctypes.c_bool

        def _try_grab() -> tuple[int, bool]:
            h = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
            err = ctypes.get_last_error()
            return int(h or 0), err != 183

        handle, owned = _try_grab()
        if owned:
            _MUTEX_HANDLE = handle
            return True

        # Another instance holds the mutex. If its visible window already exists, focus it immediately.
        hwnd = _find_window_by_title(other_pid_only=True, visible_only=True)
        if hwnd:
            _focus_hwnd(hwnd)
            if handle:
                kernel32.CloseHandle(ctypes.c_void_p(handle))
            return False

        # No visible window yet: the other instance is either mid-shutdown OR mid-boot.
        # Release our duplicate handle so we don't keep the mutex alive, then wait briefly.
        if handle:
            kernel32.CloseHandle(ctypes.c_void_p(handle))

        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            time.sleep(0.12)
            hwnd = _find_window_by_title(other_pid_only=True, visible_only=True)
            if hwnd:
                _focus_hwnd(hwnd)
                return False
            h2, owned2 = _try_grab()
            if owned2:
                _MUTEX_HANDLE = h2
                return True
            if h2:
                kernel32.CloseHandle(ctypes.c_void_p(h2))

        # Stale/ghost mutex with no visible window after 3s: never swallow the user's launch click!
        return True
    except Exception:
        return True


def _parse_cli_args(argv: list[str] | None = None) -> argparse.Namespace:
    args = list(sys.argv[1:] if argv is None else argv)
    # Allow both `Aether serve` and `Aether --serve`
    if args and args[0].lower() == "serve":
        args[0] = "--serve"
    p = argparse.ArgumentParser(add_help=True, prog="aether")
    p.add_argument("--serve", action="store_true", help="Run as headless HTTP/WebSocket server (for VPS / remote / mobile)")
    p.add_argument("--host", default="0.0.0.0", help="Bind host in --serve mode (default: 0.0.0.0)")
    p.add_argument("--port", type=int, default=18765, help="Bind port in --serve mode (default: 18765)")
    p.add_argument("--open-browser", action="store_true", help="Open local browser automatically in --serve mode")
    ns, _unknown = p.parse_known_args(args)
    return ns


_CLI_ARGS = _parse_cli_args() if __name__ == "__main__" else argparse.Namespace(serve=False, host="0.0.0.0", port=18765, open_browser=False)


def _acquire_posix_single_instance() -> bool:
    global _POSIX_LOCK_FD
    if os.environ.get("AETHER_ALLOW_MULTI") == "1":
        return True
    try:
        import fcntl
        lock_path = Path.home() / ".aether_single_instance.lock"
        fh = open(lock_path, "w")
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        fh.write(str(os.getpid()))
        fh.flush()
        _POSIX_LOCK_FD = fh
        return True
    except BlockingIOError:
        return False
    except Exception:
        return True


if __name__ == "__main__" and not _CLI_ARGS.serve:
    ok_single = _acquire_single_instance() if IS_WIN else _acquire_posix_single_instance()
    if not ok_single:
        sys.exit(0)


def _install_hotpatch_loader() -> None:
    """In frozen builds, load `backend.*` from `_internal/app_code/backend` first
    so ~150KB micro hot-patches update all Python backend code without replacing Aether.exe!
    """
    if not getattr(sys, "frozen", False):
        return
    meipass = getattr(sys, "_MEIPASS", None)
    app_code_dir = (Path(meipass) if meipass else Path(sys.executable).resolve().parent / "_internal") / "app_code"
    if not (app_code_dir / "backend").is_dir():
        return

    import importlib.abc
    import importlib.machinery

    class _AppCodeFinder(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname: str, path=None, target=None):
            if fullname != "backend" and not fullname.startswith("backend."):
                return None
            parts = fullname.split(".")
            rel = Path(*parts)
            pkg_init = app_code_dir / rel / "__init__.py"
            if pkg_init.is_file():
                return importlib.machinery.PathFinder.find_spec(fullname, [str(app_code_dir)])
            mod_file = app_code_dir / (str(rel) + ".py")
            if mod_file.is_file():
                parent_dir = app_code_dir.joinpath(*parts[:-1])
                return importlib.machinery.PathFinder.find_spec(fullname, [str(parent_dir)])
            return None

    sys.meta_path.insert(0, _AppCodeFinder())


_install_hotpatch_loader()

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.paths import get_data_dir, get_default_workspace_dir, get_frontend_dir  # noqa: E402

ICON_PATH = get_frontend_dir() / "aether.ico"
WEBVIEW_STORAGE = get_data_dir() / "webview_profile"
WINDOW_STATE_PATH = get_data_dir() / "window_state.json"

_SPLASH_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  html, body {
    margin: 0; padding: 0; width: 100%; height: 100%;
    background: #f6f6f4; color: #1a1a18;
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    display: flex; align-items: center; justify-content: center;
    user-select: none; overflow: hidden;
  }
  .splash { display: flex; flex-direction: column; align-items: center; gap: 14px; animation: fadeIn .18s ease-out; }
  .orb {
    width: 48px; height: 48px; border-radius: 14px;
    background: linear-gradient(135deg, #1b1d24 0%, #2c3244 100%);
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.12);
    animation: pulse 1.6s ease-in-out infinite;
  }
  .name { font-size: 14px; font-weight: 600; letter-spacing: 0.4px; color: #2b2b28; }
  .hint { font-size: 12px; color: #8c8c85; }
  @keyframes pulse { 0%,100% { transform: scale(1); opacity: .96; } 50% { transform: scale(1.04); opacity: 1; } }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
</style>
</head>
<body>
  <div class="splash">
    <div class="orb">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="7.5" stroke="#9ec5ff" stroke-width="1.6" stroke-dasharray="3 2.5"/>
        <circle cx="12" cy="12" r="3" fill="#ffffff"/>
      </svg>
    </div>
    <div class="name">星屿 · Aether</div>
    <div class="hint">正在唤醒协作工作台…</div>
  </div>
</body>
</html>"""


def _set_app_user_model_id() -> None:
    """Separate taskbar button from python.exe so Windows 11 displays our custom icon."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def _get_primary_work_area() -> tuple[int, int, int, int]:
    """Return primary display work area (excludes fixed taskbar) in physical pixels."""
    try:
        r = _RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0):  # SPI_GETWORKAREA
            if r.right - r.left >= 640 and r.bottom - r.top >= 480:
                return int(r.left), int(r.top), int(r.right), int(r.bottom)
    except Exception:
        pass
    return 0, 0, 1920, 1040


def _get_primary_dpi_scale() -> float:
    """Return live effective DPI scale factor of the primary monitor (1.0, 1.25, 1.5, 1.75, 2.0...)."""
    try:
        user32 = ctypes.windll.user32
        shcore = ctypes.windll.shcore
        hmon = user32.MonitorFromPoint(_POINT(0, 0), 1)  # MONITOR_DEFAULTTOPRIMARY
        if hmon:
            dx = ctypes.c_uint(0)
            dy = ctypes.c_uint(0)
            if shcore.GetDpiForMonitor(ctypes.c_void_p(hmon), 0, ctypes.byref(dx), ctypes.byref(dy)) == 0:
                if dx.value >= 96:
                    return float(dx.value) / 96.0
    except Exception:
        pass
    try:
        dpi = ctypes.windll.user32.GetDpiForSystem()
        if dpi and dpi >= 96:
            return float(dpi) / 96.0
    except Exception:
        pass
    return 1.0


def _get_window_dpi_scale(hwnd: int = 0) -> float:
    if hwnd:
        try:
            dpi = int(ctypes.windll.user32.GetDpiForWindow(hwnd) or 0)
            if dpi >= 96:
                return float(dpi) / 96.0
        except Exception:
            pass
    return _get_primary_dpi_scale()


def _compute_default_bounds(
    work_area: tuple[int, int, int, int] | None = None,
    dpi_scale: float | None = None,
) -> tuple[int, int, int, int]:
    """Compute a crisp, DPI-scaled initial window matching ~1440x900 logical px across all 100%-200% displays."""
    wl, wt, wr, wb = work_area if work_area is not None else _get_primary_work_area()
    scale = max(1.0, float(dpi_scale if dpi_scale is not None else _get_primary_dpi_scale()))
    ww = max(640, wr - wl)
    wh = max(480, wb - wt)

    margin = int(round(28 * scale))
    max_w = max(640, ww - margin)
    max_h = max(480, wh - margin)
    target_w = int(round(DEFAULT_LOGICAL_W * scale))
    target_h = int(round(DEFAULT_LOGICAL_H * scale))
    cap_w = int(round(1520 * scale))
    cap_h = int(round(940 * scale))

    w = min(max(target_w, int(ww * 0.78)), cap_w, max_w)
    h = min(max(target_h, int(wh * 0.85)), cap_h, max_h)
    x = wl + max(0, (ww - w) // 2)
    # Slightly above geometric center so the window sits comfortably high above the taskbar like Antigravity
    y = wt + max(int(round(14 * scale)), (wh - h) // 2 - int(round(14 * scale)))
    if y + h > wb - 8:
        y = max(wt, wb - h - 8)
    return int(x), int(y), int(w), int(h)


def _validate_bounds_on_monitors(x: int, y: int, w: int, h: int) -> tuple[int, int, int, int] | None:
    """Verify saved bounds land on an active monitor with a reachable title bar; clamp if needed."""
    if w < MIN_WIN_W or h < MIN_WIN_H:
        return None
    if x < -10000 or y < -10000:
        return None
    try:
        user32 = ctypes.windll.user32
        user32.MonitorFromRect.argtypes = [ctypes.POINTER(_RECT), ctypes.c_uint32]
        user32.MonitorFromRect.restype = ctypes.c_void_p
        user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_MONITORINFO)]
        user32.GetMonitorInfoW.restype = ctypes.c_bool

        # Probe the draggable titlebar area so unplugged monitors or off-screen headers never trap the user
        probe = _RECT(x + 48, y + 4, x + max(120, w - 48), y + 44)
        hmon = user32.MonitorFromRect(ctypes.byref(probe), 0)  # MONITOR_DEFAULTTONULL
        if not hmon:
            return None
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if not user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            return None
        work = mi.rcWork
        mw = max(MIN_WIN_W, work.right - work.left)
        mh = max(MIN_WIN_H, work.bottom - work.top)
        w = min(w, mw)
        h = min(h, mh)
        x = max(work.left - w + 160, min(x, work.right - 160))
        y = max(work.top, min(y, work.bottom - 80))
        return int(x), int(y), int(w), int(h)
    except Exception:
        return None


def _load_window_state() -> dict[str, Any] | None:
    try:
        if not WINDOW_STATE_PATH.is_file():
            return None
        data = json.loads(WINDOW_STATE_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        x = int(data["x"])
        y = int(data["y"])
        w = int(data["w"])
        h = int(data["h"])
        maximized = bool(data.get("maximized", False))
        dpi_v = int(data.get("dpi_v") or 1)
        return {"x": x, "y": y, "w": w, "h": h, "maximized": maximized, "dpi_v": dpi_v}
    except Exception:
        return None


def _is_legacy_hidpi_squished(saved: dict[str, Any], dpi_scale: float) -> bool:
    """Detect legacy v1.6.3-and-earlier window_state.json that was hard-capped at 1440x900 physical px on HiDPI."""
    if int(saved.get("dpi_v") or 1) >= WINDOW_STATE_DPI_VER:
        return False
    if dpi_scale <= 1.05:
        return False
    logical_w = saved["w"] / dpi_scale
    logical_h = saved["h"] / dpi_scale
    return saved["w"] <= 1450 and saved["h"] <= 920 and (logical_w < 1180 or logical_h < 740)


def _resolve_initial_bounds() -> tuple[int, int, int, int, bool]:
    scale = _get_primary_dpi_scale()
    saved = _load_window_state()
    if saved and not _is_legacy_hidpi_squished(saved, scale):
        valid = _validate_bounds_on_monitors(saved["x"], saved["y"], saved["w"], saved["h"])
        if valid is not None:
            x, y, w, h = valid
            return x, y, w, h, bool(saved["maximized"])
    x, y, w, h = _compute_default_bounds(dpi_scale=scale)
    return x, y, w, h, False


def _save_window_state(hwnd: int | None = None, force_maximized: bool | None = None) -> None:
    """Persist current window position, size, and maximized flag atomically (Antigravity-style)."""
    global _LAST_NORMAL_BOUNDS
    if not _WINDOW_POSITIONED:
        return
    try:
        user32 = ctypes.windll.user32
        target = hwnd or _get_hwnd()
        if not target or not user32.IsWindow(target):
            return
        if user32.IsIconic(target):
            return  # Never overwrite saved bounds with minimized (-32000, -32000)

        is_max = bool(force_maximized) if force_maximized is not None else bool(user32.IsZoomed(target))
        bounds: tuple[int, int, int, int] | None = None

        if not is_max:
            rect = _RECT()
            if user32.GetWindowRect(target, ctypes.byref(rect)):
                w = int(rect.right - rect.left)
                h = int(rect.bottom - rect.top)
                if w >= MIN_WIN_W and h >= MIN_WIN_H and rect.left > -10000 and rect.top > -10000:
                    bounds = (int(rect.left), int(rect.top), w, h)
                    _LAST_NORMAL_BOUNDS = bounds
        else:
            bounds = _LAST_NORMAL_BOUNDS
            if bounds is None:
                wp = _WINDOWPLACEMENT()
                wp.length = ctypes.sizeof(_WINDOWPLACEMENT)
                if user32.GetWindowPlacement(target, ctypes.byref(wp)):
                    nr = wp.rcNormalPosition
                    nw = int(nr.right - nr.left)
                    nh = int(nr.bottom - nr.top)
                    if nw >= MIN_WIN_W and nh >= MIN_WIN_H:
                        bounds = (int(nr.left), int(nr.top), nw, nh)
                        _LAST_NORMAL_BOUNDS = bounds

        if bounds is None:
            bounds = _compute_default_bounds()

        payload = {
            "x": bounds[0],
            "y": bounds[1],
            "w": bounds[2],
            "h": bounds[3],
            "maximized": is_max,
            "dpi_v": WINDOW_STATE_DPI_VER,
        }
        WINDOW_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = WINDOW_STATE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, WINDOW_STATE_PATH)
    except Exception:
        pass


def _schedule_save_window_state() -> None:
    """Debounced save for OS-driven moves/resizes (e.g. Win+Arrow snap)."""
    global _SAVE_TIMER
    if not _WINDOW_POSITIONED:
        return
    with _SAVE_TIMER_LOCK:
        if _SAVE_TIMER is not None:
            _SAVE_TIMER.cancel()
        t = threading.Timer(0.3, _save_window_state)
        t.daemon = True
        _SAVE_TIMER = t
        t.start()


def _find_free_port(preferred: int = 18765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]


_WNDPROC_TYPE = ctypes.WINFUNCTYPE(
    ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t
)


def _install_frameless_dwm_subclass(hwnd: int) -> None:
    """Install Electron/Antigravity-style WM_NCCALCSIZE subclass so the window keeps
    WS_CAPTION | WS_THICKFRAME (enabling full native Windows 11 DWM minimize/restore/maximize
    animations and taskbar click toggle) while rendering 0px native border/titlebar."""
    global _SUBCLASSED_HWND, _OLD_WNDPROC, _WNDPROC_CB
    if not hwnd or _SUBCLASSED_HWND == hwnd:
        return
    try:
        user32 = ctypes.windll.user32
        is_64 = ctypes.sizeof(ctypes.c_void_p) == 8
        set_wl = user32.SetWindowLongPtrW if is_64 else user32.SetWindowLongW
        set_wl.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        set_wl.restype = ctypes.c_ssize_t
        user32.CallWindowProcW.argtypes = [
            ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t
        ]
        user32.CallWindowProcW.restype = ctypes.c_ssize_t

        WM_NCDESTROY = 0x0082
        WM_NCCALCSIZE = 0x0083
        WM_NCACTIVATE = 0x0086
        GWLP_WNDPROC = -4

        def _proc(h: int, msg: int, wparam: int, lparam: int) -> int:
            global _SUBCLASSED_HWND, _OLD_WNDPROC
            if msg == WM_NCCALCSIZE and wparam:
                # Inset maximized rect by standard Windows sizing frame so full-screen fits exact work area
                if user32.IsZoomed(h):
                    try:
                        dpi = int(user32.GetDpiForWindow(h) or 96)
                        try:
                            fx = int(user32.GetSystemMetricsForDpi(32, dpi) + user32.GetSystemMetricsForDpi(92, dpi))
                            fy = int(user32.GetSystemMetricsForDpi(33, dpi) + user32.GetSystemMetricsForDpi(92, dpi))
                        except Exception:
                            fx = int(user32.GetSystemMetrics(32) + user32.GetSystemMetrics(92))
                            fy = int(user32.GetSystemMetrics(33) + user32.GetSystemMetrics(92))
                        r = ctypes.cast(lparam, ctypes.POINTER(_RECT)).contents
                        r.left += fx
                        r.top += fy
                        r.right -= fx
                        r.bottom -= fy
                    except Exception:
                        pass
                return 0
            if msg == WM_NCACTIVATE and not user32.IsIconic(h):
                return 1
            if msg == WM_NCDESTROY:
                old = _OLD_WNDPROC
                _SUBCLASSED_HWND = 0
                _OLD_WNDPROC = 0
                if old:
                    try:
                        set_wl(h, GWLP_WNDPROC, old)
                    except Exception:
                        pass
                    return int(user32.CallWindowProcW(old, h, msg, wparam, lparam))
            old = _OLD_WNDPROC
            if old:
                return int(user32.CallWindowProcW(old, h, msg, wparam, lparam))
            return int(user32.DefWindowProcW(h, msg, wparam, lparam))

        cb = _WNDPROC_TYPE(_proc)
        cb_addr = ctypes.cast(cb, ctypes.c_void_p).value
        if not cb_addr:
            return
        prev = int(set_wl(hwnd, GWLP_WNDPROC, cb_addr))
        if prev:
            _WNDPROC_CB = cb
            _OLD_WNDPROC = prev
            _SUBCLASSED_HWND = hwnd
    except Exception:
        pass


def _apply_native_window_chrome(dark: bool = False) -> None:
    """Apply custom .ico taskbar icon, Antigravity-grade DWM animations, Win11 rounded corners, and theme hint."""
    try:
        user32 = ctypes.windll.user32
        hwnd = _get_hwnd()
        if not hwnd:
            return
        if ICON_PATH.is_file():
            IMAGE_ICON = 1
            LR_LOADFROMFILE = 0x0010
            WM_SETICON = 0x0080
            hicon_big = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
            hicon_small = user32.LoadImageW(None, str(ICON_PATH), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            if hicon_big:
                _ICON_HANDLES.append(hicon_big)
                user32.SendMessageW(hwnd, WM_SETICON, 1, hicon_big)
            if hicon_small:
                _ICON_HANDLES.append(hicon_small)
                user32.SendMessageW(hwnd, WM_SETICON, 0, hicon_small)

        # Install WM_NCCALCSIZE subclass FIRST so adding WS_CAPTION|WS_THICKFRAME never flashes a native bar!
        _install_frameless_dwm_subclass(hwnd)

        # Match Antigravity's native style bits (WS_CAPTION | WS_THICKFRAME | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU)
        # so Windows 11 DWM renders smooth minimize-to-taskbar, restore-from-taskbar, and maximize zoom animations!
        GWL_STYLE = -16
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000
        WS_SYSMENU = 0x00080000
        WS_POPUP = 0x80000000
        user32.GetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        user32.GetWindowLongW.restype = ctypes.c_uint32
        user32.SetWindowLongW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32]
        user32.SetWindowLongW.restype = ctypes.c_uint32
        cur_style = int(user32.GetWindowLongW(hwnd, GWL_STYLE))
        want_bits = WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU
        if _SUBCLASSED_HWND == hwnd:
            want_bits |= WS_CAPTION | WS_THICKFRAME
        new_style = (cur_style | want_bits) & (~WS_POPUP if _SUBCLASSED_HWND == hwnd else 0xFFFFFFFF)
        if new_style != cur_style:
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
            # SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED
            user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)

        dwmapi = ctypes.windll.dwmapi
        val_transitions = ctypes.c_int(0)  # DWMWA_TRANSITIONS_FORCEDISABLED = FALSE -> enable smooth DWM anim!
        dwmapi.DwmSetWindowAttribute(hwnd, 3, ctypes.byref(val_transitions), ctypes.sizeof(val_transitions))
        val_dark = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val_dark), ctypes.sizeof(val_dark))
        val_round = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(val_round), ctypes.sizeof(val_round))
        margins = _MARGINS(0, 0, 1, 0)
        dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
    except Exception:
        pass


def _win32_clipboard_read() -> str:
    """Fast zero-subprocess UTF-16 Unicode clipboard read on Windows."""
    if not IS_WIN:
        return ""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_bool
    user32.GetClipboardData.argtypes = [ctypes.c_uint]
    user32.GetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = ctypes.c_bool
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_bool
    CF_UNICODETEXT = 13
    for _ in range(5):
        if user32.OpenClipboard(None):
            try:
                h = user32.GetClipboardData(CF_UNICODETEXT)
                if not h:
                    return ""
                ptr = kernel32.GlobalLock(h)
                if not ptr:
                    return ""
                try:
                    return ctypes.wstring_at(ptr) or ""
                finally:
                    kernel32.GlobalUnlock(h)
            finally:
                user32.CloseClipboard()
        time.sleep(0.01)
    return ""


def _win32_clipboard_write(text: str) -> bool:
    """Fast zero-subprocess UTF-16 Unicode clipboard write on Windows."""
    if not IS_WIN:
        return False
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    user32.OpenClipboard.argtypes = [ctypes.c_void_p]
    user32.OpenClipboard.restype = ctypes.c_bool
    user32.EmptyClipboard.argtypes = []
    user32.EmptyClipboard.restype = ctypes.c_bool
    user32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = ctypes.c_bool
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock.restype = ctypes.c_bool
    CF_UNICODETEXT = 13
    GMEM_MOVEABLE = 0x0002
    data = (text or "").encode("utf-16le") + b"\x00\x00"
    for _ in range(5):
        if user32.OpenClipboard(None):
            try:
                user32.EmptyClipboard()
                h = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(data))
                if not h:
                    return False
                ptr = kernel32.GlobalLock(h)
                if not ptr:
                    return False
                try:
                    ctypes.memmove(ptr, data, len(data))
                finally:
                    kernel32.GlobalUnlock(h)
                return bool(user32.SetClipboardData(CF_UNICODETEXT, h))
            finally:
                user32.CloseClipboard()
        time.sleep(0.01)
    return False


def _posix_clipboard_read() -> str:
    cmds = [["pbpaste"]] if IS_MAC else [["wl-paste", "--no-newline"], ["xclip", "-o", "-selection", "clipboard"], ["xsel", "-ob"]]
    for cmd in cmds:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=2)
            if r.returncode == 0:
                return r.stdout or ""
        except Exception:
            continue
    return ""


def _posix_clipboard_write(text: str) -> bool:
    cmds = [["pbcopy"]] if IS_MAC else [["wl-copy"], ["xclip", "-i", "-selection", "clipboard"], ["xsel", "-ib"]]
    for cmd in cmds:
        try:
            r = subprocess.run(cmd, input=text or "", text=True, capture_output=True, timeout=2)
            if r.returncode == 0:
                return True
        except Exception:
            continue
    return False


def _is_webview_window_alive(win: Any) -> bool:
    if win is None:
        return False
    try:
        import webview
        if win not in getattr(webview, "windows", []):
            return False
    except Exception:
        pass
    try:
        native = getattr(win, "native", None)
        if native is not None:
            if bool(getattr(native, "IsDisposed", False)):
                return False
            handle = getattr(native, "Handle", None)
            if IS_WIN and handle is not None:
                h = int(handle.ToInt32())
                if not h or not ctypes.windll.user32.IsWindow(h):
                    return False
        return True
    except Exception:
        return False


def _disable_webview2_autofill(win: Any) -> None:
    """Disable Microsoft Edge WebView2's intrusive '保存的信息' general/password autofill popups."""
    if not IS_WIN or win is None:
        return
    try:
        native = getattr(win, "native", None)
        if native is None:
            return
        candidates = []
        browser = getattr(native, "browser", None)
        if browser is not None:
            candidates.append(getattr(browser, "webview", None))
        ctrl_col = getattr(native, "Controls", None)
        if ctrl_col is not None:
            try:
                for c in ctrl_col:
                    candidates.append(c)
            except Exception:
                pass
        for wv in candidates:
            if wv is None:
                continue
            core = getattr(wv, "CoreWebView2", None)
            settings = getattr(core, "Settings", None) if core is not None else None
            if settings is not None:
                try:
                    settings.IsGeneralAutofillEnabled = False
                except Exception:
                    pass
                try:
                    settings.IsPasswordAutosaveEnabled = False
                except Exception:
                    pass
                return
    except Exception:
        pass


def _focus_webview_window(win: Any) -> None:
    if not win:
        return
    try:
        native = getattr(win, "native", None)
        if IS_WIN and native is not None and getattr(native, "Handle", None) is not None:
            h = int(native.Handle.ToInt32())
            if h:
                _focus_hwnd(h)
                return
    except Exception:
        pass
    try:
        win.restore()
    except Exception:
        pass


class _ChildHostBridge:
    """Safe bridge for spawned remote-host child windows (clipboard + nested window open only)."""

    def __init__(self, parent: "DesktopBridge") -> None:
        self._parent = parent

    def clipboard_read(self) -> str:
        return self._parent.clipboard_read()

    def clipboard_write(self, text: str = "") -> bool:
        return self._parent.clipboard_write(text)

    def open_browser_window(self, url: str = "https://www.google.com") -> bool:
        return self._parent.open_browser_window(url)

    def open_remote_host_window(
        self, url: str = "", title: str = "星屿 · 远端主机", new_window: bool = False, slot_key: str = ""
    ) -> bool:
        return self._parent.open_remote_host_window(url, title, new_window, slot_key)


class DesktopBridge:
    """Exposed as `window.pywebview.api` inside WebView2.
    Keep internal handles prefixed with `_` so pywebview never serializes WinForms objects.
    """

    def __init__(self, on_request_close=None) -> None:
        self._main_window: Any = None
        self._browser_win: Any = None
        self._remote_windows: dict[str, Any] = {}
        self._remote_seq: int = 0
        self._drag_lock = threading.Lock()
        self._on_request_close = on_request_close

    def clipboard_read(self) -> str:
        return _win32_clipboard_read() if IS_WIN else _posix_clipboard_read()

    def clipboard_write(self, text: str = "") -> bool:
        return _win32_clipboard_write(text) if IS_WIN else _posix_clipboard_write(text)

    def set_titlebar_theme(self, dark: bool = False) -> bool:
        _apply_native_window_chrome(dark=bool(dark))
        return True

    def win_minimize(self) -> bool:
        hwnd = _get_hwnd()
        if hwnd:
            # Post WM_SYSCOMMAND(SC_MINIMIZE) so Windows 11 DWM plays the full smooth glide-to-taskbar animation!
            ctypes.windll.user32.PostMessageW(hwnd, 0x0112, 0xF020, 0)
            return True
        if self._main_window:
            self._main_window.minimize()
            return True
        return False

    def win_toggle_maximize(self) -> bool:
        hwnd = _get_hwnd()
        if not hwnd:
            return False
        user32 = ctypes.windll.user32
        is_max = bool(user32.IsZoomed(hwnd))
        if not is_max:
            # Capture normal bounds right before maximizing so un-maximize & restart preserve them cleanly
            _save_window_state(hwnd, force_maximized=False)
        # Post WM_SYSCOMMAND(SC_RESTORE / SC_MAXIMIZE) for native Win11 DWM zoom animation
        user32.PostMessageW(hwnd, 0x0112, 0xF120 if is_max else 0xF030, 0)
        _save_window_state(hwnd, force_maximized=(not is_max))
        return not is_max

    def win_is_maximized(self) -> bool:
        hwnd = _get_hwnd()
        return bool(ctypes.windll.user32.IsZoomed(hwnd)) if hwnd else False

    def win_close(self) -> bool:
        hwnd = _get_hwnd()
        _save_window_state(hwnd)
        _release_single_instance_mutex()
        if self._on_request_close:
            try:
                self._on_request_close()
            except Exception:
                pass
        if hwnd:
            try:
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE for instant visual response
            except Exception:
                pass
        if self._main_window:
            self._main_window.destroy()
            return True
        return False

    def win_start_drag(self) -> bool:
        """Buttery 200Hz native physical-pixel drag with top-edge maximize snap."""
        hwnd = _get_hwnd()
        if not hwnd:
            return False
        if not self._drag_lock.acquire(blocking=False):
            return False
        moved = False
        try:
            user32 = ctypes.windll.user32
            pt = _POINT()
            rect = _RECT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            start_cx, start_cy = pt.x, pt.y
            start_l, start_t = rect.left, rect.top
            was_max = bool(user32.IsZoomed(hwnd))
            SWP_FLAGS = 0x0001 | 0x0004 | 0x0010  # NOSIZE | NOZORDER | NOACTIVATE

            while user32.GetAsyncKeyState(0x01) & 0x8000:
                user32.GetCursorPos(ctypes.byref(pt))
                dx, dy = pt.x - start_cx, pt.y - start_cy
                if not moved and (abs(dx) > 3 or abs(dy) > 3):
                    moved = True
                    if was_max:
                        old_w = max(1, rect.right - rect.left)
                        ratio = (start_cx - rect.left) / old_w
                        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                        user32.GetWindowRect(hwnd, ctypes.byref(rect))
                        new_w = rect.right - rect.left
                        start_l = int(pt.x - new_w * ratio)
                        start_t = max(0, pt.y - 20)
                        start_cx, start_cy = pt.x, pt.y
                        dx, dy = 0, 0
                if moved:
                    user32.SetWindowPos(hwnd, 0, start_l + dx, start_t + dy, 0, 0, SWP_FLAGS)
                time.sleep(0.005)

            # Snap maximize when dragged to very top edge of screen
            if moved:
                user32.GetCursorPos(ctypes.byref(pt))
                if pt.y <= 3 and not user32.IsZoomed(hwnd):
                    _save_window_state(hwnd, force_maximized=False)
                    user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            return True
        except Exception:
            return False
        finally:
            self._drag_lock.release()
            if moved:
                _save_window_state(hwnd)

    def win_start_resize(self, edge: str = "se") -> bool:
        """Buttery 200Hz native physical-pixel resize on all 8 edges & corners."""
        hwnd = _get_hwnd()
        if not hwnd:
            return False
        if not self._drag_lock.acquire(blocking=False):
            return False
        resized = False
        try:
            user32 = ctypes.windll.user32
            if user32.IsZoomed(hwnd):
                return False
            pt = _POINT()
            rect = _RECT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            start_cx, start_cy = pt.x, pt.y
            sl, st, sr, sb = rect.left, rect.top, rect.right, rect.bottom
            scale = _get_window_dpi_scale(hwnd)
            min_w = int(round(MIN_WIN_W * scale))
            min_h = int(round(MIN_WIN_H * scale))
            SWP_FLAGS = 0x0004 | 0x0010  # NOZORDER | NOACTIVATE

            while user32.GetAsyncKeyState(0x01) & 0x8000:
                user32.GetCursorPos(ctypes.byref(pt))
                dx, dy = pt.x - start_cx, pt.y - start_cy
                l, t, r, b = sl, st, sr, sb
                if "w" in edge:
                    l = min(sr - min_w, sl + dx)
                if "e" in edge:
                    r = max(sl + min_w, sr + dx)
                if "n" in edge:
                    t = min(sb - min_h, st + dy)
                if "s" in edge:
                    b = max(st + min_h, sb + dy)
                user32.SetWindowPos(hwnd, 0, l, t, r - l, b - t, SWP_FLAGS)
                resized = True
                time.sleep(0.005)
            return True
        except Exception:
            return False
        finally:
            self._drag_lock.release()
            if resized:
                _save_window_state(hwnd)

    def pick_files(self) -> list[str]:
        import webview

        if not self._main_window:
            return []
        res = self._main_window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True
        )
        return list(res) if res else []

    def pick_folder(self) -> str:
        import webview

        if not self._main_window:
            return ""
        res = self._main_window.create_file_dialog(webview.FileDialog.FOLDER)
        if res and len(res) > 0:
            return str(res[0])
        return ""

    def open_browser_window(self, url: str = "https://www.google.com") -> bool:
        import webview

        target = (url or "").strip() or "about:blank"
        if not target.startswith(("http://", "https://", "about:")):
            target = "https://" + target
        try:
            if _is_webview_window_alive(self._browser_win):
                try:
                    self._browser_win.load_url(target)
                    _focus_webview_window(self._browser_win)
                    return True
                except Exception:
                    self._browser_win = None
            else:
                self._browser_win = None

            w = webview.create_window(
                "星屿 · 共享视窗",
                url=target,
                js_api=_ChildHostBridge(self),
                width=1180,
                height=780,
                resizable=True,
            )
            self._browser_win = w

            def _on_closed() -> None:
                if self._browser_win is w:
                    self._browser_win = None

            try:
                w.events.closed += _on_closed
                w.events.loaded += lambda ref=w: _disable_webview2_autofill(ref)
            except Exception:
                pass
            return True
        except Exception:
            try:
                webbrowser.open(target)
                return True
            except Exception:
                return False

    def open_remote_host_window(
        self,
        url: str = "",
        title: str = "星屿 · 远端主机",
        new_window: bool = False,
        slot_key: str = "",
    ) -> bool:
        """Open a remote Aether host cleanly in a dedicated native window.
        - `new_window=True` (并排开): ALWAYS spawns a brand-new independent window so multiple hosts run side-by-side.
        - `new_window=False` (切换进入): reuses & focuses a still-alive window for `slot_key`, or recreates cleanly if closed."""
        import webview

        target = (url or "").strip()
        if not target:
            return False
        if not target.startswith(("http://", "https://")):
            target = "http://" + target
        win_title = (title or "星屿 · 远端主机").strip()[:64]
        key = (slot_key or "").strip()

        try:
            # Prune any closed/disposed child windows first
            for k in list(self._remote_windows.keys()):
                if not _is_webview_window_alive(self._remote_windows.get(k)):
                    self._remote_windows.pop(k, None)

            if not new_window and key and key in self._remote_windows:
                existing = self._remote_windows[key]
                if _is_webview_window_alive(existing):
                    try:
                        existing.load_url(target)
                        _focus_webview_window(existing)
                        return True
                    except Exception:
                        self._remote_windows.pop(key, None)

            self._remote_seq += 1
            store_key = key if (not new_window and key) else f"side_{self._remote_seq}"
            w = webview.create_window(
                win_title,
                url=target,
                js_api=_ChildHostBridge(self),
                width=1280,
                height=840,
                min_size=(720, 520),
                resizable=True,
            )
            self._remote_windows[store_key] = w

            def _on_closed(k=store_key, ref=w) -> None:
                if self._remote_windows.get(k) is ref:
                    self._remote_windows.pop(k, None)

            try:
                w.events.closed += _on_closed
                w.events.loaded += lambda ref=w: _disable_webview2_autofill(ref)
            except Exception:
                pass
            return True
        except Exception:
            try:
                webbrowser.open(target)
                return True
            except Exception:
                return False

    def notify_windows(self, title: str, body: str, flash: bool = True) -> bool:
        if flash:
            self.flash_taskbar()
        safe_title = title.replace("'", "''")[:80]
        safe_body = body.replace("'", "''").replace("\n", " ")[:160]
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; "
            "$n = New-Object System.Windows.Forms.NotifyIcon; "
            "$n.Icon = [System.Drawing.SystemIcons]::Information; "
            "$n.Visible = $true; "
            f"$n.ShowBalloonTip(4000, '{safe_title}', '{safe_body}', [System.Windows.Forms.ToolTipIcon]::Info); "
            "Start-Sleep -Seconds 5; $n.Dispose()"
        )
        try:
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            return True
        except Exception:
            return False

    def flash_taskbar(self) -> bool:
        try:
            user32 = ctypes.windll.user32
            hwnd = _get_hwnd()
            if not hwnd or user32.GetForegroundWindow() == hwnd:
                return False

            class FLASHWINFO(ctypes.Structure):
                _fields_ = [
                    ("cbSize", ctypes.c_uint),
                    ("hwnd", ctypes.c_void_p),
                    ("dwFlags", ctypes.c_uint),
                    ("uCount", ctypes.c_uint),
                    ("dwTimeout", ctypes.c_uint),
                ]

            info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x0000000F, 5, 0)
            user32.FlashWindowEx(ctypes.byref(info))
            return True
        except Exception:
            return False


def _run_headless_server(host: str, port: int, open_browser: bool = False) -> None:
    """Run 星屿 · Aether as a 24/7 headless server (e.g. `aether serve`) with QR pairing."""
    import uvicorn
    from backend.remote_access import render_qr_ascii
    from backend.server import app, remote_access

    remote_access.configure_headless(host=host, port=port)
    st = remote_access.get_status()
    local_url = f"http://127.0.0.1:{port}/"
    print("=" * 64)
    print(f"  {APP_TITLE} — Headless Server Mode (aether serve)")
    print(f"  Local URL   : {local_url}")
    if st.get("enabled"):
        print(f"  LAN / Mobile: {st['pair_url']}")
        print(f"  Pair Token  : {remote_access.token}")
        print("\n  Scan with phone / tablet browser (same LAN or VPN):")
        try:
            print(render_qr_ascii(st["pair_url"]))
        except Exception:
            pass
    print("=" * 64, flush=True)
    if open_browser:
        threading.Timer(1.2, lambda: webbrowser.open(local_url)).start()
    uvicorn.run(app, host=host, port=port, log_level="info", loop="asyncio")


def _run_posix_desktop() -> None:
    """Native macOS (WKWebView) / Linux (WebKitGTK) desktop mode with browser fallback."""
    get_default_workspace_dir().mkdir(parents=True, exist_ok=True)
    port = _find_free_port(18765)
    backend_state: dict[str, Any] = {"server": None, "updater": None, "error": None}
    backend_ready = threading.Event()

    def _boot_backend() -> None:
        try:
            import uvicorn
            from backend.server import app, updater

            backend_state["updater"] = updater
            config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", loop="asyncio")
            server = uvicorn.Server(config)
            backend_state["server"] = server
            threading.Thread(target=server.run, daemon=True).start()
            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.02)
        except Exception as exc:
            backend_state["error"] = exc
        finally:
            backend_ready.set()

    threading.Thread(target=_boot_backend, daemon=True).start()
    backend_ready.wait(timeout=15.0)
    if backend_state.get("error") is not None:
        raise backend_state["error"]

    url = f"http://127.0.0.1:{port}/"
    try:
        import webview

        class _PosixBridge:
            def __init__(self) -> None:
                self._main_window: Any = None
                self._remote_windows: dict[str, Any] = {}
                self._remote_seq: int = 0

            def clipboard_read(self) -> str:
                return _posix_clipboard_read()

            def clipboard_write(self, text: str = "") -> bool:
                return _posix_clipboard_write(text)

            def pick_files(self) -> list[str]:
                if not self._main_window:
                    return []
                res = self._main_window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=True)
                return list(res) if res else []

            def pick_folder(self) -> str:
                if not self._main_window:
                    return ""
                res = self._main_window.create_file_dialog(webview.FOLDER_DIALOG)
                return res[0] if res else ""

            def open_browser_window(self, target_url: str) -> bool:
                webbrowser.open(target_url)
                return True

            def open_remote_host_window(
                self, url: str = "", title: str = "星屿 · 远端主机", new_window: bool = False, slot_key: str = ""
            ) -> bool:
                target = (url or "").strip()
                if not target:
                    return False
                if not target.startswith(("http://", "https://")):
                    target = "http://" + target
                try:
                    for k in list(self._remote_windows.keys()):
                        if not _is_webview_window_alive(self._remote_windows.get(k)):
                            self._remote_windows.pop(k, None)
                    key = (slot_key or "").strip()
                    if not new_window and key and key in self._remote_windows:
                        existing = self._remote_windows[key]
                        if _is_webview_window_alive(existing):
                            existing.load_url(target)
                            return True
                    self._remote_seq += 1
                    store_key = key if (not new_window and key) else f"side_{self._remote_seq}"
                    w = webview.create_window(
                        (title or "星屿 · 远端主机").strip()[:64],
                        url=target,
                        js_api=self,
                        width=1280,
                        height=840,
                        resizable=True,
                    )
                    self._remote_windows[store_key] = w
                    try:
                        w.events.closed += lambda k=store_key, ref=w: self._remote_windows.pop(k, None) if self._remote_windows.get(k) is ref else None
                    except Exception:
                        pass
                    return True
                except Exception:
                    webbrowser.open(target)
                    return True

        bridge = _PosixBridge()
        win = webview.create_window(
            APP_TITLE,
            url=url,
            js_api=bridge,
            width=DEFAULT_LOGICAL_W,
            height=DEFAULT_LOGICAL_H,
            min_size=(MIN_WIN_W, MIN_WIN_H),
            resizable=True,
        )
        bridge._main_window = win
        upd = backend_state.get("updater")
        if upd is not None:
            upd.set_shutdown_callback(lambda: win.destroy())
        webview.start(debug=False)
    except Exception:
        # Graceful fallback on Linux desktops without WebKitGTK installed
        print(f"{APP_TITLE} running at {url} (opening system browser…)", flush=True)
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1.0)
        except KeyboardInterrupt:
            pass
    finally:
        srv = backend_state.get("server")
        if srv is not None:
            try:
                srv.should_exit = True
            except Exception:
                pass
        os._exit(0)


def main() -> None:
    if _CLI_ARGS.serve:
        _run_headless_server(_CLI_ARGS.host, _CLI_ARGS.port, _CLI_ARGS.open_browser)
        return
    if not IS_WIN:
        _run_posix_desktop()
        return

    global _OWN_HWND, _WINDOW_POSITIONED, _LAST_NORMAL_BOUNDS

    _set_app_user_model_id()
    WEBVIEW_STORAGE.mkdir(parents=True, exist_ok=True)
    get_default_workspace_dir().mkdir(parents=True, exist_ok=True)

    # Resolve target physical bounds BEFORE booting UI so window spawns right in place
    init_x, init_y, init_w, init_h, init_max = _resolve_initial_bounds()
    _LAST_NORMAL_BOUNDS = (init_x, init_y, init_w, init_h)
    scale = _get_primary_dpi_scale()
    logical_x = int(round(init_x / scale))
    logical_y = int(round(init_y / scale))
    logical_w = max(640, int(round(init_w / scale)))
    logical_h = max(480, int(round(init_h / scale)))
    min_logical_w = min(MIN_WIN_W, logical_w)
    min_logical_h = min(MIN_WIN_H, logical_h)

    port = _find_free_port(18765)
    backend_state: dict[str, Any] = {
        "server": None,
        "updater": None,
        "codex": None,
        "agy": None,
        "store": None,
        "error": None,
    }
    backend_ready = threading.Event()

    def _boot_backend() -> None:
        """Import FastAPI/uvicorn and bind 127.0.0.1 in parallel with WebView2/CLR startup."""
        try:
            import uvicorn
            from backend.server import agy, app, codex, store, updater

            backend_state["updater"] = updater
            backend_state["codex"] = codex
            backend_state["agy"] = agy
            backend_state["store"] = store

            config = uvicorn.Config(
                app, host="127.0.0.1", port=port, log_level="warning", loop="asyncio"
            )
            server = uvicorn.Server(config)
            backend_state["server"] = server
            t_srv = threading.Thread(target=server.run, daemon=True)
            t_srv.start()

            deadline = time.monotonic() + 15.0
            while time.monotonic() < deadline:
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    if s.connect_ex(("127.0.0.1", port)) == 0:
                        break
                time.sleep(0.015)
        except Exception as exc:
            backend_state["error"] = exc
        finally:
            backend_ready.set()

    threading.Thread(target=_boot_backend, daemon=True).start()

    def _fast_cleanup_and_exit(*, hard_exit: bool = True) -> None:
        """Reap child engine subprocesses, flush SQLite, release mutex, and exit cleanly without CLR hang."""
        _release_single_instance_mutex()
        srv = backend_state.get("server")
        if srv is not None:
            try:
                srv.should_exit = True
            except Exception:
                pass
        for key in ("codex", "agy"):
            adapter = backend_state.get(key)
            proc = getattr(adapter, "_proc", None) if adapter is not None else None
            if proc is not None and getattr(proc, "returncode", None) is None:
                try:
                    proc.terminate()
                except Exception:
                    pass
                try:
                    proc.kill()
                except Exception:
                    pass
        st = backend_state.get("store")
        if st is not None:
            try:
                conn = getattr(st, "_conn", None)
                if conn is not None:
                    conn.close()
            except Exception:
                pass
        if hard_exit:
            os._exit(0)

    def _arm_exit_watchdog() -> None:
        if _EXIT_STARTED.is_set():
            return
        _EXIT_STARTED.set()
        # Guarantee Aether.exe finishes within 300ms even if WebView2 / pythonnet CLR stalls on Exit()
        wd = threading.Timer(0.30, lambda: _fast_cleanup_and_exit(hard_exit=True))
        wd.daemon = True
        wd.start()

    import webview

    bridge = DesktopBridge(on_request_close=_arm_exit_watchdog)
    win = webview.create_window(
        APP_TITLE,
        html=_SPLASH_HTML,
        js_api=bridge,
        x=logical_x,
        y=logical_y,
        width=logical_w,
        height=logical_h,
        min_size=(min_logical_w, min_logical_h),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=True,
        background_color="#f6f6f4",
    )
    bridge._main_window = win

    def _capture_own_hwnd() -> int:
        global _OWN_HWND
        try:
            native = getattr(win, "native", None)
            if native is not None and getattr(native, "Handle", None) is not None:
                h = int(native.Handle.ToInt32())
                if h:
                    _OWN_HWND = h
                    return h
        except Exception:
            pass
        return _get_hwnd()

    def _apply_initial_bounds(*, apply_maximize: bool) -> None:
        global _WINDOW_POSITIONED
        hwnd = _capture_own_hwnd()
        if not hwnd:
            return
        user32 = ctypes.windll.user32
        SWP_FLAGS = 0x0004 | 0x0010  # NOZORDER | NOACTIVATE
        user32.SetWindowPos(hwnd, 0, init_x, init_y, init_w, init_h, SWP_FLAGS)
        if apply_maximize:
            if init_max:
                user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            _WINDOW_POSITIONED = True

    def _on_before_show() -> None:
        _apply_initial_bounds(apply_maximize=False)
        _apply_native_window_chrome(dark=False)

    def _on_shown() -> None:
        _apply_initial_bounds(apply_maximize=True)
        _apply_native_window_chrome(dark=False)

    def _on_closing() -> None:
        hwnd = _capture_own_hwnd()
        _save_window_state(hwnd)
        _release_single_instance_mutex()
        if hwnd:
            try:
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE for instant visual close
            except Exception:
                pass
        _arm_exit_watchdog()

    def _on_closed() -> None:
        _release_single_instance_mutex()
        _arm_exit_watchdog()

    def _graceful_shutdown_for_update() -> None:
        _save_window_state(_capture_own_hwnd())
        _release_single_instance_mutex()
        _arm_exit_watchdog()
        try:
            win.destroy()
        except Exception:
            pass

    def _on_webview_ready() -> None:
        win.events.loaded.wait(10)
        _disable_webview2_autofill(win)
        backend_ready.wait(timeout=15.0)
        upd = backend_state.get("updater")
        if upd is not None:
            upd.set_shutdown_callback(_graceful_shutdown_for_update)
        if backend_state.get("error") is None:
            try:
                win.load_url(f"http://127.0.0.1:{port}/")
            except Exception:
                pass

    win.events.before_show += _on_before_show
    win.events.shown += _on_shown
    win.events.loaded += lambda: _disable_webview2_autofill(win)
    win.events.closing += _on_closing
    win.events.closed += _on_closed
    win.events.moved += lambda *_: _schedule_save_window_state()
    win.events.resized += lambda *_: _schedule_save_window_state()

    webview.start(
        func=_on_webview_ready,
        gui="edgechromium",
        debug=False,
        private_mode=False,
        storage_path=str(WEBVIEW_STORAGE),
        icon=str(ICON_PATH) if ICON_PATH.is_file() else None,
    )
    _fast_cleanup_and_exit(hard_exit=True)


if __name__ == "__main__":
    main()
