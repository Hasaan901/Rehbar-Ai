"""Unit tests for free cloud + local speech helper (Step 0)."""
from __future__ import annotations

import io
import wave
from types import SimpleNamespace

from services.voice import cloud_speech


def _make_wav_bytes(duration_s: float = 0.8, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    n = int(sample_rate * duration_s)
    # Mild non-silent square-ish tone so RMS passes silence check.
    samples = bytearray()
    for i in range(n):
        val = 3000 if (i // 20) % 2 == 0 else -3000
        samples.extend(int(val).to_bytes(2, byteorder="little", signed=True))
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(samples))
    return buf.getvalue()


def test_stt_privacy_notice_trilingual():
    assert "Groq" in cloud_speech.stt_privacy_notice("en")
    assert "Groq" in cloud_speech.stt_privacy_notice("ur")
    assert "Groq" in cloud_speech.stt_privacy_notice("pa")


def test_groq_stt_success_marks_external():
    class _FakeResp:
        status_code = 200

        def json(self):
            return {"text": "3.5 acres wheat in Sheikhupura"}

    class _FakeSession:
        def post(self, url, headers=None, data=None, files=None, timeout=None):
            assert headers["Authorization"] == "Bearer gsk_test"
            assert data["model"] == cloud_speech.GROQ_WHISPER_MODEL
            return _FakeResp()

    res = cloud_speech.transcribe_audio_cloud_or_local(
        _make_wav_bytes(),
        "en",
        api_key="gsk_test",
        session=_FakeSession(),
    )
    assert res.status == "ok"
    assert res.text == "3.5 acres wheat in Sheikhupura"
    assert res.provider == "groq_whisper"
    assert res.sent_externally is True


def test_groq_stt_http_error_returns_friendly_fallback():
    class _FakeSession:
        def post(self, *args, **kwargs):
            return SimpleNamespace(status_code=429)

    res = cloud_speech.transcribe_audio_cloud_or_local(
        _make_wav_bytes(),
        "ur",
        api_key="gsk_test",
        session=_FakeSession(),
    )
    assert res.status == "error"
    assert res.sent_externally is True
    assert "429" in (res.error_message or "")


def test_stt_unavailable_without_key_or_local_model(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(cloud_speech, "get_groq_api_key", lambda: None)
    monkeypatch.setattr(
        cloud_speech,
        "get_default_asr_provider",
        lambda _lang: SimpleNamespace(is_available=lambda _l: False),
    )
    res = cloud_speech.transcribe_audio_cloud_or_local(_make_wav_bytes(), "ur")
    assert res.status == "unavailable"
    assert res.sent_externally is False
    assert "GROQ_API_KEY" in (res.error_message or "")


def test_stt_invalid_audio_rejected():
    res = cloud_speech.transcribe_audio_cloud_or_local(b"not-a-wav", "en", api_key="gsk_test")
    assert res.status == "invalid_audio"


def test_edge_tts_punjabi_discloses_urdu_voice(monkeypatch):
    monkeypatch.setattr(cloud_speech, "_edge_tts_cached", lambda text, voice: b"ID3fake-mp3")
    res = cloud_speech.synthesize_speech_edge("السلام علیکم", "pa")
    assert res.status == "ok"
    assert res.voice == "ur-PK-UzmaNeural"
    assert res.warning is not None and "Shahmukhi" in res.warning
    assert res.audio_bytes == b"ID3fake-mp3"


def test_speech_backend_status_shape(monkeypatch):
    monkeypatch.setattr(cloud_speech, "get_groq_api_key", lambda: "gsk_demo")
    monkeypatch.setattr(
        cloud_speech,
        "get_default_asr_provider",
        lambda _lang: SimpleNamespace(is_available=lambda _l: False),
    )
    st_info = cloud_speech.speech_backend_status("ur")
    assert st_info["groq_stt_configured"] is True
    assert st_info["sends_audio_externally"] is True
    assert st_info["stt_provider"] == "groq_whisper"
    assert st_info["edge_tts_available"] is True
