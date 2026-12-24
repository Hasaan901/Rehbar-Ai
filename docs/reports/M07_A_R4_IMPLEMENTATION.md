# M07-A-R4 Privacy Boundary Correction

**Status:** Independent reviewer recommends APPROVE at 93/100 with zero blockers observed. Final architectural approval remains pending; M07-A-R4 is not recorded as formally approved. M07-B remains unstarted.

## Scope and changes

M07-A-R4 corrects the M07-A-R3 privacy boundary while retaining its read-only M02–M06 evidence validation. `models/assistant_evidence.py` keeps the closed domain projection, adds Unicode compatibility normalization and fail-closed checks for sensitive values in all projected text, omits hash-shaped catalog content digests from model-bound context after validating them locally, and advances the serialized contract to version 1.3. Source dataset checksums remain in the projection as required provenance. No calculation engine, climate snapshot, Ollama/Qwen call, model training or M07-B code was changed.

The focused regression tests reproduce the 14 failures recorded in the M07-A-R3 privacy QA matrix and add further normalization variants. Independent review then found an additional letter-spaced credential-key bypass (`a p i key = abc123`); the implementation now strips normalized inter-letter separators for credential labels and includes that probe as a regression. Numeric coordinate comparisons reject precision expansion and scientific notation. The serializer also rejects private field names on directly constructed evidence contracts, and the builder checks current M04–M06 private IDs/fingerprints against permitted text. The existing English, Urdu and Shahmukhi Punjabi summary tests and genuine M02–M06 producer pipeline remain unchanged and pass.

## Correction matrix

See [acceptance_matrix.md](../evidence/M07/implementation/run_20261218T102527+0500/acceptance_matrix.md) for the individual 14 defect probes and each acceptance item.

## Verification

Final exact-source verification: **423 passed, 0 failed** for the complete repository suite and **82 passed, 0 failed** for the focused M07 evidence suite. The full run includes Chromium regressions and uses the project `.venv` plus isolated evidence/audit paths. Captured output is [full_regression.log](../evidence/M07/implementation/run_20261218T102527+0500/full_regression.log); focused output is [focused_m07.log](../evidence/M07/implementation/run_20261218T102527+0500/focused_m07.log).

Other attempted invocations exposed environment requirements rather than source failures: the system `pytest` lacks the pinned `pytest-playwright` fixture plugin (406 passed, 11 setup errors); `.venv` without the harness environment produced 414 passed and 3 browser failures because `KISAN_CLIMATE_REQUEST_AUDIT` and `KISAN_REVIEW_EVIDENCE_DIR` were unset. The configured repository invocation is the acceptance result.

## Evidence and review state

Local implementation evidence is under `docs/evidence/M07/implementation/run_20261218T102527+0500/`; independent review evidence is under `docs/evidence/M07/review/`. The suite logs, focused log, acceptance matrix, Git metadata, review report and this report are retained locally. ZIP packaging is omitted under the project evidence protocol. The independent reviewer read source/diffs/history, ran the tests, added adversarial probes, made no production edits and returned a 93/100 APPROVE recommendation with zero blockers observed. This is not final ChatGPT architectural approval; M07-A-R4 is not recorded as formally approved and M07-B is not authorized.

## Confirmed corrections and remaining limits

All 14 privacy failures from the R3 QA matrix are rejected by tests. The projection retains the local dependency validation path and multilingual behavior. Pattern checks may conservatively reject benign text resembling private or sensitive data. Pattern-based validation cannot guarantee detection of arbitrary unknown encodings or steganography; independent adversarial review remains necessary.
