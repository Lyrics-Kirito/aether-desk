"""Standalone Frameless Windows Desktop Launcher for 星屿 · Aether (FastAPI + Edge WebView2)."""

from __future__ import annotations

import ctypes
import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

APP_TITLE = "星屿 · Aether"
APP_USER_MODEL_ID = "Aether.StarIsle.Desktop.1"
SINGLE_INSTANCE_MUTEX = "Local\\AetherStarIsleSingleInstance_8E92D6F4"
_ICON_HANDLES: list[int] = []
_MUTEX_HANDLE: int = 0


def _get_hwnd() -> int:
    try:
        return int(ctypes.windll.user32.FindWindowW(None, APP_TITLE) or 0)
    except Exception:
        return 0


def _acquire_single_instance() -> bool:
    """Ensure only one Aether desktop window runs at a time; focus existing window if open."""
    global _MUTEX_HANDLE
    if os.environ.get("AETHER_ALLOW_MULTI") == "1":
        return True
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        handle = kernel32.CreateMutexW(None, False, SINGLE_INSTANCE_MUTEX)
        last_err = ctypes.get_last_error()
        _MUTEX_HANDLE = int(handle or 0)
        if last_err == 183:  # ERROR_ALREADY_EXISTS
            hwnd = _get_hwnd()
            if hwnd:
                user32 = ctypes.windll.user32
                if user32.IsIconic(hwnd):
                    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                else:
                    user32.ShowWindow(hwnd, 5)  # SW_SHOW
                user32.SetForegroundWindow(hwnd)
            return False
    except Exception:
        pass
    return True


if __name__ == "__main__" and not _acquire_single_instance():
    sys.exit(0)


def _install_hotpatch_loader() -> None:
    """In frozen builds, load `backend.*` from `_internal/app_code/backend` first
    so ~100KB micro hot-patches update all Python backend code without replacing Aether.exe!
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

import uvicorn  # noqa: E402
import webview  # noqa: E402

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from backend.paths import get_data_dir, get_default_workspace_dir, get_frontend_dir  # noqa: E402
from backend.server import app, updater  # noqa: E402

ICON_PATH = get_frontend_dir() / "aether.ico"
WEBVIEW_STORAGE = get_data_dir() / "webview_profile"


def _set_app_user_model_id() -> None:
    """Separate taskbar button from python.exe so Windows 11 displays our custom icon."""
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def _find_free_port(preferred: int = 18765) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _apply_native_window_chrome(dark: bool = False) -> None:
    """Apply custom .ico taskbar icon, Win11 rounded corners, and theme hint."""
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
        dwmapi = ctypes.windll.dwmapi
        val_dark = ctypes.c_int(1 if dark else 0)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val_dark), ctypes.sizeof(val_dark))
        val_round = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(val_round), ctypes.sizeof(val_round))
    except Exception:
        pass


class DesktopBridge:
    """Exposed as `window.pywebview.api` inside WebView2.
    Keep internal handles prefixed with `_` so pywebview never serializes WinForms objects.
    """

    def __init__(self) -> None:
        self._main_window: webview.Window | None = None
        self._browser_win: webview.Window | None = None
        self._drag_lock = threading.Lock()

    def set_titlebar_theme(self, dark: bool = False) -> bool:
        _apply_native_window_chrome(dark=bool(dark))
        return True

    def win_minimize(self) -> bool:
        hwnd = _get_hwnd()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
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
        user32.ShowWindow(hwnd, 9 if is_max else 3)  # SW_RESTORE : SW_MAXIMIZE
        return not is_max

    def win_is_maximized(self) -> bool:
        hwnd = _get_hwnd()
        return bool(ctypes.windll.user32.IsZoomed(hwnd)) if hwnd else False

    def win_close(self) -> bool:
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
        try:
            user32 = ctypes.windll.user32
            pt = _POINT()
            rect = _RECT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.GetWindowRect(hwnd, ctypes.byref(rect))
            start_cx, start_cy = pt.x, pt.y
            start_l, start_t = rect.left, rect.top
            was_max = bool(user32.IsZoomed(hwnd))
            moved = False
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
                    user32.ShowWindow(hwnd, 3)  # SW_MAXIMIZE
            return True
        except Exception:
            return False
        finally:
            self._drag_lock.release()

    def win_start_resize(self, edge: str = "se") -> bool:
        """Buttery 200Hz native physical-pixel resize on all 8 edges & corners."""
        hwnd = _get_hwnd()
        if not hwnd:
            return False
        if not self._drag_lock.acquire(blocking=False):
            return False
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
            min_w, min_h = 920, 600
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
                time.sleep(0.005)
            return True
        except Exception:
            return False
        finally:
            self._drag_lock.release()

    def pick_files(self) -> list[str]:
        if not self._main_window:
            return []
        res = self._main_window.create_file_dialog(
            webview.FileDialog.OPEN, allow_multiple=True
        )
        return list(res) if res else []

    def pick_folder(self) -> str:
        if not self._main_window:
            return ""
        res = self._main_window.create_file_dialog(webview.FileDialog.FOLDER)
        if res and len(res) > 0:
            return str(res[0])
        return ""

    def open_browser_window(self, url: str = "https://www.google.com") -> bool:
        target = url.strip() or "about:blank"
        if not target.startswith(("http://", "https://", "about:")):
            target = "https://" + target
        try:
            if self._browser_win is not None:
                try:
                    self._browser_win.load_url(target)
                    return True
                except Exception:
                    self._browser_win = None
            self._browser_win = webview.create_window(
                "星屿 · 共享视窗",
                url=target,
                width=1180,
                height=780,
                resizable=True,
            )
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


def main() -> None:
    _set_app_user_model_id()
    WEBVIEW_STORAGE.mkdir(parents=True, exist_ok=True)
    get_default_workspace_dir().mkdir(parents=True, exist_ok=True)
    port = _find_free_port(18765)
    config = uvicorn.Config(
        app, host="127.0.0.1", port=port, log_level="warning", loop="asyncio"
    )
    server = uvicorn.Server(config)
    t = threading.Thread(target=server.run, daemon=True)
    t.start()

    for _ in range(40):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.1)

    bridge = DesktopBridge()
    win = webview.create_window(
        APP_TITLE,
        url=f"http://127.0.0.1:{port}/",
        js_api=bridge,
        width=1380,
        height=880,
        min_size=(920, 600),
        resizable=True,
        frameless=True,
        easy_drag=False,
        shadow=True,
        background_color="#f6f6f4",
    )
    bridge._main_window = win

    def _graceful_shutdown_for_update() -> None:
        try:
            server.should_exit = True
        except Exception:
            pass
        try:
            win.destroy()
        except Exception:
            pass

    updater.set_shutdown_callback(_graceful_shutdown_for_update)

    def _on_shown() -> None:
        _apply_native_window_chrome(dark=False)

    win.events.shown += _on_shown
    webview.start(
        gui="edgechromium",
        debug=False,
        private_mode=False,
        storage_path=str(WEBVIEW_STORAGE),
        icon=str(ICON_PATH) if ICON_PATH.is_file() else None,
    )
    server.should_exit = True


if __name__ == "__main__":
    main()
