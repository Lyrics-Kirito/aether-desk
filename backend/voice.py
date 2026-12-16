"""Speech-to-Text (STT) and Multi-Voice Neural Text-to-Speech (TTS) for 星屿 · Aether Live."""

from __future__ import annotations

import asyncio
import io
import os
import re

from .codex_adapter import _get_windows_proxy_env

NEURAL_VOICES: list[dict[str, str]] = [
    {"id": "zh-CN-YunxiNeural", "label": "云希 · 沉稳男声", "rate": "+12%"},
    {"id": "zh-CN-YunjianNeural", "label": "云健 · 播音男声", "rate": "+10%"},
    {"id": "zh-CN-YunyangNeural", "label": "云扬 · 清朗男声", "rate": "+10%"},
    {"id": "zh-CN-YunxiaNeural", "label": "云夏 · 少年男声", "rate": "+10%"},
    {"id": "zh-CN-XiaoxiaoNeural", "label": "晓晓 · 温暖女声", "rate": "+10%"},
    {"id": "zh-CN-XiaoyiNeural", "label": "晓伊 · 灵动女声", "rate": "+10%"},
    {"id": "zh-CN-XiaochenNeural", "label": "晓辰 · 知性女声", "rate": "+10%"},
    {"id": "zh-CN-XiaohanNeural", "label": "晓涵 · 温柔女声", "rate": "+10%"},
]

DEFAULT_VOICE_BY_ENGINE: dict[str, str] = {
    "codex": "zh-CN-YunxiNeural",
    "antigravity": "zh-CN-XiaoxiaoNeural",
    "claude": "zh-CN-XiaochenNeural",
    "muse": "zh-CN-YunjianNeural",
    "deepseek": "zh-CN-YunyangNeural",
    "doubao": "zh-CN-XiaoyiNeural",
}


def _apply_proxy_env() -> None:
    env = _get_windows_proxy_env()
    for k in ("HTTP_PROXY", "HTTPS_PROXY"):
        if k in env and not os.environ.get(k):
            os.environ[k] = env[k]


def _clean_text_for_speech(text: str) -> str:
    if not text:
        return ""
    s = re.sub(r"```[\s\S]*?```", "，代码已展示在文字记录中，", text)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    s = re.sub(r"https?://\S+", "链接", s)
    s = re.sub(r"[#*_~>|]+", " ", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s[:900]


def _transcribe_wav_sync(wav_bytes: bytes, language: str = "zh-CN") -> str:
    import speech_recognition as sr

    _apply_proxy_env()
    recognizer = sr.Recognizer()
    with sr.AudioFile(io.BytesIO(wav_bytes)) as src:
        audio = recognizer.record(src)
    try:
        return (recognizer.recognize_google(audio, language=language) or "").strip()
    except sr.UnknownValueError:
        return ""
    except sr.RequestError as exc:
        raise RuntimeError(f"语音识别网络请求失败：{exc}") from exc


async def transcribe_audio(
    audio_bytes: bytes,
    filename: str = "voice.wav",
    content_type: str = "audio/wav",
    language: str = "zh-CN",
) -> str:
    if not audio_bytes or len(audio_bytes) < 600:
        return ""
    if not audio_bytes[:4] == b"RIFF":
        raise RuntimeError("仅支持 WAV PCM 音频输入，请刷新页面后重试。")
    return await asyncio.to_thread(_transcribe_wav_sync, audio_bytes, language)


async def synthesize_speech(
    text: str,
    engine: str = "antigravity",
    voice: str | None = None,
) -> bytes:
    cleaned = _clean_text_for_speech(text)
    if not cleaned:
        return b""
    _apply_proxy_env()
    chosen_id = voice or DEFAULT_VOICE_BY_ENGINE.get(engine, "zh-CN-XiaoxiaoNeural")
    rate = "+10%"
    for v in NEURAL_VOICES:
        if v["id"] == chosen_id:
            rate = v["rate"]
            break
    import edge_tts

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or None
    comm = edge_tts.Communicate(cleaned, voice=chosen_id, rate=rate, proxy=proxy)
    chunks: list[bytes] = []
    async for msg in comm.stream():
        if msg["type"] == "audio":
            chunks.append(msg["data"])
    return b"".join(chunks)
