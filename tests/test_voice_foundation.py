"""Comprehensive tests for M11-A voice accessibility foundation and interface."""
from __future__ import annotations

import io
import logging
from pathlib import Path
from string import Formatter
import struct
import wave

import pytest
from streamlit.testing.v1 import AppTest

import app
from models.voice import (
    SUPPORTED_VOICE_LANGUAGES,
    VoiceReadinessStatus,
    VoiceSessionState,
    resolve_voice_language,
)
from services.voice.audio import (
    compute_audio_digest,
    generate_test_wav,
    is_duplicate_submission,
    validate_wav_audio,
)
from services.voice.readiness import check_voice_readiness
from ui.voice_translations import VOICE_COPY, vt


def _run_voice_app(monkeypatch, tmp_path, *, voice_enabled: bool = True, language: str = "English", db_name: str = "voice_app.sqlite3"):
    from services.assistant import OllamaStatus
    from tests.auth_helpers import provision_and_authenticate_apptest

    db = tmp_path / db_name
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    monkeypatch.setattr(app.config, "VOICE_ENABLED", voice_enabled)
    monkeypatch.setattr("views.overview.check_ollama", lambda: OllamaStatus(False, False, "offline", ()))

    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.run()
    if language != "English":
        test.radio(key="language").set_value(language).run()
    test.radio(key="navigation_page").set_value("voice").run()
    return test


# ---------------------------------------------------------------------------
# Models & language resolution
# ---------------------------------------------------------------------------

def test_resolve_voice_language():
    assert SUPPORTED_VOICE_LANGUAGES == ("ur", "pa")
    assert resolve_voice_language("اردو") == "ur"
    assert resolve_voice_language("ur") == "ur"
    assert resolve_voice_language("Urdu") == "ur"
    assert resolve_voice_language("پنجابی") == "pa"
    assert resolve_voice_language("pa") == "pa"
    assert resolve_voice_language("punjabi") == "pa"
    assert resolve_voice_language("English") == "ur"
    assert resolve_voice_language(None) == "ur"


# ---------------------------------------------------------------------------
# Voice translations completeness
# ---------------------------------------------------------------------------

def test_voice_translations_complete_and_placeholders_match():
    required = set(VOICE_COPY["en"])
    formatter = Formatter()
    for lang in ("en", "ur", "pa"):
        assert set(VOICE_COPY[lang]) >= required
    for key in required:
        expected = {name for _, name, _, _ in formatter.parse(VOICE_COPY["en"][key]) if name}
        for lang in ("ur", "pa"):
            actual = {name for _, name, _, _ in formatter.parse(VOICE_COPY[lang][key]) if name}
            assert actual == expected, (key, lang, expected, actual)
            if key not in {"meta_hz", "meta_kb"}:
                assert any("\u0600" <= ch <= "\u06ff" for ch in VOICE_COPY[lang][key]), (lang, key)


def test_voice_translation_errors():
    with pytest.raises(ValueError):
        vt("fr", "title")
    with pytest.raises(KeyError):
        vt("en", "nonexistent_voice_key")


# ---------------------------------------------------------------------------
# WAV validation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("sample_width", [1, 2, 3, 4])
@pytest.mark.parametrize("channels", [1, 2])
def test_valid_pcm_wav_formats(sample_width, channels):
    wav_bytes = generate_test_wav(duration_seconds=1.2, sample_rate=16000, channels=channels, sample_width=sample_width, amplitude=0.3)
    res = validate_wav_audio(wav_bytes)
    assert res.is_valid is True
    assert res.error_code is None
    assert res.metadata is not None
    assert res.metadata.channels == channels
    assert res.metadata.sample_width == sample_width
    assert res.metadata.sample_rate == 16000
    assert 1.1 <= res.metadata.duration_seconds <= 1.3
    assert res.metadata.is_silent is False
    assert len(res.metadata.sha256_prefix) == 12


def test_empty_and_non_bytes_audio():
    assert validate_wav_audio(None).error_code == "empty_audio"
    assert validate_wav_audio(b"").error_code == "empty_audio"
    assert validate_wav_audio("not-bytes").error_code == "read_error"  # type: ignore[arg-type]


def test_oversized_audio_rejected():
    wav_bytes = generate_test_wav(duration_seconds=1.0, amplitude=0.2)
    res = validate_wav_audio(wav_bytes, max_bytes=100)
    assert res.is_valid is False
    assert res.error_code == "too_large"


def test_non_wav_and_corrupt_audio_rejected():
    assert validate_wav_audio(b"ID3\x04\x00fake-mp3-data").error_code == "invalid_format"
    assert validate_wav_audio(b"RIFF\x24\x00\x00\x00WAVEfmt \x10\x00\x00\x00truncated").error_code == "corrupt_audio"
    # Header claiming frames with empty PCM payload
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
    header_only = bytearray(buf.getvalue())
    struct.pack_into("<I", header_only, 40, 32000)
    res = validate_wav_audio(bytes(header_only))
    assert res.is_valid is False
    assert res.error_code in {"corrupt_audio", "too_short"}


def test_invalid_channels_and_sample_rate_rejected():
    bad_ch = generate_test_wav(duration_seconds=1.0, channels=3, amplitude=0.2)
    assert validate_wav_audio(bad_ch).error_code == "invalid_channels"

    bad_sr = generate_test_wav(duration_seconds=1.0, sample_rate=4000, amplitude=0.2)
    assert validate_wav_audio(bad_sr).error_code == "invalid_sample_rate"


def test_duration_bounds_and_silence_detection():
    short_wav = generate_test_wav(duration_seconds=0.1, amplitude=0.3)
    assert validate_wav_audio(short_wav, min_duration_seconds=0.4).error_code == "too_short"

    long_wav = generate_test_wav(duration_seconds=2.5, amplitude=0.3)
    assert validate_wav_audio(long_wav, max_duration_seconds=2.0).error_code == "too_long"

    silent_wav = generate_test_wav(duration_seconds=1.2, amplitude=0.0)
    res = validate_wav_audio(silent_wav)
    assert res.is_valid is False
    assert res.error_code == "silent_audio"
    assert res.metadata is not None and res.metadata.is_silent is True


def test_clipping_and_short_clip_warnings():
    loud_short = generate_test_wav(duration_seconds=0.6, amplitude=1.0)
    res = validate_wav_audio(loud_short)
    assert res.is_valid is True
    assert "warn_clipping" in res.warnings
    assert "warn_short_clip" in res.warnings


def test_duplicate_digest_detection():
    wav_a = generate_test_wav(duration_seconds=1.0, frequency_hz=440.0)
    wav_b = generate_test_wav(duration_seconds=1.0, frequency_hz=550.0)
    da = compute_audio_digest(wav_a)
    db = compute_audio_digest(wav_b)
    assert da != db
    assert is_duplicate_submission(da, da) is True
    assert is_duplicate_submission(da, db) is False
    assert is_duplicate_submission(None, da) is False


# ---------------------------------------------------------------------------
# Readiness checks
# ---------------------------------------------------------------------------

def test_readiness_enabled_and_disabled(monkeypatch):
    monkeypatch.setattr(app.config, "VOICE_ENABLED", True)
    ready = check_voice_readiness()
    assert ready.feature_enabled is True
    assert ready.streamlit_audio_available is True
    assert ready.stdlib_wave_available is True
    assert ready.ready_for_recording is True
    assert ready.summary_key == "readiness_recording_ready"

    disabled = check_voice_readiness(feature_enabled=False)
    assert disabled.feature_enabled is False
    assert disabled.ready_for_recording is False
    assert disabled.summary_key == "readiness_disabled"


def test_readiness_graceful_when_audio_input_missing(monkeypatch):
    monkeypatch.setattr("services.voice.readiness._streamlit_audio_input_available", lambda: False)
    status = check_voice_readiness(feature_enabled=True)
    assert status.ready_for_recording is False
    assert status.summary_key == "readiness_no_audio_widget"


# ---------------------------------------------------------------------------
# Streamlit AppTest UI & session isolation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    ("ui_lang", "expected_dir", "expected_title"),
    [
        ("English", 'dir="ltr"', "Speak to Rehbar Ai"),
        ("اردو", 'dir="rtl"', "رہبر سے بات کریں"),
        ("پنجابی", 'dir="rtl"', "رہبر نال گل کرو"),
    ],
)
def test_voice_page_renders_all_languages(monkeypatch, tmp_path, ui_lang, expected_dir, expected_title):
    test = _run_voice_app(monkeypatch, tmp_path, language=ui_lang)
    assert not test.exception
    html = "\n".join(m.value for m in test.markdown)
    assert expected_dir in html
    assert expected_title in html


def test_voice_language_toggle_and_feature_flag_disabled(monkeypatch, tmp_path):
    test = _run_voice_app(monkeypatch, tmp_path, voice_enabled=True)
    assert test.session_state["kisan_voice_state"].voice_language == "ur"
    test.button(key="voice_select_pa").click().run()
    assert not test.exception
    assert test.session_state["kisan_voice_state"].voice_language == "pa"
    test.button(key="voice_select_ur").click().run()
    assert test.session_state["kisan_voice_state"].voice_language == "ur"

    disabled_test = AppTest.from_file(str(Path(app.__file__)))
    from services.assistant import OllamaStatus
    from tests.auth_helpers import provision_and_authenticate_apptest
    db_disabled = tmp_path / "voice_disabled.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db_disabled)
    monkeypatch.setattr(app.config, "VOICE_ENABLED", False)
    monkeypatch.setattr("views.overview.check_ollama", lambda: OllamaStatus(False, False, "offline", ()))
    provision_and_authenticate_apptest(disabled_test, db_disabled)
    disabled_test.run()
    assert not disabled_test.exception
    # When KISAN_VOICE_ENABLED=false, Voice Assistant is completely hidden from the sidebar.
    assert "Voice Assistant" not in disabled_test.radio(key="navigation_page").options
    # Direct route fallback still shows the disabled warning cleanly.
    disabled_test.session_state["page"] = "voice"
    disabled_test.run()
    assert not disabled_test.exception
    assert disabled_test.radio(key="navigation_page").value == "overview"


def test_voice_graceful_fallback_when_audio_input_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "views.voice_assistant.check_voice_readiness",
        lambda: VoiceReadinessStatus(
            feature_enabled=True,
            streamlit_audio_available=False,
            stdlib_wave_available=True,
            local_asr_installed=False,
            local_tts_installed=False,
            active_asr_provider=None,
            active_tts_provider=None,
            ready_for_recording=False,
            summary_key="readiness_no_audio_widget",
        ),
    )
    test = _run_voice_app(monkeypatch, tmp_path)
    assert not test.exception
    assert any("st.audio_input" in w.value for w in test.warning)


def test_voice_validation_duplicate_retry_cancel_and_reset(monkeypatch, tmp_path, caplog):
    valid_wav = generate_test_wav(duration_seconds=1.2, amplitude=0.3)
    silent_wav = generate_test_wav(duration_seconds=1.2, amplitude=0.0)
    current_audio = {"bytes": valid_wav}

    from services.voice.asr import UnavailableASRProvider
    monkeypatch.setattr("views.voice_assistant._read_audio_input_bytes", lambda _val: current_audio["bytes"])
    monkeypatch.setattr("views.voice_assistant.get_default_asr_provider", lambda _lang: UnavailableASRProvider())
    with caplog.at_level(logging.INFO):
        test = _run_voice_app(monkeypatch, tmp_path)
        assert not test.exception
        state: VoiceSessionState = test.session_state["kisan_voice_state"]
        assert state.status == "validated"
        assert state.validation is not None and state.validation.is_valid is True
        assert any("passed quality checks" in s.value for s in test.success)

        # First confirm succeeds; second identical confirm triggers duplicate guard.
        test.button(key="voice_btn_confirm").click().run()
        assert test.session_state["kisan_voice_state"].duplicate_detected is False
        test.button(key="voice_btn_confirm").click().run()
        assert test.session_state["kisan_voice_state"].duplicate_detected is True
        assert any("already checked" in i.value for i in test.info)

        # Retry clears bytes and increments attempt counter.
        prev_attempt = test.session_state["kisan_voice_state"].attempt_counter
        current_audio["bytes"] = None
        test.button(key="voice_btn_retry").click().run()
        state = test.session_state["kisan_voice_state"]
        assert state.audio_bytes is None
        assert state.attempt_counter == prev_attempt + 1

        # Silent audio shows validation error and disables Confirm button.
        current_audio["bytes"] = silent_wav
        test.run()
        assert not test.exception
        assert test.session_state["kisan_voice_state"].status == "error"
        assert test.button(key="voice_btn_confirm").disabled is True
        assert any("No clear speech" in e.value for e in test.error)

        # Cancel clears audio and sets cancelled state.
        current_audio["bytes"] = None
        test.button(key="voice_btn_cancel").click().run()
        assert test.session_state["kisan_voice_state"].status == "cancelled"

        # Reset clears last_processed_digest as well.
        test.button(key="voice_btn_reset_session").click().run()
        assert test.session_state["kisan_voice_state"].last_processed_digest is None

    # Privacy: raw WAV header bytes must never appear in logs.
    assert "RIFF" not in caplog.text
    assert "WAVE" not in caplog.text


def test_voice_session_isolated_across_users(monkeypatch, tmp_path):
    from views.voice_assistant import _get_or_init_state
    import streamlit as st

    fake_state: dict[str, object] = {}
    monkeypatch.setattr(st, "session_state", fake_state)

    state_a = _get_or_init_state("اردو", owner_id="user-a")
    state_a.audio_bytes = b"RIFF-private-user-a-audio"
    state_a.audio_digest = "digest-a"
    state_a.last_processed_digest = "digest-a"

    # Switching owner immediately purges User A's in-memory voice data.
    state_b = _get_or_init_state("پنجابی", owner_id="user-b")
    assert state_b is not state_a
    assert state_b.audio_bytes is None
    assert state_b.audio_digest is None
    assert state_b.last_processed_digest is None
    assert state_b.voice_language == "pa"


def test_overview_quick_navigation_opens_voice(monkeypatch, tmp_path):
    from services.assistant import OllamaStatus
    from tests.auth_helpers import provision_and_authenticate_apptest

    db = tmp_path / "overview_voice.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    monkeypatch.setattr(app.config, "VOICE_ENABLED", True)
    monkeypatch.setattr("views.overview.check_ollama", lambda: OllamaStatus(False, False, "offline", ()))
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.run()
    test.button(key="overview_go_voice").click().run()
    assert not test.exception
    assert test.radio(key="navigation_page").value == "voice"
