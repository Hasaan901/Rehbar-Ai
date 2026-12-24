# Kisan AI — M11 Multilingual Voice Accessibility Implementation Summary (M11-A through M11-F)

## 1. Executive Status

| Submodule | Scope | Status | Internal Verification | External / Human Gate |
|---|---|---|---|---|
| **M11-A** | Voice foundation, UI, WAV validation, readiness, feature flag | Implemented & reviewed | Independent subagent score **94/100 (APPROVE)**; 3 minor fixes applied | Physical mic + native Punjabi copy review pending |
| **M11-B** | Provider-independent ASR (`whisper.cpp`, `whisper-small`, `translynx-pakistani-punjabi-whisper-small`) & intent parser | Implemented (code + unit tests) | All tests passed; licenses verified | Local weights + consented native-speaker WER/CER benchmark pending |
| **M11-C** | Multilingual TTS interface, Shahmukhi prompt localization, prerecorded fallback, license gating | Implemented (code + unit tests) | All tests passed; `mms-tts-urd-script_arabic` flagged **CC-BY-NC-4.0** | Native-speaker prerecorded WAVs / commercial Urdu & Shahmukhi TTS pending |
| **M11-D** | Deterministic conversational farm profile agent | Implemented (code + unit tests) | All tests passed; reuses `validate_profile_input()` & `FarmRepository` | End-to-end spoken audio dialogue pending ASR weights |
| **M11-E** | Integration with M02–M09 via `build_current_evidence()` & `explain()` | Implemented (code + unit tests) | All tests passed; zero independent calculations | Live spoken Q&A with local Ollama + ASR weights pending |
| **M11-F** | Full regression, M4 deterministic benchmark, deployment notes, review archive | Completed locally | **543 unit/integration passed (0 failed)**; E2E **13 passed / 1 pre-existing M02 failure** | Independent external approval + real device/field QA pending |

> **Approval notice:** Internal verification is recorded separately from independent external approval. No production deployment has been performed.

## 2. Architecture & Files

- **Models:** [models/voice.py](file:///Users/hasaanahmed/Desktop/lums-Hack/models/voice.py)
- **Services:**
  - [services/voice/audio.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/audio.py) — pure-Python PCM WAV validator (Python 3.13 compatible, zero disk writes/logging).
  - [services/voice/readiness.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/readiness.py) — `KISAN_VOICE_ENABLED`, `st.audio_input`, non-intrusive `importlib.util.find_spec` probes.
  - [services/voice/asr.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/asr.py) — provider-independent ASR protocol, verified model registry, `WhisperCppProvider`, `UnavailableASRProvider`, uncertainty/hallucination detector.
  - [services/voice/intent.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/intent.py) — Urdu/Punjabi Shahmukhi/English entity & intent parser (districts, crops, seasons, irrigation, soil, acres/kanal conversion `8 kanal = 1 acre`, PKR `ہزار/لاکھ/کروڑ`, pH, ambiguity detection).
  - [services/voice/localization.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/localization.py) — Urdu & Shahmukhi spoken prompts, quantity/unit formatters, negative-statement clarity helper.
  - [services/voice/tts.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/tts.py) — provider-independent TTS protocol, license-aware registry, `PrerecordedPromptProvider` (path-traversal protected), honest `UnavailableTTSProvider`.
  - [services/voice/dialogue.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/dialogue.py) — deterministic one-question-at-a-time farm profile state machine reusing `FarmProfileInput`, `validate_profile_input()`, `FarmRepository.create_profile()`, `FarmRepository.set_active_profile()` with confirmation gate and duplicate-write prevention.
  - [services/voice/orchestration.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/voice/orchestration.py) — read-only delegation to `build_current_evidence()` and `explain()` with localized missing-evidence explanations.
- **UI & Assets:** [views/voice_assistant.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/voice_assistant.py), [ui/voice_translations.py](file:///Users/hasaanahmed/Desktop/lums-Hack/ui/voice_translations.py), [assets/voice/ur/README.md](file:///Users/hasaanahmed/Desktop/lums-Hack/assets/voice/ur/README.md), [assets/voice/pa/README.md](file:///Users/hasaanahmed/Desktop/lums-Hack/assets/voice/pa/README.md).
- **Tests:** [tests/test_voice_foundation.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_voice_foundation.py), [tests/test_voice_asr.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_voice_asr.py), [tests/test_voice_tts.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_voice_dialogue.py), [tests/test_voice_integration.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_voice_integration.py).

## 3. Verified Model Licensing (No Custom Training, No Mandatory Paid APIs)

| Model / Runtime | Purpose | License | Commercial Use? | Local M4 16 GB Status |
|---|---|---|---|---|
| `openai/whisper-small` | Urdu multilingual ASR | **Apache-2.0** | Yes | Weights not installed yet (~466 MB) |
| `whisper.cpp` (`whisper-cli`) | Fast local ASR runtime | **MIT** | Yes | Binary not installed yet |
| `Ghost3454/translynx-pakistani-punjabi-whisper-small` | Pakistani Punjabi (Shahmukhi) ASR candidate | **Apache-2.0** | Yes | Weights not installed yet; native eval pending |
| `facebook/mms-tts-urd-script_arabic` | Urdu dynamic TTS candidate | **CC-BY-NC-4.0** | **NO (noncommercial only)** | Weights not installed yet |
| `assets/voice/{ur,pa}/*.wav` | Limited prerecorded fallback prompts | Native-speaker consent required | Pending consent | No recordings bundled yet |

> Eastern Punjabi (**Gurmukhi**) models are explicitly **not** substituted for Pakistani Punjabi (**Shahmukhi**).

## 4. Test & Verification Results

- **M11-A independent review (subagent):** `94/100` — **APPROVE** ([INDEPENDENT_REVIEW.md](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-A/INDEPENDENT_REVIEW.md)). All 3 minor findings and 1 UX label note fixed.
- **Full unit & integration suite (M11-F):** **543 passed, 0 failed** (`17.17 s`), `compileall` exit 0, `pip check` clean — [pytest_full_unit_integration.log](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-F/logs/pytest_full_unit_integration.log).
- **Playwright E2E suite (captured at M11-A):** **13 passed, 1 failed** (`111.06 s`) — pre-existing failure in `tests/e2e/test_m02_farm_profile.py:226` (`views/farm_profile.py` untouched since commit `8d99b91`).
- **Simulated-mic browser verification:** **9/9 checks passed, 0 JS page errors** — [browser_voice_flows.json](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-A/browser_voice_flows.json).
- **Performance benchmark (deterministic pipeline only):** [performance_benchmark.json](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/M11-F/performance_benchmark.json). Neural ASR/TTS latency was **not** benchmarked because weights are not installed.

## 5. Deployment & Enablement Instructions (MacBook Air M4, 16 GB RAM)

```bash
# Default startup (voice foundation enabled; degrades cleanly without ASR/TTS weights)
export KISAN_VOICE_ENABLED=true
.venv/bin/python -m streamlit run app.py

# Disable voice assistant completely via feature flag
export KISAN_VOICE_ENABLED=false
.venv/bin/python -m streamlit run app.py
```

To enable local speech recognition later (M11-B activation):
1. Install `whisper.cpp` (`brew install whisper-cpp`) and download `ggml-small.bin` (Apache-2.0) for Urdu, or install `transformers` + `torch` (MPS) to evaluate `Ghost3454/translynx-pakistani-punjabi-whisper-small` (Apache-2.0) for Pakistani Punjabi Shahmukhi.
2. Benchmark WER/CER on genuine, consented native-speaker recordings across rural accents and noisy conditions before enabling in field pilots.
3. For voice output (M11-C activation), record consented native-speaker Urdu & Shahmukhi prompts under `assets/voice/ur/` and `assets/voice/pa/`. Only use `facebook/mms-tts-urd-script_arabic` for strictly **non-commercial** research/demo deployments.

## 6. Items Requiring Human Intervention Before Production

1. **Consented native-speaker Urdu & Pakistani Punjabi (Shahmukhi) recordings** for real ASR WER/CER benchmarking and prerecorded fallback prompts.
2. **Physical Android & iOS browser microphone testing** (Safari/Chrome permission prompts, ambient noise, audio container formats).
3. **Native-speaker linguistic review** of Urdu and Shahmukhi UI strings (`ui/voice_translations.py`) and spoken prompts (`services/voice/localization.py`).
4. **Pre-existing M02 E2E delete-selectbox `aria-label` lag** (`tests/e2e/test_m02_farm_profile.py:226`) if desired before release.
5. **External architectural approval & explicit production deployment authorization.**
