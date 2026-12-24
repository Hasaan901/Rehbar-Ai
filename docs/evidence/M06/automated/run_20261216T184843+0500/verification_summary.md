# M06 Automated Review Summary

- Run: `run_20261216T184843+0500`
- Python: 3.13.9 (arm64)
- Chromium: 160.0.8195.19 (Playwright 1.66.0).
- Viewport: 1440 × 1000; screenshots are genuine headless Chromium captures.
- Backend/AppTest exit code: 0; browser test exit code: 0.
- `pip check` exit code: 0; compileall exit code: 0.
- Screenshots: 66; required screenshots: 15/15; traces: 2.
- Browser console/page errors recorded: 0; total elapsed: 84.25s.

## Acceptance results

| ID | Result | Evidence |
|---|---|---|
| M06-AC01 | PASS | Backend and AppTest JUnit regression suite. |
| M06-AC02 | PASS | Scenario arithmetic, provenance, bounds and incomplete coverage tests. |
| M06-AC03 | PASS | Sensitivity, farm, crop-comparison, stale-state and privacy tests. |
| M06-AC04 | PASS | Runtime network isolation tests. |
| M06-AC05 | PASS | Chromium economic workflows and language switching. |
| M06-AC06 | PASS | All required M06 screenshots are genuine Chromium captures. |
| M06-AC07 | PASS | All nine historical snapshot hashes verify. |
| M06-AC08 | PASS | pip check reports no broken requirements. |
| M06-AC09 | PASS | Python compileall completes. |
| M06-AC10 | PASS | Browser console and page error log. |
| M06-AC11 | PASS | Approved M01–M05 regression and runtime protections. |
| M06-AC12 | PASS | Protected M05 scoring and climate snapshot paths remain unchanged; runtime isolation regression passes. |
| M06-AC15 | PASS | Archive integrity is checked after packaging. |
| M06-AC14 | PASS | 500-run offline scenario and sensitivity timings recorded. |
| M06-AC16 | PASS | Branch, commit and working-tree metadata recorded. |

## Failed or unverified checks

None in automated verification. Human visual review is still required for typography, spacing, cropping and aesthetics.

Final status: **READY FOR REVIEW**.
Review ZIP: `~/Downloads/Kisan_AI_M06_R1_Review_run_20261216T184843+0500.zip` — 12649138 bytes, 115 files; ZIP integrity check passed.
