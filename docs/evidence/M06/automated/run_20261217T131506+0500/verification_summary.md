# M06 Automated Review Summary

- Run: `run_20261217T131506+0500`
- Python: 3.13.9 (arm64)
- Chromium: 160.0.8195.19 (Playwright 1.66.0).
- Viewport: 1440 × 1000; screenshots are genuine headless Chromium captures.
- Backend/AppTest exit code: 0; browser test exit code: 1.
- `pip check` exit code: 0; compileall exit code: 0.
- Screenshots: 66; required screenshots: 14/15; traces: 3.
- Browser console/page errors recorded: 0; total elapsed: 87.04s.

## Acceptance results

| ID | Result | Evidence |
|---|---|---|
| M06-AC01 | PASS | Backend and AppTest JUnit regression suite. |
| M06-AC02 | PASS | Scenario arithmetic, provenance, bounds and incomplete coverage tests. |
| M06-AC03 | PASS | Sensitivity, farm, crop-comparison, stale-state and privacy tests. |
| M06-AC04 | PASS | Runtime network isolation tests. |
| M06-AC05 | FAIL | Chromium economic workflows and language switching. |
| M06-AC06 | FAIL | All required M06 screenshots are genuine Chromium captures. |
| M06-AC07 | PASS | All nine historical snapshot hashes verify. |
| M06-AC08 | PASS | pip check reports no broken requirements. |
| M06-AC09 | PASS | Python compileall completes. |
| M06-AC10 | FAIL | Browser console and page error log. |
| M06-AC11 | PASS | Approved M01–M05 regression and runtime protections. |
| M06-AC12 | PASS | Protected M05 scoring and climate snapshot paths remain unchanged; runtime isolation regression passes. |
| M06-AC15 | FAIL | Review ZIP generation failed: RuntimeError. |
| M06-AC14 | PASS | 500-run offline scenario and sensitivity timings recorded. |
| M06-AC16 | PASS | Branch, commit and working-tree metadata recorded. |

## Failed or unverified checks

One or more required checks failed; see pytest_results.txt, browser_test_results.txt, browser_console.json and traces/ for diagnostics.

Final status: **INCOMPLETE**.
