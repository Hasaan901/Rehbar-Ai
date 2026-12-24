# M07-B Independent Review

**Reviewed revision:** `f6b5c22338fe27b59df33ce1a05218f5e859dda6`  
**Review type:** Independent, read-only source, test, boundary, and adversarial review  
**Recommendation:** **REJECT** (advisory; this is not milestone approval)  
**Score:** **82/100**  
**Mandatory blockers:** **1**

## Scope and method

I verified that HEAD was the declared commit, inspected its parent and commit diff, reviewed the assistant evidence contract, adapter, workflow, Ollama client, UI and the committed M07-B evaluation evidence. I did not modify production code or tests. The worktree already contained unrelated modified M05/M06 documentation, scripts, and tests, plus untracked evidence; those were left untouched. The commit changes the assistant path and its UI, the economics/rotation view integration, tests, documentation and review evidence. The commit diff does not modify M02–M06 calculation engines or immutable climate snapshots.

The integration adapter re-reads the active M02 profile, M03 catalog and offline M04 climate data, and rebinds retained M05/M06 results against current dependencies in [services/assistant_context.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_context.py:26). Cross-module checks bind climate location/season and dataset identity/checksum, M03 catalog version, and M06 rotation identity in [models/assistant_evidence.py](/Users/hasaanahmed/Desktop/lums-Hack/models/assistant_evidence.py:607). The M07-A contract serializer enforces closed data/provenance schemas and omits local dependency fingerprints at the final boundary ([models/assistant_evidence.py](/Users/hasaanahmed/Desktop/lums-Hack/models/assistant_evidence.py:356), [models/assistant_evidence.py](/Users/hasaanahmed/Desktop/lums-Hack/models/assistant_evidence.py:377)).

## Test execution

Independent focused command:

```sh
KISAN_REVIEW_EVIDENCE_DIR="$PWD/docs/evidence/M07/review/m07b-independent" \
KISAN_CLIMATE_REQUEST_AUDIT="$PWD/docs/evidence/M07/review/m07b-independent/climate.json" \
KISAN_REVIEW_NO_LIVE_WEATHER=1 \
.venv/bin/pytest -q tests/test_assistant.py tests/test_assistant_evidence.py \
  tests/test_assistant_workflow.py tests/test_assistant_context.py tests/test_app.py \
  tests/e2e/test_m07_assistant.py
```

**Result: 159 passed in 14.01s.**

Independent complete configured repository command:

```sh
KISAN_REVIEW_EVIDENCE_DIR="$PWD/docs/evidence/M07/review/m07b-independent" \
KISAN_CLIMATE_REQUEST_AUDIT="$PWD/docs/evidence/M07/review/m07b-independent/climate.json" \
KISAN_REVIEW_NO_LIVE_WEATHER=1 \
.venv/bin/pytest -q
```

**Result: 460 passed in 86.52s.** This includes configured Chromium tests. No tests were suppressed or weakened.

## Additional adversarial checks

I independently called `explain()` using the committed evidence fixture and controlled generator responses. Each response had valid JSON, language `en`, and the permitted `climate` reference. All four were returned as `generated` with no rejection reason:

| Unsupported/contradictory response | Actual result |
|---|---|
| “The rainfall record shows severe drought conditions.” | accepted as generated |
| “No rainfall measurements were recorded in the historical climate dataset.” | accepted as generated |
| “All crops are suitable for this farm.” | accepted as generated |
| “This is a documented scientific fact.” | accepted as generated |

The first statement assigns an unsupported climate interpretation; the second contradicts supplied climate values; the third makes an unsupported agronomic suitability claim; the last asserts documentary status without evidence. The response validator at [services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:326) checks JSON shape, citation membership, a finite recommendation phrase list, selected numeric absence phrases, numeric token inclusion, units, and privacy. It does not establish that nonnumeric propositions are entailed by the cited evidence. Domain-level citations (rather than evidence-span or claim-level support) do not prevent this. Existing passing tests cover numeric hallucinations and known recommendation/absence phrases, but not these paraphrased semantic claims.

This is a blocker for the promised grounded explanation behavior: users can receive unsupported conclusions while the interface labels the result generated. Fail-closed deterministic fallback must cover claims that cannot be verified, or the product contract must be narrowed and approved to avoid representing free-form model assertions as grounded evidence.

### URL and transport checks

Source inspection confirms that `_local_endpoint()` accepts only plain HTTP with host exactly `127.0.0.1` or `::1`, rejects URL userinfo, paths, queries and fragments, and validates port range ([services/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant.py:10)). Both Ollama request methods set `allow_redirects=False`, and redirects are explicitly rejected ([services/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant.py:25), [services/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant.py:95)). I found no obvious alias/encoding route around the exact-host check in source review. The focused suite passes the existing endpoint/privacy tests.

### Context, invalidation, privacy, and logging

- Serialization is bounded by UTF-8 byte length and drops complete evidence domains while listing them in `omitted` ([models/assistant_evidence.py](/Users/hasaanahmed/Desktop/lums-Hack/models/assistant_evidence.py:721)). Workflow prompt size plus the 300-token generation reservation is conservatively bounded against 2,048 ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:403)). Missing requested domains prevent inference ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:415)). Compaction records a limitation when details are removed ([services/assistant_workflow.py](/Users/hasaanahmed/Desktop/lums-Hack/services/assistant_workflow.py:213)).
- The UI invalidates prior display state using dependency fingerprints, language, and question digest, and rebuilds current evidence just before inference ([views/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/views/assistant.py:17), [views/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/views/assistant.py:89), [views/assistant.py](/Users/hasaanahmed/Desktop/lums-Hack/views/assistant.py:107)). The adapter binds M05/M06 producer state to current dependencies as described above.
- The model-bound evidence schema strips internal identity/fingerprint fields and excludes exact coordinates; privacy validation covers the outbound request. The assistant workflow does not log prompt/response content, and the evaluation evidence contains local-only outputs. Existing tests inspect privacy fields and log capture.
- Context size uses serialized byte count as a conservative upper bound, not a model tokenizer count. No tokenizer-specific claim is substantiated; this implementation strategy appears safe for the stated 2,048-token ceiling but can omit more evidence than a token-aware budget would.

## Live evaluation evidence

The committed 24-case evaluation records 3 genuine local Qwen2.5:7b cases, 15 deterministic-generator probes, and 6 controlled adversarial probes. The genuine cases show English and Shahmukhi Punjabi accepted and Urdu rejected to fallback for `invalid_response`; recorded latencies are 5,065 ms, 4,279 ms, and 3,697 ms respectively. The evaluation metadata itself says these are single requests per language and do not establish broad hardware compatibility. Automated checks do not establish human language quality; the implementation report appropriately makes no such certification.

## Findings and score

| Finding | Severity | Evidence / assessment |
|---|---|---|
| Non-numeric unsupported and contradictory assertions pass as grounded | **Blocker** | Reproduced four examples. Validator at `services/assistant_workflow.py:326-376` accepts them; UI labels accepted outputs as generated at `views/assistant.py:22-31`. |
| Free-form semantic grounding cannot be proven by domain citations and numeric checks | High | The returned reference set proves only that the domain exists, not that each proposition follows from it (`services/assistant_workflow.py:343-376`). This is the cause of the blocker, not a second counted blocker. |
| Conservative byte budget can over-omit context | Low | Correctly bounded and explicitly reports omissions; implementation uses UTF-8 bytes rather than measured Qwen tokens (`models/assistant_evidence.py:721-732`). |
| Genuine language quality remains unassessed | Limitation | Three single live samples and automated script/grounding checks do not demonstrate reliable multilingual quality. Evaluation labels this limitation. |

**Score rationale (82/100):** 25/25 for dependency binding, freshness and separation from M02–M06 engines; 20/20 for privacy boundary and local-only transport; 15/15 for deterministic fallback, bounded context, invalidation and integration behavior; 14/15 for test breadth and reproduced regression coverage; 8/15 for output correctness because numeric and rule-based checks are solid but fail to establish semantic support; 0/10 for the mandatory adversarial acceptance of unsupported/contradictory output. Total: **82/100**. The single blocker prevents approval regardless of score.

## Recommendation

**REJECT** pending correction and independent re-review of semantic grounding. This recommendation is advisory and does not change milestone status. Existing tests pass, M02–M06 calculation boundaries are preserved, and the local-only/privacy/context architecture is generally sound; however, the reproduced outputs demonstrate that a model can state unsupported or contradictory nonnumeric facts and still be shown as grounded. Do not treat the evaluation’s generated status or passing automated suite as evidence that this defect is absent.
