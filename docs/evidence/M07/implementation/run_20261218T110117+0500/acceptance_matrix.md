# M07-A-R5 Acceptance Matrix

Status: fresh independent R5 review recommends APPROVE at 91/100; M07-A final architectural approval remains pending; M07-B is not started. Reviewer independently passed 87 focused tests; the full 428-pass Chromium-enabled run remains implementation evidence and was not independently repeated.

| Finding / criterion | Pre-fix reproduction | Correction and verification |
|---|---|---|
| R4-B01: checksum privacy exception | Confirmed. Directly constructed climate evidence serialized a nested `dataset_checksum` containing `/Users/example/secret.txt`; a raw R4 build also skipped checksum values during privacy validation. | Checksums are removed from model-bound climate data and provenance. Local provenance retains only canonical lowercase 64-hex SHA-256 values. Authoritative M04/M05 result and dependency checks validate the checksum and cross-module equality. Regression tests reject nested, malformed and model-bound checksum values. |
| R4-B02: direct-construction projection bypass | Confirmed. `serialize_context()` retained unknown data, provenance and an overridden top-level `to_dict()` field from direct evidence construction. | Final serialization requires exact contract/item types, contract version and timestamp; revalidates closed domain data/provenance schemas; rejects unknown data/provenance fields and serializer subclasses; creates fixed top-level metadata itself. Regression tests cover each path. |
| Legitimate climate source provenance | The M04 checksum is validated against authoritative current dependencies. | Checksum remains locally readable at `contract.evidence[2].provenance["dataset_checksum"]`; model context retains dataset identity, dataset ID and source IDs. |
| Existing multilingual and numerical evidence | Existing tests covered English, Urdu and Shahmukhi Punjabi deterministic summaries and Decimal precision. | Existing tests retained; focused M07 and complete repository results recorded in adjacent logs. |
| Scope preservation | Git diff reviewed against R4 HEAD. | No M02–M06 calculation engine, climate snapshot, agricultural scoring or model-generation code changed. |

## Reproduction details before correction

The R4 serializer was run with direct `EvidenceItem` and `AssistantEvidence` instances. B01 emitted `{"dataset_checksum":{"private_path":"/Users/example/secret.txt"}}`. B02 emitted `unapproved_data_field`, `unapproved_provenance_field`, and `unapproved_contract_field` in the serialized payload. The executable pre-fix probe run is recorded in `reproduction_before_fix.log`; the R5 tests now assert rejection of those constructions.

## Regression run history

The first complete R5 run reported 427 passed and one existing M02 Chromium lifecycle failure: the deleted “Demo Farm B” remained visible in the browser after confirmation. The unchanged test passed on isolated rerun (1 passed). The second complete run passed: 428 passed, 0 failed. All three raw logs are retained; the initial failure remains part of the record.

## Residual limitations

The serializer enforces the declared schemas and sensitive-pattern checks; pattern-based free-text checks cannot prove absence of arbitrary novel encodings or steganography. This package records implementation/test evidence only and is not final architectural approval.

## Independent review

Fresh read-only review: `docs/evidence/M07/review/r5-independent/INDEPENDENT_REVIEW.md`. Recommendation APPROVE for R5 corrections, score 91/100; no blockers found. Deductions cover the reviewer not rerunning the full suite (5), residual pattern-based free-text privacy detection (2), and no new independent producer-backed integration run (2).
