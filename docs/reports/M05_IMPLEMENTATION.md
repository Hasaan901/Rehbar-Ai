# Kisan AI M05 Implementation Report

Formal architectural approval — 93/100. See [release approval](RELEASE_APPROVAL_V1.md) and [independent review](../evidence/M05/final_review_run/independent_review.md). Earlier handoff statuses below are historical.

## M05-R1 corrective implementation

Date: 15 December 2026

**Current status: PENDING FINAL VERIFICATION.**

### Corrective changes

- Canonical dependency fingerprints and stale-result protection.
- Historical climate sufficiency and joint observation coverage.
- Custom-coordinate identity and explicit district substitution.
- Strict policy and scenario assumption validation.
- Separate highest-index candidate and accepted scenario leader.
- Nested privacy-reduced export allowlist.
- Individual assumption provenance and mixed hypothetical comparability.
- Evidence-first agricultural facts and practical next actions.
- English, Urdu and Shahmukhi Punjabi localization.
- Comparison-specific offline network auditing.
- Production source-scope verification.
- Expanded acceptance and browser evidence requirements.

### Latest reported verification

| Verification | Result |
|---|---|
| Targeted F02-C tests | 76 passed |
| Backend and AppTest regression | 240 passed |
| Previous combined M05 Chromium run | 2 passed |
| Previous historical snapshot verification | 9/9 unchanged |
| Original acceptance criteria | 46 |
| Corrective acceptance criteria | 19 |
| Total mandatory acceptance criteria | 65 |
| Required M05 screenshots | 15 |
| Final combined automated review | PENDING |
| Independent approval | PENDING |

The Chromium and historical snapshot checks must be repeated
against the final corrective source.

### Review and scientific limitations

Hypothetical scores are not scientifically validated suitability
estimates. Evidence-first comparisons remain descriptive.
Historical gridded climate data do not establish field conditions.
Reduced exports are not anonymous. Native-speaker validation
of Urdu and Punjabi remains outstanding.

M06 and subsequent modules remain locked pending M05 approval.

### Final acceptance evidence

The final automated review must evaluate all 65 mandatory
acceptance criteria using actual test results and generated evidence.
Missing evidence must not be classified as PASS.

The final review archive must follow the naming convention:

Kisan_AI_M05_R1_Review_run_<timestamp>.zip

A detached SHA-256 checksum is required.

## Historical M05 report and earlier verification runs

The following material preserves previous implementation reports
and historical test outcomes. Status declarations below refer
to earlier runs and do not represent current M05-R1 approval.

---


**Module:** M05 — Evidence-Informed Crop Rotation Engine  
**Date:** 15 December 2026  
**Status:** READY FOR REVIEW or INCOMPLETE, based on generated evidence. No approval is claimed.

## A. Executive summary

M05 adds an evidence-first crop rotation page and an opt-in synthetic scenario arithmetic demonstration. Evidence-first mode presents farm context, candidate scope, descriptive crop facts and matching offline climate exposure while abstaining from suitability ranking. No database migration or M06 work was added.

## B. Baseline and prior approvals

Pre-change regression baseline: 149 backend/AppTest tests passed. M01 96/100, M02 96/100, M03-R1 93/100 and M04-R2 97/100 are owner-reported approved scores recorded in project status. Canonical proposal and experiment protocol files were not present in this checkout; no requirements were fabricated from them.

## C. Candidate scope and transitions

Rabi candidates: wheat, chickpea, mustard. Kharif candidates: rice, maize, mung bean. These lists reflect app scope, not agronomic suitability. Intended next crop remains separate from previous crop and an out-of-scope intended crop is never silently replaced.

## D. Evidence-first behavior

The catalog’s computational restrictions are unchanged. Catalog climate, water, soil and rotation facts remain descriptive. Candidate numerical scores are unavailable and the engine emits structured abstention reasons.

## E. Hypothetical scenario arithmetic

The explicit scenario is disabled by default and requires user acknowledgement. Values are synthetic and editable, with assumption provenance/rationale/limitations. The original weights are 30/25/20/15/10. Candidates share one common factor set. Climate/water are essential; minimum coverage is 60%; profitability remains unavailable.

## F. Climate, privacy and offline behavior

The service reads through approved M04 climate functions with offline mode. A custom coordinate requires a matching cache. Selecting a district reference is an explicit opt-in and is disclosed. No farm identity or exact coordinates are included in public exports. Nine approved historical snapshot files are checked against the M04 baseline hashes.

## G. Localization and interface

Crop Rotation is available in English, Urdu and Punjabi Shahmukhi. Domain values persist across language changes. The approved Crop Knowledge Library remains available on the page. Native-speaker review is still useful before public release.

## H. Numerical verification and performance

The independent arithmetic cross-check and local timing evidence are generated in `numerical_cross_check.json`. Synthetic preferences are not validated crop suitability values. Local performance is environment-specific.

## I. Test and evidence summary

The runner records baseline and final regression outcomes, Chromium scenarios, console errors, dependencies, compilation, diff whitespace checks, provider-request audit, exact screenshot set, snapshot SHA-256 values, and compact package checksums. Routine M05 review makes no weather requests. The prior M04-R2 live evidence is referenced by archive checksum.

## J. Files and architecture

The pure comparison logic is in `engine/rotation.py`; records in `models/rotation.py`; local orchestration in `services/rotation_service.py`; UI in `views/rotation.py`; policy and synthetic demo assumptions are versioned JSON. The engine makes no Streamlit, provider or Ollama call.

## K. Scientific and technical limitations

No sourced numerical suitability model exists in the catalog. Regional climate is gridded point exposure, not field measurements. Scenario arithmetic reflects only synthetic preferences. One-at-a-time sensitivity is not exhaustive uncertainty. Economic assessment is pending M06.

## L. M06/M07 integration readiness

The structured result has schema and engine versions, deterministic comparison ID and fingerprint, baseline/previous crop distinction, candidate facts, factor assessments, coverage, sources, assumptions, abstention codes, sensitivity and limitations. Export omits direct farm identifiers and coordinates.

## M. Acceptance criteria

| Criterion | Result | Evidence |
|---|---|---|
| M05-AC01 — All approved M01–M04 functionality is preserved. | PASS | Full backend/AppTest and Chromium regressions; M04-R2 archive reference. |
| M05-AC02 — The active farm is obtained through the approved repository contract. | PASS | tests/test_rotation_service.py; tests/e2e/test_m05_rotation.py. |
| M05-AC03 — Exact approved crop identifiers and seasonal MVP scope are preserved. | PASS | candidate_generation_verification.json; tests/test_rotation_engine.py. |
| M05-AC04 — Application-scope exclusions are not mislabeled as agronomic impossibility. | PASS | candidate_generation_verification.json; engine result scope_exclusions. |
| M05-AC05 — Intended next crop is distinct from previous crop. | PASS | tests/test_rotation_engine.py baseline transition test; structured result. |
| M05-AC06 — Baseline and alternative rotation transitions are represented correctly. | PASS | tests/test_rotation_engine.py; Chromium Rabi screenshot. |
| M05-AC07 — Genuine historical climate data are obtained through approved M04 services. | PASS | climate_context_verification.json; verified snapshot manifest/hash. |
| M05-AC08 — Missing custom-coordinate data never cause silent location substitution. | PASS | tests/test_rotation_service.py custom-location test; Chromium custom M04 regression. |
| M05-AC09 — Historical climate exposure and suitability remain conceptually separate. | PASS | knowledge_restriction_verification.json; climate_context_verification.json. |
| M05-AC10 — M03 computational-use restrictions remain enforced. | PASS | knowledge_restriction_verification.json; catalog unit tests. |
| M05-AC11 — Water requirement, rainfall and irrigation availability are not conflated. | PASS | knowledge_restriction_verification.json; M03 catalog and UI copy. |
| M05-AC12 — Soil preferences are not converted into unsupported scores or exclusions. | PASS | knowledge_restriction_verification.json; evidence-first score assertions. |
| M05-AC13 — Rotation considerations are not converted into invented agricultural benefits. | PASS | knowledge_restriction_verification.json; catalog rotation rule tests. |
| M05-AC14 — Profitability remains unavailable pending M06. | PASS | scenario calculation evidence; test assertions. |
| M05-AC15 — Original default factor weights are preserved and validated. | PASS | rotation policy and validation tests. |
| M05-AC16 — Evidence-first mode is the default. | PASS | AppTest and Chromium evidence-first default assertions. |
| M05-AC17 — Unsupported evidence-first numerical ranking correctly abstains. | PASS | evidence_first_abstention_verification.json. |
| M05-AC18 — Hypothetical scenario mode requires explicit opt-in and acknowledgement. | PASS | AppTest scenario gating; Chromium scenario workflow. |
| M05-AC19 — Hypothetical assumptions remain separate from sourced agricultural facts. | PASS | scenario_calculation_verification.json; result provenance. |
| M05-AC20 — Scenario values, provenance and limitations are inspectable. | PASS | Chromium scenario assumptions screenshot; scenario JSON. |
| M05-AC21 — Invalid, nonfinite and out-of-range scenario inputs are rejected. | PASS | Parameterized tests in tests/test_rotation_engine.py. |
| M05-AC22 — Missing factor values remain unavailable rather than becoming zero. | PASS | tests/test_rotation_engine.py missing/coverage tests. |
| M05-AC23 — Comparable candidates use one common factor set. | PASS | shared_factor_coverage_verification.json. |
| M05-AC24 — Conditional scenario-index arithmetic is correct. | PASS | numerical_cross_check.json independent arithmetic. |
| M05-AC25 — Original weighted contributions are correct. | PASS | numerical_cross_check.json and engine unit test. |
| M05-AC26 — Evaluated, sourced computational and hypothetical coverage are distinct. | PASS | scenario_calculation_verification.json. |
| M05-AC27 — Essential-factor and minimum-coverage policies are enforced. | PASS | engine unit tests at 55% and missing essentials. |
| M05-AC28 — Ties and near ties do not produce misleading definitive rankings. | PASS | near-tie unit test; Chromium comparison evidence. |
| M05-AC29 — Sensitivity analysis is deterministic and correctly labeled. | PASS | sensitivity_verification.json and unit tests. |
| M05-AC30 — Sensitive scenario results do not become definitive agricultural recommendations. | PASS | sensitivity test and localized result UI. |
| M05-AC31 — Abstention reasons are structured and understandable. | PASS | evidence_first_abstention_verification.json and UI reason mapping. |
| M05-AC32 — Unranked comparisons remain useful to farmers. | PASS | Rabi evidence screenshot and climate/candidate context. |
| M05-AC33 — Identical comparison inputs produce deterministic results. | PASS | stable fingerprint test. |
| M05-AC34 — Changed farm, climate or scenario inputs invalidate stale results. | PASS | UI fingerprint/stale state and rerun tests. |
| M05-AC35 — English, Urdu and Punjabi interfaces are complete for new functionality. | PASS | localization_verification.json; translation parity tests; screenshots. |
| M05-AC36 — Three-language switching preserves comparison and scenario state. | PASS | AppTest state test and Chromium Urdu/Punjabi captures. |
| M05-AC37 — The approved agricultural knowledge library remains available. | PASS | M03 regression and empty-farm M05 screenshot. |
| M05-AC38 — The core engine operates locally without external API or Ollama calls. | PASS | backend_external_request_audit.json; pure-engine imports. |
| M05-AC39 — Farm profiles and approved historical datasets remain unchanged. | PASS | snapshot_preservation_hashes.json; service read-only test. |
| M05-AC40 — A structured result contract is available for M06 and M07. | PASS | representative_structured_result.json; models/rotation.py. |
| M05-AC41 — Independent mathematical cross-checks pass. | PASS | numerical_cross_check.json absolute_error=0. |
| M05-AC42 — Full backend, AppTest and Chromium regression suites pass. | PASS | pytest_results.txt and browser_test_results.txt. |
| M05-AC43 — Genuine automated screenshots demonstrate required states. | PASS | 12 named Chromium PNGs; screenshot inventory. |
| M05-AC44 — Compact package inventory accurately identifies included and excluded artifacts. | PASS | compact_package_manifest.json and ZIP hash validation. |
| M05-AC45 — No fabricated agricultural outcomes or scientific validation claims are introduced. | PASS | limitations docs; synthetic provenance and scenario guard tests. |
| M05-AC46 — No M06 or subsequent functionality is implemented. | PASS | git diff review; feature boundary docs; M06–M10 status NOT STARTED. |

## N. Baseline and final test results

Pre-M05 baseline: 149 passed. Final M05 backend/AppTest: 174 passed. Final Chromium regression suite: 7 passed. `pip check`, source compilation, `git diff --check`, local arithmetic, and all nine snapshot SHA-256 checks passed. The run made zero climate-provider requests and recorded zero browser console/page errors.

## O. Browser screenshots and review evidence

47 Chromium screenshots were captured; all 12 required M05 screenshots are listed in the evidence manifest and compact archive inventory. One retained browser trace is included for failure diagnostics; there were zero console/page errors.

## P. Compact archive

Archive: `~/Downloads/Kisan_AI_M05_Review_run_20261215T120026+0500.zip` (182 entries, approximately 3.37 MB; ZIP integrity and compact inventory validation passed). The adjacent `.sha256` file contains the detached archive checksum. M04-R2 live-provider evidence remains available by archive reference; M05 requested no live weather data.

**Final implementation status:** READY FOR REVIEW.

## M05 automated browser verification

- Run: `run_20261216T155254+0500`; Python 3.13.9; Chromium 160.0.8195.19.
- Backend/AppTest: exit 0; Playwright: exit 0; pip check: exit 0; compileall: exit 0.
- Browser screenshots: 50; required screenshots present: 15/15; traces: 1.
- Browser console/page errors captured: 0; elapsed time: 77.23s.
- Automated status: READY FOR REVIEW. Human visual evaluation remains necessary; screenshot generation alone does not approve aesthetics.
- Evidence: `docs/evidence/M05/automated/run_20261216T155254+0500/`.
- Review ZIP: `~/Downloads/Kisan_AI_M05_R2_Review_run_20261216T155254+0500.zip`; package checksum is printed by the runner.
- Screenshot generation does not establish scientific correctness or professional translation quality.
