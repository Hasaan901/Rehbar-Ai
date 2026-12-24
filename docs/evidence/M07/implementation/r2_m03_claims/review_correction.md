# M07-B R2 M03 source-summary correction

## Prior independent finding

The fresh R1 review of commit `f21e11cf163b2572a7417d156a273fb9c75d7ba4` recommended REJECT at 88/100 with one blocker. Reproduction: `explain(contract(), "What source is recorded?", "en", ...)` retained the M03 `knowledge_base` domain but returned `fallback/required_evidence_omitted`, because the deterministic claim renderer had no M03 branch. The full independent finding and rationale are preserved in `../../review/M07_B_R1_INDEPENDENT_REVIEW.md`.

## Correction

Added a localized, fixed M03 catalog evidence statement. Its claim code is bound to the M03 evidence item's domain and validated source identifiers; arbitrary catalog notes and support text are not interpolated into user-visible model output. The same fixed statement is included in deterministic fallback. Query-specific fallback serialization now occurs before model availability is checked, so missing Ollama cannot substitute an unrelated full-context summary. Source references are retained and rendered literally, not as Markdown.

Regression tests cover a generated M03-only source query and its Urdu deterministic fallback, including assertions that knowledge evidence is present and not listed as omitted. The prior four unsupported-prose reproductions, claim-domain binding, and multilingual label tests remain in place.

## Verification

- Focused M07 suite: **169 passed** (`focused_pytest.log`).
- Full configured suite: **470 passed, 0 failed** (`full_pytest.log`).
- Fresh read-only independent review: **APPROVE, 93/100, zero blockers**, with 169 focused and 470 full tests independently rerun. Report: `docs/evidence/M07/review/M07_B_R2_INDEPENDENT_REVIEW.md`.
- The recommendation is advisory. M07-B is ready for final architectural review, not formally approved.
