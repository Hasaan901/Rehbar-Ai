"""Reusable inline microphone voice-fill widget for Rehbar form blanks.

Places a compact ``st.popover("🎙️")`` push-to-talk recorder beside any input field.
Uses local Whisper ASR (Urdu ``openai/whisper-small`` / Pakistani Punjabi
``Ghost3454/translynx-pakistani-punjabi-whisper-small``) with zero disk writes
and zero logging of farmer audio or transcripts.
"""
from __future__ import annotations

from typing import Callable

import streamlit as st

import config
from models.voice import VoiceLanguage, resolve_voice_language
from services.voice.asr import get_default_asr_provider, transcribe_audio
from services.voice.audio import compute_audio_digest, validate_wav_audio
from services.voice.intent import normalize_digits, parse_voice_intent

_PENDING_KEY = "farm_pending_voice_fills"


def _extract_number_string(text: str) -> str | None:
    import re
    norm = normalize_digits(text or "")
    match = re.search(r"-?\d+(?:\.\d+)?", norm)
    return match.group(0) if match else None


def parse_field_value(field_name: str, transcript: str) -> str | None:
    """Parse a single form field value from a spoken Urdu/Punjabi/English transcript."""
    cleaned = (transcript or "").strip()
    if not cleaned:
        return None
    if field_name == "farm_name":
        return cleaned[:80]
    parsed = parse_voice_intent(cleaned)
    if field_name in parsed.slots:
        return str(parsed.slots[field_name])
    if field_name == "acreage":
        return _extract_number_string(cleaned)
    if field_name == "seasonal_budget_pkr":
        num = _extract_number_string(cleaned)
        if num is not None:
            try:
                val = int(float(num))
                return str(val) if val >= 0 else None
            except ValueError:
                return None
    if field_name == "soil_ph":
        num = _extract_number_string(cleaned)
        if num is not None:
            try:
                val = float(num)
                return str(val) if 0.0 <= val <= 14.0 else None
            except ValueError:
                return None
    if field_name == "soil_texture" and cleaned == "میرا":
        return "loamy"
    return None


def queue_voice_fill(target_key: str, value: object, *, raw_key: str | None = None) -> None:
    """Schedule a value to be applied before Streamlit instantiates the target widget."""
    pending = st.session_state.setdefault(_PENDING_KEY, {})
    pending[target_key] = value
    if raw_key:
        pending[raw_key] = value


def apply_pending_voice_fills() -> None:
    """Flush queued voice-filled values into widget session state before rendering widgets."""
    pending = st.session_state.pop(_PENDING_KEY, None)
    if not isinstance(pending, dict):
        return
    for key, value in pending.items():
        st.session_state[key] = value


def _read_bytes(audio_obj: object) -> bytes | None:
    if audio_obj is None:
        return None
    limit = config.VOICE_MAX_BYTES + 1
    if isinstance(audio_obj, (bytes, bytearray)):
        return bytes(audio_obj[:limit])
    if hasattr(audio_obj, "read"):
        if hasattr(audio_obj, "seek"):
            try:
                audio_obj.seek(0)
            except Exception:
                pass
        try:
            data = audio_obj.read(limit)
        except TypeError:
            data = audio_obj.read()
        return bytes(data[:limit]) if data is not None else None
    if hasattr(audio_obj, "getvalue"):
        data = audio_obj.getvalue()
        return bytes(data[:limit]) if data is not None else None
    return None


def render_field_mic(
    field_name: str,
    target_key: str,
    language: str,
    *,
    raw_key: str | None = None,
    help_text: str | None = None,
    multi_fill: bool = False,
    select_key_map: dict[str, str] | None = None,
    container=None,
) -> None:
    """Render a compact ``🎙️`` popover beside a form blank to fill it by speaking."""
    if not getattr(config, "VOICE_ENABLED", True):
        return
    host = container if container is not None else st
    voice_lang: VoiceLanguage = resolve_voice_language(language)
    digest_key = f"_inline_mic_digest_{field_name}"
    attempt_key = f"_inline_mic_attempt_{field_name}"
    attempt = int(st.session_state.get(attempt_key, 0))

    with host.popover("🎙️", help=help_text or "Speak to fill this field"):
        st.caption(
            "اردو یا پنجابی میں بولیں" if voice_lang == "ur" else "پنجابی یا اردو وچ بولو"
        )
        audio = st.audio_input(
            "Mic",
            key=f"inline_mic_input_{field_name}_{attempt}",
            label_visibility="collapsed",
        )
        raw = _read_bytes(audio)
        if not raw:
            return
        digest = compute_audio_digest(raw)
        if digest == st.session_state.get(digest_key):
            return
        val_res = validate_wav_audio(raw)
        if not val_res.is_valid:
            st.error(val_res.error_code or "invalid_audio")
            return
        asr = get_default_asr_provider(voice_lang)
        if not asr.is_available(voice_lang):
            st.warning("Local speech model not available.")
            return
        with st.spinner("Transcribing…"):
            tr = transcribe_audio(raw, voice_lang, provider=asr)
        st.session_state[digest_key] = digest
        st.session_state[attempt_key] = attempt + 1
        if not tr.text:
            st.warning("Could not hear clearly. Please try again.")
            return

        if multi_fill and select_key_map is not None:
            parsed = parse_voice_intent(tr.text)
            if parsed.ambiguous_fields:
                st.warning(f"Ambiguous fields skipped: {', '.join(parsed.ambiguous_fields)}")
            filled = 0
            for slot_key, slot_val in parsed.slots.items():
                if slot_key.endswith("_candidates"):
                    continue
                if slot_key in select_key_map:
                    queue_voice_fill(select_key_map[slot_key], str(slot_val), raw_key=f"_farm_form_{slot_key}")
                    filled += 1
                elif slot_key in {"acreage", "seasonal_budget_pkr", "soil_ph"}:
                    queue_voice_fill(f"farm_form_{slot_key}", str(slot_val))
                    filled += 1
            if filled:
                st.rerun()
            st.info(f"Heard: {tr.text}")
            return

        extracted = parse_field_value(field_name, tr.text)
        if extracted is not None:
            queue_voice_fill(target_key, extracted, raw_key=raw_key)
            st.rerun()
        st.warning(f"Heard “{tr.text}” — could not match a valid value for this field.")


def render_number_mic(
    field_id: str,
    target_key: str,
    language: str,
    *,
    min_value: float = 0.0,
    allow_budget_scale: bool = False,
    disabled: bool = False,
    help_text: str | None = None,
    container=None,
) -> None:
    """Render a compact ``🎙️`` popover beside a numeric ``st.number_input`` blank."""
    if disabled or not getattr(config, "VOICE_ENABLED", True):
        return
    host = container if container is not None else st
    voice_lang: VoiceLanguage = resolve_voice_language(language)
    digest_key = f"_inline_num_digest_{field_id}"
    attempt_key = f"_inline_num_attempt_{field_id}"
    attempt = int(st.session_state.get(attempt_key, 0))

    with host.popover("🎙️", help=help_text or "Speak a number"):
        st.caption(
            "نمبر بولیں (مثلاً ۳۵ یا ۲ لاکھ)" if voice_lang == "ur" else "نمبر بولو (مثلاً ۳۵ یا ۲ لکھ)"
        )
        audio = st.audio_input(
            "Mic",
            key=f"inline_num_input_{field_id}_{attempt}",
            label_visibility="collapsed",
        )
        raw = _read_bytes(audio)
        if not raw:
            return
        digest = compute_audio_digest(raw)
        if digest == st.session_state.get(digest_key):
            return
        val_res = validate_wav_audio(raw)
        if not val_res.is_valid:
            st.error(val_res.error_code or "invalid_audio")
            return
        asr = get_default_asr_provider(voice_lang)
        if not asr.is_available(voice_lang):
            st.warning("Local speech model not available.")
            return
        with st.spinner("Transcribing…"):
            tr = transcribe_audio(raw, voice_lang, provider=asr)
        st.session_state[digest_key] = digest
        st.session_state[attempt_key] = attempt + 1
        if not tr.text:
            st.warning("Could not hear clearly. Please try again.")
            return
        value_float: float | None = None
        if allow_budget_scale:
            parsed = parse_voice_intent(tr.text)
            if "seasonal_budget_pkr" in parsed.slots:
                value_float = float(parsed.slots["seasonal_budget_pkr"])
        if value_float is None:
            num_str = _extract_number_string(tr.text)
            if num_str is not None:
                try:
                    value_float = float(num_str)
                except ValueError:
                    value_float = None
        if value_float is not None and value_float >= min_value:
            queue_voice_fill(target_key, value_float)
            st.rerun()
        st.warning(f"Heard “{tr.text}” — could not parse a valid number.")


def render_question_mic(
    target_key: str,
    language: str,
    *,
    help_text: str | None = None,
    container=None,
) -> None:
    """Render a compact ``🎙️`` popover beside the AI Assistant question text box."""
    if not getattr(config, "VOICE_ENABLED", True):
        return
    host = container if container is not None else st
    voice_lang: VoiceLanguage = resolve_voice_language(language)
    digest_key = "_inline_question_digest"
    attempt_key = "_inline_question_attempt"
    attempt = int(st.session_state.get(attempt_key, 0))

    with host.popover("🎙️", help=help_text or "Speak your question"):
        st.caption(
            "اپنا سوال اردو یا پنجابی میں بولیں" if voice_lang == "ur" else "اپنا سوال پنجابی یا اردو وچ بولو"
        )
        audio = st.audio_input(
            "Mic",
            key=f"inline_question_input_{attempt}",
            label_visibility="collapsed",
        )
        raw = _read_bytes(audio)
        if not raw:
            return
        digest = compute_audio_digest(raw)
        if digest == st.session_state.get(digest_key):
            return
        val_res = validate_wav_audio(raw)
        if not val_res.is_valid:
            st.error(val_res.error_code or "invalid_audio")
            return
        asr = get_default_asr_provider(voice_lang)
        if not asr.is_available(voice_lang):
            st.warning("Local speech model not available.")
            return
        with st.spinner("Transcribing…"):
            tr = transcribe_audio(raw, voice_lang, provider=asr)
        st.session_state[digest_key] = digest
        st.session_state[attempt_key] = attempt + 1
        if tr.text:
            queue_voice_fill(target_key, tr.text[:500])
            st.rerun()
        st.warning("Could not hear clearly. Please try again.")
