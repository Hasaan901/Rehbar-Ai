# M07-B Genuine Local Inference Diagnostic — R2

Run: 2026-12-18T09:32Z. Repository HEAD observed: `1173cc46d52de3d1587f801be0e0eba8b4c28a66`. Evaluation inputs are synthetic and created in a temporary SQLite database. No source or calculation engine was modified. The evaluator is a copy of the existing 24-case evaluator; its output path was redirected to this directory so historical R1/R2 evidence was not changed.

## Reproduction result

A genuine local `qwen2.5:7b` request was issued for each supported language. The run reproduced one safe rejection:

| Language | Result | Reason | Latency | Prompt bytes | Ollama output tokens |
|---|---|---|---:|---:|---:|
| English | deterministic fallback | `invalid_response` | 5,624 ms | 1,683 | 23 |
| Urdu | generated | accepted | 2,790 ms | 1,734 | 24 |
| Shahmukhi Punjabi | generated | accepted | 2,797 ms | 1,738 | 24 |

English candidate: `{"language":"en","explanation":"climate_temperature","evidence_refs":["NASA_POWER"]}`. It cites the public source identifier but omits the `climate` evidence domain. `_validate_response()` requires at least one referenced evidence item whose `domain` is also cited (`services/assistant_workflow.py`, lines 434–436). The validator therefore rejects this response and returns the safe deterministic fallback. This is expected fail-closed behavior, not a confirmed production defect. No acceptance rule was weakened and no corrective source change is indicated.

The prior run's evidence in `../final_delivery/evaluation_24_cases.json` shows the same EN-01 candidate and reason. This rerun independently reproduced it. The two non-English responses cite both `NASA_POWER` and `climate` and pass. All three inference calls used the local Ollama client. The request code constrains the endpoint to loopback (`services/assistant.py`) and no cloud inference path is implemented.

## Runtime configuration

- Ollama server: 0.40.21 at the default loopback endpoint `http://127.0.0.1:11434`.
- Model: Qwen2.5 7B Instruct, GGUF, Q4_K_M; runtime tag `qwen2.5:7b`.
- Request options from the checked-in client: context 2,048, output cap 300, temperature 0, non-streamed structured response.
- Inference outcome: 3 genuine requests, 2 generated responses, 1 safe fallback; Ollama reported `done_reason=stop` for all three. Per-call server metrics are recorded verbatim in `evaluation_24_cases.json`.
- Climate source is synthetic offline producer output; no live weather refresh was enabled. The climate audit file was not created, consistent with no climate provider request being recorded.

## Evidence files

- `evaluate_live_r2.py` — copied evaluator with only its evidence output redirected here.
- `evaluation_execution.log` — stdout/stderr summary of the evaluator run.
- `evaluation_24_cases.json` — 24 cases, including 3 genuine local requests and per-request Ollama metrics.
- `runtime_metadata.json` — sanitized model/runtime details and source-control status.

This diagnostic does not claim formal M07-B completion or approval.

## Prompt-correction follow-up runs

Two further runs were kept separately and never overwrote the reproduction above:

1. `evaluation_24_cases_post_prompt_fix.json` evaluated the first instruction that explicitly asked for the evidence domain. The added prompt bytes reduced the English evidence allowance to 875 bytes, below the 884-byte climate context, so all 3 languages safely fell back with `required_evidence_omitted` and no model request. This demonstrated a context-budget regression in that wording; the finding was returned to the implementation agent.
2. `evaluation_24_cases_post_prompt_compact.json` evaluated a shortened prompt retaining the domain instruction. All climate context fit and all 3 genuine inference requests completed. Urdu and Shahmukhi Punjabi passed. English again returned only `NASA_POWER`, and was safely rejected with `invalid_response`. This confirms the English omission persists under the compact instruction. The response validator's domain-citation guard remains effective.

Post-compact run: English 3,935 ms / 350 prompt tokens / 40 output tokens; Urdu 2,905 ms / 378 / 25; Punjabi 2,840 ms / 381 / 25. The generated Urdu and Punjabi responses retained the domain plus source identifier. The English case's evidence context included the climate domain and preserved the climate data; the model candidate omitted that domain in its reference list. No unsupported claim was displayed; fallback was deterministic. This remains an observed language-specific model behavior, not a privacy or grounding bypass.
