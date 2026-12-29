"""SQLite persistence for Dual-Agent Desktop group chats, messages, and settings."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .paths import get_data_dir, get_default_workspace_dir

DATA_DIR = get_data_dir()
DB_PATH = DATA_DIR / "dual_desk.db"


def normalize_collab_mode(mode: str | None) -> str:
    m = (mode or "").strip().lower()
    if m in ("relay", "pipeline"):
        return "relay"
    return "natural"


def normalize_thought_share(mode: str | None) -> str:
    m = (mode or "").strip().lower()
    if m in ("facts", "digest", "off"):
        return m
    return "facts"


def normalize_relay_order(
    members: list[str], raw_order: list[str] | None = None
) -> list[str]:
    """Ensure relay_order contains the exact same member set as `members`,
    preserving custom user order, dropping removed members, and appending newly invited ones."""
    member_set = set(members)
    out: list[str] = []
    for eng in raw_order or []:
        if eng in member_set and eng not in out:
            out.append(eng)
    for eng in members:
        if eng not in out:
            out.append(eng)
    return out


class Store:
    def __init__(self, db_path: Path = DB_PATH) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._lock:
            cur = self._conn.cursor()
            cur.executescript(
                """
                PRAGMA journal_mode=WAL;
                PRAGMA foreign_keys=ON;

                CREATE TABLE IF NOT EXISTS rooms (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    kind TEXT NOT NULL DEFAULT 'group', -- 'group' | 'codex' | 'antigravity'
                    members_json TEXT NOT NULL DEFAULT '["codex","antigravity"]',
                    relay_order_json TEXT NOT NULL DEFAULT '[]',
                    workspace_dir TEXT NOT NULL DEFAULT '',
                    collab_mode TEXT NOT NULL DEFAULT 'natural', -- 'natural' | 'relay'
                    thought_share TEXT NOT NULL DEFAULT 'facts', -- 'facts' | 'digest' | 'off'
                    worktree_mode INTEGER NOT NULL DEFAULT 0, -- 0=shared workspace, 1=isolated per-agent git worktrees
                    blind_proposal INTEGER NOT NULL DEFAULT 0,
                    codex_thread_id TEXT DEFAULT NULL,
                    agy_session_id TEXT DEFAULT NULL,
                    codex_last_seen_seq INTEGER NOT NULL DEFAULT 0,
                    agy_last_seen_seq INTEGER NOT NULL DEFAULT 0,
                    codex_model TEXT NOT NULL DEFAULT 'gpt-6.3-astra-fast',
                    codex_effort TEXT NOT NULL DEFAULT 'medium',
                    codex_approval TEXT NOT NULL DEFAULT 'never',
                    codex_sandbox TEXT NOT NULL DEFAULT 'danger-full-access',
                    agy_model TEXT NOT NULL DEFAULT 'gemini-4-neon',
                    agy_effort TEXT NOT NULL DEFAULT 'high',
                    agy_mode TEXT NOT NULL DEFAULT 'full-auto',
                    unread_count INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    id TEXT UNIQUE NOT NULL,
                    room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    sender TEXT NOT NULL, -- 'user' | 'codex' | 'antigravity' | 'system'
                    kind TEXT NOT NULL DEFAULT 'chat', -- 'chat' | 'divider' | 'plan_card' | 'approval'
                    content TEXT NOT NULL DEFAULT '',
                    thinking TEXT NOT NULL DEFAULT '',
                    tool_calls_json TEXT NOT NULL DEFAULT '[]',
                    attachments_json TEXT NOT NULL DEFAULT '[]',
                    model_badge TEXT NOT NULL DEFAULT '',
                    meta_json TEXT NOT NULL DEFAULT '{}',
                    status TEXT NOT NULL DEFAULT 'done', -- 'streaming' | 'done' | 'error' | 'stopped'
                    created_at REAL NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_messages_room_seq ON messages(room_id, seq);

                CREATE TABLE IF NOT EXISTS checklist_items (
                    id TEXT PRIMARY KEY,
                    room_id TEXT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
                    title TEXT NOT NULL,
                    owner TEXT NOT NULL DEFAULT 'both',
                    status TEXT NOT NULL DEFAULT 'pending', -- 'pending' | 'in_progress' | 'review' | 'done'
                    created_at REAL NOT NULL
                );

                CREATE TABLE IF NOT EXISTS kv_settings (
                    key TEXT PRIMARY KEY,
                    value_json TEXT NOT NULL
                );
                """
            )
            self._conn.commit()
            # Safe schema migration for existing DBs: add relay_order_json if missing
            cols = {
                row["name"]
                for row in cur.execute("PRAGMA table_info(rooms)").fetchall()
            }
            if "relay_order_json" not in cols:
                cur.execute(
                    "ALTER TABLE rooms ADD COLUMN relay_order_json TEXT NOT NULL DEFAULT '[]'"
                )
                self._conn.commit()
            if "thought_share" not in cols:
                cur.execute(
                    "ALTER TABLE rooms ADD COLUMN thought_share TEXT NOT NULL DEFAULT 'facts'"
                )
                self._conn.commit()
            if "worktree_mode" not in cols:
                cur.execute(
                    "ALTER TABLE rooms ADD COLUMN worktree_mode INTEGER NOT NULL DEFAULT 0"
                )
                self._conn.commit()

            # Ensure at least one default group room exists
            default_ws = str(get_default_workspace_dir())
            count = cur.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            if count == 0:
                self.create_room(
                    title="星屿 · 自由协作群",
                    kind="group",
                    members=["codex", "antigravity"],
                    workspace_dir=default_ws,
                    collab_mode="natural",
                )
            else:
                # Migrate pristine default room from legacy naming/mode
                cur.execute(
                    """
                    UPDATE rooms
                    SET title = '星屿 · 自由协作群', collab_mode = 'natural'
                    WHERE title = 'Codex × Antigravity 双核协作群'
                      AND (SELECT COUNT(*) FROM messages WHERE messages.room_id = rooms.id) = 0
                    """
                )
                cur.execute(
                    "UPDATE rooms SET collab_mode = 'natural' WHERE collab_mode IN ('free_chat', 'full_auto', 'confirm_first')"
                )
                cur.execute(
                    "UPDATE rooms SET collab_mode = 'relay' WHERE collab_mode = 'pipeline'"
                )
                # Ensure every room points to an existing workspace directory and synced relay_order_json
                rows = cur.execute(
                    "SELECT id, workspace_dir, members_json, relay_order_json FROM rooms"
                ).fetchall()
                for row in rows:
                    ws = (row["workspace_dir"] or "").strip()
                    if not ws or not Path(ws).is_dir():
                        cur.execute(
                            "UPDATE rooms SET workspace_dir = ? WHERE id = ?",
                            (default_ws, row["id"]),
                        )
                    try:
                        mems = json.loads(row["members_json"] or '["codex","antigravity"]')
                    except Exception:
                        mems = ["codex", "antigravity"]
                    try:
                        raw_ro = json.loads(row["relay_order_json"] or "[]")
                    except Exception:
                        raw_ro = []
                    norm_ro = normalize_relay_order(mems, raw_ro)
                    if norm_ro != raw_ro:
                        cur.execute(
                            "UPDATE rooms SET relay_order_json = ? WHERE id = ?",
                            (json.dumps(norm_ro), row["id"]),
                        )
                self._conn.commit()

    def _row_to_room(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        d = dict(row)
        members = json.loads(d.pop("members_json", '["codex","antigravity"]'))
        try:
            raw_relay = json.loads(d.pop("relay_order_json", "[]") or "[]")
        except Exception:
            raw_relay = []
        d["members"] = members
        d["relay_order"] = normalize_relay_order(members, raw_relay)
        d["collab_mode"] = normalize_collab_mode(d.get("collab_mode"))
        d["thought_share"] = normalize_thought_share(d.get("thought_share"))
        d["worktree_mode"] = bool(d.get("worktree_mode", 0))
        d["blind_proposal"] = bool(d.get("blind_proposal", 0))
        return d

    def _row_to_msg(self, row: sqlite3.Row | None) -> dict[str, Any] | None:
        if row is None:
            return None
        d = dict(row)
        d["tool_calls"] = json.loads(d.pop("tool_calls_json", "[]"))
        d["attachments"] = json.loads(d.pop("attachments_json", "[]"))
        d["meta"] = json.loads(d.pop("meta_json", "{}"))
        return d

    def list_rooms(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM rooms ORDER BY updated_at DESC"
            ).fetchall()
            return [self._row_to_room(r) for r in rows if r is not None]

    def get_room(self, room_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM rooms WHERE id = ?", (room_id,)
            ).fetchone()
            return self._row_to_room(row)

    def create_room(
        self,
        title: str,
        kind: str = "group",
        members: list[str] | None = None,
        relay_order: list[str] | None = None,
        workspace_dir: str = "",
        collab_mode: str = "natural",
        thought_share: str = "facts",
        worktree_mode: bool = False,
        codex_model: str = "gpt-6.3-astra-fast",
        codex_effort: str = "medium",
        codex_approval: str = "never",
        codex_sandbox: str = "danger-full-access",
        agy_model: str = "gemini-4-neon",
        agy_effort: str = "high",
        agy_mode: str = "full-auto",
    ) -> dict[str, Any]:
        now = time.time()
        rid = uuid.uuid4().hex[:12]
        if members is None:
            if kind == "codex":
                members = ["codex"]
            elif kind == "antigravity":
                members = ["antigravity"]
            else:
                members = ["codex", "antigravity"]
        norm_mode = normalize_collab_mode(collab_mode)
        norm_share = normalize_thought_share(thought_share)
        norm_relay = normalize_relay_order(members, relay_order)
        if not workspace_dir:
            workspace_dir = str(get_default_workspace_dir())
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO rooms (
                    id, title, kind, members_json, relay_order_json, workspace_dir, collab_mode,
                    thought_share, worktree_mode, codex_model, codex_effort, codex_approval, codex_sandbox,
                    agy_model, agy_effort, agy_mode, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid,
                    title,
                    kind,
                    json.dumps(members),
                    json.dumps(norm_relay),
                    workspace_dir,
                    norm_mode,
                    norm_share,
                    1 if worktree_mode else 0,
                    codex_model,
                    codex_effort,
                    codex_approval,
                    codex_sandbox,
                    agy_model,
                    agy_effort,
                    agy_mode,
                    now,
                    now,
                ),
            )
            self._conn.commit()
        return self.get_room(rid)  # type: ignore[return-value]

    def update_room(self, room_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {
            "title",
            "kind",
            "members",
            "relay_order",
            "workspace_dir",
            "collab_mode",
            "thought_share",
            "worktree_mode",
            "blind_proposal",
            "codex_thread_id",
            "agy_session_id",
            "codex_last_seen_seq",
            "agy_last_seen_seq",
            "codex_model",
            "codex_effort",
            "codex_approval",
            "codex_sandbox",
            "agy_model",
            "agy_effort",
            "agy_mode",
            "unread_count",
        }
        with self._lock:
            current = self.get_room(room_id)
            if not current:
                return None

            # Auto-sync relay_order whenever members or relay_order changes
            eff_fields = dict(fields)
            if "members" in eff_fields or "relay_order" in eff_fields:
                eff_members = list(eff_fields.get("members", current["members"]))
                raw_ro = (
                    eff_fields["relay_order"]
                    if "relay_order" in eff_fields
                    else current.get("relay_order", [])
                )
                eff_fields["relay_order"] = normalize_relay_order(eff_members, raw_ro)

            sets: list[str] = []
            vals: list[Any] = []
            for k, v in eff_fields.items():
                if k not in allowed:
                    continue
                if k == "members":
                    sets.append("members_json = ?")
                    vals.append(json.dumps(v))
                elif k == "relay_order":
                    sets.append("relay_order_json = ?")
                    vals.append(json.dumps(v))
                elif k == "collab_mode":
                    sets.append("collab_mode = ?")
                    vals.append(normalize_collab_mode(v))
                elif k == "thought_share":
                    sets.append("thought_share = ?")
                    vals.append(normalize_thought_share(v))
                elif k == "worktree_mode":
                    sets.append("worktree_mode = ?")
                    vals.append(1 if v else 0)
                elif k == "blind_proposal":
                    sets.append("blind_proposal = ?")
                    vals.append(1 if v else 0)
                else:
                    sets.append(f"{k} = ?")
                    vals.append(v)
            if not sets:
                return current
            sets.append("updated_at = ?")
            vals.append(time.time())
            vals.append(room_id)
            self._conn.execute(
                f"UPDATE rooms SET {', '.join(sets)} WHERE id = ?", vals
            )
            self._conn.commit()
        return self.get_room(room_id)

    def delete_room(self, room_id: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM rooms WHERE id = ?", (room_id,))
            self._conn.commit()

    def add_message(
        self,
        room_id: str,
        sender: str,
        content: str = "",
        kind: str = "chat",
        thinking: str = "",
        tool_calls: list[dict[str, Any]] | None = None,
        attachments: list[dict[str, Any]] | None = None,
        model_badge: str = "",
        meta: dict[str, Any] | None = None,
        status: str = "done",
        msg_id: str | None = None,
    ) -> dict[str, Any]:
        mid = msg_id or uuid.uuid4().hex[:14]
        now = time.time()
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO messages (
                    id, room_id, sender, kind, content, thinking,
                    tool_calls_json, attachments_json, model_badge, meta_json,
                    status, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    mid,
                    room_id,
                    sender,
                    kind,
                    content,
                    thinking,
                    json.dumps(tool_calls or [], ensure_ascii=False),
                    json.dumps(attachments or [], ensure_ascii=False),
                    model_badge,
                    json.dumps(meta or {}, ensure_ascii=False),
                    status,
                    now,
                ),
            )
            self._conn.execute(
                "UPDATE rooms SET updated_at = ? WHERE id = ?", (now, room_id)
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM messages WHERE id = ?", (mid,)
            ).fetchone()
            return self._row_to_msg(row)  # type: ignore[return-value]

    def update_message(self, msg_id: str, **fields: Any) -> dict[str, Any] | None:
        allowed = {
            "content",
            "thinking",
            "tool_calls",
            "attachments",
            "model_badge",
            "meta",
            "status",
        }
        sets: list[str] = []
        vals: list[Any] = []
        for k, v in fields.items():
            if k not in allowed:
                continue
            if k in ("tool_calls", "attachments", "meta"):
                sets.append(f"{k}_json = ?")
                vals.append(json.dumps(v, ensure_ascii=False))
            else:
                sets.append(f"{k} = ?")
                vals.append(v)
        if not sets:
            return self.get_message(msg_id)
        vals.append(msg_id)
        with self._lock:
            self._conn.execute(
                f"UPDATE messages SET {', '.join(sets)} WHERE id = ?", vals
            )
            self._conn.commit()
        return self.get_message(msg_id)

    def get_message(self, msg_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM messages WHERE id = ?", (msg_id,)
            ).fetchone()
            return self._row_to_msg(row)

    def list_messages(
        self, room_id: str, after_seq: int = 0, limit: int = 300
    ) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                """
                SELECT * FROM messages
                WHERE room_id = ? AND seq > ?
                ORDER BY seq ASC
                LIMIT ?
                """,
                (room_id, after_seq, limit),
            ).fetchall()
            return [self._row_to_msg(r) for r in rows if r is not None]

    def get_latest_seq(self, room_id: str) -> int:
        with self._lock:
            row = self._conn.execute(
                "SELECT COALESCE(MAX(seq), 0) FROM messages WHERE room_id = ?",
                (room_id,),
            ).fetchone()
            return int(row[0]) if row else 0

    def list_checklist(self, room_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM checklist_items WHERE room_id = ? ORDER BY created_at ASC",
                (room_id,),
            ).fetchall()
            return [dict(r) for r in rows]

    def replace_checklist(
        self, room_id: str, items: list[dict[str, str]]
    ) -> list[dict[str, Any]]:
        now = time.time()
        with self._lock:
            self._conn.execute(
                "DELETE FROM checklist_items WHERE room_id = ?", (room_id,)
            )
            for idx, item in enumerate(items):
                self._conn.execute(
                    """
                    INSERT INTO checklist_items (id, room_id, title, owner, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.get("id") or uuid.uuid4().hex[:10],
                        room_id,
                        item.get("title", "").strip(),
                        item.get("owner", "both"),
                        item.get("status", "pending"),
                        now + idx * 0.001,
                    ),
                )
            self._conn.commit()
        return self.list_checklist(room_id)

    def update_checklist_item(
        self, item_id: str, status: str
    ) -> dict[str, Any] | None:
        with self._lock:
            self._conn.execute(
                "UPDATE checklist_items SET status = ? WHERE id = ?",
                (status, item_id),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM checklist_items WHERE id = ?", (item_id,)
            ).fetchone()
            return dict(row) if row else None

    def is_path_referenced(self, resolved_path: str) -> bool:
        """Check whether a local file path was attached or explicitly mentioned in any chat message."""
        p_norm = (resolved_path or "").strip()
        if not p_norm:
            return False
        variants = {p_norm, p_norm.replace("\\", "/"), p_norm.replace("/", "\\")}
        with self._lock:
            cur = self._conn.cursor()
            for v in variants:
                like_pat = f"%{v}%"
                row = cur.execute(
                    "SELECT 1 FROM messages WHERE attachments_json LIKE ? OR content LIKE ? LIMIT 1",
                    (like_pat, like_pat),
                ).fetchone()
                if row is not None:
                    return True
        return False

    def get_setting(self, key: str, default: Any = None) -> Any:
        with self._lock:
            row = self._conn.execute(
                "SELECT value_json FROM kv_settings WHERE key = ?", (key,)
            ).fetchone()
            if not row:
                return default
            try:
                return json.loads(row[0])
            except Exception:
                return default

    def set_setting(self, key: str, value: Any) -> None:
        with self._lock:
            self._conn.execute(
                """
                INSERT INTO kv_settings (key, value_json) VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value_json = excluded.value_json
                """,
                (key, json.dumps(value, ensure_ascii=False)),
            )
            self._conn.commit()
