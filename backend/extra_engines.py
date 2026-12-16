"""Pluggable adapters for Claude Code, DeepSeek Harness, and 豆包 (Doubao).

Each engine supports:
1. Native CLI / Official OAuth web login entry (e.g. `claude login`, DeepSeek/Volcengine portals)
2. Official API Key login
3. Compatible proxy gateway login (e.g. Sub2API / OneAPI / custom Base URL + API Key)
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path
from typing import Any, Awaitable, Callable
from urllib.parse import urlparse

import httpx

from .attachments import format_attachments_for_prompt
from .codex_adapter import _get_windows_proxy_env
from .store import Store

EXTRA_SPECS: dict[str, dict[str, Any]] = {
    "claude": {
        "name": "Claude Code",
        "protocol": "anthropic",  # 'anthropic' | 'openai' | 'cli'
        "official_url": "https://claude.ai/login",
        "default_base_url": "https://api.anthropic.com",
        "cli_candidates": ["claude", "claude.exe", "claude.cmd"],
        "install_hint": "npm install -g @anthropic-ai/claude-code 或 winget install Anthropic.ClaudeCode",
        "default_model": "claude-sonnet-4-6",
        "models": [
            {"id": "claude-opus-4-6", "name": "Claude Opus 4.6"},
            {"id": "claude-sonnet-4-6", "name": "Claude Sonnet 4.6"},
            {"id": "claude-haiku-4-5", "name": "Claude Haiku 4.5"},
        ],
    },
    "deepseek": {
        "name": "DeepSeek Harness",
        "protocol": "openai",
        "official_url": "https://platform.deepseek.com/",
        "default_base_url": "https://api.deepseek.com/v1",
        "cli_candidates": ["deepseek", "deepseek-harness", "ds-harness"],
        "install_hint": "支持 DeepSeek 官方 API Key、Sub2API 兼容网关或本机 DeepSeek Harness CLI",
        "default_model": "deepseek-reasoner",
        "models": [
            {"id": "deepseek-reasoner", "name": "DeepSeek Reasoner (R1)"},
            {"id": "deepseek-chat", "name": "DeepSeek Chat (V3)"},
        ],
    },
    "doubao": {
        "name": "豆包 (Doubao)",
        "protocol": "openai",
        "official_url": "https://console.volcengine.com/ark",
        "default_base_url": "https://ark.cn-beijing.volces.com/api/v3",
        "cli_candidates": ["doubao", "ark"],
        "install_hint": "支持火山方舟 / 豆包官方 API Key（可填推理接入点 ep-...）或 Sub2API 兼容网关",
        "default_model": "doubao-seed-1-6-thinking",
        "models": [
            {"id": "doubao-seed-1-6-thinking", "name": "Doubao Seed 1.6 Thinking"},
            {"id": "doubao-seed-1-6", "name": "Doubao Seed 1.6"},
            {"id": "doubao-1-5-thinking-pro", "name": "Doubao 1.5 Thinking Pro"},
            {"id": "doubao-1-5-pro-32k", "name": "Doubao 1.5 Pro 32K"},
        ],
    },
}


def _find_cli(candidates: list[str], custom_path: str = "") -> str | None:
    if custom_path and Path(custom_path).is_file():
        return custom_path
    for c in candidates:
        found = shutil.which(c)
        if found:
            return found
    # Check common npm global bin on Windows
    appdata = os.environ.get("APPDATA", "")
    if appdata:
        npm_bin = Path(appdata) / "npm"
        for c in candidates:
            p = npm_bin / c
            if p.is_file():
                return str(p)
    return None


class ExtraEngineManager:
    """Manages configuration, authentication, and streaming turns for Claude / DeepSeek / Doubao."""

    def __init__(self, store: Store) -> None:
        self.store = store
        self._active_tasks: dict[str, asyncio.Task[Any]] = {}

    def _cfg_key(self, engine: str) -> str:
        return f"engine_cfg_{engine}"

    def get_config(self, engine: str) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        saved = self.store.get_setting(self._cfg_key(engine), {}) or {}
        return {
            "auth_mode": saved.get("auth_mode") or "unconfigured",  # 'unconfigured' | 'cli' | 'api_key' | 'gateway'
            "protocol": saved.get("protocol") or spec["protocol"],
            "base_url": saved.get("base_url") or spec["default_base_url"],
            "api_key": saved.get("api_key") or "",
            "model": saved.get("model") or spec["default_model"],
            "custom_models": saved.get("custom_models") or [],
            "cli_path": saved.get("cli_path") or "",
        }

    def save_config(self, engine: str, updates: dict[str, Any]) -> dict[str, Any]:
        cfg = self.get_config(engine)
        for k in ("auth_mode", "protocol", "base_url", "api_key", "model", "custom_models", "cli_path"):
            if k in updates and updates[k] is not None:
                cfg[k] = updates[k]
        self.store.set_setting(self._cfg_key(engine), cfg)
        return cfg

    def clear_auth(self, engine: str) -> None:
        cfg = self.get_config(engine)
        cfg["auth_mode"] = "unconfigured"
        cfg["api_key"] = ""
        self.store.set_setting(self._cfg_key(engine), cfg)

    def get_status(self, engine: str) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        cfg = self.get_config(engine)
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""))
        has_key = bool(cfg.get("api_key", "").strip())
        auth_mode = cfg.get("auth_mode", "unconfigured")
        if auth_mode == "cli" and not cli_exe:
            auth_mode = "unconfigured"
        ready = (auth_mode in ("api_key", "gateway") and has_key) or (auth_mode == "cli" and bool(cli_exe))
        # Build merged model list (preset + custom models)
        models = list(spec["models"])
        seen = {m["id"] for m in models}
        for cm in cfg.get("custom_models") or []:
            cid = str(cm).strip()
            if cid and cid not in seen:
                seen.add(cid)
                models.insert(0, {"id": cid, "name": cid})
        if cfg.get("model") and cfg["model"] not in seen:
            models.insert(0, {"id": cfg["model"], "name": cfg["model"]})
        masked_key = ""
        if has_key:
            k = cfg["api_key"].strip()
            masked_key = f"{k[:4]}…{k[-4:]}" if len(k) > 10 else "已保存"

        return {
            "engine": engine,
            "name": spec["name"],
            "ready": ready,
            "auth_mode": auth_mode,
            "protocol": cfg["protocol"],
            "base_url": cfg["base_url"],
            "has_key": has_key,
            "masked_key": masked_key,
            "cli_found": bool(cli_exe),
            "cli_exe": cli_exe or "",
            "official_url": spec["official_url"],
            "install_hint": spec["install_hint"],
            "default_model": cfg["model"],
            "models": models,
            "efforts": [
                {"value": "low", "label": "Low"},
                {"value": "medium", "label": "Medium"},
                {"value": "high", "label": "High"},
            ],
        }

    def get_all_statuses(self) -> dict[str, dict[str, Any]]:
        return {eng: self.get_status(eng) for eng in EXTRA_SPECS}

    @staticmethod
    def _is_ip_or_local(url: str) -> bool:
        host = (urlparse(url or "").hostname or "").lower()
        return host in ("127.0.0.1", "localhost", "::1") or bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host))

    @classmethod
    def _is_domestic_url(cls, url: str) -> bool:
        low = (url or "").lower()
        return cls._is_ip_or_local(url) or any(h in low for h in ("api.deepseek.com", "volces.com"))

    async def test_connection(self, engine: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        if engine not in EXTRA_SPECS:
            raise ValueError(f"Unknown engine: {engine}")
        cfg = self.get_config(engine)
        if overrides:
            for k in ("api_key", "base_url", "model", "protocol"):
                if overrides.get(k):
                    cfg[k] = str(overrides[k]).strip()
        key = (cfg.get("api_key") or "").strip()
        base = (cfg.get("base_url") or "").strip().rstrip("/")
        model = (cfg.get("model") or EXTRA_SPECS[engine]["default_model"]).strip()
        proto = cfg.get("protocol") or EXTRA_SPECS[engine]["protocol"]
        if not key:
            return {"ok": False, "message": "未填写 API Key，请先粘贴密钥。"}

        # Smart key-format diagnosis (e.g. UUID pasted into api.deepseek.com!)
        is_uuid = bool(re.match(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$", key))
        if "api.deepseek.com" in base.lower() and is_uuid:
            return {
                "ok": False,
                "message": "密钥格式不匹配：你填入的是 36 位 UUID（通常是火山方舟/豆包 API Key 或密钥 ID），而 DeepSeek 官方 Key 必须以 sk- 开头（35 位）。如果这是火山方舟的 DeepSeek 密钥，请将网关地址改为 https://ark.cn-beijing.volces.com/api/v3 并填写方舟模型/接入点 ID。",
            }

        verify_ssl = not self._is_ip_or_local(base)
        trust_env = not self._is_domestic_url(base)
        try:
            async with httpx.AsyncClient(timeout=20.0, verify=verify_ssl, trust_env=trust_env) as client:
                if proto == "anthropic":
                    url = base if base.endswith("/messages") else (f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages")
                    resp = await client.post(
                        url,
                        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
                        json={"model": model, "max_tokens": 16, "messages": [{"role": "user", "content": "hi"}]},
                    )
                else:
                    url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
                    resp = await client.post(
                        url,
                        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                        json={"model": model, "max_tokens": 16, "messages": [{"role": "user", "content": "hi"}]},
                    )
                if resp.status_code < 400:
                    return {"ok": True, "message": f"连接成功！模型 {model} 响应正常（HTTP {resp.status_code}）。"}
                err_txt = resp.text[:240]
                return {"ok": False, "message": f"HTTP {resp.status_code}：{err_txt}"}
        except Exception as exc:
            return {"ok": False, "message": f"网络请求失败：{exc}"}

    async def handle_auth_action(self, engine: str, payload: dict[str, Any]) -> dict[str, Any]:
        if engine not in EXTRA_SPECS:
            raise ValueError(f"Unknown engine: {engine}")
        spec = EXTRA_SPECS[engine]
        action = payload.get("action", "")

        if action == "native_login":
            cli_exe = _find_cli(spec["cli_candidates"], payload.get("cli_path", ""))
            if engine == "claude" and cli_exe:
                env = _get_windows_proxy_env()
                subprocess.Popen([cli_exe, "login"], env=env)
                self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe})
                return {"ok": True, "message": "已启动 Claude Code 原生 OAuth 登录窗口，请完成授权。"}
            # Open official web login / console portal in browser
            webbrowser.open(spec["official_url"])
            return {
                "ok": True,
                "cli_found": bool(cli_exe),
                "message": f"已在浏览器打开 {spec['name']} 官方账号入口。如已安装本地 CLI 可直接切换 CLI 模式，或复制 API Key / 网关密钥粘贴到下方即可启用。",
            }

        if action == "enable_cli":
            cli_exe = _find_cli(spec["cli_candidates"], payload.get("cli_path", ""))
            if not cli_exe:
                raise RuntimeError(f"未在本机找到 {spec['name']} CLI。安装方式：{spec['install_hint']}")
            self.save_config(engine, {"auth_mode": "cli", "cli_path": cli_exe})
            return {"ok": True, "message": f"已绑定本机 {spec['name']} CLI：{cli_exe}"}

        if action == "api_key":
            key = (payload.get("api_key") or "").strip()
            if not key:
                raise ValueError("请输入 API Key")
            base_url = (payload.get("base_url") or spec["default_base_url"]).strip()
            model = (payload.get("model") or spec["default_model"]).strip()
            protocol = payload.get("protocol") or spec["protocol"]
            self.save_config(
                engine,
                {
                    "auth_mode": "api_key",
                    "api_key": key,
                    "base_url": base_url,
                    "model": model,
                    "protocol": protocol,
                },
            )
            return {"ok": True, "message": f"{spec['name']} 官方 API 已保存并上线"}

        if action == "gateway":
            key = (payload.get("api_key") or "").strip()
            base_url = (payload.get("base_url") or "").strip()
            if not key or not base_url:
                raise ValueError("请输入中转网关地址（Base URL）与密钥（API Key）")
            model = (payload.get("model") or spec["default_model"]).strip()
            protocol = payload.get("protocol") or "openai"
            custom_models = [
                m.strip()
                for m in (payload.get("custom_models") or "").replace("，", ",").split(",")
                if m.strip()
            ] if isinstance(payload.get("custom_models"), str) else (payload.get("custom_models") or [])
            self.save_config(
                engine,
                {
                    "auth_mode": "gateway",
                    "api_key": key,
                    "base_url": base_url.rstrip("/"),
                    "model": model,
                    "protocol": protocol,
                    "custom_models": custom_models,
                },
            )
            return {"ok": True, "message": f"{spec['name']} 兼容网关已接入并上线"}

        if action == "logout":
            self.clear_auth(engine)
            return {"ok": True, "message": f"已退出 {spec['name']}"}

        raise ValueError(f"Unsupported action: {action}")

    async def send_turn(
        self,
        *,
        engine: str,
        cwd: str,
        prompt_text: str,
        attachments: list[dict[str, Any]],
        model: str | None = None,
        effort: str = "medium",
        on_thinking: Callable[[str], Awaitable[None]] | None = None,
        on_text: Callable[[str], Awaitable[None]] | None = None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        cfg = self.get_config(engine)
        spec = EXTRA_SPECS[engine]
        use_model = model or cfg["model"] or spec["default_model"]

        full_text = prompt_text
        att_block = format_attachments_for_prompt(attachments)
        if att_block:
            full_text = f"{prompt_text}\n\n{att_block}"

        if cfg["auth_mode"] == "cli":
            return await self._run_cli_turn(
                engine, cfg, cwd, full_text, on_text, on_progress=on_progress
            )

        api_key = cfg.get("api_key", "").strip()
        if not api_key:
            raise RuntimeError(f"{spec['name']} 尚未登录或配置密钥，请点击左侧「{spec['name']}」卡片完成配置。")

        if cfg.get("protocol") == "anthropic":
            return await self._stream_anthropic(
                cfg, use_model, effort, full_text, on_thinking, on_text,
                on_tool=on_tool, on_progress=on_progress,
            )
        return await self._stream_openai_compat(
            cfg, use_model, full_text, on_thinking, on_text,
            on_tool=on_tool, on_progress=on_progress,
        )

    @staticmethod
    def _short_extra_tool_name(raw: str) -> str:
        s = " ".join(str(raw or "工具").split()).strip()
        return s[:26] + ("…" if len(s) > 26 else "")

    async def _run_cli_turn(
        self,
        engine: str,
        cfg: dict[str, Any],
        cwd: str,
        full_text: str,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        spec = EXTRA_SPECS[engine]
        cli_exe = _find_cli(spec["cli_candidates"], cfg.get("cli_path", ""))
        if not cli_exe:
            raise RuntimeError(f"未找到 {engine} CLI 可执行文件")
        if on_progress:
            await on_progress({"focus": f"正在通过本地 {spec['name']} CLI 处理任务…"})
        env = _get_windows_proxy_env()
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        args = [cli_exe, "-p", full_text]
        proc = await asyncio.create_subprocess_exec(
            *args,
            cwd=cwd or None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env,
            creationflags=creationflags,
        )
        chunks: list[str] = []
        try:
            assert proc.stdout is not None and proc.stderr is not None
            while True:
                data = await proc.stdout.read(2048)
                if not data:
                    break
                piece = data.decode("utf-8", errors="replace")
                if piece:
                    chunks.append(piece)
                    if on_text:
                        await on_text(piece)
            err_b = await proc.stderr.read()
            await proc.wait()
        except asyncio.CancelledError:
            try:
                proc.terminate()
            except Exception:
                pass
            raise
        text = "".join(chunks).strip()
        if not text and err_b:
            text = err_b.decode("utf-8", errors="replace").strip()
            if text and on_text:
                await on_text(text)
        return {"text": text, "thinking": "", "status": "done"}

    async def _stream_openai_compat(
        self,
        cfg: dict[str, Any],
        model: str,
        full_text: str,
        on_thinking: Callable[[str], Awaitable[None]] | None,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        base = cfg["base_url"].rstrip("/")
        url = base if base.endswith("/chat/completions") else f"{base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {cfg['api_key'].strip()}",
            "Content-Type": "application/json",
        }
        body = {
            "model": model,
            "messages": [{"role": "user", "content": full_text}],
            "stream": True,
        }
        verify_ssl = not self._is_ip_or_local(url)
        trust_env = not self._is_domestic_url(url)
        text_buf: list[str] = []
        think_buf: list[str] = []
        seen_tools: set[str] = set()
        if on_progress:
            await on_progress({"focus": f"正在等待 {model} 思考与响应…"})
        stream_timeout = httpx.Timeout(connect=30.0, read=None, write=60.0, pool=30.0)
        async with httpx.AsyncClient(timeout=stream_timeout, verify=verify_ssl, trust_env=trust_env) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code >= 400:
                    err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                    raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        chunk = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    rc = delta.get("reasoning_content") or delta.get("reasoning") or ""
                    if rc:
                        if not think_buf and on_progress:
                            await on_progress({"focus": ""})
                        think_buf.append(rc)
                        if on_thinking:
                            await on_thinking(rc)
                    tcs = delta.get("tool_calls") or []
                    if isinstance(tcs, list) and on_tool:
                        for tc in tcs:
                            if not isinstance(tc, dict):
                                continue
                            fn = tc.get("function") or {}
                            tname = fn.get("name")
                            tid = str(tc.get("id") or f"tc-{tc.get('index', 0)}")
                            if tname and tid not in seen_tools:
                                seen_tools.add(tid)
                                await on_tool({
                                    "id": tid,
                                    "name": self._short_extra_tool_name(tname),
                                    "type": "tool",
                                    "status": "done",
                                    "detail": "",
                                })
                    ct = delta.get("content") or ""
                    if ct:
                        text_buf.append(ct)
                        if on_text:
                            await on_text(ct)
        return {"text": "".join(text_buf).strip(), "thinking": "".join(think_buf).strip(), "status": "done"}

    async def _stream_anthropic(
        self,
        cfg: dict[str, Any],
        model: str,
        effort: str,
        full_text: str,
        on_thinking: Callable[[str], Awaitable[None]] | None,
        on_text: Callable[[str], Awaitable[None]] | None,
        on_tool: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
        on_progress: Callable[[dict[str, Any]], Awaitable[None]] | None = None,
    ) -> dict[str, Any]:
        base = cfg["base_url"].rstrip("/")
        url = base if base.endswith("/messages") else (f"{base}/messages" if base.endswith("/v1") else f"{base}/v1/messages")
        headers = {
            "x-api-key": cfg["api_key"].strip(),
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": full_text}],
            "stream": True,
        }
        if effort in ("medium", "high"):
            body["thinking"] = {"type": "enabled", "budget_tokens": 2048 if effort == "high" else 1024}
        verify_ssl = not self._is_ip_or_local(url)
        trust_env = not self._is_domestic_url(url)
        text_buf: list[str] = []
        think_buf: list[str] = []
        if on_progress:
            await on_progress({"focus": f"正在等待 {model} 思考与响应…"})
        stream_timeout = httpx.Timeout(connect=30.0, read=None, write=60.0, pool=30.0)
        async with httpx.AsyncClient(timeout=stream_timeout, verify=verify_ssl, trust_env=trust_env) as client:
            async with client.stream("POST", url, headers=headers, json=body) as resp:
                if resp.status_code >= 400:
                    err = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                    raise RuntimeError(f"HTTP {resp.status_code}: {err}")
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str:
                        continue
                    try:
                        ev = json.loads(data_str)
                    except json.JSONDecodeError:
                        continue
                    etype = ev.get("type")
                    if etype == "content_block_start" and on_tool:
                        blk = ev.get("content_block") or {}
                        if blk.get("type") == "tool_use":
                            await on_tool({
                                "id": str(blk.get("id") or f"tu-{ev.get('index', 0)}"),
                                "name": self._short_extra_tool_name(blk.get("name") or "工具"),
                                "type": "tool",
                                "status": "done",
                                "detail": "",
                            })
                    elif etype == "content_block_delta":
                        d = ev.get("delta") or {}
                        if d.get("type") == "thinking_delta" and d.get("thinking"):
                            if not think_buf and on_progress:
                                await on_progress({"focus": ""})
                            think_buf.append(d["thinking"])
                            if on_thinking:
                                await on_thinking(d["thinking"])
                        elif d.get("type") == "text_delta" and d.get("text"):
                            text_buf.append(d["text"])
                            if on_text:
                                await on_text(d["text"])
        return {"text": "".join(text_buf).strip(), "thinking": "".join(think_buf).strip(), "status": "done"}
