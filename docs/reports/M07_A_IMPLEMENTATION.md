# M07-A-R3 Final Evidence Contract Hardening

**Review status:** Ready for independent M07-A-R3 review; not approved. M07-A-R1 scored 78/100 and M07-A-R2 scored 84/100; neither was approved. No M07-B or Qwen/Ollama work has begun.

## Scope

R3 updates the deterministic evidence boundary to contract version `1.2`. It performs read-only validation/projection of M02–M06 outputs. It does not change calculation engines, immutable climate snapshots, invoke model generation, train models, or use paid/cloud LLM services.

## Finding-by-finding correction matrix

| Independent R2 finding | R3 correction | Regression evidence |
|---|---|---|
| 1. Validate dependencies collectively | Validate current M02, M03, M04, M05 and M06 dependency objects as a linked chain before evidence construction; retain separate local digests for invalidation | `test_cross_module_dependencies_are_invalidated_collectively` |
| 2. Bind M04 to active farm | Match district, reporting season/window, location mode, requested coordinates and M02 farm identity using current climate/farm data | `test_m04_dependencies_must_match_active_farm_season_and_location` |
| 3. Bind M05 to exact M04 and M03 | Require exact M04 dataset identity/checksum in M05; bind M03 catalog identity/version to M05's authoritative content digest with explicit semantics | `test_m05_must_share_exact_m04_dataset_and_authoritative_m03_catalog_version` |
| 4. Bind M06 to M05 | Require M06's rotation identity to equal the current M05 input fingerprint | `test_m06_must_be_bound_to_current_m05_rotation_and_fit_farm_area` |
| 5. Enforce cultivated acreage | Reject cultivated acreage greater than validated M02 acreage | Same acreage regression test |
| 6. Recompute M06 coverage and leaders | Derive evaluated count from actual record availability evidence; validate record cardinality, exact coverage semantics, comparison leader and ties against economic metrics | `test_m06_recomputes_availability_coverage_and_crop_comparison_leaders` |
| 7. Require valid M05 ranking evidence | Ranked outputs must cover all candidates and include scenario indices, comparable factors, approved weights, correct weighted contributions and ranking evidence; abstention remains preserved | `test_m05_conditional_leader_requires_consistent_ranking_evidence` |
| 8. Hide internal IDs/fingerprints | Bump serialized contract version to 1.2; remove M05 comparison IDs and input fingerprints from the projection while retaining all current dependency fingerprints locally | `test_local_invalidation_fingerprints_never_enter_model_context` |
| 9. Strengthen privacy | Detect short private names, exact coordinate text, path/credential/UUID patterns; bind location changes to M02 and keep exact coordinates out of the closed projection | `test_short_private_name_and_exact_private_coordinates_in_text_are_rejected`; M04 location regressions |
| 10. Reject negative precipitation arrays | Check each precipitation total as a finite nonnegative decimal, including array elements | `test_negative_precipitation_values_inside_season_arrays_are_rejected` |
| 11. Validate M02 categories | Reuse `validate_profile_input` to enforce supported pilot district, crop, season, irrigation, soil and location values | `test_unsupported_m02_categorical_values_are_rejected` |

## Producer-backed pipeline

`test_full_pipeline_accepts_genuine_m02_m03_m04_m05_m06_outputs` creates and reads an actual M02 farm profile, loads M03's catalog, loads the local M04 climate snapshot, calls the M05 rotation service, and runs M06 base economics, scenarios, sensitivity and crop comparison. The test binds each producer result to independently assembled current dependencies, then passes the integrated mapping through `build_evidence` and `serialize_context`. It verifies both the 2,048-byte conservative inference bound and the serialized scenario count against actual scenario records. The existing producer projection test also covers preserved M05 factor assessments, weighted contributions and M06 crop scenario coverage.

The M02 farm deletion fix remains in place. The original Chromium lifecycle test is unchanged and passed after the widget-state correction. Generated browser artifacts are excluded from the implementation changes.

## Verification

Verification result for the final R3 source state: complete repository suite — **399 passed, 0 failed (85.96 seconds)**; focused M07 evidence suite — **58 passed (0.25 seconds)**. The unchanged M02 Chromium farm lifecycle regression passed in the complete suite. Do not treat automated checks as independent approval. Exact results, browser regression evidence, commit hash, and working-tree state are included with the timestamped review bundle.

## Boundaries

M07-A-R3 is a deterministic evidence contract and serializer only. M07-B remains not started and blocked until independent R3 approval. No model-generation request is made by the evidence service.
