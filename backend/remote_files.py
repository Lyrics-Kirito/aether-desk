"""Cross-Platform Remote File Explorer & Multi-Format Online Preview Engine (100% Pure Stdlib).

Enables mobile apps (Android / iPhone / iPad) and remote desktop browsers to:
- Browse host PC workspaces & referenced files by default (Option A security model),
  or browse all host drives & folders read-only when explicitly unlocked on the host desktop.
- Preview documents online WITHOUT downloading:
  * Images (PNG/JPG/WebP/GIF/SVG/BMP/ICO)
  * Markdown (.md)
  * Code / text / logs / JSON / YAML / MATLAB (.m) / LaTeX (.tex) (UTF-8 + GBK fallback)
  * Spreadsheets (.csv, .tsv, .xlsx) -> structured HTML/JSON tables
  * Word documents (.docx) -> semantic headings, paragraphs & tables
  * PowerPoint decks (.pptx) -> slide-by-slide structured cards
  * HTML pages (.html/.htm) -> live sandboxed rendering
  * PDF (.pdf), Audio (.mp3/.wav/.m4a/.ogg/.flac), Video (.mp4/.webm/.mov) -> HTTP Range streaming
  * ZIP archives (.zip) -> inspectable file listing
- Download any allowed file to the remote device's local storage with UTF-8 RFC 5987 filenames.
- Upload files/photos from remote devices into an allowed host directory (never allows remote deletion).
"""

from __future__ import annotations

import csv
import html
import io
import mimetypes
import os
import re
import string
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .attachments import UPLOAD_DIR, human_size
from .platform_compat import is_macos, is_windows
from .store import Store

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg", ".ico"}
MARKDOWN_EXTS = {".md", ".markdown", ".mdx"}
HTML_EXTS = {".html", ".htm"}
PDF_EXTS = {".pdf"}
CSV_EXTS = {".csv", ".tsv"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac", ".opus"}
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".m4v", ".ogv"}
CODE_EXTS = {
    ".txt", ".log", ".py", ".pyw", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".json", ".jsonl", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env",
    ".css", ".scss", ".less", ".xml", ".sql", ".sh", ".bash", ".zsh", ".ps1", ".bat", ".cmd",
    ".c", ".h", ".cpp", ".hpp", ".cc", ".cxx", ".cs", ".java", ".kt", ".go", ".rs",
    ".rb", ".php", ".swift", ".m", ".mm", ".r", ".jl", ".lua", ".dart", ".vue", ".svelte",
    ".tex", ".bib", ".cls", ".sty", ".cmake", ".dockerfile", ".gitignore", ".editorconfig",
}

MAX_TEXT_PREVIEW_BYTES = 384 * 1024  # 384 KB safe cap for mobile preview
MAX_OFFICE_PARSE_BYTES = 25 * 1024 * 1024  # 25 MB cap for in-memory zip XML parsing


def _norm_case(p: Path) -> str:
    s = str(p.resolve())
    return s.lower() if is_windows() else s


def _is_under_dir(target: Path, parent: Path) -> bool:
    try:
        t = target.resolve()
        p = parent.resolve()
    except Exception:
        return False
    if is_windows():
        ts = str(t).lower().rstrip("\\")
        ps = str(p).lower().rstrip("\\")
        return ts == ps or ts.startswith(ps + "\\")
    try:
        t.relative_to(p)
        return True
    except ValueError:
        return False


def get_allowed_workspace_dirs(store: Store) -> list[Path]:
    dirs: list[Path] = []
    seen: set[str] = set()

    def _add(p: Path) -> None:
        try:
            r = p.expanduser().resolve()
            key = _norm_case(r)
            if key not in seen and r.is_dir():
                seen.add(key)
                dirs.append(r)
        except Exception:
            pass

    for rm in store.list_rooms():
        ws = (rm.get("workspace_dir") or "").strip()
        if ws:
            _add(Path(ws))
    _add(UPLOAD_DIR)
    return dirs


def is_path_allowed(
    raw_path: str,
    store: Store,
    *,
    is_local: bool,
    allow_full_fs: bool,
) -> tuple[bool, Path | None, str]:
    """Validate Option-A remote file access boundaries cleanly."""
    clean = (raw_path or "").strip()
    if not clean:
        return False, None, "路径不能为空"
    try:
        target = Path(clean).expanduser().resolve()
    except Exception:
        return False, None, "无效的文件路径"

    if is_local or allow_full_fs:
        return True, target, ""

    # Option A default: allow any active/saved room workspace, uploads dir, or chat-referenced file
    for root in get_allowed_workspace_dirs(store):
        if _is_under_dir(target, root):
            return True, target, ""

    if target.is_file() and store.is_path_referenced(str(target)):
        return True, target, ""

    return (
        False,
        target,
        "当前仅允许远程访问工作区及对话内提及的文件。如需浏览主电脑全部目录，请在主电脑「📱 远程连入」弹窗中开启「允许远程浏览主电脑全部盘符」。",
    )


def classify_preview_kind(path: Path) -> str:
    if path.is_dir():
        return "dir"
    ext = path.suffix.lower()
    name_low = path.name.lower()
    if ext in IMAGE_EXTS:
        return "image"
    if ext in MARKDOWN_EXTS:
        return "markdown"
    if ext in HTML_EXTS:
        return "html"
    if ext in PDF_EXTS:
        return "pdf"
    if ext in CSV_EXTS:
        return "csv"
    if ext == ".docx":
        return "office_docx"
    if ext == ".xlsx":
        return "office_xlsx"
    if ext == ".pptx":
        return "office_pptx"
    if ext in AUDIO_EXTS:
        return "audio"
    if ext in VIDEO_EXTS:
        return "video"
    if ext == ".zip":
        return "zip"
    if ext in CODE_EXTS or name_low in ("makefile", "dockerfile", "license", "readme", "procfile"):
        return "code"
    return "binary"


def _list_windows_drives() -> list[dict[str, str]]:
    drives: list[dict[str, str]] = []
    if not is_windows():
        return drives
    for ch in string.ascii_uppercase:
        root = f"{ch}:\\"
        if os.path.exists(root):
            drives.append({"label": f"{ch}: 盘", "path": root, "kind": "drive"})
    return drives


def get_fs_roots(
    store: Store,
    *,
    room_id: str = "",
    is_local: bool = False,
    allow_full_fs: bool = False,
) -> dict[str, Any]:
    """Return clickable quick-jump root folders for the File Explorer panel."""
    roots: list[dict[str, str]] = []
    seen: set[str] = set()

    def _add(label: str, path_obj: Path, kind: str) -> None:
        try:
            r = path_obj.expanduser().resolve()
            key = _norm_case(r)
            if key not in seen and r.is_dir():
                seen.add(key)
                roots.append({"label": label, "path": str(r), "kind": kind})
        except Exception:
            pass

    active_ws = ""
    if room_id:
        rm = store.get_room(room_id)
        if rm and rm.get("workspace_dir"):
            active_ws = str(Path(rm["workspace_dir"]).expanduser().resolve())
            _add("当前工作区", Path(active_ws), "workspace")

    for rm in store.list_rooms():
        ws = (rm.get("workspace_dir") or "").strip()
        if ws:
            p = Path(ws)
            _add(f"工作区 · {p.name or ws}", p, "workspace")

    _add("已上传文件", UPLOAD_DIR, "uploads")

    full_access = bool(is_local or allow_full_fs)
    if full_access:
        home = Path.home()
        for lbl, sub in (("桌面", "Desktop"), ("文档", "Documents"), ("下载", "Downloads")):
            _add(lbl, home / sub, "shortcut")
        _add("用户主目录", home, "home")
        if is_windows():
            for d in _list_windows_drives():
                key = d["path"].lower()
                if key not in seen:
                    seen.add(key)
                    roots.append(d)
        elif is_macos():
            _add("外接卷 (/Volumes)", Path("/Volumes"), "drive")
            _add("根目录 (/)", Path("/"), "drive")
        else:
            _add("根目录 (/)", Path("/"), "drive")

    default_path = active_ws or (roots[0]["path"] if roots else str(UPLOAD_DIR))
    return {
        "roots": roots,
        "default_path": default_path,
        "allow_full_fs": allow_full_fs,
        "can_browse_full_fs": full_access,
    }


def _build_breadcrumbs(
    target: Path,
    store: Store,
    *,
    is_local: bool,
    allow_full_fs: bool,
) -> list[dict[str, str]]:
    chain: list[Path] = [target]
    cur = target
    for _ in range(32):
        parent = cur.parent
        if parent == cur:
            break
        ok, _, _ = is_path_allowed(str(parent), store, is_local=is_local, allow_full_fs=allow_full_fs)
        if not ok:
            break
        chain.append(parent)
        cur = parent
    chain.reverse()
    out: list[dict[str, str]] = []
    for p in chain:
        lbl = p.name or str(p)
        out.append({"label": lbl, "path": str(p)})
    return out


def list_directory_entries(
    raw_path: str,
    store: Store,
    *,
    is_local: bool,
    allow_full_fs: bool,
    sort_by: str = "mtime",
    query: str = "",
    limit: int = 300,
) -> dict[str, Any]:
    ok, target, err = is_path_allowed(raw_path, store, is_local=is_local, allow_full_fs=allow_full_fs)
    if not ok or target is None:
        raise PermissionError(err or "无权访问该目录")
    if not target.exists() or not target.is_dir():
        raise FileNotFoundError(f"目录不存在：{target}")

    ql = (query or "").strip().lower()
    dirs: list[dict[str, Any]] = []
    files: list[dict[str, Any]] = []
    total = 0

    try:
        entries = list(os.scandir(target))
    except PermissionError as exc:
        raise PermissionError(f"系统拒绝访问该目录：{target}") from exc

    for ent in entries:
        name = ent.name
        if ql and ql not in name.lower():
            continue
        # Skip noisy Windows system pseudo-folders unless explicitly searched
        if not ql and name in ("$RECYCLE.BIN", "System Volume Information", "Recovery", "Config.Msi"):
            continue
        try:
            st = ent.stat(follow_symlinks=False)
            is_dir = ent.is_dir(follow_symlinks=False)
            size = 0 if is_dir else int(st.st_size)
            mtime = float(st.st_mtime)
        except OSError:
            continue
        p = Path(ent.path)
        item = {
            "name": name,
            "path": str(p),
            "is_dir": is_dir,
            "size": size,
            "size_label": "文件夹" if is_dir else human_size(size),
            "mtime": mtime,
            "ext": "" if is_dir else p.suffix.lower(),
            "kind": "dir" if is_dir else classify_preview_kind(p),
        }
        total += 1
        if is_dir:
            dirs.append(item)
        else:
            files.append(item)

    if sort_by == "name":
        dirs.sort(key=lambda x: x["name"].lower())
        files.sort(key=lambda x: x["name"].lower())
    else:
        # Default: newest modified files/dirs right at the top for quick task inspection!
        dirs.sort(key=lambda x: (-x["mtime"], x["name"].lower()))
        files.sort(key=lambda x: (-x["mtime"], x["name"].lower()))

    combined = (dirs + files)[:limit]
    parent_path = ""
    if target.parent != target:
        p_ok, _, _ = is_path_allowed(str(target.parent), store, is_local=is_local, allow_full_fs=allow_full_fs)
        if p_ok:
            parent_path = str(target.parent)

    return {
        "path": str(target),
        "name": target.name or str(target),
        "parent": parent_path,
        "breadcrumbs": _build_breadcrumbs(target, store, is_local=is_local, allow_full_fs=allow_full_fs),
        "items": combined,
        "total": total,
        "truncated": total > limit,
        "allow_full_fs": allow_full_fs,
    }


def _decode_text_smart(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "utf-16"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def _parse_docx_to_html(path: Path) -> tuple[str, bool]:
    """Pure-stdlib .docx (Word) XML -> clean semantic HTML (headings, paragraphs, tables)."""
    if path.stat().st_size > MAX_OFFICE_PARSE_BYTES:
        return "<p>文档体积较大（超过 25 MB），请点击下方按钮直接下载到本地使用 Word / WPS 查看。</p>", True
    with zipfile.ZipFile(path, "r") as zf:
        if "word/document.xml" not in zf.namelist():
            return "<p>无法解析此 Word 文档结构，请直接下载查看。</p>", False
        xml_bytes = zf.read("word/document.xml")

    root = ET.fromstring(xml_bytes)
    ns_w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    body = root.find(f"{ns_w}body")
    if body is None:
        return "<p>文档为空。</p>", False

    blocks: list[str] = []
    truncated = False

    def _extract_para_text(p_el: ET.Element) -> str:
        parts: list[str] = []
        for elem in p_el.iter():
            tag = elem.tag
            if tag == f"{ns_w}t" and elem.text:
                parts.append(elem.text)
            elif tag == f"{ns_w}tab":
                parts.append("    ")
            elif tag in (f"{ns_w}br", f"{ns_w}cr"):
                parts.append("\n")
        return "".join(parts)

    for child in body:
        if len(blocks) >= 600:
            truncated = True
            break
        if child.tag == f"{ns_w}p":
            txt = _extract_para_text(child).strip()
            if not txt:
                continue
            style_val = ""
            ppr = child.find(f"{ns_w}pPr")
            if ppr is not None:
                ps = ppr.find(f"{ns_w}pStyle")
                if ps is not None:
                    style_val = (ps.attrib.get(f"{ns_w}val") or "").lower()
            safe = html.escape(txt).replace("\n", "<br/>")
            if "heading1" in style_val or style_val in ("1", "title"):
                blocks.append(f"<h2>{safe}</h2>")
            elif "heading2" in style_val or style_val == "2":
                blocks.append(f"<h3>{safe}</h3>")
            elif "heading3" in style_val or style_val == "3":
                blocks.append(f"<h4>{safe}</h4>")
            else:
                blocks.append(f"<p>{safe}</p>")
        elif child.tag == f"{ns_w}tbl":
            rows_html: list[str] = []
            for tr in child.findall(f"{ns_w}tr")[:120]:
                cells_html: list[str] = []
                for tc in tr.findall(f"{ns_w}tc")[:30]:
                    cell_lines = [_extract_para_text(p).strip() for p in tc.findall(f"{ns_w}p")]
                    cell_txt = "\n".join(x for x in cell_lines if x)
                    cells_html.append(f"<td>{html.escape(cell_txt).replace(chr(10), '<br/>')}</td>")
                if cells_html:
                    rows_html.append("<tr>" + "".join(cells_html) + "</tr>")
            if rows_html:
                blocks.append(f'<div class="fp-table-wrap"><table class="fp-table">{"".join(rows_html)}</table></div>')

    if not blocks:
        blocks.append("<p>文档中未检测到可读文本（可能为纯扫描件或矢量图形），请下载原文件查看。</p>")
    return "\n".join(blocks), truncated


def _col_letters_to_idx(ref: str) -> int:
    m = re.match(r"^([A-Za-z]+)", ref or "")
    if not m:
        return 0
    idx = 0
    for ch in m.group(1).upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return max(0, idx - 1)


def _parse_xlsx_to_sheets(path: Path) -> tuple[list[dict[str, Any]], bool]:
    """Pure-stdlib .xlsx (Excel) parser returning up to 5 sheets × 150 rows."""
    if path.stat().st_size > MAX_OFFICE_PARSE_BYTES:
        return [], True
    sheets_out: list[dict[str, Any]] = []
    truncated = False
    with zipfile.ZipFile(path, "r") as zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in ss_root.iter():
                if si.tag.endswith("}si") or si.tag == "si":
                    txt = "".join(t.text or "" for t in si.iter() if t.tag.endswith("}t") or t.tag == "t")
                    shared.append(txt)

        sheet_titles: list[str] = []
        if "xl/workbook.xml" in names:
            wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
            for sh in wb_root.iter():
                if sh.tag.endswith("}sheet") or sh.tag == "sheet":
                    sheet_titles.append(sh.attrib.get("name") or f"Sheet {len(sheet_titles) + 1}")

        sheet_files = sorted(
            [n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)],
            key=lambda s: int(re.search(r"(\d+)", Path(s).stem).group(1)),  # type: ignore[union-attr]
        )
        if len(sheet_files) > 5:
            truncated = True
        for idx, sf in enumerate(sheet_files[:5]):
            title = sheet_titles[idx] if idx < len(sheet_titles) else f"Sheet {idx + 1}"
            s_root = ET.fromstring(zf.read(sf))
            rows: list[list[str]] = []
            max_cols = 0
            for row_el in s_root.iter():
                if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                    continue
                if len(rows) >= 150:
                    truncated = True
                    break
                row_map: dict[int, str] = {}
                for c_el in row_el:
                    if not (c_el.tag.endswith("}c") or c_el.tag == "c"):
                        continue
                    col_i = _col_letters_to_idx(c_el.attrib.get("r", ""))
                    if col_i >= 30:
                        continue
                    ctype = c_el.attrib.get("t", "")
                    val = ""
                    if ctype == "inlineStr":
                        val = "".join(t.text or "" for t in c_el.iter() if t.tag.endswith("}t") or t.tag == "t")
                    else:
                        v_el = next((ch for ch in c_el if ch.tag.endswith("}v") or ch.tag == "v"), None)
                        raw_v = (v_el.text or "") if v_el is not None else ""
                        if ctype == "s" and raw_v.isdigit() and int(raw_v) < len(shared):
                            val = shared[int(raw_v)]
                        elif ctype == "b":
                            val = "TRUE" if raw_v == "1" else "FALSE"
                        else:
                            val = raw_v
                    row_map[col_i] = val
                    if col_i + 1 > max_cols:
                        max_cols = col_i + 1
                if row_map:
                    rows.append([row_map.get(i, "") for i in range(max_cols)])
            # Normalize row lengths
            norm_rows = [r + [""] * (max_cols - len(r)) for r in rows]
            sheets_out.append({"name": title, "rows": norm_rows})
    return sheets_out, truncated


def _parse_pptx_to_slides(path: Path) -> tuple[list[dict[str, Any]], bool]:
    """Pure-stdlib .pptx (PowerPoint) slide text extractor."""
    if path.stat().st_size > MAX_OFFICE_PARSE_BYTES:
        return [], True
    slides: list[dict[str, Any]] = []
    truncated = False
    with zipfile.ZipFile(path, "r") as zf:
        slide_files = sorted(
            [n for n in zf.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)],
            key=lambda s: int(re.search(r"(\d+)", Path(s).stem).group(1)),  # type: ignore[union-attr]
        )
        if len(slide_files) > 60:
            truncated = True
        for i, sf in enumerate(slide_files[:60], 1):
            s_root = ET.fromstring(zf.read(sf))
            paras: list[str] = []
            for p_el in s_root.iter():
                if p_el.tag.endswith("}p") or p_el.tag == "p":
                    txt = "".join(t.text or "" for t in p_el.iter() if t.tag.endswith("}t") or t.tag == "t").strip()
                    if txt:
                        paras.append(txt)
            slides.append({"index": i, "lines": paras})
    return slides, truncated


def build_file_preview_payload(
    raw_path: str,
    store: Store,
    *,
    is_local: bool,
    allow_full_fs: bool,
) -> dict[str, Any]:
    """Return a rich online-preview JSON payload for any allowed host file."""
    ok, target, err = is_path_allowed(raw_path, store, is_local=is_local, allow_full_fs=allow_full_fs)
    if not ok or target is None:
        raise PermissionError(err or "无权访问该文件")
    if not target.exists() or not target.is_file():
        raise FileNotFoundError(f"文件不存在：{target}")

    st = target.stat()
    size = int(st.st_size)
    ext = target.suffix.lower()
    mime, _ = mimetypes.guess_type(str(target))
    mime = mime or "application/octet-stream"
    kind = classify_preview_kind(target)
    q_path = quote(str(target), safe="")

    base: dict[str, Any] = {
        "name": target.name,
        "path": str(target),
        "size": size,
        "size_label": human_size(size),
        "mtime": float(st.st_mtime),
        "ext": ext,
        "mime": mime,
        "kind": kind,
        "stream_url": f"/api/fs/preview?path={q_path}",
        "download_url": f"/api/fs/preview?path={q_path}&download=1",
        "truncated": False,
    }

    if kind in ("image", "pdf", "html", "audio", "video"):
        return base

    if kind in ("markdown", "code"):
        with target.open("rb") as fh:
            raw = fh.read(MAX_TEXT_PREVIEW_BYTES)
        # Guard against misnamed binary files
        if b"\x00" in raw[:2048]:
            base["kind"] = "binary"
            return base
        text = _decode_text_smart(raw)
        base["text"] = text
        base["truncated"] = size > MAX_TEXT_PREVIEW_BYTES
        base["line_count"] = text.count("\n") + 1
        base["lang"] = ext.lstrip(".") or "text"
        return base

    if kind == "csv":
        with target.open("rb") as fh:
            raw = fh.read(MAX_TEXT_PREVIEW_BYTES)
        text = _decode_text_smart(raw)
        delim = "\t" if ext == ".tsv" else ","
        rows: list[list[str]] = []
        reader = csv.reader(io.StringIO(text), delimiter=delim)
        for idx, r in enumerate(reader):
            if idx >= 200:
                base["truncated"] = True
                break
            rows.append(r[:40])
        if size > MAX_TEXT_PREVIEW_BYTES:
            base["truncated"] = True
        base["rows"] = rows
        return base

    if kind == "office_docx":
        try:
            html_body, trunc = _parse_docx_to_html(target)
            base["html"] = html_body
            base["truncated"] = trunc
        except Exception as exc:
            base["kind"] = "binary"
            base["parse_error"] = str(exc)
        return base

    if kind == "office_xlsx":
        try:
            sheets, trunc = _parse_xlsx_to_sheets(target)
            base["sheets"] = sheets
            base["truncated"] = trunc
        except Exception as exc:
            base["kind"] = "binary"
            base["parse_error"] = str(exc)
        return base

    if kind == "office_pptx":
        try:
            slides, trunc = _parse_pptx_to_slides(target)
            base["slides"] = slides
            base["truncated"] = trunc
        except Exception as exc:
            base["kind"] = "binary"
            base["parse_error"] = str(exc)
        return base

    if kind == "zip":
        try:
            entries: list[dict[str, Any]] = []
            with zipfile.ZipFile(target, "r") as zf:
                infos = zf.infolist()
                for info in infos[:150]:
                    entries.append({
                        "name": info.filename,
                        "size": info.file_size,
                        "size_label": "目录" if info.is_dir() else human_size(info.file_size),
                        "is_dir": info.is_dir(),
                    })
                base["truncated"] = len(infos) > 150
                base["total_entries"] = len(infos)
            base["entries"] = entries
        except Exception as exc:
            base["kind"] = "binary"
            base["parse_error"] = str(exc)
        return base

    # Check if unknown small extension is actually plain UTF-8 text (e.g. .dat, .out, .asc)
    if size <= 128 * 1024:
        try:
            raw = target.read_bytes()
            if raw and b"\x00" not in raw[:4096]:
                decoded = raw.decode("utf-8")
                base["kind"] = "code"
                base["text"] = decoded
                base["line_count"] = decoded.count("\n") + 1
                base["lang"] = "text"
        except Exception:
            pass

    return base
