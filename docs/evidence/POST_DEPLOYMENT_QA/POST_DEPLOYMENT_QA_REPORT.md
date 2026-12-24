# Post-deployment QA report

## Verdict

Controlled local hackathon demonstration GO with synthetic data, local-only access and deterministic fallback available. Unrestricted public deployment NO-GO. Overall audit score 68/100. AI assistant 65/100. These are QA judgments, with access control and answer quality weighted heavily. They do not change formal release approval.

## Scope and baseline

Read AGENTS.md and the release approval record. Release tag v1.0.0-hackathon points to 2d1a961dcddba51c697603308159ba3894727021. Audited repository HEAD 08b02f1ea357e759eb7379059156778f15ae24ce. No production code was modified. Synthetic databases were isolated. No live farm records were inspected or mutated by the auditors. The local overview may read the active profile as part of normal application rendering. Public probing stopped after the access-control finding.

## Coverage

The grouped functional matrix identifies 33 checks, 29 passing after isolated retry and 4 untested at the time of that matrix. A subsequent public-reference live forecast check passed, leaving 3 grouped categories untested and 30 passing. This is grouped coverage, not a complete widget count. The remaining gaps are live deployment mutation, exhaustive widget/input coverage and genuine inference via browser. The latter was verified through the application service with genuine Ollama calls.

The full suite returned 496 passed and 2 failed in 109.06 s. The M02 deletion browser test retained a visible selection after deletion, and the M04 localization browser test expected Kharif but saw Rabi. Both passed on the correctly configured isolated retry together with the second M04 browser check (3/3 in 34.93 s). The initial separate browser run also had two missing audit-environment failures. All logs remain. Intermittent failures remain reliability concerns. Focused assistant/economics/report tests passed 219/219, and focused privacy/workflow/PDF tests passed 134/134.

Local desktop and mobile navigation connected via WebSocket. All nine historical snapshot hashes matched the pinned manifest; all three districts had 7,305 daily records spanning 2006–2025. A public-reference Open-Meteo forecast returned seven days. SQLite was exercised with isolated synthetic databases. Dependency check passed. Three genuine PDFs were generated and first pages visually inspected. Urdu and Punjabi showed shaped RTL labels, with some English source text embedded and mixed-direction lines. Full-page-by-page linguistic validation was not performed.

## Confirmed findings

Critical — Public access control. Farm profiles are globally listed and deletable by ID without ownership checks, subject to any external access policy. See views/farm_profile.py:142–143,176,200–208; storage/farm_repository.py:68–71,89–96; config.py:12. Actual private records were not accessed. External tunnel policy is unverified. Restrict public access immediately pending authenticated ownership controls.

Major — Assistant answer targeting and completeness. services/assistant_workflow.py:293–296,421–426,513–514. Acreage questions returned district/season, multipart climate answers omitted a requested field, and many economic/rotation questions fell back before inference. See AI_RESPONSE_EVALUATION.md and genuine_queries.json.

Major — Shared resource access. No application rate limiting identified. services/assistant.py:10–23,95–105 limits inference to loopback but does not establish user ownership or quotas. Effective external policies remain unknown.

Minor — Browser reliability. Initial failures at tests/e2e/test_m02_farm_profile.py::test_m02_real_browser_profile_lifecycle_language_validation_delete_and_restart and tests/e2e/test_m04_climate.py::test_m04_offline_climate_dashboard_localization_and_evidence. Retries passed. Browser console captured repeated theme-color and Vega warnings. No root cause established.

## Evidence and limitations

See FUNCTIONAL_TEST_MATRIX.md, AI_RESPONSE_EVALUATION.md, PERFORMANCE_BENCHMARK.md and DEPLOYMENT_SECURITY_REPORT.md. Screenshots are in functional_review/screenshots. Logs include full_regression.log, focused.log, privacy_pdf_focused.log and functional_review/browser.log and retry.log. Genuine model outputs and synthetic probe records are in the JSON files. Public page-loading and deployed authentication policy were not verified after the blocker. PDF inspection covered first pages and visible shaping, with no native-speaker validation. No production fixes were made. Preserve feature freeze pending authorization.

The critical shared-store issue was reproduced in two separate Chromium sessions against an isolated synthetic database. The second session could view and delete the first session's shared profile. No live farm was touched. The static UI inventory contains 89 interactive call sites, including conditional and repeated controls. Individual pass/fail status for all 89 sites was not established. See ui_control_inventory.json.
