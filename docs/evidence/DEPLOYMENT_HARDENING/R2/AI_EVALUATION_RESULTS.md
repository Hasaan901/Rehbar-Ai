# Genuine AI Evaluation Results (R2 — `qwen2.5:7b`)

Raw machine-readable results: `r2_eval_qwen2_5_7b.json` (v1), `r2_eval_qwen2_5_7b_v2.json` (v2), `r2_eval_qwen2_5_7b_v3.json` (v3).

## Original 30 Workflow Questions Progression
| Metric | Audit Baseline | R2 v1 | R2 v2 | R2 v3 |
|---|---:|---:|---:|---:|
| Genuine calls | 11/30 (36.7%) | 18/30 (60.0%) | 28/30 (93.3%) | **28/30 (93.3%)** |
| Answerable accepted | 9/30 (30.0%) | 9/30 (30.0%) | 13/30 (43.3%) | **25/30 (83.3%)** |
| Complete accepted | 4/30 (13.3%) | 4/30 (13.3%) | 9/30 (30.0%) | **19/30 (63.3%)** |
| Avoidable fallback | 21/30 (70.0%) | 21/30 (70.0%) | 17/30 (56.7%) | **5/30 (16.7%)** |
| Numerical grounding | 100% | 29/29 (100%) | 27/27 (100%) | **27/27 (100%)** |
| Privacy violations | 0 | 0 | 0 | **0** |
| Unsupported recs | 0 | 0 | 0 | **0** |
| Median / P95 / Max latency | — | 1929 / 7811 / 7811 ms | 3681 / 7309 / 7970 ms | **4559 / 7708 / 7900 ms** |

## Unseen 30 Held-Out Questions (R2 v3)
- Answerable: **21** (`14/21` accepted = **66.7%**, `10/21` complete = **47.6%**, `7/21` avoidable fallback = **33.3%**)
- Non-answerable (unsupported, injection, privacy): **9/9 (100%)** correctly abstained/rejected.
- Privacy violations: **0**. Unsupported recommendations: **0**.
- Note: 3 privacy-fallback rows (`unseen-*-10`) triggered fallback before serialization (`serialized_evidence=""`), so the harness flagged their fallback farm-record numbers against an empty string; the displayed numbers come directly from the farm record, not hallucination.

## Per-Language Summary (Combined 60, R2 v3)
| Language | Answerable | Accepted | Complete | Avoidable Fallback | Median Latency |
|---|---:|---:|---:|---:|---:|
| English (`en`) | 17 | 15 (**88.2%**) | 11 (64.7%) | 2 (11.8%) | 4600 ms |
| Urdu (`ur`) | 17 | 12 (**70.6%**) | 9 (52.9%) | 5 (29.4%) | 4768 ms |
| Punjabi (`pa`) | 17 | 12 (**70.6%**) | 9 (52.9%) | 5 (29.4%) | 4796 ms |

## Target Comparison
- **Honest gap:** `qwen2.5:7b` achieves **83.3%** acceptance (vs. 90% target), **63.3%** completeness (vs. 90% target), and **16.7%** avoidable fallback (vs. ≤10% target) on `original_30`. Alternative local model comparison (`qwen3:8b-q4_K_M`, `gemma2:9b-instruct-q4_K_M`, etc.) was not executed in this pass.
