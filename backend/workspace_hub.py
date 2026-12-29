"""Unified Workspace Hub for 星屿 · Aether v2.1.0:
1. NotificationInboxManager: state-transition notifications (task finished, approval needed,
   account switched, errors) + unread inbox + per-room status pills (running/approval/review/idle).
2. SkillsRegistryManager: cross-engine `/slash` workflow commands & reusable Markdown skills
   shared identically by Codex, Antigravity, Claude Code, Muse, DeepSeek, and Doubao.
3. HostRegistryManager: saved multi-host directory (local PC, home workstation, cloud Linux)
   with live reachability/latency probing for 1-click host switching.
"""

from __future__ import annotations

import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any

import httpx

from .paths import get_data_dir
from .store import Store

INBOX_SETTINGS_KEY = "notification_inbox_v1"
HOSTS_SETTINGS_KEY = "saved_hosts_v1"

BUILTIN_SKILLS: list[dict[str, Any]] = [
    {
        "id": "review",
        "command": "/review",
        "title": "深度代码审查",
        "description": "逐文件排查逻辑漏洞、边界条件、并发竞争与安全隐患",
        "builtin": True,
        "prompt": "请对当前工作区最近的改动（或指定文件）进行严格代码审查，重点排查：1）逻辑漏洞与空值/边界异常；2）并发与异步竞态；3）安全/隐私泄露风险；4）性能瓶颈。请按「严重度 + 文件:行号 + 根因 + 修复建议」输出。",
    },
    {
        "id": "fix-ci",
        "command": "/fix-ci",
        "title": "诊断并修复报错 / CI 红灯",
        "description": "定位根因、最小改动修复，并用本地测试验证至全绿",
        "builtin": True,
        "prompt": "请根据下方报错或失败日志定位根因，先简要说明触发链路，再以最小必要改动完成修复，并实际运行相关测试/编译命令验证通过，最后总结改动点与验证结果。",
    },
    {
        "id": "tests",
        "command": "/tests",
        "title": "补齐自动化单测与回归用例",
        "description": "为核心逻辑和边界场景编写可运行的测试并执行验证",
        "builtin": True,
        "prompt": "请为当前核心模块补齐完整的自动化单元测试与边界回归用例（覆盖正常路径、异常输入与临界条件），并直接运行测试确保 100% 通过。",
    },
    {
        "id": "refactor",
        "command": "/refactor",
        "title": "无损重构与结构提纯",
        "description": "消除重复代码、拆分巨型函数、保持外部接口 100% 兼容",
        "builtin": True,
        "prompt": "请在严格保持对外接口和行为 100% 向后兼容的前提下，对指定模块进行结构重构：消除重复逻辑、理清职责边界、改善命名与可读性，并跑通全部现有测试确认无回归。",
    },
    {
        "id": "explain",
        "command": "/explain",
        "title": "架构脉络与代码精读",
        "description": "用清晰结构梳理调用链、状态流转与关键设计取舍",
        "builtin": True,
        "prompt": "请用通俗清晰的结构拆解目标模块：1）核心职责与输入输出；2）关键调用链路与状态流转；3）隐藏边界条件与踩坑点，避免流水账逐行翻译。",
    },
    {
        "id": "summary",
        "command": "/summary",
        "title": "提炼阶段结论与下一步清单",
        "description": "将长讨论沉淀为可执行结论、待决项与风险清单",
        "builtin": True,
        "prompt": "请将本群聊截至目前的讨论与代码进展提炼为一页纸总结：1）已达成共识与已完成事项；2）尚未解决的分歧或风险；3）按优先级排序的下一步可执行清单。",
    },
    {
        "id": "polish",
        "command": "/polish",
        "title": "学术论文 / 技术文档润色",
        "description": "优化表达严谨性、逻辑衔接与图表说明，不篡改原始事实",
        "builtin": True,
        "prompt": "请在不改变任何核心事实、实验数据与公式含义的前提下，对以下文段进行专业润色：提升逻辑衔接与学术/技术表达精度，修正冗余与语病，并简要列出主要优化点。",
    },
]


class NotificationInboxManager:
    """Manages state-transition task notifications and per-room status badges."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self._lock = threading.RLock()
        saved = store.get_setting(INBOX_SETTINGS_KEY, [])
        self._items: list[dict[str, Any]] = saved if isinstance(saved, list) else []
        # room_id -> {"status": "idle"|"running"|"approval"|"review", "detail": str, "updated_at": float}
        self._room_states: dict[str, dict[str, Any]] = {}

    def _persist_locked(self) -> None:
        self._items = self._items[-60:]
        try:
            self.store.set_setting(INBOX_SETTINGS_KEY, self._items)
        except Exception:
            pass

    def push(
        self,
        *,
        kind: str,
        room_id: str,
        room_title: str,
        engine: str,
        title: str,
        body: str,
        urgent: bool = False,
    ) -> dict[str, Any]:
        rec = {
            "id": uuid.uuid4().hex[:10],
            "kind": kind,  # 'task_done' | 'approval' | 'account_switch' | 'error'
            "room_id": room_id,
            "room_title": room_title,
            "engine": engine,
            "title": title[:120],
            "body": (body or "").strip()[:240],
            "urgent": bool(urgent),
            "read": False,
            "created_at": time.time(),
        }
        with self._lock:
            self._items.append(rec)
            self._persist_locked()
            if kind == "approval":
                self._room_states[room_id] = {
                    "status": "approval",
                    "detail": title,
                    "updated_at": rec["created_at"],
                }
            elif kind == "task_done":
                cur = self._room_states.get(room_id, {})
                if cur.get("status") != "approval":
                    self._room_states[room_id] = {
                        "status": "review",
                        "detail": title,
                        "updated_at": rec["created_at"],
                    }
        return rec

    def set_room_status(self, room_id: str, status: str, detail: str = "") -> dict[str, Any]:
        with self._lock:
            rec = {"status": status, "detail": detail, "updated_at": time.time()}
            self._room_states[room_id] = rec
            return rec

    def get_room_statuses(self) -> dict[str, dict[str, Any]]:
        with self._lock:
            return dict(self._room_states)

    def list_inbox(self) -> dict[str, Any]:
        with self._lock:
            ordered = list(reversed(self._items))
            unread = sum(1 for x in ordered if not x.get("read"))
            return {
                "items": ordered,
                "unread_count": unread,
                "room_statuses": dict(self._room_states),
            }

    def mark_read(self, notif_id: str | None = None, room_id: str | None = None) -> dict[str, Any]:
        with self._lock:
            for it in self._items:
                if notif_id and it.get("id") == notif_id:
                    it["read"] = True
                elif room_id and it.get("room_id") == room_id:
                    it["read"] = True
                elif not notif_id and not room_id:
                    it["read"] = True
            if room_id:
                cur = self._room_states.get(room_id)
                if cur and cur.get("status") == "review":
                    self._room_states[room_id] = {
                        "status": "idle",
                        "detail": "",
                        "updated_at": time.time(),
                    }
            self._persist_locked()
        return self.list_inbox()

    def clear_all(self) -> dict[str, Any]:
        with self._lock:
            self._items.clear()
            self._persist_locked()
        return self.list_inbox()


class SkillsRegistryManager:
    """Cross-engine `/slash` command & reusable Markdown skill library."""

    def __init__(self, global_dir: Path | None = None) -> None:
        self.global_dir = (global_dir or (get_data_dir() / "skills")).resolve()
        self.global_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _parse_skill_md(path: Path, scope: str) -> dict[str, Any] | None:
        try:
            raw = path.read_text(encoding="utf-8", errors="replace").strip()
            if not raw:
                return None
            slug = re.sub(r"[^a-zA-Z0-9_-]", "-", path.stem).strip("-").lower()
            if not slug:
                return None
            title = slug
            desc = ""
            body = raw
            # Optional simple frontmatter `---`
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                if len(parts) == 3:
                    fm, body = parts[1], parts[2].strip()
                    for ln in fm.splitlines():
                        if ":" in ln:
                            k, v = ln.split(":", 1)
                            kl = k.strip().lower()
                            vv = v.strip().strip('"').strip("'")
                            if kl in ("title", "name") and vv:
                                title = vv
                            elif kl == "description" and vv:
                                desc = vv
            if not desc:
                first_line = next((l.strip("# ").strip() for l in body.splitlines() if l.strip()), "")
                desc = first_line[:60]
            return {
                "id": f"{scope}:{slug}",
                "slug": slug,
                "command": f"/{slug}",
                "title": title,
                "description": desc,
                "prompt": body,
                "scope": scope,
                "builtin": False,
                "path": str(path),
            }
        except Exception:
            return None

    def list_skills(self, workspace_dir: str = "") -> list[dict[str, Any]]:
        by_cmd: dict[str, dict[str, Any]] = {}
        for sk in BUILTIN_SKILLS:
            by_cmd[sk["command"]] = {**sk, "scope": "builtin"}

        # Global user skills override built-ins with same command
        if self.global_dir.is_dir():
            for md in sorted(self.global_dir.glob("*.md")):
                parsed = self._parse_skill_md(md, "global")
                if parsed:
                    by_cmd[parsed["command"]] = parsed

        # Project workspace skills override global skills
        if workspace_dir:
            ws_skills = Path(workspace_dir).expanduser().resolve() / ".aether" / "skills"
            if ws_skills.is_dir():
                for md in sorted(ws_skills.glob("*.md")):
                    parsed = self._parse_skill_md(md, "workspace")
                    if parsed:
                        by_cmd[parsed["command"]] = parsed

        return sorted(by_cmd.values(), key=lambda x: (0 if x.get("scope") == "workspace" else (1 if x.get("scope") == "global" else 2), x["command"]))

    def save_skill(
        self,
        *,
        command: str,
        title: str,
        description: str,
        prompt: str,
        scope: str = "global",
        workspace_dir: str = "",
    ) -> dict[str, Any]:
        slug = re.sub(r"[^a-zA-Z0-9_-]", "-", (command or "").lstrip("/").strip()).strip("-").lower()
        if not slug:
            raise ValueError("指令标识不能为空（仅支持英文、数字、-、_）")
        body = (prompt or "").strip()
        if not body:
            raise ValueError("技能指令内容不能为空")
        if scope == "workspace" and workspace_dir:
            target_dir = Path(workspace_dir).expanduser().resolve() / ".aether" / "skills"
        else:
            scope = "global"
            target_dir = self.global_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        fp = target_dir / f"{slug}.md"
        t_clean = (title or slug).replace("\n", " ").strip()
        d_clean = (description or "").replace("\n", " ").strip()
        content = f"---\ntitle: {t_clean}\ndescription: {d_clean}\n---\n\n{body}\n"
        fp.write_text(content, encoding="utf-8")
        return self._parse_skill_md(fp, scope) or {"command": f"/{slug}", "title": t_clean}

    def delete_skill(self, slug: str, scope: str = "global", workspace_dir: str = "") -> bool:
        clean = re.sub(r"[^a-zA-Z0-9_-]", "", (slug or "").lstrip("/")).lower()
        if not clean:
            return False
        if scope == "workspace" and workspace_dir:
            fp = Path(workspace_dir).expanduser().resolve() / ".aether" / "skills" / f"{clean}.md"
        else:
            fp = self.global_dir / f"{clean}.md"
        if fp.is_file():
            fp.unlink(missing_ok=True)
            return True
        return False


class HostRegistryManager:
    """Multi-host switcher directory (local PC, home workstation, cloud Linux headless server)."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self._lock = threading.RLock()

    def list_hosts(self) -> list[dict[str, Any]]:
        with self._lock:
            saved = self.store.get_setting(HOSTS_SETTINGS_KEY, [])
            return list(saved) if isinstance(saved, list) else []

    @staticmethod
    def classify_transport(url: str) -> str:
        from urllib.parse import urlsplit

        raw = (url or "").strip()
        if not raw:
            return "lan"
        if not re.match(r"^https?://", raw, re.I):
            raw = "http://" + raw
        host = (urlsplit(raw).hostname or "").strip().lower()
        if any(
            host.endswith(sfx)
            for sfx in (".serveo.net", ".serveousercontent.com", ".trycloudflare.com", ".lhr.life", ".pinggy.link")
        ):
            return "tunnel"
        if re.match(r"^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.", host):
            return "mesh"
        if re.match(r"^(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|localhost$)", host):
            return "lan"
        return "mesh"

    def save_host(
        self,
        *,
        name: str,
        url: str,
        note: str = "",
        host_id: str | None = None,
        remote_host_id: str = "",
    ) -> dict[str, Any]:
        clean_name = (name or "").strip()
        clean_url = (url or "").strip()
        if not clean_name or not clean_url:
            raise ValueError("主机名称与访问地址不能为空")
        if not re.match(r"^https?://", clean_url, re.I):
            clean_url = "http://" + clean_url
        clean_rhid = (remote_host_id or "").strip()
        transport = self.classify_transport(clean_url)
        with self._lock:
            items = self.list_hosts()
            if host_id:
                for it in items:
                    if it.get("id") == host_id:
                        it["name"] = clean_name
                        it["url"] = clean_url
                        it["note"] = (note or "").strip()
                        it["transport"] = transport
                        if clean_rhid:
                            it["remote_host_id"] = clean_rhid
                        it["updated_at"] = time.time()
                        self.store.set_setting(HOSTS_SETTINGS_KEY, items)
                        return it
            # Deduplicate by remote_host_id if saving an updated URL (e.g. renewed public tunnel) for the same PC!
            if clean_rhid:
                for it in items:
                    if it.get("remote_host_id") == clean_rhid:
                        it["name"] = clean_name
                        it["url"] = clean_url
                        if note:
                            it["note"] = note.strip()
                        it["transport"] = transport
                        it["updated_at"] = time.time()
                        self.store.set_setting(HOSTS_SETTINGS_KEY, items)
                        return it
            rec = {
                "id": uuid.uuid4().hex[:8],
                "remote_host_id": clean_rhid,
                "name": clean_name,
                "url": clean_url,
                "note": (note or "").strip(),
                "transport": transport,
                "created_at": time.time(),
            }
            items.append(rec)
            self.store.set_setting(HOSTS_SETTINGS_KEY, items)
            return rec

    def delete_host(self, host_id: str) -> bool:
        with self._lock:
            items = self.list_hosts()
            nxt = [x for x in items if x.get("id") != host_id]
            if len(nxt) == len(items):
                return False
            self.store.set_setting(HOSTS_SETTINGS_KEY, nxt)
            return True

    @staticmethod
    async def probe_host(url: str) -> dict[str, Any]:
        from urllib.parse import urlsplit
        from .platform_compat import get_system_proxy_url

        base = (url or "").strip()
        if not base:
            return {"online": False, "error": "地址为空"}
        if not re.match(r"^https?://", base, re.I):
            base = "http://" + base
        parsed = urlsplit(base)
        probe_root = f"{parsed.scheme}://{parsed.netloc}".rstrip("/") if parsed.netloc else base.split("?", 1)[0].rstrip("/")
        transport = HostRegistryManager.classify_transport(probe_root)
        is_private = bool(
            re.match(r"^https?://(127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.|localhost)", probe_root, re.I)
        )
        probe_headers = {
            "Accept": "application/json",
            "serveo-skip-browser-warning": "true",
            "Bypass-Tunnel-Reminder": "true",
            "User-Agent": "AetherHostProbe/2.8",
        }
        proxy = None if is_private else get_system_proxy_url()
        # Try direct first (fastest for LAN, Tailscale, & Serveo direct), then fallback to system proxy if configured!
        proxy_attempts: list[str | None] = [None, proxy] if proxy else [None]

        last_result: dict[str, Any] = {"online": False, "transport": transport, "error": "连接超时"}
        for px in proxy_attempts:
            client_kwargs: dict[str, Any] = {
                "timeout": 4.5 if is_private else 6.5,
                "follow_redirects": False,
                "trust_env": False,
            }
            if px:
                client_kwargs["proxy"] = px
            t0 = time.monotonic()
            try:
                async with httpx.AsyncClient(**client_kwargs) as cli:
                    r = await cli.get(
                        f"{probe_root}/api/remote/ping",
                        params={"serveo-skip-browser-warning": "true"},
                        headers=probe_headers,
                    )
                    ms = int((time.monotonic() - t0) * 1000)
                    ctype = (r.headers.get("content-type") or "").lower()
                    if r.status_code == 200 and "json" in ctype:
                        j = r.json()
                        if j.get("enabled") is False:
                            return {
                                "online": False,
                                "latency_ms": ms,
                                "transport": transport,
                                "host_disabled": True,
                                "ephemeral_dead": transport == "tunnel",
                                "error": "主机已关闭远程接入",
                            }
                        return {
                            "online": True,
                            "latency_ms": ms,
                            "transport": transport,
                            "version": j.get("version", ""),
                            "host_id": j.get("host_id", ""),
                            "host_name": j.get("host_name", ""),
                            "needs_pair": not bool(j.get("authorized")),
                        }
                    if r.status_code == 403:
                        return {
                            "online": False,
                            "latency_ms": ms,
                            "transport": transport,
                            "host_disabled": True,
                            "ephemeral_dead": transport == "tunnel",
                            "error": "主机已关闭远程接入",
                        }
                    if r.status_code in (404, 502, 503, 504) and transport == "tunnel":
                        return {
                            "online": False,
                            "latency_ms": ms,
                            "transport": transport,
                            "host_disabled": True,
                            "ephemeral_dead": True,
                            "error": f"公网穿透通道已关闭或失效（HTTP {r.status_code}）",
                        }
                    # Fallback for older hosts without /api/remote/ping
                    r2 = await cli.get(
                        f"{probe_root}/api/system/platform",
                        params={"serveo-skip-browser-warning": "true"},
                        headers=probe_headers,
                    )
                    ms2 = int((time.monotonic() - t0) * 1000)
                    if r2.status_code == 200 and "json" in (r2.headers.get("content-type") or "").lower():
                        j2 = r2.json()
                        return {
                            "online": True,
                            "latency_ms": ms2,
                            "transport": transport,
                            "os": j2.get("os", ""),
                            "version": j2.get("version", ""),
                            "needs_pair": False,
                        }
                    if r2.status_code == 401:
                        return {"online": True, "latency_ms": ms2, "transport": transport, "needs_pair": True}
                    last_result = {
                        "online": False,
                        "latency_ms": ms2,
                        "transport": transport,
                        "ephemeral_dead": transport == "tunnel" and r2.status_code in (404, 502, 503, 504),
                        "error": f"HTTP {r2.status_code}",
                    }
            except Exception as exc:
                last_result = {
                    "online": False,
                    "transport": transport,
                    "error": str(exc)[:120],
                }
        return last_result
