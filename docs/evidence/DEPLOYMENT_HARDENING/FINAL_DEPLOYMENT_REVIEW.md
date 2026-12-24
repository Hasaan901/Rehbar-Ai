# Final Deployment Review (R1)

**Branch:** `deployment-hardening`
**Baseline:** `v1.0.0-hackathon` (`2d1a961dcddba51c697603308159ba3894727021`), `08b02f1`
**Committed D01:** `8d99b91` (`feat(auth): implement D01 authentication, schema v3, and owner-scoped isolation`)
**Uncommitted changes (sandbox blocked `.git/index.lock`):** D02 (`services/assistant.py`, `services/assistant_workflow.py`), D03 (`views/climate.py`, `tests/*`), D05 (`.streamlit/config.toml`), D06 (`docs/reports/KISAN_AI_USER_GUIDE.md`, `docs/evidence/DEPLOYMENT_HARDENING/*`).

## Verified Results
- **3 consecutive full regression runs (`pytest -q`):**
  - Run 1: **505 passed, 0 failed** in 109.13s
  - Run 2: **505 passed, 0 failed** in 109.15s
  - Run 3: **505 passed, 0 failed** in 110.62s
- **Browser-level auth & isolation (`test_d01_browser_isolation.py`):** Passed in Chromium (`d01_login_gate.png`, `d01_user_a_farm.png`, `d01_user_b_isolated.png`).
- **Climate snapshot integrity:** **9/9** hashes unchanged.
- **Browser console diagnostics:** **0** `console_error` or `page_error` across 5,832 entries.
- **Pending outside-sandbox execution:**
  1. Live Ollama (`qwen2.5:7b`) 30+30 evaluation (`docs/evidence/DEPLOYMENT_HARDENING/run_live_ai_eval.py`) — blocked in sandbox (`127.0.0.1:11434` TCP restricted).
  2. Git commits of D02–D06 changes (`.git/index.lock` blocked in sandbox).
  3. Independent reviewer verification.

## Readiness Verdicts
- **Controlled Local Demonstration:** **GO**
- **Authenticated External Deployment:** **CONDITIONAL / NO-GO** (pending live Ollama 30+30 benchmark & independent review)
- **Unrestricted Public Deployment:** **NO-GO**
