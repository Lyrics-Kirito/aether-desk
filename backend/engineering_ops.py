"""Orca-Grade Engineering Operations for 星屿 · Aether v2.1.0:
1. WorkspaceCheckpointManager: zero-pollution Git tree snapshots (captures tracked + untracked
   files via isolated temp GIT_INDEX_FILE) with 1-click reversible rollback.
2. ProjectWorkflowConfig: optional `aether.yaml` / `.aether/config.yaml` per-repo `setup`
   (copy .env + run init script in fresh worktrees) and `verify` test gate before merge.
3. GitHubOpsManager: 1-click commit/push, Draft PR creation, and failed GitHub Actions CI log
   retrieval (auto-injecting OS system proxy + locating `gh`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from .paths import get_data_dir
from .platform_compat import build_shell_command, get_system_proxy_env, get_subprocess_kwargs
from .worktree_mgr import GitWorktreeManager, _run_git


def _find_gh_exe() -> str | None:
    found = shutil.which("gh")
    if found:
        return found
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        cand = Path(local_app) / "Programs" / "gh" / "bin" / "gh.exe"
        if cand.is_file():
            return str(cand)
    for p in ("/opt/homebrew/bin/gh", "/usr/local/bin/gh", "/usr/bin/gh"):
        if Path(p).is_file():
            return p
    return None


def _run_gh(args: list[str], cwd: Path | str, timeout: float = 25.0) -> subprocess.CompletedProcess[str]:
    gh = _find_gh_exe()
    if not gh:
        raise RuntimeError("未检测到 GitHub CLI (gh)，请先安装并登录 gh")
    env = dict(os.environ)
    env.update(get_system_proxy_env())
    return subprocess.run(
        [gh, *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
        **get_subprocess_kwargs(hidden=True),
    )


class WorkspaceCheckpointManager:
    """Zero-pollution Git tree checkpoints that never touch HEAD, git log, or user's stash."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = (base_dir or (get_data_dir() / "checkpoints")).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _meta_path(self, room_id: str) -> Path:
        safe = re.sub(r"[^a-zA-Z0-9_-]", "", room_id)[:24] or "room"
        return self.base_dir / f"{safe}.json"

    def _load_list(self, room_id: str) -> list[dict[str, Any]]:
        p = self._meta_path(room_id)
        if not p.is_file():
            return []
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_list(self, room_id: str, items: list[dict[str, Any]]) -> None:
        p = self._meta_path(room_id)
        p.write_text(json.dumps(items[-30:], ensure_ascii=False, indent=2), encoding="utf-8")

    def list_checkpoints(self, room_id: str, target: str | None = None) -> list[dict[str, Any]]:
        items = self._load_list(room_id)
        if target:
            items = [x for x in items if (x.get("target") or "main") == target]
        return list(reversed(items))

    def create_checkpoint(
        self,
        room_id: str,
        cwd: str,
        *,
        label: str = "手动存档检查点",
        target: str = "main",
        auto: bool = False,
    ) -> dict[str, Any]:
        repo_root = GitWorktreeManager.get_git_root(cwd)
        if not repo_root:
            return {"ok": False, "error": "当前目录不是 Git 仓库，无法创建检查点"}

        work_dir = Path(cwd).resolve()
        tmp_idx_fd, tmp_idx_name = tempfile.mkstemp(prefix="aether_cp_idx_")
        os.close(tmp_idx_fd)
        try:
            # Remove empty file so git creates a clean index
            Path(tmp_idx_name).unlink(missing_ok=True)
            env = dict(os.environ)
            env["GIT_INDEX_FILE"] = tmp_idx_name
            env["GIT_TERMINAL_PROMPT"] = "0"

            def _git_idx(args: list[str], timeout: float = 15.0) -> subprocess.CompletedProcess[str]:
                return subprocess.run(
                    ["git", *args],
                    cwd=str(work_dir),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=timeout,
                    env=env,
                    **get_subprocess_kwargs(hidden=True),
                )

            # Seed temp index from HEAD if present, then add all working-tree + untracked files
            if GitWorktreeManager.has_head_commit(work_dir):
                _git_idx(["read-tree", "HEAD"], timeout=10.0)
            add_res = _git_idx(["add", "-A"], timeout=20.0)
            if add_res.returncode != 0:
                return {"ok": False, "error": f"快照暂存失败：{(add_res.stderr or add_res.stdout).strip()[:200]}"}

            wt_res = _git_idx(["write-tree"], timeout=15.0)
            if wt_res.returncode != 0 or not wt_res.stdout.strip():
                return {"ok": False, "error": f"生成树快照失败：{(wt_res.stderr or wt_res.stdout).strip()[:200]}"}
            tree_sha = wt_res.stdout.strip()

            # Deduplicate identical consecutive snapshots for auto-checkpoints
            existing = self._load_list(room_id)
            same_tgt = [x for x in existing if (x.get("target") or "main") == target]
            if auto and same_tgt and same_tgt[-1].get("tree") == tree_sha:
                return {"ok": True, "skipped": True, "checkpoint": same_tgt[-1]}

            # Pin snapshot under a private git ref (`refs/aether-checkpoints/<id>`) so git gc never purges it!
            cp_id = uuid.uuid4().hex[:10]
            commit_args = [
                "-c", "user.name=Aether Checkpoint",
                "-c", "user.email=aether@local",
                "commit-tree", tree_sha, "-m", label,
            ]
            if GitWorktreeManager.has_head_commit(work_dir):
                head_sha = _run_git(["rev-parse", "HEAD"], work_dir).stdout.strip()
                if head_sha:
                    commit_args = [
                        "-c", "user.name=Aether Checkpoint",
                        "-c", "user.email=aether@local",
                        "commit-tree", tree_sha, "-p", head_sha, "-m", label,
                    ]
            cm_res = _git_idx(commit_args, timeout=10.0)
            commit_sha = cm_res.stdout.strip() if cm_res.returncode == 0 else ""
            if commit_sha:
                _run_git(["update-ref", f"refs/aether-checkpoints/{cp_id}", commit_sha], work_dir, timeout=6.0)

            st = _run_git(["status", "--short"], work_dir, timeout=6.0)
            dirty_cnt = len([l for l in (st.stdout or "").splitlines() if l.strip()])
            branch = GitWorktreeManager.get_current_branch(work_dir)

            rec = {
                "id": cp_id,
                "tree": tree_sha,
                "commit": commit_sha,
                "label": label,
                "target": target,
                "branch": branch,
                "cwd": str(work_dir),
                "dirty_count": dirty_cnt,
                "auto": auto,
                "created_at": time.time(),
            }
            existing.append(rec)
            self._save_list(room_id, existing)
            return {"ok": True, "skipped": False, "checkpoint": rec}
        finally:
            Path(tmp_idx_name).unlink(missing_ok=True)

    def restore_checkpoint(
        self,
        room_id: str,
        checkpoint_id: str,
        fallback_cwd: str,
    ) -> dict[str, Any]:
        items = self._load_list(room_id)
        rec = next((x for x in items if x.get("id") == checkpoint_id), None)
        if not rec:
            return {"ok": False, "error": "未找到该检查点记录"}

        work_dir = Path(rec.get("cwd") or fallback_cwd).resolve()
        if not work_dir.is_dir():
            work_dir = Path(fallback_cwd).resolve()
        tree_sha = str(rec.get("tree") or "").strip()
        if not tree_sha:
            return {"ok": False, "error": "检查点树哈希无效"}

        # Save an automatic safety backup right before rollback so rollback itself is 100% reversible!
        self.create_checkpoint(
            room_id,
            str(work_dir),
            label=f"回滚前自动保护快照（将恢复至：{rec.get('label', checkpoint_id)[:24]}）",
            target=str(rec.get("target") or "main"),
            auto=False,
        )

        # Verify tree exists
        chk = _run_git(["cat-file", "-t", tree_sha], work_dir, timeout=6.0)
        if chk.returncode != 0 or chk.stdout.strip() != "tree":
            return {"ok": False, "error": "该检查点对象已不可用"}

        # 1. Remove untracked non-ignored files introduced after the snapshot
        _run_git(["clean", "-fd"], work_dir, timeout=15.0)
        # 2. Restore working tree directly from the saved tree object WITHOUT moving HEAD!
        rt = _run_git(["read-tree", "--reset", "-u", tree_sha], work_dir, timeout=20.0)
        if rt.returncode != 0:
            return {"ok": False, "error": f"恢复工作区失败：{(rt.stderr or rt.stdout).strip()[:240]}"}
        # 3. Reset index back to HEAD (keeping restored files on disk) so git status accurately reflects working edits
        if GitWorktreeManager.has_head_commit(work_dir):
            _run_git(["reset", "--mixed", "HEAD"], work_dir, timeout=10.0)
        return {"ok": True, "checkpoint": rec, "cwd": str(work_dir)}


class ProjectWorkflowConfig:
    """Reads/writes `aether.yaml` (setup/verify/copy_files) and runs worktree setup & verify gates."""

    @staticmethod
    def resolve_config_path(workspace_dir: str) -> Path:
        root = GitWorktreeManager.get_git_root(workspace_dir) or Path(workspace_dir or ".").resolve()
        for rel in ("aether.yaml", "aether.yml", ".aether/config.yaml"):
            cand = root / rel
            if cand.is_file():
                return cand
        return root / ".aether" / "config.yaml"

    @classmethod
    def load_config(cls, workspace_dir: str) -> dict[str, Any]:
        p = cls.resolve_config_path(workspace_dir)
        base = {
            "path": str(p),
            "exists": False,
            "setup": "",
            "verify": "",
            "verify_before_merge": False,
            "copy_files": [".env", ".env.local"],
        }
        if not p.is_file():
            return base
        try:
            raw = p.read_text(encoding="utf-8", errors="replace")
            import yaml

            parsed = yaml.safe_load(raw) or {}
            if not isinstance(parsed, dict):
                return base
            scripts = parsed.get("scripts") if isinstance(parsed.get("scripts"), dict) else {}
            setup = str(parsed.get("setup") or scripts.get("setup") or "").strip()
            verify = str(parsed.get("verify") or scripts.get("verify") or "").strip()
            vbm = bool(parsed.get("verify_before_merge", False))
            cf = parsed.get("copy_files")
            if isinstance(cf, list):
                copy_files = [str(x).strip() for x in cf if str(x).strip()]
            else:
                copy_files = [".env", ".env.local"]
            return {
                "path": str(p),
                "exists": True,
                "setup": setup,
                "verify": verify,
                "verify_before_merge": vbm,
                "copy_files": copy_files,
            }
        except Exception:
            return base

    @classmethod
    def save_config(
        cls,
        workspace_dir: str,
        *,
        setup: str = "",
        verify: str = "",
        verify_before_merge: bool = False,
        copy_files: list[str] | None = None,
    ) -> dict[str, Any]:
        p = cls.resolve_config_path(workspace_dir)
        p.parent.mkdir(parents=True, exist_ok=True)
        import yaml

        cf = [str(x).strip() for x in (copy_files if copy_files is not None else [".env", ".env.local"]) if str(x).strip()]
        payload = {
            "setup": (setup or "").strip(),
            "verify": (verify or "").strip(),
            "verify_before_merge": bool(verify_before_merge),
            "copy_files": cf,
        }
        p.write_text(
            "# 星屿 · Aether 项目自动化脚本配置（新建 Worktree 自动初始化 + 合并前验收门禁）\n"
            + yaml.safe_dump(payload, allow_unicode=True, sort_keys=False),
            encoding="utf-8",
        )
        return cls.load_config(workspace_dir)

    @classmethod
    def run_worktree_setup(cls, repo_root: Path, wt_dir: Path) -> dict[str, Any]:
        cfg = cls.load_config(str(repo_root))
        copied: list[str] = []
        for rel in cfg.get("copy_files") or []:
            src = (repo_root / rel).resolve()
            dst = (wt_dir / rel).resolve()
            try:
                if src.is_file() and str(src).startswith(str(repo_root.resolve())) and not dst.exists():
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, dst)
                    copied.append(rel)
            except OSError:
                pass

        setup_cmd = (cfg.get("setup") or "").strip()
        if not setup_cmd:
            return {"ok": True, "ran": False, "copied": copied, "output": ""}
        t0 = time.monotonic()
        try:
            res = subprocess.run(
                build_shell_command(setup_cmd),
                cwd=str(wt_dir),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=180.0,
                **get_subprocess_kwargs(hidden=True),
            )
            out = ((res.stdout or "") + "\n" + (res.stderr or "")).strip()[-3000:]
            return {
                "ok": res.returncode == 0,
                "ran": True,
                "exit_code": res.returncode,
                "copied": copied,
                "output": out,
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        except Exception as exc:
            return {"ok": False, "ran": True, "copied": copied, "output": str(exc)}

    @classmethod
    def run_verify_gate(cls, cwd: str, workspace_dir: str) -> dict[str, Any]:
        cfg = cls.load_config(workspace_dir)
        cmd = (cfg.get("verify") or "").strip()
        if not cmd:
            return {"ok": False, "configured": False, "error": "尚未配置验收门禁命令（verify），请先点击「脚本」配置"}
        t0 = time.monotonic()
        try:
            res = subprocess.run(
                build_shell_command(cmd),
                cwd=str(Path(cwd).resolve()),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=240.0,
                **get_subprocess_kwargs(hidden=True),
            )
            out = ((res.stdout or "") + "\n" + (res.stderr or "")).strip()[-6000:]
            return {
                "ok": res.returncode == 0,
                "configured": True,
                "command": cmd,
                "exit_code": res.returncode,
                "output": out,
                "duration_ms": int((time.monotonic() - t0) * 1000),
            }
        except subprocess.TimeoutExpired:
            return {"ok": False, "configured": True, "command": cmd, "exit_code": -1, "output": "验收命令超时（>240s）"}
        except Exception as exc:
            return {"ok": False, "configured": True, "command": cmd, "exit_code": -1, "output": str(exc)}


class GitHubOpsManager:
    """Git Commit/Push + GitHub PR & Failed Actions CI Log Loop via `gh` CLI."""

    @staticmethod
    def suggest_commit_message(cwd: str) -> str:
        st = _run_git(["status", "--short"], cwd, timeout=6.0)
        lines = [l.strip() for l in (st.stdout or "").splitlines() if l.strip()]
        if not lines:
            return "chore: update workspace"
        names = [l.split(None, 1)[-1].strip().strip('"') for l in lines]
        bases = [Path(n).name for n in names[:3]]
        suffix = f" 等 {len(names)} 个文件" if len(names) > 3 else ""
        return f"feat: update {', '.join(bases)}{suffix}"

    @staticmethod
    def commit_and_push(cwd: str, message: str, *, push: bool = False) -> dict[str, Any]:
        msg = (message or "").strip()
        if not msg:
            return {"ok": False, "error": "提交信息不能为空"}
        repo = GitWorktreeManager.get_git_root(cwd)
        if not repo:
            return {"ok": False, "error": "当前目录不是 Git 仓库"}
        st = _run_git(["status", "--porcelain"], cwd, timeout=8.0)
        if not (st.stdout or "").strip():
            if not push:
                return {"ok": False, "error": "当前工作区没有需要提交的改动"}
        else:
            add = _run_git(["add", "-A"], cwd, timeout=12.0)
            if add.returncode != 0:
                return {"ok": False, "error": (add.stderr or add.stdout).strip()[:240]}
            cm = _run_git(["commit", "-m", msg], cwd, timeout=15.0)
            if cm.returncode != 0:
                return {"ok": False, "error": (cm.stderr or cm.stdout).strip()[:240]}

        pushed = False
        push_out = ""
        if push:
            env = dict(os.environ)
            env.update(get_system_proxy_env())
            env["GIT_TERMINAL_PROMPT"] = "0"
            br = GitWorktreeManager.get_current_branch(Path(cwd))
            pr = subprocess.run(
                ["git", "push", "-u", "origin", br],
                cwd=str(cwd),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=45.0,
                env=env,
                **get_subprocess_kwargs(hidden=True),
            )
            push_out = ((pr.stdout or "") + "\n" + (pr.stderr or "")).strip()[:400]
            if pr.returncode != 0:
                return {"ok": False, "committed": True, "pushed": False, "error": f"已提交但推送失败：{push_out}"}
            pushed = True

        sha = _run_git(["rev-parse", "--short", "HEAD"], cwd, timeout=5.0).stdout.strip()
        return {"ok": True, "committed": True, "pushed": pushed, "sha": sha, "output": push_out}

    @staticmethod
    def get_ci_and_pr_status(cwd: str) -> dict[str, Any]:
        repo = GitWorktreeManager.get_git_root(cwd)
        if not repo:
            return {"ok": False, "gh_available": bool(_find_gh_exe()), "error": "当前目录不是 Git 仓库"}
        if not _find_gh_exe():
            return {"ok": False, "gh_available": False, "error": "本机未安装 GitHub CLI (gh)"}

        branch = GitWorktreeManager.get_current_branch(Path(cwd))
        runs: list[dict[str, Any]] = []
        prs: list[dict[str, Any]] = []
        err = ""
        try:
            r = _run_gh(
                ["run", "list", "--limit", "6", "--json", "databaseId,displayTitle,status,conclusion,headBranch,url,createdAt,workflowName"],
                cwd,
                timeout=20.0,
            )
            if r.returncode == 0 and r.stdout.strip():
                runs = json.loads(r.stdout)
            elif r.stderr.strip():
                err = r.stderr.strip()[:240]
        except Exception as exc:
            err = str(exc)

        try:
            p = _run_gh(
                ["pr", "list", "--limit", "6", "--json", "number,title,state,isDraft,headRefName,url"],
                cwd,
                timeout=20.0,
            )
            if p.returncode == 0 and p.stdout.strip():
                prs = json.loads(p.stdout)
        except Exception:
            pass

        return {
            "ok": True,
            "gh_available": True,
            "branch": branch,
            "runs": runs,
            "prs": prs,
            "warning": err,
        }

    @staticmethod
    def fetch_failed_ci_log(cwd: str, run_id: str) -> dict[str, Any]:
        if not run_id:
            return {"ok": False, "error": "缺少 run_id"}
        try:
            r = _run_gh(["run", "view", str(run_id), "--log-failed"], cwd, timeout=30.0)
            txt = (r.stdout or r.stderr or "").strip()
            if not txt:
                return {"ok": False, "error": "该流水线暂无失败日志（可能仍在运行中或已被取消）"}
            if len(txt) > 4500:
                txt = "…（已截取末尾 4500 字核心报错）\n" + txt[-4500:]
            return {"ok": True, "run_id": str(run_id), "log": txt}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @staticmethod
    def create_draft_pr(cwd: str, title: str, body: str = "", *, draft: bool = True) -> dict[str, Any]:
        t = (title or "").strip()
        if not t:
            return {"ok": False, "error": "PR 标题不能为空"}
        # Ensure branch is pushed first
        br = GitWorktreeManager.get_current_branch(Path(cwd))
        env = dict(os.environ)
        env.update(get_system_proxy_env())
        env["GIT_TERMINAL_PROMPT"] = "0"
        subprocess.run(
            ["git", "push", "-u", "origin", br],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=45.0,
            env=env,
            **get_subprocess_kwargs(hidden=True),
        )
        args = ["pr", "create", "--title", t, "--body", body or "由「星屿 · Aether」多智能体协作生成。"]
        if draft:
            args.append("--draft")
        try:
            r = _run_gh(args, cwd, timeout=30.0)
            out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
            if r.returncode != 0:
                return {"ok": False, "error": out[:300]}
            m = re.search(r"https?://\S+", out)
            return {"ok": True, "url": m.group(0) if m else out, "output": out}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
