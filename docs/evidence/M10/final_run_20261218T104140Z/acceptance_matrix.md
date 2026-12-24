# M10 acceptance matrix

| Criterion | Result | Evidence |
|---|---|---|
| Playwright is a pinned runtime dependency | PASS | `requirements.txt`, `requirements-dev.txt`; runtime install log |
| Chromium install command documented and verified | PASS | README and demo guide; `chromium_install.log`; runtime PDF smoke |
| One direct application startup command documented and verified | PASS | README/demo guide; `startup_verification.txt`; Streamlit log |
| Local Ollama/Qwen availability checked; no cloud generation | PASS | `ollama list`; genuine inference JSON identifies local `qwen2.5:7b` |
| Deterministic assistant fallback preserved | PASS | Full regression, including assistant workflow tests; offline backup instructions |
| M05/M06 status reconciled only from documented approval evidence | PASS | `docs/DEVELOPMENT_STATUS.md`; M05 and M06 implementation reports/review references |
| Genuine 3/3 and historical 2/3 inference results distinguished | PASS | M10 and historical M07 evaluation JSON; demo guide |
| Offline complete farm-to-report browser workflow | PASS | `integrated_workflow.log`; `screenshots/dashboard_current_integrated_evidence.png`; `screenshots/report_download_ready.png` |
| M05 abstention preserved; no unsupported ranking presented | PASS | Integrated browser assertion and `screenshots/rotation_abstention.png` |
| M06 economic result remains indicative and independent | PASS | Integrated workflow assertion; existing M06 regression tests |
| Current evidence/freshness, navigation and language behavior | PASS | Integrated browser test and complete suite |
| Actual PDF generation, download, privacy and signature | PASS | Integrated browser test; `report_download_ready.png`; full PDF tests |
| Full repository regression after integration | PASS | `full_regression_retry.log`: 492 passed, zero failures |
| Failed initial regression attempt retained | PASS | `full_regression.log`: 491 passed, 1 scope-allowlist failure; corrected narrowly, no acceptance assertion removed |
| No calculation engine or climate snapshot changes | PASS | implementation diff and Git scope record |
| M10 diff limited to authorized M10 paths; pre-existing M05/M06 edits preserved | PASS | `git_metadata.txt`, commit path list |
| Independent M10 review recommendation | PENDING | `independent_review_status.md`; no reviewer score was fabricated |
| Formal approval or production-grade validation claimed | PASS | No approval claim; limitations are explicit; M10 marked ready for review |
