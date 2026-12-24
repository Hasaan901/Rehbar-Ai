# Functional coverage

Local isolated Chromium run. PASS indicates an existing scenario asserted the behavior, not exhaustive input coverage. FAIL indicates a harness error before complete verification. Source references identify the owning view; test files live under `tests/e2e/`.

| Function | Result | Evidence |
|---|---|---|
| Overview and navigation | PASS | test_m01_overview.py; app.py:65-86 |
| Language selection | PASS | test_m03_knowledge_base.py; app.py:55 |
| Mobile assistant layout | PASS | test_m07_assistant.py; views/assistant.py |
| Farm create | PASS | test_m02_farm_profile.py; views/farm_profile.py:269-311 |
| Farm edit | PASS | test_m02_farm_profile.py; views/farm_profile.py:200-247 |
| Farm validation | PASS | test_m02_farm_profile.py; views/farm_profile.py:311 |
| Farm selection | PASS | test_m02_farm_profile.py; views/farm_profile.py:171 |
| Farm deletion and restart persistence | PASS | test_m02_farm_profile.py |
| Knowledge catalog selection and source display | PASS | test_m03_knowledge_base.py; views/knowledge_library.py:28 |
| Climate offline load | PASS (retry) | test_m04_climate.py:17; retry.log |
| Climate language and seasonal charts | PASS (retry) | test_m04_climate.py:17; retry.log |
| Climate custom cache and consent | PASS (retry) | test_m04_climate.py:124; retry.log |
| Rotation evidence-first abstention | PASS | test_m05_rotation.py:35; views/rotation.py:494 |
| Hypothetical rotation | PASS | test_m05_rotation.py:35 |
| Rotation sensitivity / near tie | PASS | test_m05_rotation.py:35; engine/rotation.py:495-524 |
| Rotation stale comparison | PASS | test_m05_rotation.py:440 |
| Rotation privacy export | PASS | test_m05_rotation.py:35; views/rotation.py:391 |
| Economics missing farm guidance | PASS | test_m06_economics.py:21 |
| Economics incomplete inputs | PASS | test_m06_economics.py:42 |
| Economics itemized costs and calculation | PASS | test_m06_economics.py:61; views/economics.py:283 |
| Economics scenarios and sensitivity | PASS | test_m06_economics.py:61 |
| Economics stale result | PASS | test_m06_economics.py:61 |
| Economics public export | PASS | test_m06_economics.py:61; views/economics.py:424 |
| Assistant missing evidence and language UI | PASS | test_m07_assistant.py:9 |
| Dashboard current evidence | PASS | test_m08_m09_workflow.py:11 |
| PDF English download | PASS | test_m08_m09_workflow.py:11 |
| PDF Urdu download | PASS | test_m08_m09_workflow.py:11 |
| PDF Shahmukhi download | PASS | test_m08_m09_workflow.py:11 |
| Browser diagnostics | PASS | test_m99_diagnostics.py:7 |
| Live forecast against provider | PASS (separate) | live_forecast.json |
| Real deployment mutation | UNTESTED | deliberately avoided |
| Exhaustive every widget and possible inputs | UNTESTED | scenario coverage only |
| Genuine inference through browser | UNTESTED | fixture disables Ollama |

Browser result 11 test cases passed and 2 failed. The table groups distinct functions, and a failed case can contain several functions. See `browser.log` and `screenshots/` for captured synthetic UI states. Live provider and public deployment checks require separate evidence.

Correctly configured M02/M04 retry passed 3/3 in 34.93s. The initial browser suite had two M04 harness failures. The parent full suite also recorded an intermittent M02 deletion and M04 locale failure. These remain reliability concerns.

Additional live forecast verification succeeded against Open-Meteo for the public Sheikhupura district reference (seven days, 0.5921 s). See live_forecast.json. All three historical snapshots cover 2006–2025 and nine hashes match the earlier manifest. Actual deployment writes and browser-driven genuine inference remain untested. The exhaustive widget inventory is incomplete. Counts refer to 33 grouped checks, not every widget. The live forecast check is additional to the isolated browser matrix.

The static UI control call-site inventory is in ui_control_inventory.json. A call site may render multiple controls or none, and this inventory does not establish individual widget pass rates.
