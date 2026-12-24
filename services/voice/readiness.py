"""Non-intrusive dependency and feature-flag readiness checks for voice (M11-A).

Uses ``importlib.util.find_spec`` so optional heavy ML/audio libraries are never
imported during application startup.
"""
from __future__ import annotations

import importlib.util

import config
from models.voice import VoiceReadinessStatus

_ASR_CANDIDATE_MODULES = ("faster_whisper", "pywhispercpp", "whisper", "transformers")
_TTS_CANDIDATE_MODULES = ("piper", "TTS", "edge_tts", "kokoro")


def is_voice_enabled() -> bool:
    """Return whether the voice accessibility feature flag is enabled."""
    return bool(getattr(config, "VOICE_ENABLED", True))


def _module_installed(name: str) -> bool:
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        return False


def _streamlit_audio_input_available() -> bool:
    try:
        import streamlit as st
    except Exception:
        return False
    return callable(getattr(st, "audio_input", None))


def _first_installed(modules: tuple[str, ...]) -> str | None:
    for name in modules:
        if _module_installed(name):
            return name
    return None


def check_voice_readiness(*, feature_enabled: bool | None = None) -> VoiceReadinessStatus:
    """Inspect local voice capabilities without crashing or importing ML frameworks."""
    enabled = is_voice_enabled() if feature_enabled is None else bool(feature_enabled)
    st_audio_ok = _streamlit_audio_input_available()
    wave_ok = _module_installed("wave")
    asr_mod = _first_installed(_ASR_CANDIDATE_MODULES)
    tts_mod = _first_installed(_TTS_CANDIDATE_MODULES)

    ready_for_recording = enabled and st_audio_ok and wave_ok
    if not enabled:
        summary_key = "readiness_disabled"
    elif not st_audio_ok:
        summary_key = "readiness_no_audio_widget"
    elif not wave_ok:
        summary_key = "readiness_no_wave"
    else:
        summary_key = "readiness_recording_ready"

    details = {
        "feature_flag": "enabled" if enabled else "disabled",
        "streamlit_audio_input": "available" if st_audio_ok else "unavailable",
        "wav_validator": "available" if wave_ok else "unavailable",
        "asr_status": asr_mod if asr_mod else "not_configured_m11b",
        "tts_status": tts_mod if tts_mod else "not_configured_m11c",
    }

    return VoiceReadinessStatus(
        feature_enabled=enabled,
        streamlit_audio_available=st_audio_ok,
        stdlib_wave_available=wave_ok,
        local_asr_installed=asr_mod is not None,
        local_tts_installed=tts_mod is not None,
        active_asr_provider=asr_mod,
        active_tts_provider=tts_mod,
        ready_for_recording=ready_for_recording,
        summary_key=summary_key,
        details=details,
    )
