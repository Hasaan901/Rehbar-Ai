# Functional Test Matrix (D04)

Executed in real headless Chromium (`160.0.8195.19`) against isolated Streamlit processes on `127.0.0.1` (`1440x1000` desktop and `390x844` mobile viewports).

| Workflow / Control | Result | Evidence |
|---|---|---|
| Unauthenticated login gate | PASS | `test_d01_browser_isolation.py`; `d01_login_gate.png` |
| Login & Logout invalidation | PASS | `test_d01_browser_isolation.py` |
| Two-user cross-session isolation | PASS | `test_d01_browser_isolation.py`; `d01_user_a_farm.png`, `d01_user_b_isolated.png` |
| Overview & 8-page navigation (EN/UR/PA) | PASS | `test_m01_overview.py`, `test_m03_knowledge_base.py` |
| Farm create, edit, validation, delete, restart | PASS | `test_m02_farm_profile.py` |
| Knowledge catalog & Punjabi RTL layout | PASS | `test_m03_knowledge_base.py` |
| Climate offline snapshots & Rabi/Kharif switch | PASS | `test_m04_climate.py` |
| Climate custom-coordinate consent guard | PASS | `test_m04_climate.py` |
| Crop rotation evidence-first & hypothetical | PASS | `test_m05_rotation.py` |
| Economics base, scenarios, sensitivity, export | PASS | `test_m06_economics.py` |
| AI assistant 3-language mobile/desktop UI | PASS | `test_m07_assistant.py` |
| Planning dashboard & EN/UR/PA PDF downloads | PASS | `test_m08_m09_workflow.py` |
| Browser console & page error audit | PASS | 0 `console_error` / `page_error` in 5,832 entries |
| Genuine Ollama inference via browser | PENDING | Blocked in sandbox (TCP `127.0.0.1:11434` restricted) |
