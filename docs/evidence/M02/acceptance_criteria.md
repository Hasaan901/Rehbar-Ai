# M02 acceptance criteria — evidence index

| ID | Status | Evidence |
|---|---|---|
| AC01 | PASS | Baseline/final pytest results; approved M01 source retained |
| AC02 | PASS | `config.py`, `tests/test_config.py`, `tests/test_farm_validation.py` |
| AC03 | PASS | `tests/test_app.py` farm page and create workflow |
| AC04 | PASS | `models/farm_profile.py`, AppTest, validation tests |
| AC05 | PASS | `tests/test_farm_validation.py`, direct repository validation tests |
| AC06 | PASS | `persistence_verification.txt`, unknown condition validation/repository tests |
| AC07 | PASS | coordinate/pH tests in `test_farm_validation.py` |
| AC08 | PASS | UI labels, zero budget tests, synthetic scenario output |
| AC09 | PASS | `persistence_verification.txt`, repository reopen tests |
| AC10 | PASS | Repository list tests and AppTest |
| AC11 | PASS | edit test preserves UUID and created_at |
| AC12 | PASS | AppTest confirms delete/cancel behavior |
| AC13 | PASS | Repository/AppTest active-farm lifecycle tests |
| AC14 | PASS | `migration_verification.txt`, rollback/migration tests |
| AC15 | PASS | future schema version 99 preserved and reported |
| AC16 | PASS | parameterized repository SQL, UUID/injection tests, explicit connection context |
| AC17 | NOT TESTED | English behavior is covered by AppTest; visual polish awaits owner screenshot review |
| AC18 | NOT TESTED | Urdu strings/state are covered by AppTest; pixel-level RTL, spacing and number direction await screenshots |
| AC19 | PASS | AppTest language switching preserves draft and profile identity |
| AC20 | PASS | AppTest and repository lifecycle tests show one row after reruns |
| AC21 | PASS | AppTest covers inaccessible and malformed databases |
| AC22 | PASS | Offline Ollama AppTest; repository uses local SQLite only |
| AC23 | PASS | `pytest_results.txt`: 78 passed, 0 failed, 0 skipped |
| AC24 | PASS | README, architecture, status, report, evidence and verified archive |
| AC25 | PASS | Code review: no M03+ agronomic, climate or analytics behavior |

AC17 and AC18 remain NOT TESTED because visual criteria require genuine screenshots. The browser helper was unavailable; see `manual_screenshot_guide.md`.
