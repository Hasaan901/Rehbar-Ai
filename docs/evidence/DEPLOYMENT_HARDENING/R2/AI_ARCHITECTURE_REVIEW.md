# AI Architecture Review (R2-C)

- **Context budget:** `CONTEXT_LIMIT=4096`, `OUTPUT_RESERVATION=300`, `MAX_RESPONSE_STATEMENTS=16` (`services/assistant.py`, `services/assistant_workflow.py`). Verified `economics` and `knowledge_base` now serialize well under 4,096 bytes after compaction.
- **`additional_claims` validation:** Every claim in `explanation` and `additional_claims` is validated against `allowed_citations`, per-claim `evidence_refs` domain/same-domain source-ID binding, exact numeric subset matching, unit validation (`mm`, `°c`, `pkr`/`روپے`, `acre`/`acres`/`ایکڑ`), recommendation restrictions, and privacy filtering.
- **Safety:** Zero weakened validators; `test_additional_claims_multipart_and_adversarial_validation` explicitly confirms ungrounded and uncited `additional_claims` reject the entire response.
