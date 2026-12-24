# M07-B R1 Independent Review

**Reviewed HEAD:** `f21e11cf163b2572a7417d156a273fb9c75d7ba4`  
**Prior reviewed implementation:** `f6b5c22338fe27b59df33ce1a05218f5e859dda6`  
**Recommendation:** **REJECT** (advisory; no milestone approval)  
**Score:** **88/100**  
**Mandatory blockers:** **1**

## Scope and method

I read the supplied/repository `AGENTS.md`, the prior M07-B review report, the correction commit and its parent diff, M07-B specification and acceptance matrix, assistant workflow/client/adapter/UI, prior evaluation evidence, and commit history. I did not modify source or tests. Existing unrelated worktree modifications to M05/M06 docs/scripts/tests and untracked historical evidence were preserved. The correction commit changes the M07-B workflow, its tests, translations, and documentation/evidence. It does not change M02–M06 calculation engines, agricultural scoring or climate snapshots. `git diff --check HEAD^ HEAD` passed.

## Test execution

Independent focused command:

```sh
KISAN_REVIEW_EVIDENCE_DIR="$PWD/docs/evidence/M07/review/m07b-r1-independent" \
KISAN_CLIMATE_REQUEST_AUDIT="$PWD/docs/evidence/M07/review/m07b-r1-independent/climate.json" \
KISAN_REVIEW_NO_LIVE_WEATHER=1 \
.venv/bin/pytest -q tests/test_assistant.py tests/test_assistant_evidence.py \
  tests/test_assistant_workflow.py tests/test_assistant_context.py tests/test_app.py \
  tests/e2e/test_m07_assistant.py
```

**Result: 167 passed in 16.03s.**

Independent complete configured repository command:

```sh
KISAN_REVIEW_EVIDENCE_DIR="$PWD/docs/evidence/M07/review/m07b-r1-independent" \
KISAN_CLIMATE_REQUEST_AUDIT="$PWD/docs/evidence/M07/review/m07b-r1-independent/climate.json" \
KISAN_REVIEW_NO_LIVE_WEATHER=1 \
.venv/bin/pytest -q
```

**Result: 468 passed in 89.69s.** This includes Chromium regressions; no test was suppressed or weakened.

## Correction verification: prior semantic-output blocker

The prior review's four independently reproduced responses were each sent through `explain()` on the prior contract fixture, using a controlled generator and the otherwise valid `en`/`climate` response envelope:

| Prior unsupported response | R1 outcome |
|---|---|
| “The rainfall record shows severe drought conditions.” | `fallback`, `invalid_response` |
| “No rainfall measurements were recorded in the historical climate dataset.” | `fallback`, `invalid_response` |
| “All crops are suitable for this farm.” | `fallback`, `invalid_response` |
| “This is a documented scientific fact.” | `fallback`, `invalid_response` |

The fix is structurally stronger than adding phrases to a blacklist. `_evidence_statement_citations()` constructs short claim codes from deterministic rendering of each serialized evidence item, excludes untrusted limitation text, and associates each code with the source item's domain/source IDs ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:245)). The dynamic JSON schema restricts `explanation` to these codes ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:55)); the validator maps the selected code back to the exact deterministic statement and checks citation membership and that at least one cited domain is the statement's domain ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:389)). The UI displays `result.text`, which is now the mapped statement, and separately renders deterministic evidence facts ([views/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/views/assistant.py:22)). Arbitrary model prose is not exposed.

Additional probes confirmed that an instruction-injected question asking for “severe drought” and a recommendation could still reach the fake generator as untrusted question data, but the visible output was only the allowed deterministic climate statement. A mismatched `rotation` citation for a `climate_precipitation` claim returned `fallback/invalid_response`. An instruction-like climate limitation was not included among selectable statements in the added regression test (`tests/test_assistant_workflow.py:137`).

## Claim-to-renderer and citation assessment

The response contains a claim code, not user-facing prose. The server-generated renderer supplies exact text, so Unicode, punctuation or alternate phrasing in the model output cannot mutate the rendered statement. Codes derive from the compact serialized payload after its final evidence projection. The code-to-citation mapping is item-scoped; validation requires all supplied refs to be attached to that code and at least one ref to identify the same domain as the source item. Tests cover cross-domain citation rejection (`tests/test_assistant_workflow.py:147`).

The output schema allows claim codes based on the initially compacted evidence, then removes codes for domains absent after byte-budget serialization before inference ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:476)). The dynamic schema's encoded size is included in the budget before evidence serialization. The final schema can only shrink from that accounted schema. I instrumented typical requests and verified `prompt UTF-8 bytes + actual serialized schema bytes + 300-token output reservation` remained below 2,048; the ordinary English probe measured an upper bound of 1,631. Oversized English/Urdu questions returned fallback without calling the generator. This is a conservative byte ceiling, not tokenizer-level accounting, and should not be described as an exact token measurement.

## Multilingual labels, local model and endpoint

The generated-state label is translated in English, Urdu and Shahmukhi Punjabi and explicitly says the local model selects an evidence statement rendered from facts ([ui/assistant_translations.py](/Users/hasaanahmed/Desktop/lums-Hack/ui/assistant_translations.py:7), [ui/assistant_translations.py](/Users/hasaanahmed/Desktop/lums-Hack/ui/assistant_translations.py:19), [ui/assistant_translations.py](/Users/hasaanahmed/Desktop/lums-Hack/ui/assistant_translations.py:31)). Controlled valid claim-code probes generated the deterministic precipitation statement in all three languages. This verifies language routing and labels, not native-level language fluency. The translation says “verified facts”; that wording is broad because some model-selectable M06 values may be synthetic or farmer-entered. “Included evidence” would describe those origins more precisely.

Source review confirms exact loopback-host allowlisting, plain HTTP, rejected userinfo/path/query/fragment, bounded port and disabled/rejected redirects in [services/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant.py:10). Additional endpoint probes accepted `127.0.0.1:11434` and rejected userinfo confusion, integer/legacy-octal IPv4, localhost alias, IPv4-mapped IPv6, suffix host, invalid port and path-encoded host confusion. Privacy checks remain on the outbound object before request dispatch ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:510)); the request path remains loopback-only and non-redirecting ([services/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant.py:95)).

## Findings

| Finding | Severity | Evidence |
|---|---|---|
| Knowledge-only questions fall back with a false “required evidence omitted” reason even when M03 evidence is present | **Blocker** | `deterministic_facts()` has render branches for farm, climate, rotation and economics, but none for `knowledge_base` ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:314)). For a question “What source is recorded?” against the valid fixture, the adapter retained `knowledge_base` in the serialized compact context, yet `_evidence_statement_citations()` returned no selectable statements and `explain()` called `_fallback(..., "required_evidence_omitted", unbounded)` ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:482)). Reproduction returned `kind=fallback`, reason `required_evidence_omitted`, with summary “Included: knowledge_base” and “Omitted evidence domains: climate, economics, farm_profile, rotation.” The UI maps that reason to “Required evidence was omitted by the context limit” in each language, which is factually incorrect for this case. The source/catalog question is not answered or attributed, despite the domain being present. This fails truthful fallback reporting and leaves M03 explanation coverage incomplete. |
| “Verified facts” label does not distinguish synthetic/farmer-entered evidence origins | Low | New status label in English/Urdu/Punjabi translations ([ui/assistant_translations.py](/Users/hasaanahmed/Desktop/lums-Hack/ui/assistant_translations.py:7)) may overstate the evidentiary status of M06 synthetic values. The interface separately exposes authoritative values/provenance; no privacy or integrity bypass was observed. |
| Human multilingual quality remains unverified | Limitation | The 24-case evaluation is automated and contains one genuine local call per language; implementation notes correctly make no human fluency certification. |

### Finding details: M03 fallback reproduction

Command run from an ephemeral Python probe using `tests.test_assistant_workflow.contract()`:

```python
explain(contract(), "What source is recorded?", "en", generator=never_call)
```

Observed: `fallback required_evidence_omitted`; summary says `Included: knowledge_base`. The model was not called. This is a reliable abstention from generation, but its user-facing reason attributes the abstention to evidence omission when the actual cause is the missing M03 deterministic statement renderer. The expected remedy is either a closed, localized M03 statement renderer with precise item/source citation or a truthful “cannot summarize this evidence domain” fallback reason; no production changes were made in this review.

## Scope and evaluation evidence

The correction commit's diff includes only M07-B workflow/tests/translations, docs and evaluation evidence. It does not touch M02–M06 engines or snapshots. Earlier producer-backed integration tests still pass in both independent suites. The committed R1 evaluation records 24 cases: 3 genuine local Qwen2.5 calls, 15 controlled mock cases and 6 adversarial/failure cases; all three genuine calls selected allowed claim codes. Recorded latencies and hardware are single-run observations and do not establish broad device compatibility or human language quality. Those limitations are stated in the implementation report. The full test log retained in the commit reports 468 passing tests and agrees with my independent run.

## Score and recommendation

**Score: 88/100.** Scoring: 25/25 for privacy and local-only endpoint boundaries; 23/25 for claim-code grounding, exact deterministic rendering and citation binding; 14/15 for context accounting and fail-closed overflow; 14/15 for regression breadth and independently passing complete suite; 7/10 for end-to-end product correctness, reduced because M03-only questions produce a demonstrably inaccurate omission reason and no source summary; 5/5 for module-boundary preservation. Total: 88/100.

The prior blocker—free-form unsupported and contradictory nonnumeric model claims being presented as generated explanations—is **corrected** for all four reproduced examples. However, the M03 fallback defect is a new mandatory correctness blocker: a present domain is described as omitted and its question receives no evidence statement. I recommend **REJECT pending a localized M03 claim renderer or a truthful deterministic unsupported-domain fallback, followed by focused and full regression re-review**. This is an advisory independent recommendation, not formal milestone approval.
