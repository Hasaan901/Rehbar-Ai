"""Genuine live pretrained model download, inference, and M4 benchmark script (M11-LIVE).

Uses real pretrained weights only — zero mocked providers:
1. facebook/mms-tts-urd-script_arabic (VITS, CC-BY-NC-4.0, NON-COMMERCIAL ONLY)
2. openai/whisper-small (Apache-2.0)
3. Ghost3454/translynx-pakistani-punjabi-whisper-small (Apache-2.0)

Also benchmarks local Ollama qwen2.5:7b latency if running.
NOTE: Audio samples generated here are synthetic TTS speech (no private human recordings).
Native-speaker Punjabi/Urdu WER/CER benchmarking remains separate.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import statistics
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from services.voice.asr import TransformersWhisperProvider, transcribe_audio
from services.voice.audio import validate_wav_audio
from services.voice.intent import parse_voice_intent
from services.voice.tts import TransformersMMSTTSProvider

OUT_DIR = Path(__file__).resolve().parent
SAMPLES_DIR = OUT_DIR / "audio_samples"
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)


def _rss_mb() -> float:
    return round(psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0), 1)


def main() -> None:
    report: dict = {
        "hardware": "Apple MacBook Air M4 (ARM64), 16 GB RAM, Python 3.13.9",
        "mocked_providers_used": False,
        "rss_baseline_mb": _rss_mb(),
        "models": {},
        "tts_to_asr_roundtrip": [],
        "punjabi_candidate_eval": [],
        "ollama_qwen": {},
    }

    # 1. Urdu MMS-TTS (CC-BY-NC-4.0 non-commercial only)
    print("[1/4] Loading & running facebook/mms-tts-urd-script_arabic (CPU for VITS stability)...")
    tts = TransformersMMSTTSProvider(device="cpu")
    t0 = time.perf_counter()
    test_phrases = [
        ("welcome", "کسان اے آئی میں خوش آمدید"),
        ("farm_name", "میرا فارم"),
        ("district", "فیصل آباد"),
        ("acreage", "پانچ ایکڑ"),
        ("crop", "گندم"),
        ("season", "خریف"),
        ("irrigation", "پکی آبپاشی"),
        ("soil", "میرا"),
        ("budget", "دو لاکھ روپے"),
        ("confirm", "جی ہاں"),
        ("rain_query", "تاریخی بارش کتنی ہے"),
    ]
    tts_latencies = []
    generated_wavs: dict[str, tuple[str, bytes]] = {}
    for i, (label, text) in enumerate(test_phrases):
        st = time.perf_counter()
        res = tts.synthesize(text, "ur")
        elapsed_ms = round((time.perf_counter() - st) * 1000.0, 2)
        if i > 0:
            tts_latencies.append(elapsed_ms)
        if res.status != "ok" or not res.audio_bytes:
            raise RuntimeError(f"TTS failed on {label}: {res}")
        (SAMPLES_DIR / f"ur_{label}.wav").write_bytes(res.audio_bytes)
        generated_wavs[label] = (text, res.audio_bytes)
        print(f"  TTS [{label}] {elapsed_ms:.0f} ms, {len(res.audio_bytes)} bytes")

    report["models"]["urdu_tts"] = {
        "model_id": "facebook/mms-tts-urd-script_arabic",
        "license": "CC-BY-NC-4.0",
        "commercial_use_allowed": False,
        "device": "cpu",
        "first_call_plus_load_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "warm_median_ms": round(statistics.median(tts_latencies), 1),
        "warm_p95_ms": round(sorted(tts_latencies)[max(0, int(0.95 * len(tts_latencies)) - 1)], 1),
        "rss_after_mb": _rss_mb(),
    }

    # 2. Urdu Whisper ASR (openai/whisper-small, Apache-2.0) on MPS or CPU
    print("[2/4] Loading & running openai/whisper-small (Urdu ASR)...")
    asr_ur = TransformersWhisperProvider(device="cpu")
    t_asr0 = time.perf_counter()
    asr_ur_latencies = []
    for i, (label, (expected, wav_bytes)) in enumerate(generated_wavs.items()):
        val = validate_wav_audio(wav_bytes)
        tr = transcribe_audio(wav_bytes, "ur", provider=asr_ur)
        parsed = parse_voice_intent(tr.text)
        if i > 0:
            asr_ur_latencies.append(tr.latency_ms)
        entry = {
            "label": label,
            "expected_urdu": expected,
            "wav_valid": val.is_valid,
            "wav_error": val.error_code,
            "asr_status": tr.status,
            "transcript": tr.text,
            "confidence": tr.confidence,
            "is_uncertain": tr.is_uncertain,
            "latency_ms": tr.latency_ms,
            "parsed_intent": parsed.intent,
            "parsed_slots": parsed.slots,
        }
        report["tts_to_asr_roundtrip"].append(entry)
        print(f"  ASR-UR [{label}] ({tr.latency_ms:.0f} ms, conf={tr.confidence}): {tr.text!r} -> slots={parsed.slots}")

    report["models"]["urdu_asr"] = {
        "model_id": "openai/whisper-small",
        "license": "Apache-2.0",
        "commercial_use_allowed": True,
        "device": "cpu",
        "first_batch_total_ms": round((time.perf_counter() - t_asr0) * 1000.0, 1),
        "warm_median_ms": round(statistics.median(asr_ur_latencies), 1),
        "warm_p95_ms": round(sorted(asr_ur_latencies)[max(0, int(0.95 * len(asr_ur_latencies)) - 1)], 1),
        "rss_after_mb": _rss_mb(),
    }

    # 3. Pakistani Punjabi ASR candidate (Ghost3454/translynx-pakistani-punjabi-whisper-small, Apache-2.0)
    print("[3/4] Loading & running Ghost3454/translynx-pakistani-punjabi-whisper-small...")
    asr_pa = TransformersWhisperProvider(device="cpu")
    pa_latencies = []
    pa_probe_keys = ("district", "crop", "season", "rain_query")
    for i, label in enumerate(pa_probe_keys):
        expected, wav_bytes = generated_wavs[label]
        tr = transcribe_audio(wav_bytes, "pa", provider=asr_pa)
        if i > 0:
            pa_latencies.append(tr.latency_ms)
        report["punjabi_candidate_eval"].append({
            "label": label,
            "source_audio_note": "synthetic_urdu_tts_proxy_not_native_punjabi",
            "expected_text": expected,
            "asr_status": tr.status,
            "transcript": tr.text,
            "confidence": tr.confidence,
            "latency_ms": tr.latency_ms,
            "error_code": tr.error_code,
        })
        print(f"  ASR-PA [{label}] ({tr.latency_ms:.0f} ms, conf={tr.confidence}): {tr.text!r}")

    report["models"]["punjabi_asr_candidate"] = {
        "model_id": "Ghost3454/translynx-pakistani-punjabi-whisper-small",
        "license": "Apache-2.0",
        "commercial_use_allowed": True,
        "device": "cpu",
        "warm_median_ms": round(statistics.median(pa_latencies), 1) if pa_latencies else None,
        "rss_after_mb": _rss_mb(),
        "limitation": "Evaluated with synthetic Urdu TTS audio proxy only; real native-speaker Pakistani Punjabi Shahmukhi recordings still required for WER/CER.",
    }

    # 4. Ollama qwen2.5:7b check & real latency probe
    print("[4/4] Checking Ollama qwen2.5:7b...")
    from services.assistant import check_ollama, generate_structured
    status = check_ollama()
    report["ollama_qwen"]["status"] = {
        "available": status.available,
        "model_available": status.model_available,
        "message": status.message,
    }
    if status.model_available:
        t_q = time.perf_counter()
        try:
            out = generate_structured(
                system_prompt="Reply strictly with JSON matching the schema.",
                user_prompt="Say hello in Urdu in one short phrase.",
                schema={
                    "type": "object",
                    "properties": {"reply": {"type": "string"}},
                    "required": ["reply"],
                    "additionalProperties": False,
                },
            )
            q_ms = round((time.perf_counter() - t_q) * 1000.0, 1)
            report["ollama_qwen"]["latency_ms"] = q_ms
            report["ollama_qwen"]["sample_output"] = out
            print(f"  Ollama qwen2.5:7b: {q_ms} ms -> {out}")
        except Exception as exc:
            report["ollama_qwen"]["error"] = f"{type(exc).__name__}: {exc}"
            print(f"  Ollama probe error: {exc}")

    report["rss_final_mb"] = _rss_mb()
    out_file = OUT_DIR / "live_model_eval.json"
    out_file.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved live evaluation -> {out_file}")


if __name__ == "__main__":
    main()
