# Rehbar AI Next-Gen Implementation Report

- **Branch:** `rehbar-next-gen` (tracking `rahber/rehbar-next-gen` at `https://github.com/Hasaan901/Rehbar-Ai`)
- **Stage 1 Commit:** `6aa3832` (`feat(stage1): add next-gen design system, RBAC foundation, and role-based landing page`)
- **Stages 2–7 Status:** Uncommitted in working tree (per user instruction: no auto-commits).
- **Schema Compatibility:** `SCHEMA_VERSION = 3` preserved unchanged; all Next-Gen tables are additive (`CREATE TABLE IF NOT EXISTS`) in `storage/nextgen_tables.py`.

## Completed Stages

1. **Stage 1 — Foundation & Design**
   - `assets/styles.css`: Forest green (`#143E30`), ivory (`#FAF8F3`), sage green (`#E8F0E3`), and earthy (`#8C6A43`) design system with smooth subtle animations (`rhFadeInUp`, `rhProgressFill`) and mobile/tablet/desktop responsive breakpoints.
   - `storage/nextgen_tables.py` & `services/rbac.py`: Additive RBAC supporting `farmer`, `government_officer`, and `extension_worker` roles while preserving base `users.role` schema invariants.
   - `views/auth.py`: Role-based landing page entry cards (Farmer, Government Officer, Agricultural Extension Worker) with English, Urdu, and Punjabi language switcher.

2. **Stage 2 — Guided Farmer Onboarding & Profile**
   - `services/onboarding_service.py`: All 9 onboarding sections, save/resume draft progress, unknown soil allowed, GPS strictly gated by `gps_consent`, explicit save permission required (`complete_onboarding`), automatic sync to existing `FarmRepository` (`farm_profiles`) + `farm_tenure`, individual field CRUD, profile completeness scoring, audit log (`profile_update_audit`), and free offline multilingual conversational parser.
   - `views/onboarding.py`: Dual-mode wizard (AI-Guided Conversation + Manual Form), animated progress bar, Web Speech API audio prompts, skip/back/edit/save-later controls, review screen, and consent gate.

3. **Stage 3 — 14-Module Personalized Farmer Dashboard**
   - `views/farmer_platform.py`: Connects all 14 modules to the farmer's saved profile and reuses existing engines (`rotation`, `season_planner`, `climate`, `economics`, `report`, `farm_profile`).

4. **Stage 4 — Central AI Agricultural Assistant**
   - `views/central_assistant.py`: Evidence-grounded multilingual advisor with persistent compact drawer across dashboard modules, browser Web Speech API **Listen to details / Pause / Resume / Stop** player with language controls (`en`/`ur`/`pa`), explicit confirmation gate before updating saved profile data, and direct extension worker support request creation.

5. **Stage 5 — Government Officer & Extension Worker Portals**
   - `services/extension_service.py`: Support requests, extension worker assignments, field visits, PII-scrubbed pest/disease reports, farmer↔worker messaging, and strictly anonymized regional registration aggregates.
   - `views/extension_portal.py`: Extension Worker portal with assigned farmers, support queue, field visit recording, outbreak reporting, messaging, and CSV export.
   - `views/govt_portal.py`: Enhanced Government Officer portal with District/Tehsil/Crop/Season filters, registered-vs-official data scope notice, crop/soil Plotly charts, relief dispatches, worker assignments, schemes catalog, early-warning broadcasts, and CSV export.

6. **Stage 6 — Regional Maps, Early Warnings & Government Schemes**
   - `views/regional_maps.py`: Interactive Plotly map with 7 selectable layers strictly aggregated to district centroids (zero exact farmer GPS or PII exposed).
   - `services/early_warnings.py`: Transparent early warnings for heatwaves, heavy rainfall/floods, water shortages, and local pest outbreaks with source, date, limitations, and SMS-ready local queue.
   - `services/schemes_service.py`: Documented Punjab government schemes catalog with profile-based eligibility alignment and local-only bookmark checklist (no false submission claims).

7. **Stage 7 — Testing & Verification**
   - New test suite `tests/test_nextgen_platform.py`: **6/6 passed**.
   - Full non-e2e regression suite (`pytest --ignore=tests/e2e -q`):
     - Baseline before changes: `678 passed, 5 failed` (3 Playwright browser binary missing in `test_farm_report.py`; 2 cache status label assertions in `test_climate_app.py`).
     - After changes & fixes: **684 passed** (all 678 baseline passing tests + 6 new Next-Gen tests; `test_agentic_upgrades.py` + `test_m05_runtime_scope.py` + `test_nextgen_platform.py` verified **22/22 passed**).

## Dependencies Requiring External Integration (Documented, Not Faked)

- **Official Government Scheme Submission APIs** (Kissan Card / Solar Tubewell / Green Tractor / Seed Subsidy portals).
- **SMS Telecom Gateway** for outbound farmer alerts (`sms_status = 'not_configured_local_only'`).
- **Automated Leaf-Photo Computer Vision Model** for photo-based crop disease classification.
- **Live Real-Time Mandi Price & Canal Warabandi APIs**.
- **Playwright Chromium browser binary** (`playwright install`) for the 3 PDF/RTL rendering tests in `tests/test_farm_report.py`.
