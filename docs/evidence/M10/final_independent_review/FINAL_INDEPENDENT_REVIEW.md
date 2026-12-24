# Kisan AI Consolidated Final Release Audit

**Review target:** `a2b8c237d80ef26ab37537a46046a5ede141a490`  
**Review type:** Independent, read-only source, evidence, security, regression and demonstration review  
**Overall recommendation:** **NO-GO for declaring the complete project release-ready.** The application is demonstrable as a local prototype, but mandatory approval/review gates remain outstanding and multilingual PDF body localization is incomplete.

## Repository integrity and method

`HEAD` exactly matches the requested release candidate. No tracked working-tree modifications were present. Untracked implementation artifacts already existed under `docs/evidence/M10/final_run_20261218T104140Z/`; they were left untouched. This review wrote only under this report's directory. The candidate's existing M10 archive at `/Users/hasaanahmed/Downloads/Kisan_AI_M10_Final_Release_20261218T104140Z.zip` has 213 entries, passes ZIP CRC verification, and matches its detached SHA-256 `ed4bf9d96bef550a634016a476cdcb739b7c48fc269b3f45c1249916978fe006`. Its recorded 212-entry payload inventory and 179 Git source blobs passed the supplied package inventory verification. This audit did not create another archive.

Git history confirms HEAD is `Record M10 external review handoff status`, parent `d8b46ffca8bed66f0a08b9e25f75513219b2070d`. The candidate status document explicitly retains M05, M06-R4, M07-B, M08, M09 and M10 approval/review limitations; tests are not treated as approval.

## Independent test execution

- Full suite: **492 passed, 0 failed** in 97.95s; `full_regression.log`.
- Focused assistant, evidence, workflow, economics, report and browser tests: **217 passed, 0 failed** in 21.67s; `focused_test_results.txt`.
- Integrated Chromium farmer workflow: **1 passed, 0 failed** in 9.84s; `browser_demo.log`. This used a synthetic isolated database, historical climate fixture, M05 abstention, indicative M06 economics, dashboard, and downloaded PDF.
- Offline climate interaction records zero NASA POWER and zero Open-Meteo backend requests (`offline_backend_request_counts.json`). Live-weather browser interaction was explicitly disabled during this suite run. Existing provider verification is historical evidence, not claimed as repeated here.
- Genuine local inference on target hardware: latest evaluator recorded **3/3 accepted genuine Qwen2.5:7b calls** (English, Urdu, Shahmukhi Punjabi), plus 15 mocked and 6 adversarial cases. This is a single sample per language, not a reliability guarantee. English returned historical precipitation. Urdu and Shahmukhi selected temperature for a question asking for both precipitation and temperature: values were grounded, but the response was incomplete. Deterministic fallback remains available and is tested for generator unavailability and offline mode.
- Hardware: native Apple silicon `Mac16,13`, macOS 26.5.2, 16 GiB RAM, Ollama 0.40.21, local `qwen2.5:7b` (4.7 GB). No paid service, cloud inference or external GPU was involved in the verified inference run.

## Module evaluation

| Module | Score | Recommendation | Rationale |
| --- | ---: | --- | --- |
| M05 | 88/100 | REJECT pending final approval | Corrective/browser evidence and current tests support abstention, scenario labeling, freshness, localization and privacy behavior. Repository still declares final verification/approval pending (`docs/DEVELOPMENT_STATUS.md:9`, `docs/reports/M05_IMPLEMENTATION.md:37,75`). Current full suite passes, but the M05 evidence package predates this release candidate and final correction findings have no independent disposition record. This is a governance/evidence gap, not a demonstrated calculation failure. |
| M06-R4 | 88/100 | REJECT pending independent module approval | M06-A/B-R2 is documented approved at 98/100, but R4 remains pending (`docs/DEVELOPMENT_STATUS.md:10`; `docs/reports/M06_IMPLEMENTATION.md:5`). Historical R4 captures show no-farm and incomplete-input guidance, stale-result behavior, Decimal/scenario tests and privacy-reduced export; current full and focused suites pass. The prior M06 R4 browser evidence is older than this candidate, so final approval remains unresolved. |
| M07-A | 94/100 | APPROVE (already approved) | R5 external decision and exact baseline are recorded. Closed serialization schemas, final-boundary privacy checks, dependency/freshness validation, and 21 adversarial payloads are present. Original 14 R3 bypass classes and subsequent representation variants have regression coverage. No new critical bypass reproduced in source/test review. |
| M07-B | 92/100 | APPROVE recommendation | Existing independent R2 review recommended 93/100; this audit reran full and focused suites and observed a genuine 3/3 run on local hardware. Ollama calls are loopback-only; response codes map locally to fixed evidence statements; output validation and deterministic fallback are retained. Deduction: language responses can be incomplete (Urdu/Shahmukhi omitted part of a multi-part question), and three live calls are too small a sample. `docs/DEVELOPMENT_STATUS.md:12` still correctly says final milestone approval is pending. |
| M08 | 92/100 | APPROVE recommendation | Integrated browser workflow passes with actual current evidence, stale/current gate, M05 abstention, indicative economics and navigation to dashboard. Dashboard rebuilds current evidence instead of trusting stale session state (`services/planning_dashboard.py:37-79`). Deduction: the audit's live workflow is one synthetic scenario, not broad usability testing across real users/devices. |
| M09 | 82/100 | REJECT | Privacy-reduced PDF output and PDF signature/download are verified. **Major:** Urdu/Shahmukhi PDFs translate headings and notices only; body values and labels remain English. Exact hardcoded labels include `District`, `Farm acreage`, `Previous crop`, and `Historical precipitation mean` at `services/farm_report.py:50-64`; PDF tests check only PDF bytes and nonempty sections (`tests/test_farm_report.py:42-48`), not extracted text or multilingual glyph shaping. Rendered page evidence is under `multilingual_pdf/`; Arabic-script title/notice/section headings render, but data bullets are visibly English. This fails the multilingual usability requirement and merits correction before M09 approval. |
| M10 | 91/100 | APPROVE recommendation, subject to project gate | Runtime docs specify Playwright/Chromium installation, single Streamlit startup, and offline fallback. Candidate package integrity, checksum, payload inventory, source blobs and exclusion checks are verified; synthetic offline workflow passes; genuine local inference succeeded 3/3. Deduction: package build only records evidence and does not independently prove every clean-machine install scenario; Urdu/Shahmukhi PDF content gap is assigned to M09. No M10 formal approval is claimed. |

Scores apply to implementation quality; recommendations do not override the project approval gate or formally close milestones. M07-A is already approved; M07-B/M08/M10 remain recommendations pending final architectural approval. M05/M06-R4/M09 are rejected for closure pending corrective evidence or work.

## Findings

### Major — M09 multilingual PDF body is English

At `services/farm_report.py:50-64`, user-facing data labels are hardcoded English strings for farm, catalog and climate sections. The Urdu PDF rendered in `multilingual_pdf/farm_report_ur.png` shows Urdu headings but English body labels and values. The implementation's RTL layout and fonts support shaping for translated labels, but translation coverage is missing; current tests do not assert language text. This is the only reproduced product behavior defect in this review.

### Major — final approval records missing for M05 and M06-R4

`docs/DEVELOPMENT_STATUS.md:9-10` and implementation reports say these approvals remain pending. M05 evidence has 65 automated criteria recorded in a prior run, and M06 R4 evidence predates this candidate; neither repository record provides a final independent approval decision. Passing this audit's current suite cannot substitute for the explicitly required final findings reconciliation and approval record.

### Minor — multilingual inference response completeness

The latest actual Qwen run accepted grounded outputs in all three languages, but Urdu and Shahmukhi responses addressed only temperature when the question asked for precipitation and temperature. No unsupported number or private identifier was observed. Keep deterministic fallback and characterize the assistant as constrained, not comprehensive.

### Minor — repeated M02 Chromium reliability note

The repository preserves an intermittent Chromium deletion failure as a known non-blocking reliability concern (`docs/DEVELOPMENT_STATUS.md:17`). The current full suite and integrated browser run passed; this audit does not claim the intermittent failure is fixed.

## Privacy, correctness and architecture

- M07-A closed projection is applied at serialization; model-bound content excludes local farm/internal dependency fingerprints. Dataset checksum remains local provenance, not model context. Structured fields and nested content receive privacy and numeric validation.
- M07-B output is a constrained local selection over allowed evidence claim codes; the model does not write arbitrary explanatory prose. Offline fallback tests pass. This reduces, but does not universally eliminate, model or privacy risk.
- Public export excludes private farmer name and exact coordinates by contract/tests. Dashboard's local farm UI may display the user's own private farm name; it is not sent in model context or public PDF.
- M05 maintains explicit abstention. The integrated browser test observed the abstention label; no ranking was fabricated.
- M06 outputs are marked indicative/hypothetical, and current arithmetic/scenario tests passed. These are not observed prices or validated profitability forecasts.
- No evidence suggests approved M01-M04 calculation engines or immutable climate snapshots were changed by M10. This audit did not reopen those milestones.
- No credentials or private farmer data were observed in model requests or packaged release inventory. The PDF specimen used synthetic data.

## Release recommendation

**NO-GO for the complete hackathon release claim at this point.** The application can be demonstrated as a locally running prototype with synthetic data and explicit limitations. Before declaring the full release ready, resolve the M09 translated PDF body defect and close M05/M06-R4 with final independently reviewable records. M07-B, M08 and M10 receive positive independent recommendations, not formal project approval. Do not describe outputs as validated agronomic advice or production-grade agricultural predictions.

## Evidence inventory

- `head.txt`, `head_metadata.txt`, `git_history.txt`, `tracked_worktree.txt`, `working_tree_before.txt`
- `full_regression.log`, `focused_test_results.txt`, `browser_demo.log`
- `genuine_inference_24_cases.json`, `genuine_inference.log`, `target_hardware_and_ollama.txt`
- `browser_runtime.json`, `browser_console.json`, `offline_backend_request_counts.json`, `privacy_request_counts.json`, `climate_request_audit.json`
- `multilingual_pdf/farm_report_{en,ur,pa}.pdf` and matching rendered PNGs
- `diff_check.txt`, `final_release_diff.patch`, and screenshots generated during the independent workflow

No ZIP was generated. No production code or milestone implementation was modified.

**Overall project release score:** **89/100** (simple arithmetic mean of the seven module scores above, including already-approved M07-A). The score does not erase module-level blockers or approval requirements.
