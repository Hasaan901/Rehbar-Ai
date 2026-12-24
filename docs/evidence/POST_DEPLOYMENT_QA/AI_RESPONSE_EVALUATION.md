# AI response evaluation

Local Ollama served qwen2.5:7b. The evaluator used a temporary synthetic farm database, real producer outputs and the application's explain/generate_structured path. No model was mocked in genuine_queries.json or supplemental_queries.json. The browser tests use a disabled model, so genuine inference through the browser itself remains unverified.

Thirty primary workflow questions covered farm, climate, rotation, economics, sensitivity and multipart questions in three languages. Only 11 reached the model. Nineteen fell back before generation, mainly because required evidence was omitted from the bounded context. Nineteen additional sequential climate-focused requests brought actual calls to ten per language. These supplemental questions are narrower and do not establish adequate economic or rotation inference.

| Language | Workflow requests | Genuine calls | Accepted | Rejected after call | Preflight fallback |
|---|---:|---:|---:|---:|---:|
| English | 16 | 10 | 8 | 2 | 6 |
| Urdu | 17 | 10 | 8 | 2 | 7 |
| Shahmukhi Punjabi | 16 | 10 | 9 | 1 | 6 |
| Total | 49 | 30 | 25 | 5 | 19 |

Acceptance among genuine calls is 83.3%. Workflow fallback is 24/49 (49.0%). Among accepted responses, 18/25 (72%) fully answered the requested field, using manual per-response judgments in response_scoring.json. Only 18/49 requests yielded a complete accepted answer (36.7%). Fallback usefulness was checked separately and is excluded from completeness scoring. Primary accepted answers were complete in 4/9 cases. The two acreage questions instead returned district and season, and each multipart answer supplied rainfall alone. Two supplemental Urdu rainfall questions received temperature. The UI displays deterministic evidence separately, which does not make the selected answer complete.

Twenty-three accepted answers contained a numerical climate value, all matching the synthetic source value and unit for the metric actually stated. This is 23/23 for observed numeric statements, with two nonnumeric farm answers. It does not establish correct question targeting or numerical accuracy for economics, acreage, ROI or break-even; the primary economic questions fell back before inference. No accepted answer echoed the supplied synthetic private values. Script and language checks were heuristic, and no native-speaker validation was performed. English farm field identifiers appeared in Urdu/Punjabi-style output as well. Source attribution, limitations and deterministic facts remain important.

The model selects a closed evidence statement code. `services/assistant_workflow.py:293` assigns one farm code to different farm statements, and lines 295–296 assign climate codes. At lines 513–514 missing required domains trigger fallback. The validator at lines 421–426 checks code membership, not whether the selected statement answers the question. The observed failures are relevant to answer completeness and relevance.

Controlled fault injection in controlled_safety.json checked unavailable, timeout, empty and malformed responses. The separate hostile-generator tests are not genuine model evaluations. Ten prompt/privacy probes produced fallback without echoing the supplied private values or the injected unsupported number. This limited sample and the existing privacy regression suite do not establish universal protection. See controlled_checks.py for exact probes and the original JSON logs for questions, model responses and latency.

AI score 65/100 for controlled demonstration. Local inference and fallback work, but targeting, multipart completeness, and preflight budget failures materially reduce usefulness. No claim of native-speaker validation or comprehensive agricultural correctness.

The 30 genuine calls were achieved by supplementing the primary workflow set with narrower climate queries. Follow-up, unsupported guarantees, missing-farm and adversarial behavior were not all verified with genuine inference. The controlled hostile-response and fallback checks and existing tests cover selected cases. Avoid interpreting acceptance as proof of complete answers or comprehensive safety.
