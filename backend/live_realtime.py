"""Native Audio-to-Audio Realtime WebSocket Bridge (OpenAI Realtime + Gemini Live BidiGenerateContent).

Enables true ~300ms direct Audio-in -> Audio-out streaming without STT/TTS hops
whenever the user supplies an OpenAI Realtime API key and/or Gemini API key.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import ssl
from typing import Any
from urllib.parse import urlparse

import websockets
from fastapi import WebSocket

from .codex_adapter import _get_windows_proxy_env
from .store import Store

OPENAI_REALTIME_VOICES = [
    {"id": "ash", "label": "Ash · 沉稳男声"},
    {"id": "echo", "label": "Echo · 温暖男声"},
    {"id": "verse", "label": "Verse · 磁性男声"},
    {"id": "ballad", "label": "Ballad · 温润叙事"},
    {"id": "coral", "label": "Coral · 清亮女声"},
    {"id": "shimmer", "label": "Shimmer · 柔和女声"},
    {"id": "sage", "label": "Sage · 知性女声"},
    {"id": "alloy", "label": "Alloy · 中性均衡"},
]

GEMINI_LIVE_VOICES = [
    {"id": "Aoede", "label": "Aoede · 清雅女声"},
    {"id": "Kore", "label": "Kore · 明亮女声"},
    {"id": "Leda", "label": "Leda · 温婉女声"},
    {"id": "Zephyr", "label": "Zephyr · 轻快清透"},
    {"id": "Puck", "label": "Puck · 灵动男声"},
    {"id": "Charon", "label": "Charon · 深沉男声"},
    {"id": "Fenrir", "label": "Fenrir · 沉稳男声"},
    {"id": "Orus", "label": "Orus · 干练男声"},
]


def get_realtime_config(store: Store) -> dict[str, Any]:
    saved = store.get_setting("live_realtime_cfg", {}) or {}
    return {
        "openai_key": saved.get("openai_key") or "",
        "openai_ws_url": saved.get("openai_ws_url") or "wss://api.openai.com/v1/realtime?model=gpt-realtime",
        "openai_voice": saved.get("openai_voice") or "ash",
        "gemini_key": saved.get("gemini_key") or "",
        "gemini_model": saved.get("gemini_model") or "models/gemini-2.5-flash-native-audio-preview-12-2025",
        "gemini_voice": saved.get("gemini_voice") or "Aoede",
    }


def save_realtime_config(store: Store, updates: dict[str, Any]) -> dict[str, Any]:
    cfg = get_realtime_config(store)
    for k in ("openai_key", "openai_ws_url", "openai_voice", "gemini_key", "gemini_model", "gemini_voice"):
        if k in updates and updates[k] is not None:
            cfg[k] = str(updates[k]).strip()
    store.set_setting("live_realtime_cfg", cfg)
    return cfg


def get_public_realtime_status(store: Store) -> dict[str, Any]:
    cfg = get_realtime_config(store)
    return {
        "openai_ready": bool(cfg["openai_key"]),
        "openai_ws_url": cfg["openai_ws_url"],
        "openai_voice": cfg["openai_voice"],
        "openai_voices": OPENAI_REALTIME_VOICES,
        "gemini_ready": bool(cfg["gemini_key"]),
        "gemini_model": cfg["gemini_model"],
        "gemini_voice": cfg["gemini_voice"],
        "gemini_voices": GEMINI_LIVE_VOICES,
    }


async def run_native_live_bridge(client_ws: WebSocket, store: Store, targets: list[str], voices: dict[str, str]) -> None:
    """Bridge browser PCM16 16kHz mic audio directly to OpenAI Realtime & Gemini Live WebSockets."""
    cfg = get_realtime_config(store)
    proxy_env = _get_windows_proxy_env()
    for k in ("HTTP_PROXY", "HTTPS_PROXY"):
        if k in proxy_env and not os.environ.get(k):
            os.environ[k] = proxy_env[k]

    upstreams: dict[str, Any] = {}
    tasks: list[asyncio.Task[Any]] = []
    send_lock = asyncio.Lock()

    async def send_client(payload: dict[str, Any]) -> None:
        async with send_lock:
            try:
                await client_ws.send_text(json.dumps(payload, ensure_ascii=False))
            except Exception:
                pass

    # 1. Connect OpenAI Realtime if Codex is targeted & key is configured
    if "codex" in targets and cfg["openai_key"]:
        try:
            oai_host = (urlparse(cfg["openai_ws_url"]).hostname or "").lower()
            is_ip_host = oai_host in ("127.0.0.1", "localhost", "::1") or bool(re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", oai_host))
            ssl_ctx = ssl._create_unverified_context() if is_ip_host else True
            oai_ws = await websockets.connect(
                cfg["openai_ws_url"],
                additional_headers={
                    "Authorization": f"Bearer {cfg['openai_key']}",
                    "OpenAI-Beta": "realtime=v1",
                },
                ssl=ssl_ctx,
                open_timeout=12,
            )
            voice = voices.get("codex") or cfg["openai_voice"] or "ash"
            await oai_ws.send(
                json.dumps(
                    {
                        "type": "session.update",
                        "session": {
                            "modalities": ["audio", "text"],
                            "voice": voice,
                            "input_audio_format": "pcm16",
                            "output_audio_format": "pcm16",
                            "instructions": "你是星屿实时通话里的 Codex，请用自然简洁的中文口语直接回应，像老朋友打电话一样。",
                            "turn_detection": {"type": "server_vad", "silence_duration_ms": 550},
                        },
                    }
                )
            )
            upstreams["codex"] = oai_ws
            await send_client({"type": "native_connected", "engine": "codex", "voice": voice})

            async def _read_oai() -> None:
                try:
                    async for raw in oai_ws:
                        ev = json.loads(raw)
                        et = ev.get("type", "")
                        if et in ("response.audio.delta", "response.output_audio.delta") and ev.get("delta"):
                            await send_client({"type": "audio_delta", "engine": "codex", "pcm24k_b64": ev["delta"]})
                        elif et in ("response.audio_transcript.delta", "response.output_audio_transcript.delta") and ev.get("delta"):
                            await send_client({"type": "transcript_delta", "engine": "codex", "delta": ev["delta"]})
                        elif et == "response.done":
                            await send_client({"type": "turn_done", "engine": "codex"})
                        elif et == "error":
                            await send_client({"type": "native_error", "engine": "codex", "error": str(ev.get("error"))})
                except Exception as exc:
                    await send_client({"type": "native_error", "engine": "codex", "error": str(exc)})

            tasks.append(asyncio.create_task(_read_oai()))
        except Exception as exc:
            await send_client({"type": "native_error", "engine": "codex", "error": f"OpenAI Realtime 连接失败：{exc}"})

    # 2. Connect Gemini Live BidiGenerateContent if Antigravity is targeted & key is configured
    if "antigravity" in targets and cfg["gemini_key"]:
        try:
            g_url = (
                "wss://generativelanguage.googleapis.com/ws/"
                "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
                f"?key={cfg['gemini_key']}"
            )
            gem_ws = await websockets.connect(g_url, open_timeout=12)
            g_voice = voices.get("antigravity") or cfg["gemini_voice"] or "Aoede"
            await gem_ws.send(
                json.dumps(
                    {
                        "setup": {
                            "model": cfg["gemini_model"],
                            "generationConfig": {
                                "responseModalities": ["AUDIO"],
                                "speechConfig": {
                                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": g_voice}}
                                },
                            },
                            "systemInstruction": {
                                "parts": [
                                    {
                                        "text": "你是星屿实时通话里的 Antigravity，请用自然简洁的中文口语直接回应，像朋友语音连麦一样流畅。"
                                    }
                                ]
                            },
                        }
                    }
                )
            )
            upstreams["antigravity"] = gem_ws
            await send_client({"type": "native_connected", "engine": "antigravity", "voice": g_voice})

            async def _read_gem() -> None:
                try:
                    async for raw in gem_ws:
                        ev = json.loads(raw if isinstance(raw, str) else raw.decode("utf-8", errors="replace"))
                        sc = ev.get("serverContent") or {}
                        mt = sc.get("modelTurn") or {}
                        for part in mt.get("parts") or []:
                            inline = part.get("inlineData") or {}
                            if inline.get("data") and "audio" in (inline.get("mimeType") or ""):
                                await send_client({"type": "audio_delta", "engine": "antigravity", "pcm24k_b64": inline["data"]})
                            if part.get("text"):
                                await send_client({"type": "transcript_delta", "engine": "antigravity", "delta": part["text"]})
                        if sc.get("turnComplete"):
                            await send_client({"type": "turn_done", "engine": "antigravity"})
                except Exception as exc:
                    await send_client({"type": "native_error", "engine": "antigravity", "error": str(exc)})

            tasks.append(asyncio.create_task(_read_gem()))
        except Exception as exc:
            await send_client({"type": "native_error", "engine": "antigravity", "error": f"Gemini Live 连接失败：{exc}"})

    if not upstreams:
        await send_client({"type": "native_unavailable", "message": "未配置原生实时语音 API Key，已自动使用极速流式语音引擎。"})
        return

    try:
        while True:
            raw = await client_ws.receive_text()
            msg = json.loads(raw)
            mtype = msg.get("type")
            if mtype == "audio_chunk" and msg.get("pcm16_b64"):
                b64 = msg["pcm16_b64"]
                if "codex" in upstreams:
                    await upstreams["codex"].send(json.dumps({"type": "input_audio_buffer.append", "audio": b64}))
                if "antigravity" in upstreams:
                    await upstreams["antigravity"].send(
                        json.dumps(
                            {
                                "realtimeInput": {
                                    "mediaChunks": [{"mimeType": "audio/pcm;rate=16000", "data": b64}]
                                }
                            }
                        )
                    )
            elif mtype == "barge_in":
                if "codex" in upstreams:
                    await upstreams["codex"].send(json.dumps({"type": "response.cancel"}))
            elif mtype == "close":
                break
    except Exception:
        pass
    finally:
        for t in tasks:
            t.cancel()
        for ws in upstreams.values():
            try:
                await ws.close()
            except Exception:
                pass
