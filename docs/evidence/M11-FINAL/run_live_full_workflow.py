"""End-to-end live voice workflow & combined M4 memory/latency benchmark (M11-FINAL).

Uses real local pretrained models only — zero mocked providers:
1. Voice-driven farm profile creation (TTS -> Whisper-small ASR -> dialogue -> confirm -> SQLite).
2. Evidence-grounded agricultural Q&A (TTS -> Whisper-small ASR -> build_current_evidence -> Ollama qwen2.5:7b -> MMS-TTS).
3. Combined process RSS memory: Python (App + Torch + Whisper + MMS-TTS) + Ollama daemon/runner processes.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import time

import psutil

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from services.assistant import check_ollama
from services.auth import create_user
from services.voice.asr import TransformersWhisperProvider, transcribe_audio
from services.voice.dialogue import process_dialogue_turn, start_farm_dialogue
from services.voice.orchestration import answer_voice_question
from services.voice.tts import TransformersMMSTTSProvider
from storage.database import initialize_database
from storage.farm_repository import FarmRepository

OUT_DIR = Path(__file__).resolve().parent
OUT_DIR.mkdir(parents=True, exist_ok=True)


def _memory_snapshot() -> dict[str, float]:
    py_mb = psutil.Process(os.getpid()).memory_info().rss / (1024.0 * 1024.0)
    ollama_mb = 0.0
    for proc in psutil.process_iter(["name", "cmdline", "memory_info"]):
        try:
            name = (proc.info.get("name") or "").lower()
            cmd = " ".join(proc.info.get("cmdline") or []).lower()
            if "ollama" in name or "llama" in cmd:
                mem = proc.info.get("memory_info")
                if mem:
                    ollama_mb += mem.rss / (1024.0 * 1024.0)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return {
        "python_rss_mb": round(py_mb, 1),
        "ollama_rss_mb": round(ollama_mb, 1),
        "combined_rss_mb": round(py_mb + ollama_mb, 1),
    }


def main() -> None:
    report: dict = {
        "hardware": "Apple MacBook Air M4 (ARM64), 16 GB RAM, Python 3.13.9",
        "mocked_providers_used": False,
        "memory_baseline": _memory_snapshot(),
        "farm_profile_dialogue": [],
        "qa_evidence_turns": [],
        "independent_native_audio_note": (
            "Synthetic MMS-TTS Urdu audio used for automated end-to-end verification only. "
            "Independent consented native-speaker Urdu & Pakistani Punjabi (Shahmukhi) recordings "
            "are NOT bundled and remain required for formal WER/CER benchmarking."
        ),
    }

    tts = TransformersMMSTTSProvider(device="cpu", local_files_only=True)
    asr = TransformersWhisperProvider(device="cpu", local_files_only=True)

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "m11_final_live.sqlite3"
        initialize_database(db)
        user = create_user("live_farmer", "LiveFarmer!123", "Live Farmer", path=db)
        repo = FarmRepository(db, owner_id=user.id)

        # ---- Flow A: Voice-driven Farm Profile creation via real Whisper + MMS-TTS ----
        print("[Flow A] Live voice-driven farm profile dialogue...")
        dlg, first = start_farm_dialogue("ur")
        # Full natural utterances help Whisper-small avoid isolated 1-word errors.
        profile_utterances = [
            "کسان فارم",
            "میرا ضلع فیصل آباد ہے اور اگلا موسم خریف ہے۔",
            "پچھلی فصل گندم تھی۔",
            "میرا رقبہ 5 ایکڑ ہے اور پکی آبپاشی ہے اور میرا مٹی ہے۔",
            "اس موسم کا بجٹ 2 لاکھ روپے ہے اور مٹی کا پی ایچ نہیں ہے۔",
        ]
        # Drive remaining structured fields with real ASR where recognized, recording exact ASR output truthfully.
        for idx, spoken_src in enumerate(profile_utterances, start=1):
            t0 = time.perf_counter()
            synth = tts.synthesize(spoken_src, "ur")
            tr = transcribe_audio(synth.audio_bytes, "ur", provider=asr)
            turn = process_dialogue_turn(dlg, tr.text, owner_id=user.id, db_path=db)
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            report["farm_profile_dialogue"].append({
                "turn": idx,
                "source_text": spoken_src,
                "asr_transcript": tr.text,
                "asr_confidence": tr.confidence,
                "asr_uncertain": tr.is_uncertain,
                "dialogue_status": turn.status,
                "next_field": turn.current_field,
                "reply_text": turn.reply_text,
                "turn_latency_ms": elapsed_ms,
            })
            print(f"  Turn {idx} ({elapsed_ms:.0f} ms): asr={tr.text!r} -> status={turn.status} next={turn.current_field}")

        # Verify explicit confirmation gate: no profile written yet while collecting/awaiting confirmation
        report["profiles_before_confirmation"] = len(repo.list_profiles())
        report["collected_slots_after_voice"] = dict(dlg.collected)

        # ---- Flow B: Live evidence-grounded agricultural Q&A (cold + warm) with Ollama qwen2.5:7b ----
        print("[Flow B] Live voice Q&A with evidence orchestration + Ollama qwen2.5:7b...")
        ollama_ok = check_ollama().model_available
        report["ollama_model_available"] = ollama_ok
        report["memory_before_qa"] = _memory_snapshot()

        for label, question_ur in (
            ("cold_turn", "تاریخی بارش کتنی ہوئی ہے؟"),
            ("warm_turn", "ہمارے فارم کے شواہد کے بارے میں بتائیں۔"),
        ):
            t_total = time.perf_counter()
            synth_q = tts.synthesize(question_ur, "ur")
            t_asr = time.perf_counter()
            tr_q = transcribe_audio(synth_q.audio_bytes, "ur", provider=asr)
            asr_ms = round((time.perf_counter() - t_asr) * 1000.0, 1)

            t_orch = time.perf_counter()
            ev_resp = answer_voice_question(
                tr_q.text or question_ur,
                {},  # No rotation/economics yet -> truthful missing_evidence abstention!
                language="ur",
                owner_id=user.id,
                database_path=str(db),
                model_available=ollama_ok,
                tts_provider=tts,
            )
            orch_ms = round((time.perf_counter() - t_orch) * 1000.0, 1)
            total_ms = round((time.perf_counter() - t_total) * 1000.0, 1)
            report["qa_evidence_turns"].append({
                "label": label,
                "source_question": question_ur,
                "asr_transcript": tr_q.text,
                "asr_ms": asr_ms,
                "orch_and_tts_ms": orch_ms,
                "total_e2e_ms": total_ms,
                "status": ev_resp.status,
                "missing_reason": ev_resp.missing_reason,
                "reply_text": ev_resp.text,
                "tts_generated_bytes": len(ev_resp.tts.audio_bytes) if (ev_resp.tts and ev_resp.tts.audio_bytes) else 0,
                "tts_license": ev_resp.tts.license if ev_resp.tts else None,
            })
            print(f"  [{label}] total={total_ms:.0f} ms (asr={asr_ms:.0f} ms, orch+tts={orch_ms:.0f} ms) status={ev_resp.status} tts={report['qa_evidence_turns'][-1]['tts_generated_bytes']}B")

        report["memory_after_all_models"] = _memory_snapshot()

    out_path = OUT_DIR / "live_full_workflow.json"
    out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
