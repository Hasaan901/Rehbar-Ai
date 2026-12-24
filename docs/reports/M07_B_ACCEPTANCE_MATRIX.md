# M07-B Acceptance Criteria Matrix

Status is based on implementation evidence; independent approval remains pending.

| ID | Result | Evidence / limitation |
|---|---|---|
| M07B-AC01 | PASS | Uses approved M07-A-R5 contract and serializer unchanged. |
| M07B-AC02 | PASS | Current evidence is rebuilt through the producer-backed adapter before inference. |
| M07B-AC03 | PASS | Stale or unbound dependencies block inference and return deterministic fallback. |
| M07B-AC04 | PASS | NFKC, privacy, control-character, and 500-character question checks. |
| M07B-AC05 | PASS | Complete structured outbound request is privacy-checked before client call. |
| M07B-AC06 | PASS | Model serializer excludes farm IDs/fingerprints, exact coordinates, and checksums; integration regression asserts identifiers absent. |
| M07B-AC07 | PASS | Only validated IPv4/IPv6 loopback HTTP endpoints; redirects disabled and rejected. |
| M07B-AC08 | PASS | Assistant client has no cloud fallback, remote host, telemetry, or non-loopback route. |
| M07B-AC09 | PASS | Prompt injection is tested as untrusted data; malformed/action-like response is rejected. Semantic detection remains bounded. |
| M07B-AC10 | PASS | Prompt bytes plus compact evidence and 300-token reservation bounded at 2,048. |
| M07B-AC11 | PASS | Requested evidence omission blocks inference; compacted details and omitted domains are exposed. |
| M07B-AC12 | PASS | Nonblocking process lock and disabled busy submit state prevent concurrent requests. |
| M07B-AC13 | PASS | Producer values/statuses are rendered separately and remain unmodified by model output. |
| M07B-AC14 | PASS | Output is restricted to one semantic claim code mapped to a deterministic evidence statement and statement-specific references; unsupported prose and contradictory claims fall back. Regression reproductions cover all four independent-review examples. |
| M07B-AC15 | PASS | Unknown evidence references rejected. |
| M07B-AC16 | PASS | Malformed/extra-key JSON rejected. |
| M07B-AC17 | PASS | Timeout, connection, HTTP, redirect, and invalid response failures fall back. |
| M07B-AC18 | PASS | Missing local service/model uses deterministic fallback. |
| M07B-AC19 | PASS | M05 abstention and blockers remain producer evidence; assistant cannot create a leader. |
| M07B-AC20 | PASS | English mock workflow and one genuine local English request recorded. |
| M07B-AC21 | PASS | Urdu mock workflow and one genuine local request recorded; contradictory output rejected to fallback. |
| M07B-AC22 | PASS | Shahmukhi Punjabi mock workflow and one genuine local request recorded. |
| M07B-AC23 | PASS | Chromium verified desktop/mobile widths and Urdu/Shahmukhi RTL behavior. |
| M07B-AC24 | PASS | Dependency signature, language, and question changes invalidate displayed answer. |
| M07B-AC25 | PASS | Generated text uses escaped Markdown rendering; unsafe angle brackets rejected. |
| M07B-AC26 | PASS | No prompt, evidence, response, or farmer data are logged by assistant path; no telemetry route exists. |
| M07B-AC27 | PASS | Actual `qwen2.5:7b` requests executed via local Ollama; accepted and rejected cases retained. |
| M07B-AC28 | PASS | Deterministic summaries remain usable offline and are labeled as deterministic. |
| M07B-AC29 | PASS | M4/macOS/Ollama/Q4_K_M, cold/warm latency, token counts, decode throughput, runner size, GPU observation, and disk availability recorded with small-sample limitations in `docs/evidence/M07/implementation/r1_semantic_guard/environment.json`. |
| M07B-AC30 | PASS | R2 final configured full M01–M07-A regression: 470 passed, 0 failed; log in `docs/evidence/M07/implementation/r2_m03_claims/full_pytest.log`. |
| M07B-AC31 | PASS | No M02–M06 calculation engine, scoring logic, or climate snapshot modified. |
| M07B-AC32 | PASS | Independent R2 review recommends APPROVE, 93/100, zero blockers; report identifies 4055e7a as the implementation baseline. Final architectural approval remains pending. |
| M07B-AC33 | PASS | Fixed 24 cases: 6 per language and 6 adversarial; genuine live vs mock modes separately identified with per-case metrics. |
| M07B-AC34 | PASS | Evaluation records automated checks separately; no human language-quality certification claimed. |
| M07B-AC35 | PENDING | Final committed-source ZIP, complete payload inventory and detached SHA-256 are being prepared after independent review evidence was added. |
| M07B-AC36 | PASS | M03-only generated and offline fallback tests preserve the M03 domain, localized source summary, and source reference without a false omission reason. Fresh independent verification remains pending. |

## Gate

M07-B is **READY FOR FINAL ARCHITECTURAL REVIEW**, not formally approved. The R2 independent reviewer recommends APPROVE at 93/100 with zero blockers. AC35 remains pending archive generation and integrity/hash verification. Do not start a subsequent milestone before explicit authorization.
