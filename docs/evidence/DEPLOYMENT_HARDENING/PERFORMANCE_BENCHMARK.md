# Performance Benchmark (D05)

- **Host:** macOS ARM64 (Apple M4, 16 GB unified memory), Python 3.13.9, Streamlit 1.53.0, Playwright 1.66.0.
- **Full regression suite (505 tests incl. 14 Chromium E2E):** 109.13s / 109.15s / 110.62s across 3 consecutive runs.
- **Auth & isolation unit suite (21 tests incl. 8-thread concurrent rate-limit test):** 0.63s.
- **AI workflow unit & adversarial suite (36 tests):** 2.43s.
- **Live Ollama (`qwen2.5:7b`) cold/warm latency & peak RSS:** Pending outside-sandbox execution of `docs/evidence/DEPLOYMENT_HARDENING/run_live_ai_eval.py`.
