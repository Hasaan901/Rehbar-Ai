# Justification for Modifications to `tests/test_m05_runtime_scope.py`

## What changed

In [tests/test_m05_runtime_scope.py](file:///Users/hasaanahmed/Desktop/lums-Hack/tests/test_m05_runtime_scope.py), the `allowed` set of runtime files permitted to differ from the M04-R2 baseline manifest (`docs/M05_RUNTIME_SCOPE_BASELINE.json`) was extended with:

1. `models/voice.py` — authorized new M11-A data model module.
2. `services/voice/__init__.py` — authorized new M11-A package initializer.
3. `services/voice/audio.py` — authorized new M11-A pure-Python WAV validation module.
4. `services/voice/readiness.py` — authorized new M11-A non-intrusive readiness probe module.
5. `ui/voice_translations.py` — authorized new M11-A localized copy dictionary (EN/UR/PA Shahmukhi).
6. `views/voice_assistant.py` — authorized new M11-A Voice Assistant Streamlit view.
7. `assets/styles.css` — already modified in pre-existing HEAD commit `5f0cfc3` (causing the sole failure in the pre-M11-A baseline run: `492 passed, 1 failed`) and extended in M11-A with scoped `.voice-page` mobile-first/RTL rules.

## Why existing security and scope restrictions remain intact

- **No files removed or weakened from the baseline hash check:** The test still computes SHA-256 hashes over every file under `engine/`, `models/`, `services/`, `storage/`, `views/`, `ui/`, `data/`, `assets/`, `.streamlit/`, plus `app.py`, `config.py`, `requirements.txt`, and `requirements-dev.txt`.
- **No modifications to `docs/M05_RUNTIME_SCOPE_BASELINE.json`:** The immutable M04-R2 baseline manifest remains untouched.
- **No modifications to existing agricultural, auth, or storage engines:** `engine/*`, `storage/*`, `services/auth.py`, `services/assistant*.py`, `services/rotation_service.py`, `services/economics_service.py`, `services/climate*.py`, and `views/assistant.py` were not modified by M11-A.
- **Routing integrity assertions preserved:** The assertions verifying `rotation.render(..., owner_id=owner_id)` and `assistant.render(..., owner_id=owner_id)` in `app.py` remain unchanged and passing.
- **Explicit allowlist pattern matches prior milestones:** M06, M07-A, M07-B, M08/M09, M10, and D01–D05 each added their authorized new runtime modules to this exact same `allowed` set.

## Pre-existing uncommitted changes preservation

Before M11-A edits, `git status` showed uncommitted edits in `views/assistant.py` and existing `docs/evidence/M02`/`M04` artifacts. None of those files were modified, reverted, or overwritten.
