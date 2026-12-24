# Accelerated final delivery evidence

Run evidence for the authorized local dashboard/report/inference integration work. This directory contains only synthetic demonstration information.

| File | Purpose |
|---|---|
| `acceptance_matrix.md` | Criterion-by-criterion implementation results |
| `final_focused_test.log` / `final_focused_test_command.txt` | Focused evidence and complete synthetic browser workflow results |
| `final_full_test_retry.log` / `final_full_test_command_retry.txt` | Final complete repository regression run against the final source |
| `final_full_test.log` | Pre-isolation-fix full-suite attempt; retained with the shared-fixture failure |
| `genuine_inference_24_cases.json` / `genuine_inference.log` | Synthetic 24-case evaluation with three genuine local Qwen2.5 calls and per-language validation results |
| `demo_workflow.json` | Earlier manual attempt notes, including its failed assistant readiness check; retained for traceability |
| `screenshots/` | Current app captures, including integrated dashboard, report-ready, Punjabi RTL and mobile views |
| `scope_preservation.md` | Baseline, authorized scope and unrelated worktree items preserved |
| `git_metadata.txt` | Commit identity, changed paths, parent, and final working-tree state |
| `final_review.md` | Independent reviewer findings and recommendation; added after review |

Historical M07-A/M07-B review records remain under `docs/evidence/M07/review/` and are not replaced by this run. The failed full-run outputs from earlier corrective attempts remain in sibling timestamped evidence directories.
