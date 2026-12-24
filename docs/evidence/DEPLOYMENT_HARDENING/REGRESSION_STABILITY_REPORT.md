# Regression Stability Report (D03)

## Resolution of 59 Initial Failures
1. **58 `AppTest` failures** (`test_app.py`, `test_climate_app.py`, `test_economics_app.py`, `test_farm_report.py`, `test_planning_dashboard.py`): Caused by the new D01 authentication gate in `app.py`. Updated using `tests/auth_helpers.py` (`provision_and_authenticate_apptest`), which creates a real synthetic user and valid SHA-256 session token in SQLite without bypassing production auth. Updated 4 broken-DB tests in `test_app.py` to assert `app.py` catches DB errors before login.
2. **1 `test_m05_runtime_scope.py` failure:** Updated allowlist to explicitly permit only authorized D01–D05 files (`config.py`, `.streamlit/config.toml`, `models/farm_profile.py`, `storage/*`, `services/auth.py`, `views/auth.py`, `views/climate.py`).

## Root Cause Fix for Intermittent E2E Failures
1. **`views/climate.py` (`climate_loaded_season_{lang}`):** Previously only initialized `st.session_state[season_widget_key]` if missing, so switching languages after selecting Kharif could revive a stale Rabi widget state. Fixed by synchronizing `season_widget_key` whenever `climate_season_widget_lang != lang`.
2. **`tests/e2e/test_m02_farm_profile.py`:** After deleting `Demo Farm B`, added deterministic wait for SQLite deletion and `aria-label` update on the farm selectbox.
3. **`tests/e2e/helpers.py` & `conftest.py`:** Added `ensure_signed_in` (scoped to `tabpanel[name="Sign in"]`) and `get_e2e_repository` so E2E tests authenticate through the real browser UI.

## Three Consecutive Full Regression Runs
Executed `.venv/bin/python -m pytest -q` (unit + Playwright E2E) three consecutive times:
- **Run 1 (`regression_run_1.log`):** **505 passed, 0 failed** in 109.13s
- **Run 2 (`regression_run_2.log`):** **505 passed, 0 failed** in 109.15s
- **Run 3 (`regression_run_3.log`):** **505 passed, 0 failed** in 110.62s

All **9/9 historical climate snapshot hashes** verified unchanged.
