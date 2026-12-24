"""Unit tests for M11-C multilingual TTS licensing, fallback honesty, and localization."""
from __future__ import annotations

from services.voice.audio import generate_test_wav
from services.voice.localization import (
    SPOKEN_PROMPTS,
    ensure_negative_clarity,
    format_spoken_quantity,
    get_spoken_prompt,
)
from services.voice.tts import (
    PrerecordedPromptProvider,
    TTS_MODEL_REGISTRY,
    UnavailableTTSProvider,
    synthesize_prompt,
)


def test_tts_registry_flags_noncommercial_urdu_and_no_gurmukhi_confusion():
    mms = TTS_MODEL_REGISTRY["facebook/mms-tts-urd-script_arabic"]
    assert mms.license == "CC-BY-NC-4.0"
    assert mms.commercial_use_allowed is False
    pa = TTS_MODEL_REGISTRY["prerecorded_pa_shahmukhi"]
    assert "Shahmukhi" in pa.script
    assert pa.mode == "prerecorded_prompt"


def test_spoken_prompt_keys_match_across_urdu_and_punjabi():
    assert set(SPOKEN_PROMPTS["ur"]) == set(SPOKEN_PROMPTS["pa"])
    assert "خوش آمدید" in get_spoken_prompt("ur", "welcome")
    assert "جی آیاں" in get_spoken_prompt("pa", "welcome")


def test_quantity_and_negative_statement_clarity():
    assert format_spoken_quantity(5, "acres", "ur") == "5 ایکڑ"
    assert format_spoken_quantity(16, "kanal", "pa") == "16 کنال"
    assert format_spoken_quantity(150000, "pkr", "ur") == "150000 روپے"
    assert "نہیں" in ensure_negative_clarity("محفوظ کیا گیا", is_negative=True, language="ur")
    assert "نئیں" in ensure_negative_clarity("محفوظ کیتا گیا", is_negative=True, language="pa")


def test_prerecorded_fallback_is_never_claimed_as_dynamic(tmp_path):
    ur_dir = tmp_path / "ur"
    ur_dir.mkdir()
    sample = generate_test_wav(duration_seconds=0.8, amplitude=0.2)
    (ur_dir / "welcome.wav").write_bytes(sample)

    provider = PrerecordedPromptProvider(assets_root=tmp_path)
    res = synthesize_prompt("ur", "welcome", provider=provider)
    assert res.status == "fallback_prerecorded"
    assert res.mode == "prerecorded_prompt"
    assert res.audio_bytes == sample
    assert res.commercial_use_allowed is False

    # Missing prompt key falls back cleanly to text_only
    missing = synthesize_prompt("ur", "abstention", provider=provider)
    assert missing.status == "unavailable"
    assert missing.mode == "text_only"

    # Path traversal blocked
    assert provider._prompt_path("ur", "../secret") is None


def test_unavailable_tts_returns_text_only():
    res = synthesize_prompt("pa", "welcome", provider=UnavailableTTSProvider())
    assert res.status == "unavailable"
    assert res.mode == "text_only"
    assert res.audio_bytes is None
    assert res.spoken_text


def test_noncommercial_tts_blocked_when_policy_disallows(monkeypatch):
    import config
    from services.voice.tts import TransformersMMSTTSProvider

    monkeypatch.setattr(config, "ALLOW_NONCOMMERCIAL_TTS", False)
    provider = TransformersMMSTTSProvider()
    assert provider.is_available("ur") is False
    res = provider.synthesize("سلام", "ur")
    assert res.status == "unavailable"
    assert res.error_code == "noncommercial_tts_disabled"
    assert res.commercial_use_allowed is False


def test_punjabi_tts_never_silently_substitutes_urdu(monkeypatch):
    import config
    from services.voice.tts import TransformersMMSTTSProvider

    monkeypatch.setattr(config, "ALLOW_NONCOMMERCIAL_TTS", True)
    provider = TransformersMMSTTSProvider()
    res = provider.synthesize("ست سری اکال", "pa")
    assert res.status == "unavailable"
    assert res.error_code == "punjabi_tts_unavailable_no_silent_urdu_substitution"
