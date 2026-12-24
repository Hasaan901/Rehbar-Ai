"""Provider-independent multilingual speech synthesis service (M11-C).

Strict licensing and truthfulness rules:
- ``facebook/mms-tts-urd-script_arabic`` is **CC-BY-NC-4.0 (NON-COMMERCIAL)**.
  It must NOT be represented as commercially licensed.
- Eastern Punjabi **Gurmukhi** TTS models must NOT be labeled or used as
  Pakistani Punjabi **Shahmukhi** support.
- Dynamic synthesis is reported ONLY when a real dynamic backend succeeds;
  prerecorded native-speaker fallback prompts are reported as ``prerecorded_prompt``.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

from models.voice import VoiceLanguage
from services.voice.localization import get_spoken_prompt

TTSMode = Literal["dynamic", "prerecorded_prompt", "text_only"]
TTSStatus = Literal["ok", "fallback_prerecorded", "unavailable", "error"]

_ASSETS_ROOT = Path(__file__).resolve().parents[2] / "assets" / "voice"


@dataclass(frozen=True)
class TTSModelCandidate:
    """Verified metadata and licensing restrictions for candidate TTS providers."""

    model_id: str
    language: VoiceLanguage
    script: str
    license: str
    commercial_use_allowed: bool
    mode: TTSMode
    installed_status: str
    notes: str


TTS_MODEL_REGISTRY: dict[str, TTSModelCandidate] = {
    "facebook/mms-tts-urd-script_arabic": TTSModelCandidate(
        model_id="facebook/mms-tts-urd-script_arabic",
        language="ur",
        script="Arabic (Urdu)",
        license="CC-BY-NC-4.0",
        commercial_use_allowed=False,
        mode="dynamic",
        installed_status="not_installed_noncommercial_only",
        notes="NON-COMMERCIAL RESEARCH/DEMO ONLY. Built on VITS (~145 MB). Do not claim commercial license.",
    ),
    "prerecorded_ur": TTSModelCandidate(
        model_id="kisan_ai_prerecorded_ur",
        language="ur",
        script="Arabic (Urdu)",
        license="project_native_speaker_consent_required",
        commercial_use_allowed=False,
        mode="prerecorded_prompt",
        installed_status="awaiting_native_speaker_recordings",
        notes="Limited fallback using prerecorded WAV prompts under assets/voice/ur/.",
    ),
    "prerecorded_pa_shahmukhi": TTSModelCandidate(
        model_id="kisan_ai_prerecorded_pa_shahmukhi",
        language="pa",
        script="Shahmukhi (Pakistani Punjabi)",
        license="project_native_speaker_consent_required",
        commercial_use_allowed=False,
        mode="prerecorded_prompt",
        installed_status="awaiting_native_speaker_recordings",
        notes="Pakistani Punjabi Shahmukhi fallback under assets/voice/pa/. Do NOT substitute Gurmukhi Eastern Punjabi models.",
    ),
}


@dataclass(frozen=True)
class SynthesisResult:
    """Output of a speech synthesis request, with explicit license and mode disclosure."""

    status: TTSStatus
    mode: TTSMode
    language: VoiceLanguage
    spoken_text: str
    audio_bytes: bytes | None = None
    mime_type: str | None = None
    provider_id: str = "unavailable"
    model_id: str | None = None
    license: str | None = None
    commercial_use_allowed: bool = False
    error_code: str | None = None
    warnings: tuple[str, ...] = ()


class TTSProvider(Protocol):
    provider_id: str
    mode: TTSMode

    def is_available(self, language: VoiceLanguage) -> bool:
        ...

    def synthesize(
        self,
        text: str,
        language: VoiceLanguage,
        *,
        prompt_key: str | None = None,
    ) -> SynthesisResult:
        ...


class PrerecordedPromptProvider:
    """Serves consented native-speaker prerecorded WAV prompts when present on disk."""

    provider_id = "prerecorded_prompts"
    mode: TTSMode = "prerecorded_prompt"

    def __init__(self, assets_root: Path | None = None) -> None:
        self.assets_root = assets_root if assets_root is not None else _ASSETS_ROOT

    def _prompt_path(self, language: VoiceLanguage, prompt_key: str | None) -> Path | None:
        if not prompt_key or "/" in prompt_key or "\\" in prompt_key or ".." in prompt_key:
            return None
        candidate = (self.assets_root / language / f"{prompt_key}.wav").resolve()
        try:
            candidate.relative_to((self.assets_root / language).resolve())
        except ValueError:
            return None
        return candidate if candidate.is_file() else None

    def is_available(self, language: VoiceLanguage) -> bool:
        lang_dir = self.assets_root / language
        return lang_dir.is_dir() and any(lang_dir.glob("*.wav"))

    def synthesize(
        self,
        text: str,
        language: VoiceLanguage,
        *,
        prompt_key: str | None = None,
    ) -> SynthesisResult:
        path = self._prompt_path(language, prompt_key)
        if path is None:
            return SynthesisResult(
                status="unavailable",
                mode="text_only",
                language=language,
                spoken_text=text,
                provider_id=self.provider_id,
                error_code="prompt_audio_missing",
                warnings=("prerecorded_prompt_only_mode",),
            )
        return SynthesisResult(
            status="fallback_prerecorded",
            mode="prerecorded_prompt",
            language=language,
            spoken_text=text,
            audio_bytes=path.read_bytes(),
            mime_type="audio/wav",
            provider_id=self.provider_id,
            model_id=f"kisan_ai_prerecorded_{language}",
            license="project_native_speaker_consent_required",
            commercial_use_allowed=False,
            warnings=("limited_prerecorded_fallback_not_dynamic_tts",),
        )


class UnavailableTTSProvider:
    """Honest fallback returning text-only when no voice assets or TTS model exist."""

    provider_id = "unavailable"
    mode: TTSMode = "text_only"

    def is_available(self, language: VoiceLanguage) -> bool:
        return False

    def synthesize(
        self,
        text: str,
        language: VoiceLanguage,
        *,
        prompt_key: str | None = None,
    ) -> SynthesisResult:
        return SynthesisResult(
            status="unavailable",
            mode="text_only",
            language=language,
            spoken_text=text,
            provider_id=self.provider_id,
            error_code="tts_unavailable",
            warnings=("tts_not_installed_text_fallback_active",),
        )


_MMS_TTS_CACHE: dict[tuple[str, str], tuple[object, object, str]] = {}


def _spec_exists(name: str) -> bool:
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError, ModuleNotFoundError):
        return False


class TransformersMMSTTSProvider:
    """Genuine local Urdu dynamic TTS using ``facebook/mms-tts-urd-script_arabic`` (VITS).

    LICENSE WARNING: Released under **CC-BY-NC-4.0 (NON-COMMERCIAL ONLY)**.
    Supports Urdu (``ur``) only. Does NOT silently synthesize Pakistani Punjabi (``pa``)
    with an Urdu voice unless the caller explicitly sets ``allow_urdu_fallback_for_punjabi=True``
    with user consent.
    """

    provider_id = "transformers_mms_tts_ur"
    mode: TTSMode = "dynamic"
    model_id = "facebook/mms-tts-urd-script_arabic"

    def __init__(self, *, device: str | None = None, local_files_only: bool = False) -> None:
        self._requested_device = device
        self._local_files_only = local_files_only

    def is_available(self, language: VoiceLanguage) -> bool:
        import config
        if not getattr(config, "ALLOW_NONCOMMERCIAL_TTS", True):
            return False
        if language != "ur":
            return False
        return all(_spec_exists(mod) for mod in ("torch", "transformers", "soundfile", "numpy"))

    def _load(self):
        import torch
        from transformers import AutoTokenizer, VitsModel

        device = self._requested_device or (
            "mps" if hasattr(torch.backends, "mps") and torch.backends.mps.is_available() else "cpu"
        )
        # VITS sometimes hits unsupported ops on MPS; fallback cleanly to CPU when loading/running.
        cache_key = (self.model_id, device)
        if cache_key in _MMS_TTS_CACHE:
            return _MMS_TTS_CACHE[cache_key]
        tokenizer = AutoTokenizer.from_pretrained(self.model_id, local_files_only=self._local_files_only)
        model = VitsModel.from_pretrained(self.model_id, local_files_only=self._local_files_only)
        model.to(device)
        model.eval()
        _MMS_TTS_CACHE[cache_key] = (tokenizer, model, device)
        return tokenizer, model, device

    def synthesize(
        self,
        text: str,
        language: VoiceLanguage,
        *,
        prompt_key: str | None = None,
        allow_urdu_fallback_for_punjabi: bool = False,
    ) -> SynthesisResult:
        import config
        if not getattr(config, "ALLOW_NONCOMMERCIAL_TTS", True):
            return SynthesisResult(
                status="unavailable",
                mode="text_only",
                language=language,
                spoken_text=text,
                provider_id=self.provider_id,
                model_id=self.model_id,
                license="CC-BY-NC-4.0",
                commercial_use_allowed=False,
                error_code="noncommercial_tts_disabled",
                warnings=("noncommercial_cc_by_nc_4_0_blocked_by_policy",),
            )
        if language == "pa" and not allow_urdu_fallback_for_punjabi:
            return SynthesisResult(
                status="unavailable",
                mode="text_only",
                language=language,
                spoken_text=text,
                provider_id=self.provider_id,
                model_id=self.model_id,
                license="CC-BY-NC-4.0",
                commercial_use_allowed=False,
                error_code="punjabi_tts_unavailable_no_silent_urdu_substitution",
                warnings=("punjabi_shahmukhi_tts_requires_explicit_consent_for_urdu_fallback",),
            )
        if not all(_spec_exists(mod) for mod in ("torch", "transformers", "soundfile", "numpy")):
            return UnavailableTTSProvider().synthesize(text, language, prompt_key=prompt_key)

        import io
        import soundfile as sf
        import torch

        try:
            tokenizer, model, device = self._load()
            inputs = tokenizer(text, return_tensors="pt")
            inputs = {k: v.to(device) for k, v in inputs.items()}
            with torch.no_grad():
                waveform = model(**inputs).waveform
            audio_np = waveform.squeeze().detach().cpu().numpy()
            sample_rate = int(getattr(model.config, "sampling_rate", 16000))
            buf = io.BytesIO()
            sf.write(buf, audio_np, sample_rate, format="WAV", subtype="PCM_16")
            wav_bytes = buf.getvalue()
        except Exception as exc:
            return SynthesisResult(
                status="error",
                mode="text_only",
                language=language,
                spoken_text=text,
                provider_id=self.provider_id,
                model_id=self.model_id,
                license="CC-BY-NC-4.0",
                commercial_use_allowed=False,
                error_code="tts_runtime_error",
                warnings=(type(exc).__name__,),
            )

        warnings = ["noncommercial_cc_by_nc_4_0_license"]
        if language == "pa":
            warnings.append("user_consented_urdu_voice_fallback_for_punjabi")
        return SynthesisResult(
            status="ok" if language == "ur" else "fallback_prerecorded",
            mode="dynamic",
            language=language,
            spoken_text=text,
            audio_bytes=wav_bytes,
            mime_type="audio/wav",
            provider_id=self.provider_id,
            model_id=self.model_id,
            license="CC-BY-NC-4.0",
            commercial_use_allowed=False,
            warnings=tuple(warnings),
        )


def get_default_tts_provider(language: VoiceLanguage) -> TTSProvider:
    """Return the best honest local TTS provider without substituting Urdu for Punjabi."""
    if language == "ur":
        mms = TransformersMMSTTSProvider()
        if mms.is_available("ur"):
            return mms
    prerecorded = PrerecordedPromptProvider()
    if prerecorded.is_available(language):
        return prerecorded
    return UnavailableTTSProvider()


def synthesize_prompt(
    language: VoiceLanguage,
    prompt_key: str,
    *,
    provider: TTSProvider | None = None,
    **format_kwargs: object,
) -> SynthesisResult:
    """Render a localized spoken prompt and synthesize audio if a provider is available."""
    spoken_text = get_spoken_prompt(language, prompt_key, **format_kwargs)
    active = provider if provider is not None else PrerecordedPromptProvider()
    if not active.is_available(language):
        return UnavailableTTSProvider().synthesize(spoken_text, language, prompt_key=prompt_key)
    try:
        return active.synthesize(spoken_text, language, prompt_key=prompt_key)
    except Exception:
        return SynthesisResult(
            status="error",
            mode="text_only",
            language=language,
            spoken_text=spoken_text,
            provider_id=active.provider_id,
            error_code="tts_runtime_error",
        )
