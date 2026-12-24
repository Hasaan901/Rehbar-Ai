"""Pure-Python WAV format, duration, size, and silence validation for M11-A.

Uses Python standard-library modules only (compatible with Python 3.13+, where
``audioop`` is removed). Raw farmer audio bytes are never written to disk or logged.
"""
from __future__ import annotations

import hashlib
import io
import math
import struct
import wave

import config
from models.voice import AudioMetadata, AudioValidationResult

_MIN_SAMPLE_RATE = 8000
_MAX_SAMPLE_RATE = 96000
_VALID_SAMPLE_WIDTHS = (1, 2, 3, 4)
_VALID_CHANNELS = (1, 2)
_MAX_AMPLITUDE_SAMPLES = 250_000


def compute_audio_digest(audio_bytes: bytes) -> str:
    """Return the full SHA-256 hex digest for in-memory duplicate detection."""
    return hashlib.sha256(audio_bytes).hexdigest()


def is_duplicate_submission(digest: str | None, last_processed_digest: str | None) -> bool:
    """Return True if this audio digest was already processed in the current session."""
    if not digest or not last_processed_digest:
        return False
    return digest == last_processed_digest


def _decode_pcm_amplitude(frames: bytes, sample_width: int) -> tuple[float, float]:
    """Compute normalized RMS and peak amplitude in [0.0, 1.0] for linear PCM bytes."""
    if not frames or sample_width not in _VALID_SAMPLE_WIDTHS:
        return 0.0, 0.0

    total_samples = len(frames) // sample_width
    if total_samples == 0:
        return 0.0, 0.0

    stride = max(1, total_samples // _MAX_AMPLITUDE_SAMPLES)
    sum_sq = 0.0
    peak = 0.0
    counted = 0

    if sample_width == 1:
        # 8-bit PCM WAV is unsigned [0, 255], centered at 128.
        scale = 128.0
        for idx in range(0, total_samples, stride):
            sample = (frames[idx] - 128) / scale
            abs_val = abs(sample)
            sum_sq += sample * sample
            if abs_val > peak:
                peak = abs_val
            counted += 1
    elif sample_width == 2:
        scale = 32768.0
        unpack_from = struct.unpack_from
        for idx in range(0, total_samples, stride):
            (raw,) = unpack_from("<h", frames, idx * 2)
            sample = raw / scale
            abs_val = abs(sample)
            sum_sq += sample * sample
            if abs_val > peak:
                peak = abs_val
            counted += 1
    elif sample_width == 3:
        scale = 8388608.0
        for idx in range(0, total_samples, stride):
            offset = idx * 3
            raw = int.from_bytes(frames[offset : offset + 3], byteorder="little", signed=True)
            sample = raw / scale
            abs_val = abs(sample)
            sum_sq += sample * sample
            if abs_val > peak:
                peak = abs_val
            counted += 1
    else:  # sample_width == 4
        scale = 2147483648.0
        unpack_from = struct.unpack_from
        for idx in range(0, total_samples, stride):
            (raw,) = unpack_from("<i", frames, idx * 4)
            sample = raw / scale
            abs_val = abs(sample)
            sum_sq += sample * sample
            if abs_val > peak:
                peak = abs_val
            counted += 1

    if counted == 0:
        return 0.0, 0.0
    rms = math.sqrt(sum_sq / counted)
    return min(1.0, rms), min(1.0, peak)


def extract_wav_metadata(
    audio_bytes: bytes,
    *,
    silence_threshold: float | None = None,
) -> AudioMetadata:
    """Parse WAV header and PCM frames into non-sensitive ``AudioMetadata``."""
    threshold = (
        config.VOICE_SILENCE_RMS_THRESHOLD if silence_threshold is None else float(silence_threshold)
    )
    if len(audio_bytes) < 12 or audio_bytes[:4] != b"RIFF" or audio_bytes[8:12] != b"WAVE":
        raise ValueError("invalid_format")

    with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
        comp_type = wav.getcomptype()
        if comp_type != "NONE":
            raise ValueError("unsupported_encoding")
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        sample_rate = wav.getframerate()
        reported_frames = wav.getnframes()
        raw_frames = wav.readframes(reported_frames)

    if channels not in _VALID_CHANNELS:
        raise ValueError("invalid_channels")
    if sample_width not in _VALID_SAMPLE_WIDTHS:
        raise ValueError("unsupported_encoding")
    if not (_MIN_SAMPLE_RATE <= sample_rate <= _MAX_SAMPLE_RATE):
        raise ValueError("invalid_sample_rate")

    bytes_per_frame = channels * sample_width
    actual_frames = len(raw_frames) // bytes_per_frame
    if reported_frames > 0 and actual_frames == 0:
        raise ValueError("corrupt_audio")

    duration = actual_frames / float(sample_rate) if sample_rate > 0 else 0.0
    rms, peak = _decode_pcm_amplitude(raw_frames[: actual_frames * bytes_per_frame], sample_width)
    digest = compute_audio_digest(audio_bytes)

    return AudioMetadata(
        sample_rate=sample_rate,
        channels=channels,
        sample_width=sample_width,
        frame_count=actual_frames,
        duration_seconds=round(duration, 3),
        byte_size=len(audio_bytes),
        rms_amplitude=round(rms, 6),
        peak_amplitude=round(peak, 6),
        is_silent=rms < threshold,
        sha256_prefix=digest[:12],
    )


def validate_wav_audio(
    audio_bytes: bytes | None,
    *,
    min_duration_seconds: float | None = None,
    max_duration_seconds: float | None = None,
    max_bytes: int | None = None,
    silence_threshold: float | None = None,
) -> AudioValidationResult:
    """Validate WAV container format, byte size, duration bounds, and silence."""
    min_dur = config.VOICE_MIN_DURATION_SECONDS if min_duration_seconds is None else float(min_duration_seconds)
    max_dur = config.VOICE_MAX_DURATION_SECONDS if max_duration_seconds is None else float(max_duration_seconds)
    byte_limit = config.VOICE_MAX_BYTES if max_bytes is None else int(max_bytes)
    sil_thresh = (
        config.VOICE_SILENCE_RMS_THRESHOLD if silence_threshold is None else float(silence_threshold)
    )

    if not audio_bytes:
        return AudioValidationResult(
            is_valid=False,
            error_code="empty_audio",
            error_message_key="err_empty_audio",
        )

    if not isinstance(audio_bytes, (bytes, bytearray)):
        return AudioValidationResult(
            is_valid=False,
            error_code="read_error",
            error_message_key="err_read_error",
        )

    raw = bytes(audio_bytes)
    if len(raw) > byte_limit:
        return AudioValidationResult(
            is_valid=False,
            error_code="too_large",
            error_message_key="err_too_large",
        )

    try:
        metadata = extract_wav_metadata(raw, silence_threshold=sil_thresh)
    except ValueError as exc:
        code = str(exc)
        if code in {"invalid_format", "unsupported_encoding", "invalid_channels", "invalid_sample_rate", "corrupt_audio"}:
            return AudioValidationResult(
                is_valid=False,
                error_code=code,  # type: ignore[arg-type]
                error_message_key=f"err_{code}",
            )
        return AudioValidationResult(
            is_valid=False,
            error_code="corrupt_audio",
            error_message_key="err_corrupt_audio",
        )
    except (wave.Error, EOFError, struct.error):
        return AudioValidationResult(
            is_valid=False,
            error_code="corrupt_audio",
            error_message_key="err_corrupt_audio",
        )
    except Exception:
        return AudioValidationResult(
            is_valid=False,
            error_code="read_error",
            error_message_key="err_read_error",
        )

    if metadata.duration_seconds < min_dur:
        return AudioValidationResult(
            is_valid=False,
            error_code="too_short",
            error_message_key="err_too_short",
            metadata=metadata,
        )

    if metadata.duration_seconds > max_dur:
        return AudioValidationResult(
            is_valid=False,
            error_code="too_long",
            error_message_key="err_too_long",
            metadata=metadata,
        )

    if metadata.is_silent:
        return AudioValidationResult(
            is_valid=False,
            error_code="silent_audio",
            error_message_key="err_silent_audio",
            metadata=metadata,
        )

    warnings: list[str] = []
    if metadata.peak_amplitude >= 0.98:
        warnings.append("warn_clipping")
    if metadata.duration_seconds < 1.0:
        warnings.append("warn_short_clip")

    return AudioValidationResult(
        is_valid=True,
        metadata=metadata,
        warnings=tuple(warnings),
    )


def generate_test_wav(
    *,
    duration_seconds: float = 1.0,
    sample_rate: int = 16000,
    channels: int = 1,
    sample_width: int = 2,
    amplitude: float = 0.25,
    frequency_hz: float = 440.0,
) -> bytes:
    """Synthesize a clean in-memory PCM WAV buffer for automated tests (non-speech)."""
    frame_count = max(0, int(round(duration_seconds * sample_rate)))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(sample_width)
        wav.setframerate(sample_rate)
        if frame_count > 0:
            clamped = max(0.0, min(1.0, amplitude))
            frames = bytearray()
            for i in range(frame_count):
                val = clamped * math.sin(2.0 * math.pi * frequency_hz * i / sample_rate)
                if sample_width == 1:
                    encoded = bytes([max(0, min(255, int(round(val * 127.0)) + 128))])
                elif sample_width == 2:
                    encoded = struct.pack("<h", max(-32768, min(32767, int(round(val * 32767.0)))))
                elif sample_width == 3:
                    encoded = int(max(-8388608, min(8388607, int(round(val * 8388607.0))))).to_bytes(
                        3, byteorder="little", signed=True
                    )
                else:
                    encoded = struct.pack("<i", max(-2147483648, min(2147483647, int(round(val * 2147483647.0)))))
                for _ in range(channels):
                    frames.extend(encoded)
            wav.writeframes(bytes(frames))
    return buf.getvalue()
