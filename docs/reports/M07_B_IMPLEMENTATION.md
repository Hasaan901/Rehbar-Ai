# M07-B Local AI Assistant — Implementation Report

**Status:** READY FOR FINAL ARCHITECTURAL REVIEW; not formally approved
**Specification:** [M07_B_SPECIFICATION.md](../specifications/M07_B_SPECIFICATION.md)
**Approved dependency:** M07-A-R5, formally approved against its recorded baseline
**Inference model:** local `qwen2.5:7b` through loopback Ollama only

## Scope and implementation

M07-B adds a Streamlit explanation page, read-only current-state adapter for M02–M06, and a deterministic workflow around the approved M07-A-R5 evidence contract. It validates current farm, climate, catalog, rotation, and economics dependencies immediately before any model call. The adapter rebuilds dependency inputs and compares saved producer results; it does not rerun M05 comparison scoring or M06 economic calculations. Historical climate data are loaded offline.

Questions pass NFKC, length, control-character, and privacy validation. Evidence and questions are marked untrusted in the prompt. The outbound request is validated, structured, non-streamed, temperature zero, and restricted to approved loopback addresses without redirects. A process lock prevents overlapping calls. After independent review reproduced unsupported nonnumeric claims, the response schema was changed to a bounded enum of semantic claim codes. Each code maps locally to exactly one complete statement rendered from the serialized evidence, and to citations on that same evidence item. M03 source-only questions use a localized fixed catalog-evidence statement bound to M03 source references. The model may select one code but cannot author user-facing prose. Free-text limitation and catalog text are excluded from claim choices. The code schema is included in context budgeting before evidence serialization; choices for omitted evidence are removed before the request. Numeric, unit, reference, recommendation, privacy, and output-shape checks remain active. Unknown codes and free-form responses use the deterministic English, Urdu, or Shahmukhi Punjabi fallback. This is a constrained evidence selection flow, not a general natural-language entailment system.

The serialized prompt, question, compact evidence, request instructions, and a 300-token output reservation are bounded by a conservative 2,048-byte check. Query-specific projection keeps necessary evidence and the associated M07-A source, provenance, warnings, uncertainty, and limitations. Omitted domains and compacted detail are reported. If requested evidence does not fit, the workflow abstains before inference.

M05 UI state records the time an actual comparison is saved; invalidation clears that timestamp. M06 UI state keeps a transient snapshot of validated inputs required to rebind its result. These are adapter inputs, not changes to M05/M06 calculation logic. Displayed answers are invalidated when dependencies, language, or question change.

## Verification

Focused M07 tests for the R2 M03 correction: **169 passed**. Final complete configured repository regression: **470 passed, 0 failed**, including Chromium tests. Exact logs and the M03-specific report are in `docs/evidence/M07/implementation/r2_m03_claims/`. Prior R1 results of 167 focused / 468 full and the transient M04 Punjabi selector failure plus unchanged retry remain in `r1_semantic_guard/`. The earlier unconfigured invocation from initial M07-B work remains reported as 450 passed / 4 failed because harness variables were absent and source-scope expectations had not yet been updated.

The independent R2 reviewer inspected implementation commit `4055e7ae481c38d072846e02af3baf74650c58cf`, independently reran both suites (169 focused / 470 full), verified both prior blockers, and recommended **APPROVE, 93/100, zero blockers**. This advisory recommendation is documented in `docs/evidence/M07/review/M07_B_R2_INDEPENDENT_REVIEW.md`; it is not formal milestone approval. The reviewer noted the retained live performance run predates R2's citation-enum change and that M03 uses a stable source ID rather than human-readable publisher metadata.

A fixed 24-case evaluation includes six English, six Urdu, six Shahmukhi Punjabi, and six adversarial/failure probes. The R1 run records three genuine local model calls (one per language), 15 controlled mock cases, and six adversarial probes separately. All three genuine responses selected an allowed claim code and rendered a deterministic evidence statement. The R2 M03-only generated and fallback paths are covered by dedicated tests in addition to this fixed evaluation. Per-case latency, grounding, privacy, values, and fallbacks are recorded in `docs/evidence/M07/implementation/r1_semantic_guard/evaluation_24_cases.json`. One request per language is a small sample and does not establish compatibility on other devices.

The recorded target observation was an Apple M4 MacBook Air with 16 GiB unified memory, macOS 26.5.2, Ollama 0.40.21, and Qwen2.5:7b Q4_K_M (7.6B parameters, 4.7 GB download). The cold request took 4.19 s total with 1.31 s model load; two warm requests took 2.60 s and 2.65 s. Prompt counts were 363–394 tokens, output counts 22–23, and measured decode throughput was 20.9–21.1 tokens/s. `ollama ps` reported a 4.6 GB runner and 100% GPU; `df` showed 181 GiB free. These are point observations, not steady-state memory attribution or a performance guarantee. Full values and limitations are in `docs/evidence/M07/implementation/r1_semantic_guard/environment.json`.

Automated script/rule checks are not a human language-quality review. No human evaluator has certified Urdu or Shahmukhi Punjabi fluency. The generated label in all three UI languages now discloses that the local model selects an evidence statement which the application renders from verified facts. Exact producer evidence remains separately visible.

## Scope preservation and limitations

No M02–M06 calculation engine, agricultural scoring logic, or immutable climate snapshot was changed. UI/session-state adapter code and the M05 source-scope regression allowlist were changed only to provide M07-B freshness inputs and permit the authorized M07-B route. No cloud LLM, paid API, model training, or fine-tuning was added. No model-generation request is made outside the explicit assistant submit path.

Residual limitations include constrained response expressiveness (the model selects evidence claims but does not author prose), model language quality, incomplete user-facing localization of some deterministic evidence field labels, and local session-state availability across process restarts. This output boundary is not a universal hallucination or privacy guarantee. The assistant is explanation-only and does not provide professional agronomic advice. The independent reviewer must verify these claims against the corrective commit and evidence.

## Review package

Final test logs, evaluation, Git metadata, scope evidence, reviewer reports, inventory, archive, and detached checksum are maintained under `docs/evidence/M07/implementation/` and in the Downloads review package. **M07-B is ready for final architectural review and remains not formally approved.**
