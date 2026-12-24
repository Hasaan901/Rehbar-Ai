# AI Root Cause Analysis (D02-A)

## Audit Baseline Failure Distribution (`docs/evidence/POST_DEPLOYMENT_QA/genuine_queries.json`)
Total primary workflow requests: **30** (10 English, 10 Urdu, 10 Shahmukhi Punjabi)

| Outcome / Reason | Count | Share | Root Cause |
|---|---:|---:|---|
| `fallback` (`required_evidence_omitted`) | 17 | 56.7% | `CONTEXT_LIMIT=2048` + verbose `rotation`/`economics` payloads + `_required_domains` always pulling `farm_profile` caused `serialize_context` to drop required domains. |
| `fallback` (`context_budget_exceeded`) | 2 | 6.7% | Multi-byte UTF-8 Urdu/Punjabi prompts + JSON schema overhead exceeded 2048 bytes. |
| `fallback` (`invalid_response`) | 2 | 6.7% | Model returned empty/malformed response under tight context budget. |
| `generated` (accepted) | 9 | 30.0% | Only 4/9 primary accepted answers were complete; acreage questions returned district/season because `farm_profile` had a single coarse claim code; multipart questions returned only 1 part because `RESPONSE_SCHEMA` allowed only 1 claim code. |

## Missing Domain Keywords Identified
- English: `acreage`, `budget`, `abstain`, `balance`, `margin`, `roi`, `revenue`, `rainfall`, `forecast`, `ph`, `district`, `season`
- Urdu / Punjabi: `رقبہ`, `لاگت`, `خرچہ`, `واری`, `درجہ بندی`, `فرق`, `حساسیت`, `بجٹ`
