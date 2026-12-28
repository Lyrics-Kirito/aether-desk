"""Git Worktree Parallel Isolation, Workspace Memory (MEMORY.md), and Workspace Terminal Runner.

Brings Orca-grade engineering ergonomics into 星屿 · Aether while staying ultra-lightweight:
1. GitWorktreeManager: optional per-agent isolated `git worktree` + branch (`aether/<room>/<engine>`)
   so multiple agents can edit the same repository simultaneously with ZERO file collisions,
   complete with per-agent diff inspection, safe merge back to main, and discard/reset.
2. WorkspaceMemoryManager: persistent per-workspace `MEMORY.md` read/write and compact context
   injection (0 extra tokens when empty).
3. WorkspaceTerminalManager: async per-room workspace command runner with live WebSocket output
   streaming, cancel/kill, and target worktree switching.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from typing import Any, Awaitable, Callable

from .paths import get_data_dir
from .platform_compat import build_shell_command, get_subprocess_kwargs

BroadcastFn = Callable[[dict[str, Any]], Awaitable[None]]

ENGINE_BRANCH_LABELS: dict[str, str] = {
    "codex": "Codex",
    "antigravity": "Antigravity",
    "claude": "Claude Code",
    "muse": "Muse",
    "deepseek": "DeepSeek",
    "doubao": "豆包",
}


def _run_git(
    args: list[str], cwd: Path | str, timeout: float = 15.0
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        **get_subprocess_kwargs(hidden=True),
    )


def _parse_unified_diff_files(diff_text: str) -> list[dict[str, Any]]:
    """Parse unified git diff into a structured per-file summary for interactive line review."""
    files: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    for line in (diff_text or "").splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"^diff --git a/(.+?) b/(.+)$", line)
            path = m.group(2) if m else line[11:].strip()
            cur = {"path": path, "added": 0, "removed": 0, "hunks": 0}
            files.append(cur)
        elif cur is not None:
            if line.startswith("@@ "):
                cur["hunks"] += 1
            elif line.startswith("+") and not line.startswith("+++ "):
                cur["added"] += 1
            elif line.startswith("-") and not line.startswith("--- "):
                cur["removed"] += 1
    return files


class GitWorktreeManager:
    """Manages isolated per-agent git worktrees outside the user's repo (`<data_dir>/worktrees`)."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = (base_dir or (get_data_dir() / "worktrees")).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def get_git_root(workspace_dir: str) -> Path | None:
        p = Path(workspace_dir or "")
        if not p.is_dir():
            return None
        try:
            res = _run_git(["rev-parse", "--show-toplevel"], p, timeout=5.0)
            if res.returncode == 0 and res.stdout.strip():
                return Path(res.stdout.strip()).resolve()
        except Exception:
            pass
        return None

    @staticmethod
    def has_head_commit(repo_root: Path) -> bool:
        try:
            res = _run_git(["rev-parse", "--verify", "HEAD"], repo_root, timeout=5.0)
            return res.returncode == 0
        except Exception:
            return False

    @staticmethod
    def get_current_branch(repo_root: Path) -> str:
        try:
            res = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo_root, timeout=5.0)
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
        return "HEAD"

    @staticmethod
    def branch_name_for(room_id: str, engine: str) -> str:
        safe_rid = re.sub(r"[^a-zA-Z0-9_-]", "", room_id)[:10] or "room"
        safe_eng = re.sub(r"[^a-zA-Z0-9_-]", "", engine)[:16] or "agent"
        return f"aether/{safe_rid}/{safe_eng}"

    def worktree_dir_for(self, room_id: str, engine: str) -> Path:
        safe_rid = re.sub(r"[^a-zA-Z0-9_-]", "", room_id)[:16] or "room"
        safe_eng = re.sub(r"[^a-zA-Z0-9_-]", "", engine)[:20] or "agent"
        return self.base_dir / safe_rid / safe_eng

    def ensure_engine_worktree(
        self, room_id: str, workspace_dir: str, engine: str
    ) -> dict[str, Any]:
        """Ensure an isolated git worktree exists for `(room_id, engine)` and return its metadata."""
        repo_root = self.get_git_root(workspace_dir)
        if not repo_root:
            return {
                "ok": False,
                "is_git": False,
                "path": workspace_dir,
                "branch": "",
                "error": "当前工作区不是 Git 仓库，无法开启 Worktree 分支隔离",
            }
        if not self.has_head_commit(repo_root):
            return {
                "ok": False,
                "is_git": True,
                "path": workspace_dir,
                "branch": "",
                "error": "当前 Git 仓库尚未有任何提交（HEAD 为空），请先提交一次初始 commit 后再开启 Worktree 隔离",
            }

        wt_dir = self.worktree_dir_for(room_id, engine)
        branch = self.branch_name_for(room_id, engine)
        wt_dir.parent.mkdir(parents=True, exist_ok=True)

        # Already active and valid?
        if wt_dir.is_dir() and (wt_dir / ".git").exists():
            # Make sure it's actually attached to this repo
            try:
                cur_root = _run_git(["rev-parse", "--git-common-dir"], wt_dir, timeout=5.0)
                if cur_root.returncode == 0:
                    common = Path(cur_root.stdout.strip())
                    if not common.is_absolute():
                        common = (wt_dir / common).resolve()
                    else:
                        common = common.resolve()
                    expected_common = (repo_root / ".git").resolve()
                    if common == expected_common:
                        return {
                            "ok": True,
                            "is_git": True,
                            "created": False,
                            "path": str(wt_dir),
                            "branch": self.get_current_branch(wt_dir) or branch,
                            "repo_root": str(repo_root),
                        }
            except Exception:
                pass
            # Stale worktree from a different repo: remove cleanly first
            shutil.rmtree(wt_dir, ignore_errors=True)

        _run_git(["worktree", "prune"], repo_root, timeout=8.0)

        # Check if branch already exists
        br_check = _run_git(["show-ref", "--verify", f"refs/heads/{branch}"], repo_root, timeout=5.0)
        if br_check.returncode == 0:
            res = _run_git(["worktree", "add", str(wt_dir), branch], repo_root, timeout=20.0)
        else:
            res = _run_git(
                ["worktree", "add", "-b", branch, str(wt_dir), "HEAD"],
                repo_root,
                timeout=20.0,
            )
        if res.returncode != 0:
            return {
                "ok": False,
                "is_git": True,
                "path": workspace_dir,
                "branch": "",
                "error": (res.stderr or res.stdout or "git worktree add 失败").strip()[:280],
            }

        setup_res: dict[str, Any] | None = None
        try:
            from .engineering_ops import ProjectWorkflowConfig

            setup_res = ProjectWorkflowConfig.run_worktree_setup(repo_root, wt_dir)
        except Exception:
            setup_res = None

        return {
            "ok": True,
            "is_git": True,
            "created": True,
            "path": str(wt_dir),
            "branch": branch,
            "repo_root": str(repo_root),
            "setup_result": setup_res,
        }

    def list_room_worktrees(
        self, room_id: str, workspace_dir: str, members: list[str] | None = None
    ) -> dict[str, Any]:
        """List primary workspace + any active isolated agent worktrees for `room_id`."""
        repo_root = self.get_git_root(workspace_dir)
        if not repo_root:
            return {
                "is_git": False,
                "has_head": False,
                "main_branch": "",
                "worktrees": [],
            }
        has_head = self.has_head_commit(repo_root)
        main_branch = self.get_current_branch(repo_root) if has_head else "(无提交)"
        main_st = _run_git(["status", "--short"], repo_root, timeout=6.0)
        main_dirty = len([l for l in (main_st.stdout or "").splitlines() if l.strip()])

        items: list[dict[str, Any]] = [
            {
                "id": "main",
                "engine": "main",
                "label": f"主工作区 ({main_branch})",
                "branch": main_branch,
                "path": str(repo_root),
                "is_main": True,
                "dirty_count": main_dirty,
                "ahead_count": 0,
            }
        ]

        room_base = self.worktree_dir_for(room_id, "_").parent
        seen: set[str] = set()
        candidates: list[str] = list(members or [])
        if room_base.is_dir():
            for child in sorted(room_base.iterdir()):
                if child.is_dir() and child.name not in candidates:
                    candidates.append(child.name)

        for eng in candidates:
            if eng in seen:
                continue
            wt_dir = self.worktree_dir_for(room_id, eng)
            if not (wt_dir.is_dir() and (wt_dir / ".git").exists()):
                continue
            seen.add(eng)
            br = self.get_current_branch(wt_dir)
            st = _run_git(["status", "--short"], wt_dir, timeout=6.0)
            dirty = len([l for l in (st.stdout or "").splitlines() if l.strip()])
            ahead = 0
            if has_head:
                ah = _run_git(["rev-list", "--count", f"{main_branch}..HEAD"], wt_dir, timeout=5.0)
                if ah.returncode == 0 and ah.stdout.strip().isdigit():
                    ahead = int(ah.stdout.strip())
            items.append(
                {
                    "id": eng,
                    "engine": eng,
                    "label": ENGINE_BRANCH_LABELS.get(eng, eng),
                    "branch": br,
                    "path": str(wt_dir),
                    "is_main": False,
                    "dirty_count": dirty,
                    "ahead_count": ahead,
                }
            )

        return {
            "is_git": True,
            "has_head": has_head,
            "repo_root": str(repo_root),
            "main_branch": main_branch,
            "worktrees": items,
        }

    def get_diff_for_target(
        self, room_id: str, workspace_dir: str, target: str = "main"
    ) -> dict[str, Any]:
        """Return status, full unified diff (working tree + committed worktree changes + new files),
        and parsed per-file stats for either 'main' or an agent's isolated worktree."""
        repo_root = self.get_git_root(workspace_dir)
        if not repo_root:
            return {
                "is_git": False,
                "target": "main",
                "branch": "",
                "cwd": workspace_dir,
                "status": "",
                "diff": "",
                "files": [],
            }

        target_clean = (target or "main").strip() or "main"
        is_wt = target_clean != "main"
        cwd = self.worktree_dir_for(room_id, target_clean) if is_wt else repo_root
        if is_wt and not (cwd.is_dir() and (cwd / ".git").exists()):
            cwd = repo_root
            target_clean = "main"
            is_wt = False

        branch = self.get_current_branch(cwd)
        main_branch = self.get_current_branch(repo_root)
        st = _run_git(["status", "--short"], cwd, timeout=8.0)
        status_text = (st.stdout or "").strip()

        diff_parts: list[str] = []
        if is_wt and self.has_head_commit(repo_root):
            # Show ALL changes relative to main_branch (both committed in worktree & uncommitted!)
            df = _run_git(["diff", main_branch], cwd, timeout=12.0)
            if df.stdout.strip():
                diff_parts.append(df.stdout.rstrip())
        else:
            if self.has_head_commit(cwd):
                df = _run_git(["diff", "HEAD"], cwd, timeout=12.0)
            else:
                df = _run_git(["diff"], cwd, timeout=12.0)
            if df.stdout.strip():
                diff_parts.append(df.stdout.rstrip())

        # Include synthetic unified diffs for untracked new text files (up to 10 files / 32 KB each)
        untracked = _run_git(
            ["ls-files", "--others", "--exclude-standard"], cwd, timeout=6.0
        )
        ut_files = [l.strip() for l in (untracked.stdout or "").splitlines() if l.strip()]
        for rel in ut_files[:10]:
            fp = cwd / rel
            if not fp.is_file():
                continue
            try:
                sz = fp.stat().st_size
                if sz > 64 * 1024:
                    diff_parts.append(
                        f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1 @@\n+[新增文件，大小 {sz} 字节]"
                    )
                    continue
                raw = fp.read_bytes()
                if b"\x00" in raw[:4096]:
                    continue
                lines = raw.decode("utf-8", errors="replace").splitlines()
                body = "\n".join(f"+{ln}" for ln in lines[:250])
                cnt = min(len(lines), 250)
                diff_parts.append(
                    f"diff --git a/{rel} b/{rel}\nnew file mode 100644\n--- /dev/null\n+++ b/{rel}\n@@ -0,0 +1,{max(1, cnt)} @@\n{body}"
                )
            except Exception:
                pass

        full_diff = "\n\n".join(p for p in diff_parts if p)[:160000]
        parsed_files = _parse_unified_diff_files(full_diff)

        return {
            "is_git": True,
            "target": target_clean,
            "branch": branch,
            "main_branch": main_branch,
            "cwd": str(cwd),
            "status": status_text,
            "diff": full_diff,
            "files": parsed_files,
        }

    def merge_worktree(
        self,
        room_id: str,
        workspace_dir: str,
        engine: str,
        *,
        cleanup_after: bool = False,
        skip_verify: bool = False,
    ) -> dict[str, Any]:
        """Commit pending worktree changes and merge the agent's branch cleanly into main workspace."""
        repo_root = self.get_git_root(workspace_dir)
        if not repo_root:
            return {"ok": False, "error": "当前目录不是 Git 仓库"}
        wt_dir = self.worktree_dir_for(room_id, engine)
        if not (wt_dir.is_dir() and (wt_dir / ".git").exists()):
            return {"ok": False, "error": f"未找到 {engine} 的隔离工作树"}

        # Optional `aether.yaml` verify_before_merge gate!
        if not skip_verify:
            try:
                from .engineering_ops import ProjectWorkflowConfig

                wcfg = ProjectWorkflowConfig.load_config(str(repo_root))
                if wcfg.get("verify_before_merge") and (wcfg.get("verify") or "").strip():
                    vg = ProjectWorkflowConfig.run_verify_gate(str(wt_dir), str(repo_root))
                    if not vg.get("ok"):
                        return {
                            "ok": False,
                            "verify_failed": True,
                            "verify_output": vg.get("output", ""),
                            "error": f"合并前验收门禁（{wcfg['verify']}）未通过（退出码 {vg.get('exit_code')}），已阻止合并以保护主分支。",
                        }
            except Exception:
                pass

        branch = self.get_current_branch(wt_dir)
        main_branch = self.get_current_branch(repo_root)

        # Ensure main repo has no uncommitted modifications that would block merge
        # (ignore untracked Aether metadata under `.aether/` such as MEMORY.md & config.yaml)
        main_st = _run_git(["status", "--porcelain"], repo_root, timeout=6.0)
        dirty_lines = [
            ln
            for ln in (main_st.stdout or "").splitlines()
            if ln.strip() and not (ln.startswith("?? ") and ln[3:].strip().replace("\\", "/").startswith(".aether/"))
        ]
        if dirty_lines:
            return {
                "ok": False,
                "error": f"主工作区（{main_branch}）当前有未提交的改动，请先提交或清理主工作区后再合并，避免覆盖您的本地修改。",
            }

        # Auto-commit any uncommitted edits inside the agent's worktree
        wt_st = _run_git(["status", "--porcelain"], wt_dir, timeout=6.0)
        committed_now = False
        if (wt_st.stdout or "").strip():
            _run_git(["add", "-A"], wt_dir, timeout=10.0)
            cm = _run_git(
                [
                    "-c",
                    "user.name=Aether Agent",
                    "-c",
                    "user.email=aether@local",
                    "commit",
                    "-m",
                    f"aether({engine}): isolated worktree changes",
                ],
                wt_dir,
                timeout=12.0,
            )
            if cm.returncode != 0:
                return {
                    "ok": False,
                    "error": f"提交隔离分支改动失败：{(cm.stderr or cm.stdout).strip()[:240]}",
                }
            committed_now = True

        # Check if there is actually anything ahead of main_branch
        ah = _run_git(["rev-list", "--count", f"{main_branch}..{branch}"], repo_root, timeout=6.0)
        ahead_n = int(ah.stdout.strip()) if (ah.returncode == 0 and ah.stdout.strip().isdigit()) else 0
        if ahead_n == 0:
            return {
                "ok": True,
                "merged": False,
                "branch": branch,
                "main_branch": main_branch,
                "message": f"{ENGINE_BRANCH_LABELS.get(engine, engine)} 分支暂无相对 {main_branch} 的新改动。",
            }

        mg = _run_git(
            [
                "-c",
                "user.name=Aether Agent",
                "-c",
                "user.email=aether@local",
                "merge",
                "--no-edit",
                branch,
            ],
            repo_root,
            timeout=20.0,
        )
        if mg.returncode != 0:
            conflicts_raw = _run_git(["diff", "--name-only", "--diff-filter=U"], repo_root, timeout=5.0)
            conflicts = [l.strip() for l in (conflicts_raw.stdout or "").splitlines() if l.strip()]
            _run_git(["merge", "--abort"], repo_root, timeout=8.0)
            return {
                "ok": False,
                "conflicts": conflicts,
                "error": (
                    f"合并分支 {branch} 到 {main_branch} 时出现冲突（已自动中止合并，主分支完好无损）"
                    + (f"：冲突文件 {', '.join(conflicts[:6])}" if conflicts else f"：{(mg.stderr or mg.stdout).strip()[:200]}")
                ),
            }

        if cleanup_after:
            self.remove_worktree(room_id, workspace_dir, engine, delete_branch=True)

        return {
            "ok": True,
            "merged": True,
            "committed_now": committed_now,
            "ahead_commits": ahead_n,
            "branch": branch,
            "main_branch": main_branch,
            "message": f"已将 {ENGINE_BRANCH_LABELS.get(engine, engine)}（{branch}）的 {ahead_n} 笔改动安全合并到 {main_branch}！",
        }

    def remove_worktree(
        self,
        room_id: str,
        workspace_dir: str,
        engine: str,
        *,
        delete_branch: bool = True,
    ) -> dict[str, Any]:
        """Remove an agent's isolated worktree and optionally delete its branch."""
        repo_root = self.get_git_root(workspace_dir)
        wt_dir = self.worktree_dir_for(room_id, engine)
        branch = self.branch_name_for(room_id, engine)
        if wt_dir.is_dir():
            if repo_root:
                _run_git(["worktree", "remove", "--force", str(wt_dir)], repo_root, timeout=12.0)
            if wt_dir.exists():
                shutil.rmtree(wt_dir, ignore_errors=True)
        if repo_root:
            _run_git(["worktree", "prune"], repo_root, timeout=8.0)
            if delete_branch:
                _run_git(["branch", "-D", branch], repo_root, timeout=6.0)
        return {"ok": True, "engine": engine, "branch": branch}

    def cleanup_room_worktrees(self, room_id: str, workspace_dir: str) -> None:
        room_base = self.worktree_dir_for(room_id, "_").parent
        if not room_base.is_dir():
            return
        for child in list(room_base.iterdir()):
            if child.is_dir():
                try:
                    self.remove_worktree(room_id, workspace_dir, child.name, delete_branch=True)
                except Exception:
                    shutil.rmtree(child, ignore_errors=True)
        try:
            room_base.rmdir()
        except OSError:
            pass


class WorkspaceMemoryManager:
    """Manages persistent project memory (`MEMORY.md`) for any workspace directory."""

    @staticmethod
    def resolve_memory_path(workspace_dir: str) -> Path:
        ws = Path(workspace_dir or ".").expanduser().resolve()
        # Honor existing root MEMORY.md or AETHER.md if user already created one
        for name in ("MEMORY.md", "AETHER.md"):
            cand = ws / name
            if cand.is_file():
                return cand
        return ws / ".aether" / "MEMORY.md"

    def read_memory(self, workspace_dir: str) -> dict[str, Any]:
        p = self.resolve_memory_path(workspace_dir)
        if p.is_file():
            try:
                content = p.read_text(encoding="utf-8", errors="replace")
            except OSError:
                content = ""
            return {
                "path": str(p),
                "exists": True,
                "content": content,
                "char_count": len(content),
            }
        return {
            "path": str(p),
            "exists": False,
            "content": "",
            "char_count": 0,
        }

    def write_memory(self, workspace_dir: str, content: str) -> dict[str, Any]:
        p = self.resolve_memory_path(workspace_dir)
        text = content or ""
        if not text.strip():
            if p.is_file():
                try:
                    p.unlink()
                except OSError:
                    pass
            return {"path": str(p), "exists": False, "content": "", "char_count": 0}
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return {
            "path": str(p),
            "exists": True,
            "content": text,
            "char_count": len(text),
        }

    def get_prompt_block(self, workspace_dir: str, max_chars: int = 3600) -> str:
        info = self.read_memory(workspace_dir)
        txt = (info.get("content") or "").strip()
        if not txt:
            return ""
        if len(txt) > max_chars:
            txt = txt[:max_chars].rstrip() + "\n…（已截断，完整记忆请阅读项目 MEMORY.md）"
        return f"### 项目长期记忆 ({Path(info['path']).name})\n{txt}"


class WorkspaceTerminalManager:
    """Async per-room command runner with streaming WebSocket output and instant stop."""

    def __init__(self, broadcast: BroadcastFn) -> None:
        self.broadcast = broadcast
        self._procs: dict[str, asyncio.subprocess.Process] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._logs: dict[str, list[dict[str, Any]]] = {}

    def get_history(self, room_id: str) -> dict[str, Any]:
        proc = self._procs.get(room_id)
        running = bool(proc and proc.returncode is None)
        return {
            "running": running,
            "entries": list(self._logs.get(room_id, []))[-120:],
        }

    def clear_history(self, room_id: str) -> None:
        self._logs[room_id] = []

    async def stop_command(self, room_id: str) -> bool:
        proc = self._procs.get(room_id)
        if not proc or proc.returncode is not None:
            return False
        try:
            proc.terminate()
        except Exception:
            pass
        try:
            await asyncio.wait_for(proc.wait(), timeout=2.0)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        return True

    async def run_command(
        self, room_id: str, cwd: str, command: str, *, target_label: str = "主工作区"
    ) -> dict[str, Any]:
        cmd_text = (command or "").strip()
        if not cmd_text:
            raise ValueError("命令不能为空")
        work_dir = Path(cwd or ".").expanduser().resolve()
        if not work_dir.is_dir():
            raise ValueError(f"工作目录不存在：{work_dir}")

        if room_id in self._procs and self._procs[room_id].returncode is None:
            await self.stop_command(room_id)

        run_id = uuid.uuid4().hex[:8]
        header = {
            "id": run_id,
            "type": "cmd",
            "command": cmd_text,
            "cwd": str(work_dir),
            "target": target_label,
            "ts": time.time(),
        }
        buf = self._logs.setdefault(room_id, [])
        buf.append(header)
        if len(buf) > 160:
            del buf[:-120]

        await self.broadcast(
            {"type": "terminal_event", "room_id": room_id, "event": "start", **header}
        )

        async def _runner() -> None:
            argv = build_shell_command(cmd_text)
            env = dict(os.environ)
            env["PYTHONIOENCODING"] = "utf-8"
            exit_code = -1
            try:
                proc = await asyncio.create_subprocess_exec(
                    *argv,
                    cwd=str(work_dir),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                    env=env,
                    **get_subprocess_kwargs(hidden=True),
                )
                self._procs[room_id] = proc
                assert proc.stdout is not None
                while True:
                    chunk = await proc.stdout.read(4096)
                    if not chunk:
                        break
                    text = chunk.decode("utf-8", errors="replace")
                    item = {"id": run_id, "type": "out", "text": text, "ts": time.time()}
                    buf.append(item)
                    if len(buf) > 200:
                        del buf[:-140]
                    await self.broadcast(
                        {
                            "type": "terminal_event",
                            "room_id": room_id,
                            "event": "output",
                            "id": run_id,
                            "text": text,
                        }
                    )
                exit_code = await proc.wait()
            except asyncio.CancelledError:
                exit_code = -15
                raise
            except Exception as exc:
                err_txt = f"[执行异常] {exc}\n"
                buf.append({"id": run_id, "type": "out", "text": err_txt, "ts": time.time()})
                await self.broadcast(
                    {
                        "type": "terminal_event",
                        "room_id": room_id,
                        "event": "output",
                        "id": run_id,
                        "text": err_txt,
                    }
                )
            finally:
                self._procs.pop(room_id, None)
                done_item = {
                    "id": run_id,
                    "type": "exit",
                    "exit_code": exit_code,
                    "ts": time.time(),
                }
                buf.append(done_item)
                await self.broadcast(
                    {
                        "type": "terminal_event",
                        "room_id": room_id,
                        "event": "exit",
                        "id": run_id,
                        "exit_code": exit_code,
                    }
                )

        task = asyncio.create_task(_runner())
        self._tasks[room_id] = task
        return {"ok": True, "run_id": run_id, "cwd": str(work_dir)}
