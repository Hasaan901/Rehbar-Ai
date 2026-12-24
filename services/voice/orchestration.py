"""Voice orchestration layer reusing existing M02–M09 authoritative services (M11-E).

Never calculates crop rankings, economic estimates, or climate statistics independently.
Always delegates to:
- ``services.assistant_context.build_current_evidence()``
- ``services.assistant_workflow.explain()``

Preserves all privacy, evidence-validation, freshness, and abstention guarantees.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Mapping

from models.voice import VoiceLanguage
from services.assistant_context import AssistantReadinessError, build_current_evidence
from services.assistant_workflow import Explanation, explain
from services.voice.localization import get_spoken_prompt
from services.voice.tts import SynthesisResult, TTSProvider, synthesize_prompt

_MISSING_HINT_LABELS: dict[VoiceLanguage, dict[str, str]] = {
    "ur": {
        "no_active_farm": "فعال فارم موجود نہیں",
        "farm_changed": "فعال فارم تبدیل ہو گیا ہے",
        "climate_unavailable": "موسمیاتی ڈیٹا دستیاب نہیں",
        "current_rotation_required": "فصلوں کی گردش کا موازنہ ابھی نہیں چلایا گیا",
        "stale_rotation": "فصلوں کی گردش کا نتیجہ پرانا ہے",
        "current_farm_economics_required": "معاشی حساب ابھی نہیں ہوا",
        "stale_economics": "معاشی حساب پرانا ہے",
        "catalog_evidence_unavailable": "فصل کیٹلاگ شواہد دستیاب نہیں",
    },
    "pa": {
        "no_active_farm": "فعال کھیت موجود نہیں",
        "farm_changed": "فعال کھیت بدل گیا اے",
        "climate_unavailable": "موسمی ڈیٹا دستیاب نہیں",
        "current_rotation_required": "فصل دی واری دا موازنہ حالے نہیں ہویا",
        "stale_rotation": "فصل دی واری دا نتیجہ پرانا اے",
        "current_farm_economics_required": "معاشی حساب حالے نہیں ہویا",
        "stale_economics": "معاشی حساب پرانا اے",
        "catalog_evidence_unavailable": "فصل کیٹلاگ ثبوت دستیاب نہیں",
    },
}


@dataclass(frozen=True)
class VoiceEvidenceResponse:
    """Authoritative response from the voice orchestration pipeline."""

    status: str  # "answered" | "missing_evidence"
    language: VoiceLanguage
    text: str
    explanation: Explanation | None = None
    missing_reason: str | None = None
    evidence_refs: tuple[str, ...] = ()
    tts: SynthesisResult | None = None


def _localized_missing_reason(reason_code: str, language: VoiceLanguage) -> str:
    base = reason_code.split(":", 1)[0].strip()
    return _MISSING_HINT_LABELS[language].get(base, base)


def answer_voice_question(
    question: str,
    state: Mapping[str, Any],
    *,
    language: VoiceLanguage,
    owner_id: str | None = None,
    database_path: str | None = None,
    private_values: tuple[str, ...] = (),
    model_available: bool = False,
    generator: Callable[..., Mapping[str, Any]] | None = None,
    tts_provider: TTSProvider | None = None,
) -> VoiceEvidenceResponse:
    """Answer a farmer's voice query exclusively via validated M02–M09 evidence."""
    try:
        evidence = build_current_evidence(
            state,
            database_path=database_path,
            owner_id=owner_id,
        )
    except AssistantReadinessError as exc:
        raw_code = str(exc).split(":", 1)[0]
        readable = _localized_missing_reason(raw_code, language)
        spoken = get_spoken_prompt(language, "missing_evidence", missing=readable)
        tts_res = synthesize_prompt(
            language,
            "missing_evidence",
            provider=tts_provider,
            missing=readable,
        )
        return VoiceEvidenceResponse(
            status="missing_evidence",
            language=language,
            text=spoken,
            missing_reason=raw_code,
            tts=tts_res,
        )

    explain_kwargs: dict[str, Any] = {
        "private_values": private_values,
        "model_available": model_available,
    }
    if generator is not None:
        explain_kwargs["generator"] = generator

    explanation = explain(evidence, question, language, **explain_kwargs)
    tts_res: SynthesisResult | None = None
    if tts_provider is not None and tts_provider.is_available(language):
        try:
            tts_res = tts_provider.synthesize(explanation.text, language)
        except Exception:
            tts_res = None
    return VoiceEvidenceResponse(
        status="answered",
        language=language,
        text=explanation.text,
        explanation=explanation,
        evidence_refs=explanation.evidence_refs,
        tts=tts_res,
    )
