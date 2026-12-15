"""Smart Attachment Router for cross-engine large files and local paths.

Prevents upload-size mismatches (e.g. 100 MB files) between Codex and Antigravity:
- Small images (<= 8 MB): passed inline as native multimodal image inputs to both engines.
- Large files / directories / arbitrary local paths: kept zero-copy on local disk and
  injected with exact absolute path + metadata summary so both Codex and Antigravity
  read them via their native local filesystem/shell/Python tools without size failures.
"""

from __future__ import annotations

import base64
import mimetypes
import os
import subprocess
import uuid
from pathlib import Path
from typing import Any

from .paths import get_data_dir

UPLOAD_DIR = get_data_dir() / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

INLINE_IMAGE_MAX_BYTES = 8 * 1024 * 1024  # 8 MB safe multimodal threshold for both engines
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
TEXT_PREVIEW_EXTS = {
    ".txt", ".md", ".py", ".js", ".ts", ".tsx", ".jsx", ".json", ".yaml", ".yml",
    ".toml", ".csv", ".tsv", ".log", ".c", ".cpp", ".h", ".go", ".rs", ".java",
    ".m", ".html", ".css", ".sql", ".xml", ".ini", ".cfg", ".sh", ".ps1", ".bat",
}


def human_size(size: int) -> str:
    val = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if val < 1024 or unit == "GB":
            return f"{val:.1f} {unit}" if unit != "B" else f"{int(val)} B"
        val /= 1024
    return f"{size} B"


def inspect_local_path(raw_path: str) -> dict[str, Any]:
    """Build a uniform attachment descriptor for any local file or directory."""
    p = Path(raw_path).expanduser().resolve()
    exists = p.exists()
    is_dir = p.is_dir() if exists else False
    size = 0
    ext = p.suffix.lower()
    mime, _ = mimetypes.guess_type(str(p))
    mime = mime or ("inode/directory" if is_dir else "application/octet-stream")
    summary = ""
    is_inline_image = False

    if exists and not is_dir:
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        if ext in IMAGE_EXTS and 0 < size <= INLINE_IMAGE_MAX_BYTES:
            is_inline_image = True
        elif ext in TEXT_PREVIEW_EXTS and size > 0:
            try:
                with open(p, "rb") as fh:
                    sample = fh.read(4096)
                lines = sample.count(b"\n")
                if size <= 4096:
                    summary = f"文本文件，约 {lines + 1} 行"
                else:
                    summary = f"较大文本/代码文件（{human_size(size)}），建议用本地工具分段读取"
            except OSError:
                pass
        elif size > INLINE_IMAGE_MAX_BYTES:
            summary = f"大文件（{human_size(size)}），已自动采用本地路径直读模式，避免模型附件体积超限"
    elif is_dir:
        try:
            entries = list(os.scandir(p))
            summary = f"本地目录，包含 {len(entries)} 个顶层项"
        except OSError:
            summary = "本地目录"

    return {
        "id": uuid.uuid4().hex[:10],
        "name": p.name or str(p),
        "path": str(p),
        "exists": exists,
        "is_dir": is_dir,
        "size": size,
        "size_label": "文件夹" if is_dir else human_size(size),
        "mime": mime,
        "ext": ext,
        "is_inline_image": is_inline_image,
        "routing_mode": "inline_image" if is_inline_image else "local_path_tool",
        "summary": summary,
    }


def save_uploaded_bytes(filename: str, data: bytes) -> dict[str, Any]:
    """Save an uploaded/pasted file (e.g. screenshot or browser upload) to local disk."""
    safe_name = Path(filename or "upload.bin").name
    safe_name = "".join(c if c not in '<>:"/\\|?*' else "_" for c in safe_name)
    unique = f"{uuid.uuid4().hex[:8]}_{safe_name}"
    dest = UPLOAD_DIR / unique
    dest.write_bytes(data)
    return inspect_local_path(str(dest))


def format_attachments_for_prompt(attachments: list[dict[str, Any]]) -> str:
    """Render a clean attachment manifest block that both Codex and Antigravity can read."""
    if not attachments:
        return ""
    lines = ["[附加本地文件 / 路径清单（请直接通过本地文件或命令工具按需读取，勿假设内容已全部内联）]"]
    for att in attachments:
        kind = "目录" if att.get("is_dir") else ("图片" if att.get("is_inline_image") else "文件")
        note = f" — {att['summary']}" if att.get("summary") else ""
        lines.append(f"- ({kind}) `{att['path']}` [{att.get('size_label', '')}]{note}")
    return "\n".join(lines)


def read_image_base64(path: str) -> tuple[str, str] | None:
    """Return (mime_type, base64_str) for inline-eligible images."""
    p = Path(path)
    if not p.is_file():
        return None
    try:
        size = p.stat().st_size
        if size <= 0 or size > INLINE_IMAGE_MAX_BYTES:
            return None
        mime, _ = mimetypes.guess_type(str(p))
        mime = mime or "image/png"
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return mime, b64
    except OSError:
        return None


def reveal_in_explorer(raw_path: str) -> bool:
    p = Path(raw_path).expanduser().resolve()
    if not p.exists():
        if p.parent.exists():
            subprocess.Popen(["explorer.exe", str(p.parent)])
            return True
        return False
    if p.is_dir():
        subprocess.Popen(["explorer.exe", str(p)])
    else:
        subprocess.Popen(["explorer.exe", f"/select,{p}"])
    return True


def open_with_default_app(raw_path: str) -> bool:
    p = Path(raw_path).expanduser().resolve()
    if not p.exists():
        return False
    os.startfile(str(p))  # type: ignore[attr-defined]
    return True
