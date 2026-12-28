# -*- mode: python ; coding: utf-8 -*-
"""Cross-platform PyInstaller spec for building standalone 星屿 · Aether (Windows / macOS / Linux)."""

import re
import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

ROOT = Path(SPECPATH).resolve().parent

_ver_text = (ROOT / "backend" / "version.py").read_text(encoding="utf-8-sig")
_ver_m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', _ver_text)
APP_VERSION = _ver_m.group(1) if _ver_m else "2.0.0"

datas = [
    (str(ROOT / "frontend"), "frontend"),
    (str(ROOT / "backend"), "app_code/backend"),
]
binaries = []
hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops",
    "uvicorn.loops.auto",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols",
    "uvicorn.protocols.http",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.httptools_impl",
    "uvicorn.protocols.websockets",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.protocols.websockets.websockets_impl",
    "uvicorn.lifespan",
    "uvicorn.lifespan.on",
    "uvicorn.lifespan.off",
    "multipart",
    "python_multipart",
    "edge_tts",
    "speech_recognition",
    "httpx",
    "websockets",
    "aiohttp",
    "backend",
    "backend.server",
    "backend.store",
    "backend.paths",
    "backend.version",
    "backend.updater",
    "backend.platform_compat",
    "backend.worktree_mgr",
    "backend.engineering_ops",
    "backend.workspace_hub",
    "backend.remote_access",
    "backend.browser_proxy",
    "backend.account_pool",
    "backend.wsl_agy",
    "backend.cli_installer",
    "backend.attachments",
    "backend.codex_adapter",
    "backend.agy_adapter",
    "backend.extra_engines",
    "backend.coordinator",
    "backend.voice",
    "backend.live_realtime",
]

if IS_WIN:
    hiddenimports.append("winreg")
    _collect_pkgs = ("webview", "pythonnet", "clr_loader")
elif IS_MAC:
    hiddenimports += ["objc", "Foundation", "AppKit", "Cocoa", "WebKit"]
    _collect_pkgs = ("webview",)
else:
    _collect_pkgs = ("webview",)

for pkg in _collect_pkgs:
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception:
        pass

datas += collect_data_files("certifi")
hiddenimports += collect_submodules("uvicorn")

a = Analysis(
    [str(ROOT / "launch.pyw")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "scipy", "pandas", "PIL", "google_antigravity"],
    noarchive=False,
)

pyz = PYZ(a.pure)

_icon = str(ROOT / "frontend" / "aether.ico") if IS_WIN and (ROOT / "frontend" / "aether.ico").exists() else None
_icns = ROOT / "frontend" / "aether.icns"
if IS_MAC and _icns.exists():
    _icon = str(_icns)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Aether",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=(not IS_WIN and not IS_MAC),
    disable_windowed_traceback=False,
    icon=_icon,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Aether",
)

if IS_MAC:
    app = BUNDLE(
        coll,
        name="Aether.app",
        icon=_icon,
        bundle_identifier="io.aetherdesk.aether",
        info_plist={
            "CFBundleDisplayName": "星屿 · Aether",
            "CFBundleName": "Aether",
            "CFBundleShortVersionString": APP_VERSION,
            "CFBundleVersion": APP_VERSION,
            "NSHighResolutionCapable": True,
            "LSMinimumSystemVersion": "12.0",
        },
    )
