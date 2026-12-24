# Automated testing and review packages

Kisan AI keeps Playwright outside runtime dependencies. The normal install remains `requirements.txt`; browser automation uses `requirements-dev.txt` with pinned `pytest-playwright` and Python Playwright versions.

## First-time setup (native project environment)

From the repository root, inspect and use the existing interpreter:

```bash
.venv/bin/python --version
.venv/bin/python -c 'import platform,sys; print(sys.executable); print(platform.machine())'
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m playwright install chromium
```

Only Chromium is installed. Do not install Firefox or WebKit for this project workflow.

## One-command review

```bash
.venv/bin/python scripts/run_review.py --module M02
```

The runner creates a timestamped evidence directory below `docs/evidence/M02/automated/`, runs backend and AppTest tests once, launches the real Streamlit app in a test-owned localhost subprocess with a temporary SQLite database, runs all current browser suites in headless Chromium, records process/browser diagnostics, checks dependencies and source compilation, and writes a review archive to `~/Downloads/Kisan_AI_M02_QA_Review.zip`. If the exact archive already exists, the runner uses a timestamped filename rather than overwriting it. Any mandatory failed check gives a nonzero exit code and a clearly `INCOMPLETE` summary while preserving artifacts.

M03 uses the same tested infrastructure with a separate evidence root and archive:

```bash
.venv/bin/python scripts/run_review.py --module M03
```

It runs all existing regressions plus catalog/localization and M03 browser cases, captures Punjabi and knowledge-library screenshots from genuine Chromium rendering, and keeps M02 evidence untouched. The catalog and translations are offline; no model inference or translation API is required for M03.

M04 uses the same one-command runner:

```bash
.venv/bin/python scripts/run_review.py --module M04
```

The M04 run retains M01–M03 regression tests, exercises climate parsing/cache/analytics/research export and AppTest, captures all required offline historical dashboard screenshots in Chromium, verifies the public NASA snapshot manifests and checksums, makes a separately recorded genuine Open-Meteo forecast request, checks dependency/compilation, and packages all three public snapshots plus research manifests. Browser tests are offline/deterministic and do not rely on provider availability. The independent live provider verification is a mandatory runner step and a failure keeps M04 incomplete.

M05 uses the same runner:

```bash
.venv/bin/python scripts/run_review.py --module M05
```

It runs the complete backend/AppTest and Chromium regression suites, captures 12 required rotation screenshots, checks scenario arithmetic independently, records offline climate and privacy evidence, verifies all nine accepted M04 snapshot hashes, checks `pip check`, compilation and `git diff --check`, and packages a compact SHA-256 inventoried archive. M05 mode sets `KISAN_REVIEW_NO_LIVE_WEATHER=1`; the earlier M04 live-provider result is referenced from M04-R2 evidence. No fresh provider requests are needed for an M05 review.

The test app binds to `127.0.0.1` on a dynamically reserved port. It sets `KISAN_DATABASE_PATH` to a `TemporaryDirectory` file and uses a local refused Ollama endpoint; farm flows make no Ollama calls. Only the subprocess process group created by the fixture is stopped. Browser contexts use a 1440×1000 viewport. Restart-persistence coverage stops and relaunches that same test-owned process against the same temporary database.

## Adding a future module suite

Add a `tests/e2e/test_mNN_<feature>.py` file and keep browser interactions label/role based through `tests/e2e/helpers.py`. Use the shared `page` fixture and `application` fixture: they provide Chromium, a new browser context, console/page/request diagnostics, trace-on-failure, localhost app lifecycle, isolated database access, and screenshot/trace directories. Save genuine screenshots using the shared screenshot helper. Backend-only tests remain outside `tests/e2e` and are picked up automatically by the runner. The runner executes all module browser files so earlier module regression tests remain active.

Do not put private farm data into fixtures or evidence. The review archive omits runtime databases, backups, secrets, model/browser binaries, caches, `.git`, and `.venv`.

## M05-R1 corrective review

The target-device runner uses `.venv/bin/python scripts/run_review.py --module M05`. It evaluates the original 46 criteria and 19 corrective criteria, using JUnit evidence for named corrective tests; unavailable evidence is not a passing result. Both M05 browser tests must run and all 15 required screenshots must be present, including `rotation_climate_insufficiency.png`, `rotation_stale_comparison.png`, and `rotation_evidence_next_actions.png`. Independent visual inspection remains necessary.

The source-scope guard compares production file hashes against the M04-R2 archive inventory and restricts changes to the recorded M05 paths. It is a structural guard, not proof of semantics inside permitted files. The offline audit intercepts HTTP requests and socket connection attempts during service-level comparisons, including custom-cache absence and explicit district substitution. The overview readiness check is outside that audit.

The review ZIP uses the `Kisan_AI_M05_R2_Review_run_<timestamp>.zip` prefix and a detached SHA-256. M05 packages tracked project files and current-run evidence, with runtime/cache, credential, backup environment, model weight and redundant trace exclusions. Inspect tracked content for sensitive information before sharing; exclusions do not guarantee anonymity.

## M06 economic intelligence review

Run `.venv/bin/python scripts/run_review.py --module M06` from the repository root. It runs the non-browser suite with JUnit output, all Chromium regressions including the M06 workflow, the nine-snapshot integrity verifier, dependency and compile checks, a 500-iteration offline scenario/sensitivity timing probe, and the M06 acceptance assessment. Chromium uses an isolated temporary database and local test server; no live market source or Ollama inference is used. The runner captures the 15 named M06 screenshots, a browser trace, console diagnostics, Git metadata and SHA-256 inventories, then creates a compact timestamped ZIP and detached checksum in `~/Downloads`. Acceptance criteria stay NOT TESTED/FAIL if evidence is missing or any mandatory check fails. Screenshot capture is not independent visual approval.

M06-R3 adds dedicated AppTests for acknowledged-result invalidation/recovery, canonical M05 farm-context freshness, and financial display formatting. The Chromium suite separately captures the no-active-farm and incomplete-input states from the fixture's isolated temporary database. Display formatting is limited to two decimal places; internal Decimal values and JSON exports retain full precision.
