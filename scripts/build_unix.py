#!/usr/bin/env python3
"""Cross-platform release packager for 星屿 · Aether on macOS & Linux.

Produces standalone PyInstaller bundles + SHA-256 checksums:
- macOS: `Aether-<ver>-macos-<arch>.dmg` and `Aether-<ver>-macos-<arch>.zip`
- Linux: `Aether-<ver>-linux-<arch>.tar.gz` (includes desktop launcher & headless serve helper)
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import py_compile
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _norm_arch() -> str:
    m = platform.machine().lower()
    if m in ("arm64", "aarch64"):
        return "arm64"
    if m in ("x86_64", "amd64", "x64"):
        return "x86_64"
    return m or "unknown"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(512 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _read_or_update_version(explicit_version: str | None) -> str:
    ver_py = ROOT / "backend" / "version.py"
    text = ver_py.read_text(encoding="utf-8-sig")
    if explicit_version:
        clean = explicit_version.lstrip("vV").strip()
        new_text = re.sub(r'APP_VERSION\s*=\s*"[^"]+"', f'APP_VERSION = "{clean}"', text)
        ver_py.write_text(new_text, encoding="utf-8")
        return clean
    m = re.search(r'APP_VERSION\s*=\s*"([^"]+)"', text)
    if not m:
        raise RuntimeError("Cannot detect APP_VERSION in backend/version.py")
    return m.group(1)


def _write_fingerprints(app_dir: Path, exe_path: Path) -> tuple[str, str]:
    internal = app_dir / "_internal"
    if not internal.is_dir():
        # PyInstaller macOS .app puts internal files in Contents/Frameworks
        alt = app_dir.parent / "Frameworks"
        if alt.is_dir():
            internal = alt
    if not internal.is_dir():
        return "", ""

    entries: list[str] = []
    for p in sorted(internal.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(internal).as_posix()
        if rel.startswith("frontend/") or rel.startswith("app_code/") or rel in (
            "deps_fingerprint.txt",
            "core_fingerprint.txt",
        ):
            continue
        entries.append(f"{rel}:{p.stat().st_size}")

    deps_fp = hashlib.sha256("\n".join(entries).encode("utf-8")).hexdigest().lower()
    (internal / "deps_fingerprint.txt").write_text(deps_fp, encoding="utf-8")

    h = hashlib.sha256()
    h.update(deps_fp.encode("utf-8"))
    if exe_path.is_file():
        with open(exe_path, "rb") as fh:
            for chunk in iter(lambda: fh.read(512 * 1024), b""):
                h.update(chunk)
    core_fp = h.hexdigest().lower()
    (internal / "core_fingerprint.txt").write_text(core_fp, encoding="utf-8")
    return deps_fp, core_fp


def _compile_all_python() -> None:
    targets = [ROOT / "launch.pyw"] + sorted((ROOT / "backend").glob("*.py"))
    for p in targets:
        py_compile.compile(str(p), doraise=True)


def _clean_pycache(base: Path) -> None:
    if not base.exists():
        return
    for d in list(base.rglob("__pycache__")):
        if d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    for f in list(base.rglob("*.pyc")):
        if f.is_file():
            f.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build macOS or Linux standalone package for Aether")
    parser.add_argument("--version", default="", help="Version string (e.g. 2.0.0)")
    args = parser.parse_args()

    if sys.platform == "win32":
        print("Use scripts/build_release.ps1 on Windows.", file=sys.stderr)
        return 1

    os_tag = "macos" if sys.platform == "darwin" else "linux"
    arch = _norm_arch()
    version = _read_or_update_version(args.version or None)
    print(f"=== Building 星屿 · Aether v{version} ({os_tag}-{arch}) ===")

    _compile_all_python()

    dist_dir = ROOT / "dist"
    build_dir = ROOT / "build"
    release_dir = ROOT / "release"
    shutil.rmtree(dist_dir / "Aether", ignore_errors=True)
    shutil.rmtree(dist_dir / "Aether.app", ignore_errors=True)
    shutil.rmtree(build_dir, ignore_errors=True)
    release_dir.mkdir(parents=True, exist_ok=True)

    cmd = [sys.executable, "-m", "PyInstaller", "--clean", "--noconfirm", str(ROOT / "packaging" / "Aether.spec")]
    subprocess.run(cmd, cwd=str(ROOT), check=True)
    shutil.rmtree(build_dir, ignore_errors=True)

    produced: list[Path] = []

    if os_tag == "macos":
        app_bundle = dist_dir / "Aether.app"
        if not app_bundle.is_dir():
            raise RuntimeError(f"Expected macOS bundle missing: {app_bundle}")
        _clean_pycache(app_bundle)
        _write_fingerprints(app_bundle / "Contents" / "MacOS", app_bundle / "Contents" / "MacOS" / "Aether")

        zip_path = release_dir / f"Aether-{version}-macos-{arch}.zip"
        if zip_path.exists():
            zip_path.unlink()
        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(app_bundle), str(zip_path)],
            check=True,
        )
        produced.append(zip_path)

        if shutil.which("hdiutil"):
            dmg_path = release_dir / f"Aether-{version}-macos-{arch}.dmg"
            if dmg_path.exists():
                dmg_path.unlink()
            stage = Path(tempfile.mkdtemp(prefix="aether_dmg_"))
            try:
                subprocess.run(["ditto", str(app_bundle), str(stage / "Aether.app")], check=True)
                os.symlink("/Applications", stage / "Applications")
                subprocess.run(
                    [
                        "hdiutil",
                        "create",
                        "-volname",
                        f"Aether {version}",
                        "-srcfolder",
                        str(stage),
                        "-ov",
                        "-format",
                        "UDZO",
                        str(dmg_path),
                    ],
                    check=True,
                )
                produced.append(dmg_path)
            finally:
                shutil.rmtree(stage, ignore_errors=True)
    else:
        linux_dir = dist_dir / "Aether"
        if not linux_dir.is_dir():
            raise RuntimeError(f"Expected Linux dist folder missing: {linux_dir}")
        _clean_pycache(linux_dir)
        exe_path = linux_dir / "Aether"
        exe_path.chmod(exe_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        _write_fingerprints(linux_dir, exe_path)

        # Add convenient headless server launcher script + desktop entry template
        serve_sh = linux_dir / "aether-serve.sh"
        serve_sh.write_text(
            "#!/usr/bin/env bash\n"
            'DIR="$(cd "$(dirname "$0")" && pwd)"\n'
            'exec "$DIR/Aether" serve "$@"\n',
            encoding="utf-8",
        )
        serve_sh.chmod(0o755)

        desktop_file = linux_dir / "aether.desktop"
        desktop_file.write_text(
            "[Desktop Entry]\n"
            "Type=Application\n"
            "Name=Aether (星屿)\n"
            "Comment=Multi-Agent Collaborative Workspace\n"
            "Exec=Aether\n"
            "Terminal=false\n"
            "Categories=Development;Utility;\n",
            encoding="utf-8",
        )

        tar_path = release_dir / f"Aether-{version}-linux-{arch}.tar.gz"
        if tar_path.exists():
            tar_path.unlink()
        with tarfile.open(tar_path, "w:gz") as tf:
            tf.add(linux_dir, arcname=f"Aether-{version}-linux-{arch}")
        produced.append(tar_path)

    sum_path = release_dir / f"SHA256SUMS-{os_tag}-{arch}.txt"
    lines = [f"{_sha256_file(p)}  {p.name}" for p in produced]
    sum_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("BUILD SUCCESSFUL:")
    for p in produced:
        print(f"  {p} ({p.stat().st_size / (1024 * 1024):.2f} MB)")
    print(f"  {sum_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
