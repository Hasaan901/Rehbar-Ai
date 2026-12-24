# Performance and Memory Report (R2 — macOS Apple M4 16 GB)

Measured via `ps`, `sysctl vm.swapusage`, and `memory_pressure -Q` during `r2_eval_qwen2_5_7b_v3.json` (`qwen2.5:7b`, `num_ctx=4096`):

| Checkpoint | Ollama RSS Sum (MiB) | Swap Used / Total (MiB) | System Memory Free % |
|---|---:|---:|---:|
| Before evaluation | 4596.57 | 9066.44 / 10240.00 | 29% |
| Mid evaluation | 4840.34 | 9391.19 / 10240.00 | 30% |
| After evaluation | 4737.58 | 9383.19 / 10240.00 | 30% |

- **Peak delta during inference:** +243.77 MiB RSS (stable, no leak).
- **Workflow latency (`original_30`):** median `4,559 ms`, P95 `7,708 ms`, max `7,900 ms`.
- **Note:** Process RSS does not equal exact Apple Silicon unified-memory / Metal GPU allocation; reported figures are OS-level process RSS plus system-wide `memory_pressure` and swap metrics.
