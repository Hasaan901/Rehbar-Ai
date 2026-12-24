# Accelerated final delivery — implementation and QA record

Date: 2026-12-18

Status: **IMPLEMENTED; independent review pending. No milestone is formally approved by this report.**

Baseline: `1173cc46d52de3d1587f801be0e0eba8b4c28a66`

## What changed

- Replaced the dashboard placeholder with a read-only dashboard assembled from the current M07-A evidence contract. It presents farm context, validated climate, M05 status and candidates, and M06 results, including provenance, warnings, coverage and limitations. If collective freshness validation fails, dependent results are withheld and the dashboard identifies the prerequisite pages.
- Added a privacy-reduced, downloadable PDF report. It rebuilds current evidence when the user requests a report, renders with existing local Playwright Chromium, labels the report preparation time in UTC, preserves M05 abstention and M06 scenario coverage, and retains local evidence provenance without printing private farm identity or exact coordinates.
- Corrected the M06 UI dependency fingerprint to bind to M05's `input_fingerprint`, the authoritative identity checked by M07-A. The M07 adapter now rejects M06 results bound to a different M05 rotation. Economic calculations and scoring were not changed.
- Updated Overview copy and added navigation shortcuts to all seven implemented feature pages. Sidebar navigation now includes the dashboard and report. English, Urdu and Shahmukhi Punjabi labels are available; right-to-left layout remains enabled for the latter two.
- Tightened the M07-B prompt instruction to explicitly mark evidence and question as untrusted data, ignore embedded instructions, preserve abstention, prohibit calculations/ranking/recommendations/predictions/tool use/private-data disclosure/fact changes, require an allowed claim code, and request the evidence-domain citation. Citation validation and deterministic fallback were not weakened.
- Updated stale browser assertions to describe the current Overview and added an independent AppTest for every Overview navigation shortcut. Updated the M05 runtime-scope test allowlist only for files directly required by the user-authorized dashboard/report and Overview work.

## Acceptance matrix

| Workstream | Acceptance criterion | Result | Evidence |
|---|---|---|---|
| A — genuine local inference | Reproduce the earlier English rejection and inspect its cause | PASS — the former English candidate cited `NASA_POWER` but omitted the required `climate` domain; strict validator correctly rejected it | Historical reproduction in `final_delivery_r2/diagnostic_report.md`; latest run in `final_delivery_run_20261218T094701Z/genuine_inference_24_cases.json` |
| A — genuine local inference | Exercise English, Urdu and Shahmukhi Punjabi through local Qwen2.5 | PASS — 3/3 latest genuine outputs were accepted; each cited `NASA_POWER` and `climate` | `final_delivery_run_20261218T094701Z/genuine_inference_24_cases.json` |
| A — safe response | Preserve deterministic fallback and guardrails for invalid or adversarial outputs | PASS — existing adversarial cases and fallback assertions pass; no validator requirement was relaxed | Focused and full test logs; source/test diff |
| B — dashboard | Use current approved module outputs, avoid duplicate algorithms and reject stale/incomplete dependencies | PASS — dashboard calls the M07-A current evidence builder; it hides dependent results on readiness failure | `services/planning_dashboard.py`, `views/dashboard.py`, producer integration tests, dashboard tests |
| B — evidence display | Show provenance, source, coverage, warnings, limitations, uncertainty and M05 abstention as available | PASS — domain evidence is projected directly from the validated contract; no ranking is manufactured | `tests/test_planning_dashboard.py`, `tests/test_assistant_evidence.py::test_full_pipeline_accepts_genuine_m02_m03_m04_m05_m06_outputs` |
| B — cross-module freshness | Bind M06 economics to the exact current M05 rotation identity | PASS — M06 fingerprint uses `input_fingerprint`; M07 adapter checks the saved identity against current M05 | `views/economics.py`, `services/assistant_context.py`, `tests/test_assistant_context.py`, integrated browser workflow |
| C — PDF | Produce actual downloadable PDF and verify signature/content | PASS — `%PDF-` signature and report sections tested with local Chromium | `tests/test_farm_report.py`; full-suite log |
| C — report content | Include validated farm, knowledge, climate, rotation and economics evidence, source metadata, assumptions and generation date | PASS — present where supplied by current evidence; omissions remain explicit | `services/farm_report.py`, `views/report.py`, focused PDF tests |
| C — privacy and multilingual | Keep private identifiers and exact coordinates out; generate English, Urdu and Shahmukhi Punjabi PDFs | PASS — tests inspect projection and PDF generation for all three languages | `tests/test_farm_report.py`; focused test log |
| D — frontend | Every implemented page is reachable from sidebar and Overview; preserve RTL and mobile use | PASS — seven Overview navigation destinations pass AppTest; dashboard desktop, mobile and Punjabi RTL screenshots captured | `tests/test_app.py`, screenshot directory and `browser_runtime.json` |
| E — regressions | Preserve existing module and Chromium regressions | PASS — complete repository suite: **492 passed, zero failed** | `final_delivery_run_20261218T094701Z/final_full_test_retry.log` |
| E — focused regressions | Exercise dashboard, PDF, assistant, app, translations and M02→M04→M05→M06→M07→M08→M09 browser workflow | PASS — **186 passed** | `final_delivery_run_20261218T094701Z/final_focused_test.log` |
| E — demonstration | Complete the synthetic browser flow and download a valid PDF | PASS — full current-evidence workflow reaches assistant, dashboard and PDF download | `tests/e2e/test_m08_m09_workflow.py`; browser screenshots and downloaded PDF evidence |
| Preservation | Do not modify M02–M06 calculation engines or climate snapshots | PASS — no such implementation files were changed by this delivery; existing unrelated M05/M06 worktree changes were preserved and excluded from this change set | Git diff and scope metadata |

## Test results and retained failures

- Focused set: `tests/e2e/test_m08_m09_workflow.py tests/test_assistant_context.py tests/test_assistant_evidence.py tests/test_planning_dashboard.py tests/test_farm_report.py tests/test_app.py tests/test_assistant_workflow.py tests/test_translation_completeness.py` — **186 passed in 17.98s**.
- Complete suite: `KISAN_REVIEW_EVIDENCE_DIR=docs/evidence/M07/implementation/final_delivery_run_20261218T094701Z KISAN_CLIMATE_REQUEST_AUDIT=docs/evidence/M07/implementation/final_delivery_run_20261218T094701Z/final_climate_audit_retry.json KISAN_REVIEW_NO_LIVE_WEATHER=1 .venv/bin/pytest -q` — **492 passed in 97.34s**. Includes M02 Chromium regression and M01–M07 tests plus the integrated workflow.
- Earlier complete-suite attempt: **480 passed, 10 failed**. Causes were (a) six stale Chromium assertions expecting removed Overview text, (b) two report tests invoking synchronous Playwright while an asyncio loop was active, and (c) the M05 scope baseline not yet listing the newly authorized view/service files. Those defects were corrected; no test was skipped or weakened. Raw failed-run output is retained at `docs/evidence/M07/implementation/final_delivery_run_20261218T160000Z/full_test.log`.
- A subsequent complete run recorded **491 passed, 1 failed** because the synthetic workflow reused an active farm left by a preceding E2E test. The workflow now resets only its isolated test-owned database. The final complete rerun passed all 492 tests; the single-failure output remains at `final_full_test.log`.
- One focused command initially named nonexistent `tests/test_translations.py`; pytest reported “file or directory not found” and ran no tests. The corrected focused command uses `tests/test_translation_completeness.py` and passed. The failed invocation is not counted as test evidence.
- The first integrated browser-test draft advanced before the M05 comparison rerun completed. The test now waits for the rendered M05 ranking-status heading. Manual reproduction also exposed and verified the M06/M07 identity correction above.

## Genuine inference findings

The original R2 issue was output quality, not a validator defect: English Qwen output used the source identifier but omitted its evidence-domain citation. With the final compact policy that preserves the untrusted-input and no-recommendation instructions, the latest three local requests were accepted in all supported languages. The 24-case evaluator contains three genuine local calls and mock-based remaining cases. This is a single run and does not establish universal reliability; the deterministic fallback remains required.

## Scope, status and limitations

- No model training, cloud inference, paid API, new runtime dependency or calculation-engine change was introduced.
- PDF generation depends on local Playwright Chromium; the application reports generation failure rather than labeling HTML as PDF if Chromium is unavailable.
- Urdu/Punjabi PDF direction is configured RTL. Text shaping quality depends on fonts installed on the host and has not received native-speaker typography review.
- The integrated browser test uses a synthetic farm and the verified offline climate snapshot, then completes M05, M06, assistant evidence readiness, dashboard display and actual PDF download in one session. Genuine Qwen language evaluations are recorded separately in the run evidence.
- Genuine local model output remains nondeterministic. If a future output fails citation or language checks, the deterministic localized explanation remains the expected result.
- M07-B, M08 and M09 remain pending independent review and architectural approval. No formal milestone approval is claimed.

## Git and working-tree handling

Implementation changes are isolated in a dedicated commit. Existing unrelated M05/M06 changes in their reports, assessment scripts, review runner and M06 E2E test were preserved. The commit and exact before/after working-tree status are recorded with the local evidence package.
