# Functional Test Matrix (R2-E)

| Check | Result | Evidence |
|---|---|---|
| Login gate & unauthenticated denial | PASS | `test_d01_browser_isolation.py`; `d01_login_gate.png` |
| Two-user Chromium isolation & logout | PASS | `test_d01_browser_isolation.py`; `d01_user_a_farm.png`, `d01_user_b_isolated.png` |
| Overview & 8-page nav (EN/UR/PA) | PASS | `test_m01_overview.py` |
| Farm CRUD, validation, delete, restart | PASS | `test_m02_farm_profile.py` |
| Knowledge catalog & Punjabi RTL | PASS | `test_m03_knowledge_base.py` |
| Climate offline snapshots & Rabi/Kharif | PASS | `test_m04_climate.py` |
| Climate custom-coordinate consent guard | PASS | `test_m04_climate.py` |
| Crop rotation evidence-first & hypothetical | PASS | `test_m05_rotation.py` |
| Economics base, scenarios, sensitivity, export | PASS | `test_m06_economics.py` |
| AI assistant 3-language mobile/desktop UI | PASS | `test_m07_assistant.py` |
| Planning dashboard & EN/UR/PA PDF downloads | PASS | `test_m08_m09_workflow.py` |
| Browser console & page error audit | PASS | 0 errors in 5,832 entries |
| Genuine Ollama 60+10 service eval | PASS (executed) | `R2/r2_eval_qwen2_5_7b_v3.json` |
| Genuine Ollama via live browser UI | NOT TESTED | Browser E2E fixture isolates Ollama to `127.0.0.1:1` |
