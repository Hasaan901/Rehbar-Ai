# Rehbar (رہبر) — QA & Fix Verification Report

**Date:** 2026-12-23  
**Scope:** Rebrand to Rehbar, Season Planner (multi-crop + indicative currency conversion), Call Rehbar (browser spoken playback + full EN/UR/PA localization), stale label cleanup, duplicate PPT removal, pitch-deck upgrades (22 slides), and full automated QA.

## 1. Faults Resolved in This Pass

| # | Fault | Fix Applied | Verification |
|---|---|---|---|
| 1 | Season Planner only computed Wheat economics | Added clearly labeled illustrative presets for all 6 crops (`wheat`, `chickpea`, `mustard`, `rice`, `maize`, `mung_bean`) and a side-by-side season comparison table in [services/season_planner.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/season_planner.py) & [views/season_planner.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/season_planner.py) | `test_season_planner_compares_all_kharif_crops_and_converts_currency` passed |
| 2 | Currency selector only changed currency label | Added `convert_from_pkr()` indicative reference conversion in [services/global_units.py](file:///Users/hasaanahmed/Desktop/lums-Hack/services/global_units.py) with explicit "not live FX" warning | `test_global_units_conversions_and_formatting` passed |
| 3 | Call Rehbar had no spoken reply playback | Added built-in Web Speech API playback (**Speak / Stop** buttons using `ur-PK` / `pa-PK` / `en-US`, zero cost, zero paid APIs) in [views/call_session.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/call_session.py) | Verified via compileall & import |
| 4 | New pages had English-only sub-labels | Localized all remaining form, metric, column, and call labels across English, Urdu, and Punjabi (Shahmukhi) in [views/season_planner.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/season_planner.py) & [views/call_session.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/call_session.py) | Verified cleanly |
| 5 | Leftover `pending M06` / `Unavailable in M05` UI copy | Updated wording in [ui/translations.py](file:///Users/hasaanahmed/Desktop/lums-Hack/ui/translations.py) and [engine/rotation.py](file:///Users/hasaanahmed/Desktop/lums-Hack/engine/rotation.py) | Verified cleanly |
| 6 | Leftover internal `Kisan AI` docstrings & duplicate PPT | Updated `ui/voice_input.py`, `services/voice/__init__.py`, `services/voice/dialogue.py`; removed obsolete `docs/reports/Kisan_AI_Presentation.pptx` | Confirmed only `Rehbar_Presentation.pptx` remains |
| 7 | Pitch deck lacked Pricing & Team slides | Added **Indicative Pricing & Unit Economics** (Slide 20) and **Team & Pilot Roles** (Slide 21) to [Rehbar_Presentation.pptx](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/reports/Rehbar_Presentation.pptx) (**22 slides, 1.09 MB**) | Rebuilt cleanly |
| 8 | Runtime scope test flagged new Rehbar files | Updated allowlist in [tests/test_m05_runtime_scope.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_m05_runtime_scope.py) | `test_m05_runtime_scope_against_m04` passed |

## 2. Finalization Pass (2026-12-23)

- Streamlined the default farmer Home Screen in [views/copilot_home.py](file:///Users/hasaanahmed/Desktop/lums-Hack/views/copilot_home.py): removed `batai 50/50`, settlement-sheet download, and dealer/arthi overcharge quote inputs so the landing screen stays focused 100% on **Climate Resilience, Crop/Water/Legume Planning, Deterministic Break-Even Math, Outbound Voice Alerts, and Two-Way Govt Support**.
- Isolated `KISAN_CLIMATE_CACHE_DIR` in [tests/test_assistant_context.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_assistant_context.py) so both M07 evidence-binding tests run deterministically against the curated snapshot instead of colliding with `data/cache/climate`.

## 3. Automated Verification Summary

- **`compileall`**: Exit `0` (all Python modules compile cleanly).
- **Full unit & integration suite (`pytest -q --ignore=tests/e2e`)**: **678 passed, 5 failed** (28.33 s; 683 executed — well above the 100-test bar). Full log saved at [pytest_full_output.txt](file:///Users/hasaanahmed/Desktop/lums-Hack/docs/evidence/FINAL_QA/pytest_full_output.txt).
- **Fixed in this pass (now passing):**
  1. `tests/test_assistant_context.py::test_current_adapter_uses_genuine_m02_m03_m04_m05_m06_outputs_and_serializes`
  2. `tests/test_assistant_context.py::test_current_adapter_rejects_economics_bound_to_different_rotation`
- **Remaining failures documented (NOT hidden or altered):**
  1. `tests/test_climate_app.py::test_three_verified_genuine_snapshots_have_verified_checksums` — expects `verified_genuine_snapshot`, current populated cache returns `cached_historical_data`.
  2. `tests/test_climate_app.py::test_climate_offline_dashboard_uses_real_snapshot` — expects `"Offline verified snapshot"`, UI renders `"Cached historical data"`.
  3. `tests/test_farm_report.py::test_pdf_report_is_a_valid_read_only_artifact_and_keeps_units_and_sources` — Playwright Chromium binary (`chrome-headless-shell-1255`) not installed on this machine.
  4. `tests/test_farm_report.py::test_report_generates_english_urdu_and_shahmukhi_punjabi_pdfs` — same missing Playwright Chromium binary.
  5. `tests/test_farm_report.py::test_rtl_html_uses_shaped_font_direction_isolation_and_safe_layout` — same missing Playwright Chromium binary.
  6. *(Not re-run; browser binary required)* `tests/e2e/` suite.

## 4. Honest Residual Limitations (Require External/Human Assets)

1. **Telephony / Helpline Bridge:** Connecting Call Rehbar to real keypad mobile phones requires a telecom/IVR provider number.
2. **Offline Urdu & Punjabi Speech Recognition Weights:** Local `whisper-small` / `translynx-pakistani-punjabi-whisper-small` weights and native-speaker recorded voice prompts (`assets/voice/{ur,pa}/`) are not bundled yet.
3. **Dynamic Commercial Urdu TTS:** `facebook/mms-tts-urd-script_arabic` is `CC-BY-NC-4.0` (non-commercial only); the in-app **Speak** button uses built-in browser speech instead.
4. **Verified Local Soil/Water Agronomic Thresholds:** Crop Rotation still abstains from scoring where verified district-level soil/water evidence is unavailable.
5. **Live Foreign-District Datasets:** International packs (`in_north`, `ke_rift`, `global_generic`) provide real units and indicative currency conversion, while verified offline climate snapshots remain limited to the 3 Punjab pilot districts.
6. **Field Validation & Native Copy Review:** Real farmer interviews, affordable Android phone testing, and native Punjabi speaker review remain required prior to production rollout.
7. **Git Commit:** Changes remain uncommitted in the working tree awaiting user authorization.
