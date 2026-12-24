# M11-LIVE: Operational Local Voice Inference Report

## 1. Summary

Genuine, unmocked pretrained speech inference is now installed, wired into `views/voice_assistant.py`, and verified live on **Apple MacBook Air M4 (16 GB RAM, Python 3.13.9)**:

- **Dependencies installed cleanly (`pip check`: no broken requirements):** `torch 2.16.0` (`mps=True`), `transformers 5.27.1`, `accelerate 1.16.0`, `soundfile 0.14.0`, `scipy 1.18.1`, `psutil 7.2.2`.
- **Unit & integration regression suite:** **543 passed, 0 failed** (`17.33 s`) — [pytest_unit_integration_final.log](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/pytest_unit_integration_final.log).
- **Playwright E2E suite (final tree):** **14 passed, 0 failed** (`102.30 s`) — [pytest_e2e_final.log](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/pytest_e2e_final.log).
- **Baseline `5f0cfc3` M02 reproduction:** `tests/e2e/test_m02_farm_profile.py` **PASSED** (`23.67 s`) on a clean detached worktree at `5f0cfc3` ([baseline_5f0cfc3_m02_repro.log](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/baseline_5f0cfc3_m02_repro.log)) and **PASSED** in the final E2E run — confirming the earlier single run failure was an intermittent rerun timing race rather than a deterministic regression.
- **Live end-to-end Streamlit voice demo video:** [kisan_ai_voice_demo.webm](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/kisan_ai_voice_demo.webm) (`3,156,550` bytes, `0` JS errors, `3` `<audio>` elements, `12,357.4 ms` cold-start roundtrip including first-time in-process load of `openai/whisper-small` + `facebook/mms-tts-urd-script_arabic`).

## 2. Real M4 Latency & Memory Benchmarks (Zero Mocks)

| Component | Model / Runtime | License | Device | Warm Median | RSS Memory |
|---|---|---|---|---|---|
| Urdu Dynamic TTS | `facebook/mms-tts-urd-script_arabic` | **CC-BY-NC-4.0 (Non-commercial only)** | CPU | **90.7 ms** (p95 113.3 ms) | `777.8 MB` |
| Urdu ASR | `openai/whisper-small` | **Apache-2.0** | CPU | **506.9 ms** (p95 549.0 ms) | `1,744.2 MB` cumulative |
| Pakistani Punjabi ASR Candidate | `Ghost3454/translynx-pakistani-punjabi-whisper-small` | **Apache-2.0** | CPU | **475.1 ms** | `2,610.1 MB` cumulative |
| Grounded Local LLM | Ollama `qwen2.5:7b` | Apache-2.0 / Qwen | Metal (Ollama) | **~1,124 ms** warm (`4,958 ms` cold+gen) | Managed by Ollama daemon |
| Intent Parser | `services/voice/intent.py` | Project | CPU | **0.024 ms** | Negligible |

- Combined speech models peak RSS: **`2,617.5 MB` (~2.6 GB / 16 GB RAM)**.
- Estimated warm end-to-end voice turn (ASR + Intent + Qwen + TTS): **~1.7–2.5 seconds** (well under the 8 s target).
- Full raw logs: [live_model_eval.json](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/live_model_eval.json), [live_model_eval.log](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/live_model_eval.log), [ollama_benchmark.json](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-LIVE/ollama_benchmark.json).

## 3. Honest Pronunciation, Accuracy & Licensing Findings

1. **Short isolated words vs. full sentences:** On ultra-short 1–2 word MMS-TTS clips (`"گندم"`, `"میرا"`), `openai/whisper-small` produced low-confidence errors (`conf 0.34–0.51`), which our uncertainty detector correctly flagged (`is_uncertain=True`). Full sentences performed far better (`conf 0.73–0.80`, `713–1,246 ms`).
2. **Real NLP bugs found & fixed from live speech testing (`services/voice/intent.py`):**
   - Fixed `"میرا"` (possessive pronoun *"my"*) falsely matching `soil_texture="loamy"`.
   - Fixed `"موسم"` (*"season"*) falsely triggering `query_climate` when asking about budget.
   - Added Urdu number-word normalization (`ایک/دو/تین/...`) before unit/scale words (`لاکھ/ہزار/ایکڑ/کنال`).
3. **Pakistani Punjabi TTS non-substitution:** No commercial or open dynamic **Pakistani Punjabi (Shahmukhi)** TTS voice is bundled. The UI does **not** silently substitute Urdu TTS for Punjabi; an explicit consent checkbox (`kisan_voice_allow_ur_for_pa`) defaults to `False`.
4. **Licensing boundary:** `facebook/mms-tts-urd-script_arabic` is **CC-BY-NC-4.0 (non-commercial research/demo only)**. Production/commercial deployment requires either a commercially licensed Urdu TTS model or consented native-speaker prerecorded prompts under `assets/voice/{ur,pa}/`.
5. **Remaining human gates:** Real rural-accent native-speaker Urdu and Pakistani Punjabi (Shahmukhi) recordings for formal WER/CER evaluation, physical Android/iOS browser microphone QA, native-speaker copy review, and external authorization before production deployment.
