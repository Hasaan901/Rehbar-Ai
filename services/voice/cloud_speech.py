"""Free cloud + local speech helper for Streamlit Community Cloud & local runs.

Design rules:
- STT priority:
  1. Groq Whisper free tier (``whisper-large-v3-turbo``) when ``GROQ_API_KEY``
     is provided in Streamlit secrets or environment variables. Always flags
     ``sent_externally=True`` so the UI shows an explicit privacy notice.
  2. Existing local ``services.voice.asr`` (Whisper) when installed locally.
  3. Honest ``status="unavailable"`` so the UI falls back cleanly to typing.
- TTS:
  - ``edge-tts`` free neural voices returning in-memory MP3 bytes (cached via
    LRU cache, zero disk writes).
  - Honest disclosure for Punjabi (Shahmukhi): ``edge-tts`` does not ship a
    dedicated ``pa-PK`` Shahmukhi voice, so ``ur-PK-UzmaNeural`` is used with
    an explicit warning.
- Zero Ollama dependency.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from functools import lru_cache
import os
from typing import Any, Literal

import requests

from models.voice import resolve_voice_language
from services.voice.asr import get_default_asr_provider, transcribe_audio
from services.voice.audio import validate_wav_audio

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
GROQ_WHISPER_MODEL = "whisper-large-v3-turbo"

EDGE_TTS_VOICES: dict[str, tuple[str, str | None]] = {
    "en": ("en-US-AriaNeural", None),
    "ur": ("ur-PK-UzmaNeural", None),
    "pa": (
        "ur-PK-UzmaNeural",
        "edge-tts does not offer a dedicated Pakistani Punjabi (Shahmukhi) voice; using ur-PK-UzmaNeural.",
    ),
}

STTStatus = Literal["ok", "unavailable", "invalid_audio", "error"]
TTSCloudStatus = Literal["ok", "unavailable", "error"]


@dataclass(frozen=True)
class CloudSTTResult:
    status: STTStatus
    text: str = ""
    provider: str = "none"
    sent_externally: bool = False
    language: str = "en"
    error_message: str | None = None


@dataclass(frozen=True)
class CloudTTSResult:
    status: TTSCloudStatus
    audio_bytes: bytes | None = None
    mime_type: str = "audio/mpeg"
    voice: str | None = None
    provider: str = "edge_tts"
    warning: str | None = None
    error_message: str | None = None


def get_groq_api_key() -> str | None:
    """Read GROQ_API_KEY from Streamlit secrets first, then environment."""
    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is not None:
            val = secrets.get("GROQ_API_KEY")
            if val and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    env_val = os.getenv("GROQ_API_KEY", "").strip()
    return env_val or None


def stt_privacy_notice(lang_code: str) -> str:
    """Clear privacy notice shown whenever audio will be sent to Groq API."""
    return {
        "en": "Privacy notice: When you record using Groq Whisper, your audio clip is sent to Groq's API solely to convert speech into text. You can type instead anytime.",
        "ur": "رازداری کی اطلاع: جب آپ Groq Whisper کے ذریعے ریکارڈ کرتے ہیں تو آپ کی آواز صرف تحریر میں بدلنے کے لیے Groq سروس کو بھیجی جاتی ہے۔ آپ جب چاہیں لکھ کر بھی جواب دے سکتے ہیں۔",
        "pa": "رازداری دی اطلاع: جدوں تسیں Groq Whisper نال ریکارڈ کردے او تے تہاڈی آواز صرف لکھائی وچ بدلن لئی Groq نوں گھلی جاندی اے۔ تسیں لکھ کے وی جواب دے سکدے او۔",
    }.get(lang_code, "Privacy notice: Your audio clip is sent to Groq's API to convert speech into text. You can type instead anytime.")


def speech_backend_status(lang_code: str = "en") -> dict[str, Any]:
    """Return honest live readiness status for STT and TTS backends."""
    groq_ok = bool(get_groq_api_key())
    local_ok = False
    try:
        vlang = resolve_voice_language(lang_code)
        local_ok = bool(get_default_asr_provider(vlang).is_available(vlang))
    except Exception:
        local_ok = False
    edge_ok = False
    try:
        import edge_tts  # noqa: F401

        edge_ok = True
    except ImportError:
        edge_ok = False
    return {
        "groq_stt_configured": groq_ok,
        "local_asr_available": local_ok,
        "edge_tts_available": edge_ok,
        "stt_provider": "groq_whisper" if groq_ok else ("local_whisper" if local_ok else "none"),
        "sends_audio_externally": groq_ok,
    }


def _groq_transcribe(
    audio_bytes: bytes,
    lang_code: str,
    api_key: str,
    *,
    session: Any = requests,
    timeout: float = 25.0,
) -> CloudSTTResult:
    groq_lang = "ur" if lang_code in ("ur", "pa") else "en"
    files = {"file": ("recording.wav", audio_bytes, "audio/wav")}
    data = {"model": GROQ_WHISPER_MODEL, "language": groq_lang, "response_format": "json"}
    headers = {"Authorization": f"Bearer {api_key}"}
    try:
        resp = session.post(GROQ_TRANSCRIPTION_URL, headers=headers, data=data, files=files, timeout=timeout)
        if resp.status_code != 200:
            return CloudSTTResult(
                status="error",
                provider="groq_whisper",
                sent_externally=True,
                language=lang_code,
                error_message=f"Groq API returned HTTP {resp.status_code}. You can type your answer instead.",
            )
        payload = resp.json() if hasattr(resp, "json") else {}
        text = str(payload.get("text") or "").strip()
        if not text:
            return CloudSTTResult(
                status="error",
                provider="groq_whisper",
                sent_externally=True,
                language=lang_code,
                error_message="No speech was detected. Please try speaking again or type your answer.",
            )
        return CloudSTTResult(
            status="ok",
            text=text,
            provider="groq_whisper",
            sent_externally=True,
            language=lang_code,
        )
    except Exception as exc:
        return CloudSTTResult(
            status="error",
            provider="groq_whisper",
            sent_externally=True,
            language=lang_code,
            error_message=f"Speech service unreachable ({type(exc).__name__}). You can type your answer instead.",
        )


def transcribe_audio_cloud_or_local(
    audio_bytes: bytes,
    lang_code: str = "en",
    *,
    api_key: str | None = None,
    session: Any = requests,
) -> CloudSTTResult:
    """Validate audio, then transcribe via Groq Whisper -> local ASR -> honest unavailable."""
    val = validate_wav_audio(audio_bytes)
    if not val.is_valid:
        return CloudSTTResult(
            status="invalid_audio",
            language=lang_code,
            error_message=f"Recording could not be used ({val.error_code or 'invalid_audio'}). Please record again or type.",
        )

    key = api_key if api_key is not None else get_groq_api_key()
    if key:
        return _groq_transcribe(audio_bytes, lang_code, key, session=session)

    try:
        vlang = resolve_voice_language(lang_code)
        asr = get_default_asr_provider(vlang)
        if asr.is_available(vlang):
            tr = transcribe_audio(audio_bytes, vlang, provider=asr)
            if tr.text and tr.text.strip():
                return CloudSTTResult(
                    status="ok",
                    text=tr.text.strip(),
                    provider="local_whisper",
                    sent_externally=False,
                    language=lang_code,
                )
            return CloudSTTResult(
                status="error",
                provider="local_whisper",
                sent_externally=False,
                language=lang_code,
                error_message="Could not hear clearly. Please try again or type your answer.",
            )
    except Exception:
        pass

    return CloudSTTResult(
        status="unavailable",
        provider="none",
        sent_externally=False,
        language=lang_code,
        error_message="Voice transcription is not configured on this deployment (add GROQ_API_KEY in Streamlit secrets). Please type your answer instead.",
    )


async def _edge_tts_collect(text: str, voice: str) -> bytes:
    import edge_tts

    communicate = edge_tts.Communicate(text=text, voice=voice)
    chunks: list[bytes] = []
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            data = chunk.get("data")
            if data:
                chunks.append(data)
    return b"".join(chunks)


@lru_cache(maxsize=64)
def _edge_tts_cached(text: str, voice: str) -> bytes:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_edge_tts_collect(text, voice))
    # Inside an already-running event loop: run in a clean worker thread.
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, _edge_tts_collect(text, voice)).result(timeout=20)


def synthesize_speech_edge(text: str, lang_code: str = "en") -> CloudTTSResult:
    """Generate in-memory MP3 audio via free edge-tts with honest Punjabi disclosure."""
    cleaned = str(text or "").strip()
    if not cleaned:
        return CloudTTSResult(status="error", error_message="No text to speak.")
    primary_voice, warning = EDGE_TTS_VOICES.get(lang_code, EDGE_TTS_VOICES["en"])
    candidates = [primary_voice]
    if lang_code in ("ur", "pa"):
        candidates.append("ur-PK-AsadNeural")
    elif lang_code == "en":
        candidates.append("en-US-GuyNeural")
    try:
        import edge_tts  # noqa: F401
    except ImportError:
        return CloudTTSResult(
            status="unavailable",
            voice=primary_voice,
            warning=warning,
            error_message="edge-tts is not installed; falling back to browser speech.",
        )
    last_exc: Exception | None = None
    for voice in candidates:
        try:
            audio = _edge_tts_cached(cleaned[:1200], voice)
            if audio:
                return CloudTTSResult(status="ok", audio_bytes=audio, voice=voice, warning=warning)
        except Exception as exc:
            last_exc = exc
            continue
    return CloudTTSResult(
        status="error",
        voice=primary_voice,
        warning=warning,
        error_message=(
            f"Could not generate audio ({type(last_exc).__name__ if last_exc else 'empty'}); "
            "falling back to browser speech."
        ),
    )
