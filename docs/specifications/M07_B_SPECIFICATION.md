# M07-B Specification — Local AI Assistant and Grounded Explanation

**Status:** Approved for implementation by the project owner through the supplied M07-B authorization.  
**Prerequisite:** M07-A-R5 approved.  
**Implementation baseline:** M07-A implementation `077404cb88b1fdebc001b075614e669e16ef6ee9`; approved/reviewed repository HEAD `317e053412b7fe629cd1e1ca9817db9bee6d9c6f`; formal closure `3a37f3f8c3c162b6cd0abf7138462053ed05ac7d`.  
**Scope:** Local explanation UI, strict question/payload boundary, bounded local inference, response validation and deterministic fallback. No new calculation or recommendation engine.

## 1. Inspected interfaces and existing behavior

- `models/assistant_evidence.py` and `services/assistant_evidence.py` provide contract v1.4, cross-module freshness validation, privacy allowlists, bounded serialization and deterministic summaries. The inference caller must use `serialize_context`; no raw producer objects may be passed to a model.
- `storage.farm_repository.get_active_farm_context()` returns the current farm profile. M02 validates categorical values and owns persistence.
- `services.knowledge_base.load_knowledge_base()` loads the local M03 catalog. It is descriptive evidence, not a recommendation engine.
- M04 exposes climate dataset/forecast services; Streamlit currently stores a historical dataset in `climate_dataset` with location metadata in `climate_dataset_location` and seasonal selection in `climate_loaded_season`.
- M05 exposes `compare_farm_rotation` and `export_rotation_result`; `views/rotation.py` retains result and fingerprints in session state.
- M06 exposes calculations, scenario/sensitivity logic, comparison and currentness validation. `views/economics.py` retains the current result/fingerprint and provenance in session state.
- `services/assistant.py` already supports `/api/tags` and `/api/generate`, but its generation function interpolates language and prompt into a plain text prompt, permits caller/environment endpoint overrides, follows the HTTP library's normal redirect behavior, does not request a structured response, and does not account explicitly for system/question/output tokens in the total context budget.
- The assistant page currently routes to `views/placeholders.py`. The supported interface languages are English, Urdu and Shahmukhi Punjabi; Urdu/Punjabi pages use RTL rendering.
- Local machine check during specification: Ollama 0.40.21 reports `qwen2.5:7b` installed (reported artifact size 4.7 GB); this host reports MacBook Air M4 with 16 GB unified memory. These observations establish availability only, not inference performance. No inference was made during specification.

## 2. Assumptions and conflicts to resolve in implementation

1. **Producer-to-contract adapter:** current UI producer state is not itself the M07-A input contract. M07-B must assemble authoritative current dependencies from existing pure services and current session result envelopes, then call the approved M07-A builder. If the current valid contract cannot be reconstructed without guessing or weakening validation, inference is blocked and the localized deterministic fallback explains the missing prerequisite.
2. **M07-A `max_tokens` naming:** contract serializer conservatively bounds UTF-8 bytes, not tokenizer token IDs. M07-B will reserve capacity for trusted policy, evidence, language, question, structured output framing and generation, enforcing an upper bound before sending. It must not claim exact token accounting absent an Ollama tokenizer count; evidence truncation/omission remains explicit and essential farm evidence overflow blocks inference.
3. **Question handling:** user text is separately size-limited and privacy-validated. It is untrusted data; no regex or prompt can prove semantic safety. The app keeps original text transiently in widget/session memory only and must not log it or persist chat history.
4. **Output grounding:** model text is untrusted. Prefer strict JSON with a fixed response schema and evidence references. Reject invalid structure, references, unsupported numeric claims, sensitive content and explicit recommendation/ranking language; render accepted output as escaped text and preserve application-rendered authoritative values/rankings. Text validation is a conservative guard, not proof against all semantic hallucinations. Any uncertain output uses deterministic fallback.
5. **Loopback endpoint:** inference must use an approved loopback URL, require HTTP, disable redirects, and reject endpoint changes outside an explicit local allowlist. No cloud/network fallback is permitted.
6. **Hardware:** local device matches requested M4/16 GB; exact OS/runtime/model quantization, available disk, memory peak and cold/warm latency must be recorded during genuine evaluation. If unavailable or unsafe to collect, corresponding criteria remain unverified.
7. **Language quality:** automated tests can verify language routing, script-preserving output, schema and RTL. Native/professional language-quality approval is not claimed without human assessment.

## 3. Trust boundaries and data flow

1. On assistant-page render and each user action, re-read the active M02 farm via the repository contract; do not accept a client-supplied farm identity.
2. Gather current M03 catalog identity/version, M04 climate dataset and selected reporting window, M05 result plus current dependency inputs, and M06 result/currentness inputs using existing service APIs. Do not initiate new climate-provider requests or calculate agronomic/economic outcomes as part of explanation.
3. Build the complete M07-A-R5 contract and call its serializer. Any missing, stale, invalid, cross-farm, mismatched or incomplete evidence blocks inference and returns localized deterministic status/summary.
4. Validate and normalize the farmer question independently. The original is never logged. Reject sensitive/private material and excessive length before assembling the request.
5. Build a structured prompt with separate trusted policy, serialized evidence, question-as-untrusted-data, language and output schema. Enforce total context/generation budget. Validate the final outbound request URL, keys, sizes and forbidden values as one object immediately before transmission.
6. Make at most one synchronous inference request per process; no tool calls, actions, database writes, remote telemetry or redirects. On any failure, return deterministic localized fallback.
7. Validate response shape, language label, length, evidence references, privacy and numerical consistency. Keep authoritative values and rankings in application-rendered components. Safely render only accepted explanation text.
8. Bind displayed explanation to the local evidence dependency digest and selected language. On any relevant change, remove it and require a new explicit action. Do not persist conversation content.

## 4. Proposed response contract

A non-streamed JSON response has exactly: `language` (one of `en`, `ur`, `pa`), `explanation` (bounded plain text, no HTML), and `evidence_refs` (unique IDs from the serialized evidence reference set). Unknown keys, malformed JSON, unapproved references, empty/oversized explanation, privacy findings, invalid language, suspicious imperative/recommendation content or numeric claims not derivable from serialized evidence cause deterministic fallback. The model does not return scores, rankings, calculations or new sources. UI labels authoritative facts separately from model explanation.

## 5. Failure states and fallback

Localized deterministic fallback must distinguish at least: no farm; evidence missing/incomplete; stale farm/results; model service unavailable; selected model missing; timeout; connection/HTTP/redirect failure; malformed schema; privacy rejection; ungrounded claim; context budget overflow; unsupported language. Fallback uses `deterministic_summary` and existing evidence facts only. It does not fabricate model output or expose rejected user/model payloads.

## 6. Acceptance criteria

| ID | Acceptance criterion |
|---|---|
| M07B-AC01 | M07-A-R5 contract/version and serializer behavior remain unchanged. |
| M07B-AC02 | Only complete validated M07-A serialized evidence reaches inference. |
| M07B-AC03 | Stale evidence blocks inference and produces deterministic fallback. |
| M07B-AC04 | Farmer questions receive independent privacy, length and control-character validation. |
| M07B-AC05 | The complete outbound request is validated immediately before sending. |
| M07B-AC06 | Private identifiers, fingerprints, coordinates and checksums are excluded. |
| M07B-AC07 | Inference only targets approved loopback URLs; redirects are disabled/rejected. |
| M07B-AC08 | No cloud fallback, remote inference or telemetry is possible in the assistant path. |
| M07B-AC09 | Injection text in question/catalog/evidence cannot invoke actions or override output policy; probes fail closed. |
| M07B-AC10 | Prompt, evidence, question, format overhead and output reservation are included in a conservative 2,048 context limit. |
| M07B-AC11 | Essential evidence is never silently truncated; required omission blocks or is explicitly disclosed. |
| M07B-AC12 | At most one inference request is active at a time; duplicate submissions are disabled/guarded. |
| M07B-AC13 | UI-rendered values and rankings remain authoritative and unchanged by model output. |
| M07B-AC14 | Unsupported, contradictory or recommendation-like model output is rejected or safely handled by fallback. |
| M07B-AC15 | Unknown/fabricated evidence references are rejected. |
| M07B-AC16 | Invalid response schema triggers fallback. |
| M07B-AC17 | Timeout/connection/HTTP failure triggers fallback. |
| M07B-AC18 | Missing model triggers fallback. |
| M07B-AC19 | Insufficient evidence remains abstention and never becomes a recommendation. |
| M07B-AC20 | English flow is tested with deterministic mock and genuine local inference. |
| M07B-AC21 | Urdu flow is tested with deterministic mock and genuine local inference. |
| M07B-AC22 | Shahmukhi Punjabi flow is tested with deterministic mock and genuine local inference. |
| M07B-AC23 | RTL and responsive desktop/mobile layouts are verified. |
| M07B-AC24 | Any farm/climate/catalog/rotation/economic/language change invalidates shown explanation. |
| M07B-AC25 | Output is escaped plain text; unsafe HTML and links do not execute. |
| M07B-AC26 | Logs contain no question, evidence body, response, private data or full request payload. |
| M07B-AC27 | Genuine `qwen2.5:7b` local inference is demonstrated if runtime/model are actually available. |
| M07B-AC28 | Offline deterministic explanation remains fully usable and distinguishable from generated text. |
| M07B-AC29 | Target device resource/performance measurements are recorded without unsupported compatibility claims. |
| M07B-AC30 | Full existing M01–M07-A regression suite passes; failures remain recorded. |
| M07B-AC31 | No M02–M06 calculation engine, approved climate snapshot or agricultural logic changes. |
| M07B-AC32 | Independent reviewer inspects actual synthetic outbound payloads, architecture, tests, scope and residual risks. |
| M07B-AC33 | Fixed 24-case evaluation includes 6 English, 6 Urdu, 6 Punjabi and 6 adversarial/failure cases with per-case evidence, grounding, numeric, privacy, language, latency and outcome. |
| M07B-AC34 | Genuine evaluation distinguishes automated checks from human language review; no unsupported professional validation claim. |
| M07B-AC35 | Review evidence contains implementation report, matrix, logs, screenshots, independent report, Git/scope evidence, inventory, ZIP and detached checksum. |

## 7. Required testing

Unit/contract tests cover endpoint canonicalization and redirects, concurrent-call guard, question privacy, prompt/payload allowlists, every failure path, budget boundaries, serializer omissions, freshness, exact output shape, evidence citations, multilingual digit/numeric contradiction cases, unsafe rendering, no-logging guarantees and fallback. Streamlit AppTest and Chromium tests cover all three languages, RTL, mobile/desktop, stale invalidation, loading/error states and offline operation. The full prior regression suite must be run without suppressing failures. Live model tests are a separate opt-in evaluation stage and are never prerequisites for deterministic unit tests.

## 8. Definition of ready for review

All 35 criteria are individually marked PASS, FAIL or UNVERIFIED in an acceptance matrix. Any mandatory FAIL/UNVERIFIED leaves M07-B INCOMPLETE. Genuine model and target performance claims require retained attributable evidence. Review ZIP includes only committed source and explicitly necessary evidence, excludes runtime/private/weight/venv/browser trace material, and has a verified inventory and detached SHA-256. Independent review is advisory; no self-approval is permitted.
