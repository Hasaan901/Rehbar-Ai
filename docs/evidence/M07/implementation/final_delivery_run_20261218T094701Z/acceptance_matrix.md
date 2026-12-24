# Accelerated delivery acceptance matrix

| ID | Requirement | Evidence | Result |
|---|---|---|---|
| A1 | Diagnose original third-language response failure | R2 report shows English Qwen candidate cited NASA_POWER but omitted climate domain; `_validate_response` rejected it | Confirmed; safe rejection |
| A2 | Preserve prompt-injection, privacy, abstention and citation controls | Final prompt source; assistant workflow tests; 3 genuine and 6 adversarial cases in the 24-case run | Pass |
| A3 | Verify genuine local inference in English, Urdu and Shahmukhi Punjabi | `genuine_inference_24_cases.json` records three generated/accepted local Qwen2.5 responses, domain and source references, script coverage and numeric/privacy checks | Pass, 3/3 in this run |
| B1 | Replace dashboard placeholder with read-only validated dashboard | `services/planning_dashboard.py`, `views/dashboard.py`; dashboard tests; screenshots | Pass |
| B2 | Display existing authoritative M02–M06 results and preserve abstention | Full producer integration test, dashboard tests; no ranking/calculation implementation added | Pass |
| B3 | Hide stale/incomplete evidence and show prerequisites | Dashboard readiness/error branches and tests | Pass |
| C1 | Generate and download actual PDF locally | PDF signature/content tests; local Playwright/Chromium renderer; Report view route | Pass |
| C2 | Include provenance, sources, warnings, limitations, uncertainty, M05/M06 coverage and UTC preparation time | PDF section projection and focused report tests | Pass |
| C3 | Exclude private farm identifiers/exact coordinates; support all languages | Report privacy assertions and English/Urdu/Shahmukhi generation tests | Pass; font shaping remains host-dependent |
| D1 | Update Overview to match implemented tools and add shortcuts to all destinations | Updated translations and Overview; seven per-page AppTests | Pass |
| D2 | Preserve RTL and mobile usability | Existing language/RTL tests; Punjabi RTL desktop/mobile screenshots | Pass |
| E1 | Keep demo synthetic and reproducible | `docs/DEMO_GUIDE.md`; isolated SQLite; public offline snapshot instructions | Pass |
| E2 | Focused set plus current integrated browser workflow | `final_focused_test.log` | **186 passed** |
| E3 | Complete repository regression set | `final_full_test_retry.log` | **492 passed, 0 failed** |
| P1 | Preserve M01–M07-A behavior and M02 Chromium regressions | Complete suite; no calculation engine or climate snapshot source modified | Pass |
| P2 | Preserve unrelated working-tree changes | Scope metadata; targeted staging | Pass |
| P3 | Do not self-approve | Status documents implementation delivered and independent review pending | Pass |

## Retained unsuccessful attempt

`../final_delivery_run_20261218T160000Z/full_test.log` records an earlier full run with 480 passed and 10 failed. Assertions referencing the superseded Overview copy were updated to the current copy; PDF rendering was moved to a separate worker thread to support callers with a running event loop; authorized new view/service files were added to the M05 runtime-scope allowlist. A later run recorded 491 passed and one failure caused by a preceding E2E test's active synthetic farm; the integrated test now resets its test-owned database before creating its synthetic profile. Both failure outputs are retained. Final full run passed all 492 tests.
