# M11-A Acceptance Criteria Matrix

| ID | Requirement | Verification Method | Result | Evidence / Notes |
|---|---|---|---|---|
| M11A-01 | Voice Assistant page inside existing Streamlit app | `test_voice_foundation.py`, Playwright screenshots | **PASS** | `views/voice_assistant.py`, routed in `app.py` as `"voice"` with `owner_id` |
| M11A-02 | Urdu & Punjabi (Shahmukhi) language selection | `test_voice_language_toggle_and_feature_flag_disabled`, live screenshots | **PASS** | Separate Urdu/Punjabi toggle buttons; Punjabi text flagged for native-speaker review |
| M11A-03 | Push-to-talk microphone recording (`st.audio_input`) | `verify_browser_voice_flows.py` (simulated Chromium fake mic) | **PASS (Simulated)** | Genuine `st.audio_input` capture verified with synthetic WAV fixture; physical device pending |
| M11A-04 | Audio playback, replay, retry & cancel controls | `test_voice_foundation.py`, `verify_browser_voice_flows.py` | **PASS** | `st.audio` playback element rendered; Replay/Check/Retry/Cancel/Reset tested |
| M11A-05 | Mobile-first UI with large icons & minimal reading | Playwright 390×844 screenshot (`voice_urdu_mobile.png`), CSS audit | **PASS** | Scoped `.voice-page` responsive CSS; physical Android/iOS browser check pending |
| M11A-06 | WAV format, duration, size & silence validation | `test_voice_foundation.py`, synthetic fixtures in `audio_fixtures/` | **PASS** | Pure-Python stdlib validator (Python 3.13 compatible, no `audioop`) |
| M11A-07 | Session isolation & duplicate-request prevention | `test_voice_session_isolated_across_users`, `verify_browser_voice_flows.py` | **PASS** | Owner-scoped state purged on owner switch & logout; SHA-256 duplicate guard |
| M11A-08 | Feature flag `KISAN_VOICE_ENABLED` | `test_voice_language_toggle_and_feature_flag_disabled`, `voice_feature_disabled.png` | **PASS** | Disabled flag displays graceful notice; rest of app unaffected |
| M11A-09 | Graceful fallback when voice deps unavailable | `test_voice_graceful_fallback_when_audio_input_unavailable` | **PASS** | Uses `importlib.util.find_spec`; no heavy ML imports at startup |
| M11A-10 | Privacy: ephemeral audio, no disk writes or logs | Code inspection, `caplog` test | **PASS** | No file I/O on audio bytes; raw WAV headers absent from logs |
| M11A-11 | Zero paid APIs & no custom model training | Code inspection, `requirements.txt` unchanged | **PASS** | Stdlib + existing Streamlit only |
| M11A-12 | Preserve M01–M10 functionality & existing theme | Full unit/integration + E2E regression suites | **PARTIAL (1 pre-existing E2E failure)** | Unit/integration: **521 passed, 0 failed**. E2E: **13 passed, 1 failed** (`test_m02_farm_profile.py:226` delete selectbox `aria-label` lag after SQLite deletion; unrelated to M11-A). |
| M11A-13 | Physical microphone & Android/iOS device testing | Not available in automated environment | **PENDING** | Explicitly separated from simulated Chromium fake-device test |
| M11A-14 | Native-speaker review of Punjabi Shahmukhi strings | Not yet performed | **PENDING** | Curated in `ui/voice_translations.py`, awaiting native-speaker QA |
| M11A-15 | Independent review & owner approval | Required by `AGENTS.md` | **PENDING** | Package prepared for independent reviewer; not self-approved |
