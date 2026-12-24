# M07-B semantic-output review correction

## Prior independent finding

The read-only reviewer rejected implementation commit `f6b5c22338fe27b59df33ce1a05218f5e859dda6` at 82/100 with one blocker. Four semantically unsupported or contradictory prose responses were accepted as generated explanations. The exact cases and reproduction details are retained in `../../review/M07_B_INDEPENDENT_REVIEW.md`.

## Correction under verification

The workflow now restricts model output to a bounded enum of semantic claim codes. Each code maps to exactly one statement rendered from the compact serialized evidence and to citations on that same evidence item. Free-text limitations are excluded because they may contain untrusted text. The choice schema is included in context-size accounting; codes for omitted evidence are removed before inference. The model response must select an allowed code, and numeric, unit, reference, recommendation, privacy, and schema checks still run. Anything else uses the localized deterministic fallback.

Regression probes cover the four rejected claims and instruction-like content in a limitation. This is a conservative output constraint, not a general semantic entailment system; generated paraphrases may be rejected, and the fallback remains authoritative.

## Verification history

- Focused assistant suite: 166 passed; captured in `focused_pytest_final.log`.
- Full repository suite attempt 1: 465 passed, 1 failed. The failure is `tests/e2e/test_m04_climate.py::test_m04_offline_climate_dashboard_localization_and_evidence[chromium]`, at the Punjabi season-selector `aria-label` assertion. No M04 test or production code was changed.
- Full unchanged retry before final claim-code optimization: 466 passed in 87.71 s. The same M04 browser assertion passed without code or test changes.
- Post-optimization focused suite: 166 passed in 15.35 s.
- Final focused suite including truthful multilingual UI-label regression: **167 passed in 14.27 s**.
- Final full repository suite: **468 passed in 87.93 s**, recorded in `full_pytest_final.log`.
- Live evaluation: 24 cases; three genuine local Qwen2.5 calls (all three accepted through allowed claim codes), 15 valid controlled mock selections, and six adversarial probes. Full metrics and responses are in `evaluation_24_cases.json`.

## Status

The prior review recommendation remains REJECT until a fresh independent reviewer evaluates the corrective commit. M07-B remains unapproved. No M08 work is authorized or started.
