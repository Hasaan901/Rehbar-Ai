# Kisan AI M02 Implementation Report

**Module:** M02 — Farm Profile & Database  
**Report date:** 14 December 2026  
**Implementation status:** READY FOR REVIEW  
**Approval:** Not claimed; independent evaluator and project owner review remain pending.

## A. Executive summary

M02 replaces the Farm Profile placeholder with bilingual create, list, select, edit, active-farm and confirmed-delete workflows. A framework-independent domain model validates user input. A parameterized SQLite repository persists UUID-identified farms and one active-farm reference. Database schema v2 is created fresh or migrated transactionally from v1. No climate retrieval, crop recommendations, economic estimates, external APIs or model inference were added.

## B. M01 regression verification

- Baseline before M02 edits: `.venv/bin/python -m pytest -q` — **29 passed** (Python 3.13.9). Raw output: `docs/evidence/M02/baseline_pytest_results.txt`.
- Final complete suite: **78 passed, 0 failed, 0 skipped**. Raw output: `docs/evidence/M02/pytest_results.txt`.
- M01 navigation IDs, Overview, diagnostics, Ollama/model separation, local model settings and benchmark code remain present; regression coverage passes.
- Intentional test updates: database expectations now cover schema v2 and v1 migration; the former Farm Profile placeholder copy assertion now checks the functional page. No test was deleted or weakened. New tests exercise farm validation, repository integrity, migration, active selection and Streamlit interactions.
- M01-R2 is formally approved by the project owner at 96/100. Its report retains the historical pre-approval handoff state. Existing M01-R1/R2 working-tree changes and historical evidence were kept. No Git commit or push was made.

## C. Farm profile implementation

Stored fields: UUID, farm name, created/updated UTC timestamps, stable district ID, location mode, optional coordinate pair, acreage in acres, previous crop ID and optional “other” description, upcoming rabi/kharif season, irrigation, soil texture, optional measured pH, and total seasonal whole-PKR budget.

Validation is in `models/farm_profile.py` and is invoked by the repository as well as the UI. It checks required/trimmed Unicode name and control characters, valid district/crop/season/irrigation/soil IDs, finite positive acreage, whole nonnegative 64-bit PKR budget, optional finite pH in 0–14, paired finite coordinates and an approximate Punjab envelope. “Other” crop requires a description; stale descriptions are dropped when another crop is selected. Unknown values stay unknown. The domain layer has no Streamlit imports.

The first created profile becomes active if none exists. Later creates preserve the active ID. Explicit selection changes it; edits retain identity; deletion uses a foreign key with `ON DELETE SET NULL`. Deleting the active farm does not activate another profile. `get_active_farm_context()` gives future modules a repository contract independent of Streamlit.

The UI uses stable internal IDs for widget state and translated display text. Inputs rerun normally so changing language does not lose unsaved values. Switching profile selection preserves the current draft; actions that replace a dirty draft ask first. Delete requires a separate named confirmation. English and Urdu labels/help/errors are centralized in `ui/translations.py`.

## D. Database and migration

- Previous schema: v1 (`app_metadata`); current schema: v2 (`app_metadata`, `farm_profiles`, singleton `app_settings`).
- Fresh DB initializes directly to v2. V1 migration runs under `BEGIN IMMEDIATE`; profile tables are created and metadata version is changed only within the same transaction. Metadata and unrelated tables are retained. A forced migration exception test confirms partial DDL rollback and v1 version retention.
- V2 repeated initialization is idempotent and checks required columns and active-farm foreign-key shape. Unsupported versions are rejected without rewriting metadata. Malformed schemas fail explicitly. SQLite foreign keys are enabled per connection, and short-lived connections close explicitly.
- Isolated verification preserved an unrelated table and metadata value, migrated to v2, repeated initialization, and rejected schema 99 without changing it. The configured runtime was observed at v1 with metadata only before migration and is now v2 with zero profile rows. Three synthetic `AppTest Farm` rows created by an earlier test-path binding defect were removed; no pre-existing farm records were present. Migration output is in `docs/evidence/M02/migration_verification.txt`.
- No backup was created. The runtime initially had only the schema metadata row; migration was transactional. The implementation does not delete/recreate the database.

## E. File changes

M02-created source: `models/__init__.py`, `models/farm_profile.py`, `storage/farm_repository.py`, `views/farm_profile.py`, `tests/test_farm_validation.py`, `tests/test_farm_repository.py`.

M02-updated integration/source: `.gitignore` (ignore model weights only), `README.md`, `app.py`, `assets/styles.css`, `config.py`, `docs/ARCHITECTURE.md`, `docs/DEVELOPMENT_STATUS.md`, `storage/database.py`, `tests/test_app.py`, `tests/test_database.py`, `ui/translations.py`, `views/overview.py`.

Evidence/report created under `docs/evidence/M02/` and `docs/reports/M02_IMPLEMENTATION.md`. No files were deleted and no dependency was added. Implementation uses a repository class plus module-level active-context helper; UI controls are regular rerunning widgets with explicit save buttons to preserve drafts when language changes.

## F. Acceptance criteria

| ID | Expected behavior | Actual behavior and evidence | Result |
|---|---|---|---|
| M02-AC01 | Preserve approved M01 | Baseline 29 and final regression suite pass; M01 code/evidence retained. | PASS |
| M02-AC02 | Stable approved pilot districts | Config IDs Sheikhupura, Faisalabad, Bahawalpur; IDs persist independently of translated labels. `test_config.py`, domain/repository tests. | PASS |
| M02-AC03 | Functional Farm Profile page | AppTest renders empty state and completes create/edit/delete/active workflows. | PASS |
| M02-AC04 | Support all proposal fields | Domain and AppTest cover name, location, coordinates, crop, season, irrigation, soil, pH, acreage and budget. | PASS |
| M02-AC05 | Independent domain validation | `test_farm_validation.py`; repository revalidates direct calls. | PASS |
| M02-AC06 | Preserve unknown values without inference | Unknown soil/crop/irrigation and zero budget persist in validation/repository scenarios. | PASS |
| M02-AC07 | Correct optional pH and coordinates | Null pH; paired bounded coordinate validation and invalid cases tested. | PASS |
| M02-AC08 | Clearly defined whole-PKR budget; zero valid | UI says whole-farm seasonal PKR; zero and per-acre arithmetic are tested. | PASS |
| M02-AC09 | Persistent SQLite save | Reopened repository reads saved UUID; isolated persistence evidence. | PASS |
| M02-AC10 | Retrieve/list profiles | Repository multi-profile deterministic list and AppTest saved list. | PASS |
| M02-AC11 | Edit without identity change | Test preserves UUID and created_at; updated values persist. | PASS |
| M02-AC12 | Confirmed isolated deletion | AppTest cancel leaves row; confirm deletes only selected row. | PASS |
| M02-AC13 | Correct persistent active farm | Repository/AppTest cover first active, explicit select, preserve, active delete clearing. | PASS |
| M02-AC14 | Safe v1→v2 migration | Isolated migration, data preservation and forced rollback tests. | PASS |
| M02-AC15 | Protect future schema | Version 99 rejected and unchanged; existing unsupported-version regression test. | PASS |
| M02-AC16 | Parameterized SQL and closed connections | Repository uses bound values and fixed internal column names; injection-like name is data; all DB work uses closing context. | PASS |
| M02-AC17 | Professional, functional English UI | English function is AppTested; visual presentation was not reviewed in a browser. | NOT TESTED |
| M02-AC18 | Readable, aligned Urdu UI | Urdu strings and language switching are AppTested; pixel layout/overlap and numeric direction need screenshots. | NOT TESTED |
| M02-AC19 | Preserve page, profile and draft on language change | AppTest switches English/Urdu with unsaved acreage and stable profile ID, then saves. | PASS |
| M02-AC20 | No rerun duplicates | AppTest and repository verify one profile after create/reruns. | PASS |
| M02-AC21 | Graceful DB errors | AppTest covers inaccessible path and malformed DB without app exception. | PASS |
| M02-AC22 | Independent of Ollama/external APIs | Offline Ollama AppTest and local-only repository operations pass; no remote calls in farm path. | PASS |
| M02-AC23 | M01+M02 tests pass | 78 passed, 0 failed, 0 skipped. | PASS |
| M02-AC24 | Complete docs and actual evidence | README, architecture, status, report, test/migration/performance/startup evidence, screenshot guide and archive included. | PASS |
| M02-AC25 | No M03+ implementation | No climate retrieval, agronomic recommendation, crop scoring, economics or later module behavior added. | PASS |

## G. Testing and scenarios

Commands: `.venv/bin/python -m pytest -q`; `.venv/bin/python -m pip check`; `.venv/bin/python -m compileall -q app.py config.py models services storage ui views tests`.

Results: 78 passed; no broken package requirements; compileall exit status 0. AppTest covers empty state, valid/invalid create, profile update, confirmation/cancel/delete, active state, language-preserved draft, database error and existing M01 Overview/navigation/Ollama regression.

Synthetic repository scenarios A–D and F ran against an isolated temporary database. Scenario A saved 5 acres and 150,000 PKR with null pH and calculated 30,000 PKR/acre. Scenario B retained unknown values and 0 PKR. Invalid Scenario C wrote no row. Scenario D update preserved UUID and creation timestamp after reopening a new repository. Scenario F cleared active selection and left the other synthetic profile. See `docs/evidence/M02/persistence_verification.txt`. Scenario E and offline behavior were exercised via AppTest. Browser-driven scenarios and a real Streamlit-process restart were not manually observed.

## H. Application and performance evidence

The actual Streamlit process launched at `http://127.0.0.1:8505` with isolated `/tmp/kisan_ai_m02_live.sqlite3`. Root returned HTTP 200 and `/_stcore/health` returned HTTP 200 / `ok`; the M02 AppTest separately verifies rendered elements and interactions. These HTTP checks do not claim browser visual review.

Thirty local CRUD iterations against an isolated SQLite file measured median create 0.3335 ms, read 0.0991 ms, update 0.3073 ms and delete 0.2863 ms. Conditions and mean/max values are in `docs/evidence/M02/repository_performance.json`. This is local repository timing, not end-to-end browser latency.

No PNG screenshots are claimed. The browser helper was unavailable; `docs/evidence/M02/manual_screenshot_guide.md` gives exact capture steps. English/Urdu visual acceptance criteria remain for owner screenshots and review.

## I. Known limitations

- Urdu typography, English visual polish, responsive layout and heading overlap have not been pixel-inspected. M02-AC17 and AC18 are NOT TESTED.
- Farm coordinate validation uses the documented approximate rectangle, not province or district polygons. It cannot establish selected-district membership.
- Browser-driven manual scenarios and restarting the actual app process with a profile were not performed; persistence was verified by a new repository instance and automated tests.
- No migration backup was made; the inspected runtime database had no farm profiles and migration uses a transaction.
- Local storage has no authentication, encryption or cloud sync. No production security claim is made.

## J. Review package

- ZIP: `~/Downloads/Kisan_AI_M02_Review.zip`
- Size and file count: 77484 bytes (75.7 KiB), 77 files.
- Integrity: PASS (`zipfile.testzip()` and required-file checks).

## K. Final implementation status

READY FOR REVIEW

## M02-QA automated browser verification

- Run: `run_20261214T223045+0500`; Python 3.13.9; Chromium 160.0.8195.19.
- Backend/AppTest: exit 0; Playwright: exit 0; pip check: exit 0; compileall: exit 0.
- Browser screenshots: 13; required screenshots present: 12/12; traces: 1.
- Browser console/page errors captured: 0; elapsed time: 18.98s.
- Automated status: READY FOR REVIEW. Human visual evaluation remains necessary; screenshot generation alone does not approve aesthetics.
- Evidence: `docs/evidence/M02/automated/run_20261214T223045+0500/`.
- Review ZIP: `~/Downloads/Kisan_AI_M02_QA_Review_run_20261214T223045+0500.zip`; package checksum is printed by the runner.
- M02-AC17/AC18 visual quality remains subject to human screenshot review.
