"""Unit tests for M11-B ASR orchestration, uncertainty detection, and multilingual intent parsing."""
from __future__ import annotations

from models.voice import VoiceLanguage
from services.voice.asr import (
    ASR_MODEL_REGISTRY,
    TranscriptionResult,
    UnavailableASRProvider,
    assess_transcription_uncertainty,
    get_available_asr_status,
    transcribe_audio,
)
from services.voice.audio import generate_test_wav
from services.voice.intent import normalize_digits, parse_voice_intent


class _FakeASRProvider:
    provider_id = "fake_test_asr"
    model_id = "fake-small"

    def __init__(self, text: str, confidence: float | None = 0.92) -> None:
        self._text = text
        self._confidence = confidence

    def is_available(self, language: VoiceLanguage) -> bool:
        return True

    def transcribe(self, audio_bytes: bytes, language: VoiceLanguage) -> TranscriptionResult:
        return TranscriptionResult(
            status="ok",
            text=self._text,
            language=language,
            provider_id=self.provider_id,
            model_id=self.model_id,
            confidence=self._confidence,
            latency_ms=12.5,
        )


def test_model_registry_licenses_are_verified():
    assert ASR_MODEL_REGISTRY["openai/whisper-small"].license == "Apache-2.0"
    assert ASR_MODEL_REGISTRY["whisper.cpp"].license == "MIT"
    assert ASR_MODEL_REGISTRY["Ghost3454/translynx-pakistani-punjabi-whisper-small"].license == "Apache-2.0"
    for candidate in ASR_MODEL_REGISTRY.values():
        assert candidate.m4_16gb_suitable is True


def test_unavailable_asr_fallback_is_honest():
    wav = generate_test_wav(duration_seconds=1.0, amplitude=0.3)
    res = transcribe_audio(wav, "ur", provider=UnavailableASRProvider())
    assert res.status == "unavailable"
    assert res.text == ""
    assert res.is_uncertain is True
    assert res.error_code == "asr_unavailable"


def test_invalid_audio_rejected_before_asr_provider():
    silent = generate_test_wav(duration_seconds=1.0, amplitude=0.0)
    res = transcribe_audio(silent, "pa", provider=_FakeASRProvider("گندم"))
    assert res.status == "invalid_audio"
    assert res.error_code == "silent_audio"


def test_uncertainty_detection_flags_low_confidence_and_hallucinations():
    uncertain, reasons = assess_transcription_uncertainty("Thank you for watching.", confidence=0.95)
    assert uncertain is True and "possible_hallucination" in reasons

    uncertain, reasons = assess_transcription_uncertainty("فیصل آباد", confidence=0.35)
    assert uncertain is True and "low_confidence" in reasons

    uncertain, reasons = assess_transcription_uncertainty("فیصل آباد", confidence=None)
    assert uncertain is True and "confidence_unavailable" in reasons

    uncertain, reasons = assess_transcription_uncertainty("فیصل آباد میں پانچ ایکڑ", confidence=0.91)
    assert uncertain is False and reasons == ()


def test_transcribe_audio_promotes_uncertain_ok_result():
    wav = generate_test_wav(duration_seconds=1.2, amplitude=0.3)
    res = transcribe_audio(wav, "ur", provider=_FakeASRProvider("پانچ ایکڑ", confidence=0.40))
    assert res.status == "uncertain"
    assert res.is_uncertain is True
    assert "low_confidence" in res.uncertainty_reasons


def test_asr_status_check_does_not_crash():
    status = get_available_asr_status()
    assert status["model_registry_count"] == 4


def test_normalize_digits_urdu_and_arabic():
    assert normalize_digits("۵۰,۰۰۰ روپے اور ۱۶ کنال") == "50000 روپے اور 16 کنال"
    assert normalize_digits("٣.٥ ایکڑ") == "3.5 ایکڑ"


def test_parse_urdu_and_punjabi_farm_entities():
    ur = parse_voice_intent("میرا ضلع فیصل آباد ہے، ۵ ایکڑ زمین، پچھلی فصل گندم، بجٹ ۲ لاکھ روپے")
    assert ur.intent == "set_farm_field"
    assert ur.slots["district_id"] == "faisalabad"
    assert ur.slots["acreage"] == "5"
    assert ur.slots["previous_crop"] == "wheat"
    assert ur.slots["seasonal_budget_pkr"] == 200000
    assert ur.ambiguous_fields == ()

    pa = parse_voice_intent("شیخوپورہ وچ ۱۶ کنال، جھونا، بارانی، میرا مٹی، ربیع")
    assert pa.slots["district_id"] == "sheikhupura"
    assert pa.slots["acreage"] == "2.00"
    assert pa.slots["previous_crop"] == "rice"
    assert pa.slots["irrigation_access"] == "rainfed"
    assert pa.slots["soil_texture"] == "loamy"
    assert pa.slots["next_season"] == "rabi"


def test_ambiguous_critical_values_are_flagged():
    res = parse_voice_intent("شیخوپورہ یا فیصل آباد، ۵ ایکڑ یا ۱۰ ایکڑ")
    assert "district_id" in res.ambiguous_fields
    assert "acreage" in res.ambiguous_fields
    assert res.needs_clarification is True
    assert "district_id" not in res.slots
    assert "acreage" not in res.slots


def test_query_and_control_intents():
    assert parse_voice_intent("بارش کا موسم کیسا رہا؟").intent == "query_climate"
    assert parse_voice_intent("فصل کی ادلا بدلی").intent == "query_rotation"
    assert parse_voice_intent("منافع اور لاگت").intent == "query_economics"
    assert parse_voice_intent("شواہد کی وضاحت").intent == "query_evidence"
    assert parse_voice_intent("جی ہاں").intent == "confirm"
    assert parse_voice_intent("نہیں رد کرو").intent == "cancel"
    assert parse_voice_intent("دوبارہ").intent == "repeat"
