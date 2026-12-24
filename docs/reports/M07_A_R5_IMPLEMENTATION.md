# M07-A-R5 Final Privacy Boundary Closure

**Status:** R5 implementation and review complete; independent reviewer recommends APPROVE at 91/100. M07-A approval pending. M07-B not started.

## Findings reproduced

- **R4-B01 — confirmed:** `_validate_privacy()` skipped recursion under every `dataset_checksum` key. A direct climate `EvidenceItem` with a nested private path under that key survived `serialize_context()`. Earlier R4 result data also carried checksums into model context.
- **R4-B02 — confirmed:** Directly constructed evidence bypassed `project_domain()` in `serialize_context()`. Unknown data and provenance fields and a subclass-provided top-level field survived serialization.

The focused pre-fix reproductions and observed payload values are recorded in `docs/evidence/M07/implementation/run_20261218T110117+0500/reproduction_before_fix.log` and `reproduction_before_fix.md`.

## Corrections

`models/assistant_evidence.py` advances the evidence contract to 1.4. Climate dataset checksums are removed from model-bound data and provenance, while retained locally in `EvidenceItem.provenance` after exact scalar/canonical lowercase SHA-256 validation. M04 and M05 authoritative checksum binding remains required and now also validates checksum form. The previous exception in `_validate_privacy()` is removed.

The final serializer now constructs its payload from supported contract/item types rather than trusting overridable `to_dict()` methods. It validates contract version, timestamp, local fingerprint shape, immutable evidence/omission metadata, closed domain data and closed provenance schemas. Unknown fields or incompatible direct construction fail with `EvidenceError`. Public climate identity, dataset ID, source IDs, multilingual catalog data and numeric evidence remain serialized according to their domain allowlists.

## Verification and evidence

Focused M07 suite: **87 passed, 0 failed**. R5-targeted regressions: **5 passed**. The first full repository run reported **427 passed, 1 failed** due to the M02 farm deletion browser check leaving “Demo Farm B” visible. The unchanged M02 test passed when rerun alone (**1 passed**). The second complete Chromium-enabled repository run passed (**428 passed, 0 failed**). All attempt logs are retained, including the initial failed run: `full_regression_attempt1.log`, `m02_chromium_recheck.log`, `full_regression_final.log`, `focused_m07.log`, `focused_r5_regressions.log`, and `reproduction_before_fix.log` under `docs/evidence/M07/implementation/run_20261218T110117+0500/`.

See the [R5 acceptance matrix](../evidence/M07/implementation/run_20261218T110117+0500/acceptance_matrix.md) for finding-level disposition. Fresh independent review recommends APPROVE for the R5 corrections at 91/100. The reviewer independently ran 87 focused tests; the full Chromium-enabled run was not independently repeated. No formal M07-A approval is claimed.

## Scope and limitations

No M02–M06 calculation engines, climate snapshots, agricultural scoring logic, model generation, dependencies or M07-B functionality are changed. Pattern-based free-text checks cannot prove absence of arbitrary novel encodings or steganography; the final external reviewer must assess residual privacy risk.
