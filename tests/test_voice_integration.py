"""Integration tests for M11-E voice orchestration with M02–M09 evidence workflow."""
from __future__ import annotations

from services.assistant_context import AssistantReadinessError
from services.assistant_workflow import Explanation, explain
from services.voice.orchestration import answer_voice_question
from services.voice.tts import UnavailableTTSProvider


def test_missing_evidence_explains_prerequisite_without_calling_explain(monkeypatch):
    def _raise_missing(*_args, **_kwargs):
        raise AssistantReadinessError("current_rotation_required")

    called = {"explain": False}

    def _spy_explain(*_args, **_kwargs):
        called["explain"] = True
        raise AssertionError("explain() must not run when evidence is missing")

    monkeypatch.setattr("services.voice.orchestration.build_current_evidence", _raise_missing)
    monkeypatch.setattr("services.voice.orchestration.explain", _spy_explain)

    res = answer_voice_question(
        "فصلوں کی گردش کے بارے میں بتائیں",
        {},
        language="ur",
        owner_id="u1",
        tts_provider=UnavailableTTSProvider(),
    )
    assert res.status == "missing_evidence"
    assert res.missing_reason == "current_rotation_required"
    assert "شواہد مکمل نہیں" in res.text
    assert res.explanation is None
    assert called["explain"] is False
    assert res.tts is not None and res.tts.mode == "text_only"


def test_voice_and_text_interfaces_share_exact_authoritative_result(monkeypatch):
    sentinel_evidence = object()
    expected = Explanation(
        kind="fallback",
        text="تصدیق شدہ شواہد کے مطابق ابھی درجہ بندی روکی گئی ہے۔",
        reason="model_unavailable",
        evidence_refs=("rotation",),
    )

    monkeypatch.setattr(
        "services.voice.orchestration.build_current_evidence",
        lambda *_args, **_kwargs: sentinel_evidence,
    )
    captured = {}

    def _fake_explain(ev, question, lang, **kwargs):
        captured["ev"] = ev
        captured["question"] = question
        captured["lang"] = lang
        captured["model_available"] = kwargs["model_available"]
        return expected

    monkeypatch.setattr("services.voice.orchestration.explain", _fake_explain)

    res = answer_voice_question(
        "فصل دی واری دا موازنہ فیصلہ کیوں روکدا اے؟",
        {"rotation_result": {}},
        language="pa",
        owner_id="user-1",
        model_available=False,
    )
    assert res.status == "answered"
    assert res.explanation == expected
    assert res.text == expected.text
    assert res.evidence_refs == ("rotation",)
    assert captured["ev"] is sentinel_evidence
    assert captured["lang"] == "pa"
    assert captured["model_available"] is False


def test_missing_evidence_punjabi_localization(monkeypatch):
    monkeypatch.setattr(
        "services.voice.orchestration.build_current_evidence",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssistantReadinessError("no_active_farm")),
    )
    res = answer_voice_question("موسم کیسا اے؟", {}, language="pa", owner_id="u2")
    assert res.status == "missing_evidence"
    assert "فعال کھیت موجود نہیں" in res.text
