"""Pre-warm local Kisan AI voice & LLM models before a live demo or pitch.

Usage:
    .venv/bin/python scripts/warm_voice_models.py
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from services.assistant import check_ollama, generate_structured
from services.voice.asr import TransformersWhisperProvider, transcribe_audio
from services.voice.tts import TransformersMMSTTSProvider


def main() -> None:
    print("1/3 Warming Urdu MMS-TTS (facebook/mms-tts-urd-script_arabic, CC-BY-NC-4.0)...")
    t0 = time.perf_counter()
    tts = TransformersMMSTTSProvider(device="cpu", local_files_only=True)
    res = tts.synthesize("کسان اے آئی میں خوش آمدید", "ur")
    print(f"    status={res.status}, bytes={len(res.audio_bytes or b'')}, {(time.perf_counter()-t0)*1000:.0f} ms")

    print("2/3 Warming Urdu Whisper-small (openai/whisper-small, Apache-2.0)...")
    t1 = time.perf_counter()
    asr = TransformersWhisperProvider(device="cpu", local_files_only=True)
    if res.audio_bytes:
        tr = transcribe_audio(res.audio_bytes, "ur", provider=asr)
        print(f"    status={tr.status}, conf={tr.confidence}, text={tr.text!r}, {(time.perf_counter()-t1)*1000:.0f} ms")

    print("3/3 Warming Ollama qwen2.5:7b...")
    status = check_ollama()
    if status.model_available:
        t2 = time.perf_counter()
        generate_structured(
            "Reply with JSON ok.",
            output_schema={
                "type": "object",
                "properties": {"reply": {"type": "string"}},
                "required": ["reply"],
                "additionalProperties": False,
            },
        )
        print(f"    Ollama warm in {(time.perf_counter()-t2)*1000:.0f} ms")
    else:
        print(f"    Ollama unavailable: {status.message}")

    print("Done — models are cached and warm.")


if __name__ == "__main__":
    main()
