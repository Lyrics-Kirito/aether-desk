"""Central path resolution for both source mode and frozen Aether.exe builds.

In frozen desktop installations, all app data (`data/`) and the default workspace
(`workspace/`) live directly inside the chosen installation directory for clean,
self-contained file management on any Windows machine (with automatic fallback to
`%LOCALAPPDATA%\\Aether` only if installed into a read-only UAC-protected path).
"""

from __future__ import annotations

import functools
import os
import shutil
import sqlite3
import sys
from pathlib import Path

from .platform_compat import get_user_data_base


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_app_dir() -> Path:
    """Directory containing Aether.exe (frozen) or the repository root (source)."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    if is_frozen():
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def get_frontend_dir() -> Path:
    return get_bundle_dir() / "frontend"


def _ensure_writable_dir(path: Path) -> bool:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".aether_write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return True
    except OSError:
        return False


def _sqlite_safe_copy(src_db: Path, dst_db: Path) -> bool:
    """WAL-safe atomic SQLite snapshot copy using sqlite3 backup API."""
    src_conn: sqlite3.Connection | None = None
    dst_conn: sqlite3.Connection | None = None
    try:
        dst_db.parent.mkdir(parents=True, exist_ok=True)
        src_conn = sqlite3.connect(str(src_db), timeout=5.0)
        dst_conn = sqlite3.connect(str(dst_db), timeout=5.0)
        src_conn.backup(dst_conn)
        dst_conn.commit()
        return True
    except Exception:
        try:
            shutil.copy2(src_db, dst_db)
            return True
        except Exception:
            return False
    finally:
        if dst_conn is not None:
            try:
                dst_conn.close()
            except Exception:
                pass
        if src_conn is not None:
            try:
                src_conn.close()
            except Exception:
                pass


def _migrate_legacy_data_if_needed(target_data_dir: Path) -> None:
    """One-time migration from legacy %LOCALAPPDATA%\\Aether\\data or dev DB when target DB is absent."""
    target_db = target_data_dir / "dual_desk.db"
    if target_db.exists():
        return

    legacy_local = get_user_data_base("Aether") / "data"
    dev_data = Path.home() / ".gemini" / "antigravity" / "scratch" / "dual-agent-desk" / "data"

    candidates = [legacy_local, dev_data]
    for src_dir in candidates:
        try:
            if src_dir.resolve() == target_data_dir.resolve():
                continue
        except OSError:
            pass
        src_db = src_dir / "dual_desk.db"
        if src_db.is_file():
            if _sqlite_safe_copy(src_db, target_db):
                # Also migrate uploaded files if present and target uploads folder is empty
                src_uploads = src_dir / "uploads"
                dst_uploads = target_data_dir / "uploads"
                if src_uploads.is_dir():
                    try:
                        dst_uploads.mkdir(parents=True, exist_ok=True)
                        if not any(dst_uploads.iterdir()):
                            for item in src_uploads.iterdir():
                                dst_item = dst_uploads / item.name
                                if item.is_file() and not dst_item.exists():
                                    shutil.copy2(item, dst_item)
                    except OSError:
                        pass
                break


@functools.lru_cache(maxsize=1)
def get_data_dir() -> Path:
    env_data = os.environ.get("AETHER_DATA_DIR", "").strip()
    if env_data:
        d = Path(env_data).expanduser()
        d.mkdir(parents=True, exist_ok=True)
        return d

    if is_frozen():
        app_dir = get_app_dir()
        # macOS .app bundles should store mutable data in ~/Library/Application Support/Aether/data
        # so replacing Aether.app never wipes user history or multi-account state.
        in_mac_bundle = sys.platform == "darwin" and ".app/Contents/" in app_dir.as_posix()
        app_data = app_dir / "data"
        if (not in_mac_bundle) and _ensure_writable_dir(app_data):
            base = app_data
        else:
            # Graceful fallback for macOS .app or read-only paths (Program Files / Linux /usr)
            base = get_user_data_base("Aether") / "data"
            base.mkdir(parents=True, exist_ok=True)
        _migrate_legacy_data_if_needed(base)
        return base

    d = Path(__file__).resolve().parent.parent / "data"
    d.mkdir(parents=True, exist_ok=True)
    return d


@functools.lru_cache(maxsize=1)
def get_default_workspace_dir() -> Path:
    """Return a clean, always-existing default workspace folder.

    Frozen Windows builds create and use `<InstallDir>\\workspace` so fresh PCs get a
    self-contained directory right inside the installation folder; macOS `.app` and
    read-only system installs fall back to the per-OS user data workspace.
    """
    env_ws = os.environ.get("AETHER_WORKSPACE_DIR", "").strip()
    if env_ws:
        w = Path(env_ws).expanduser()
        w.mkdir(parents=True, exist_ok=True)
        return w

    if is_frozen():
        app_dir = get_app_dir()
        in_mac_bundle = sys.platform == "darwin" and ".app/Contents/" in app_dir.as_posix()
        app_ws = app_dir / "workspace"
        if (not in_mac_bundle) and _ensure_writable_dir(app_ws):
            return app_ws
        fallback_ws = get_data_dir().parent / "workspace"
        fallback_ws.mkdir(parents=True, exist_ok=True)
        return fallback_ws

    scratch = Path.home() / ".gemini" / "antigravity" / "scratch"
    if scratch.is_dir():
        return scratch
    local_ws = get_app_dir() / "workspace"
    local_ws.mkdir(parents=True, exist_ok=True)
    return local_ws
