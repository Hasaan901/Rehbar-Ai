"""Framework-independent data models for M11 multilingual voice accessibility."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

VoiceLanguage = Literal["ur", "pa"]
VoiceSessionStatus = Literal["idle", "recorded", "validated", "error", "cancelled"]
AudioValidationErrorCode = Literal[
    "empty_audio",
    "too_large",
    "invalid_format",
    "unsupported_encoding",
    "invalid_sample_rate",
    "invalid_channels",
    "too_short",
    "too_long",
    "silent_audio",
    "corrupt_audio",
    "read_error",
]

SUPPORTED_VOICE_LANGUAGES: tuple[VoiceLanguage, ...] = ("ur", "pa")


def resolve_voice_language(language: str | None) -> VoiceLanguage:
    """Map an interface or explicit voice language string to a supported voice code.

    Defaults to Urdu ('ur') when the interface is set to English or an unrecognized value.
    """
    if not language:
        return "ur"
    normalized = str(language).strip().lower()
    if normalized in {"pa", "punjabi", "پنجابی", "pa-arab", "pnb"}:
        return "pa"
    if normalized in {"ur", "urdu", "اردو", "ur-pk"}:
        return "ur"
    return "ur"


@dataclass(frozen=True)
class AudioMetadata:
    """Non-sensitive acoustic and container metadata extracted from validated WAV audio."""

    sample_rate: int
    channels: int
    sample_width: int
    frame_count: int
    duration_seconds: float
    byte_size: int
    rms_amplitude: float
    peak_amplitude: float
    is_silent: bool
    sha256_prefix: str


@dataclass(frozen=True)
class AudioValidationResult:
    """Outcome of validating a recorded or uploaded WAV audio buffer."""

    is_valid: bool
    error_code: AudioValidationErrorCode | None = None
    error_message_key: str | None = None
    metadata: AudioMetadata | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class VoiceReadinessStatus:
    """Truthful local availability summary for voice dependencies and feature flags."""

    feature_enabled: bool
    streamlit_audio_available: bool
    stdlib_wave_available: bool
    local_asr_installed: bool
    local_tts_installed: bool
    active_asr_provider: str | None
    active_tts_provider: str | None
    ready_for_recording: bool
    summary_key: str
    details: dict[str, str] = field(default_factory=dict)


@dataclass
class VoiceSessionState:
    """Ephemeral per-owner voice interaction state kept in memory only."""

    voice_language: VoiceLanguage = "ur"
    status: VoiceSessionStatus = "idle"
    audio_bytes: bytes | None = None
    audio_digest: str | None = None
    validation: AudioValidationResult | None = None
    last_processed_digest: str | None = None
    attempt_counter: int = 0
    duplicate_detected: bool = False
    error_key: str | None = None
    status_message_key: str = "state_idle"
