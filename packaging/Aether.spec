# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for building standalone native Aether.exe (星屿 · Aether)."""

from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_data_files, collect_submodules

ROOT = Path(SPECPATH).resolve().parent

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
    "winreg",
    "backend",
    "backend.server",
    "backend.store",
    "backend.paths",
    "backend.version",
    "backend.updater",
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

for pkg in ("webview", "pythonnet", "clr_loader"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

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
    console=False,
    disable_windowed_traceback=False,
    icon=str(ROOT / "frontend" / "aether.ico"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Aether",
)
