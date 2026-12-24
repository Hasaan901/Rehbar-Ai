# Performance benchmark

Host observed as Mac16,13, 16 GiB RAM, Ollama 0.40.21, qwen2.5:7b. Ollama ps reported 100% GPU residency, approximately 4.6 GB, 2,048 context. Residency is not GPU utilization. No direct GPU utilization measurement was available.

Local health/root requests returned HTTP 200 in 2–8 ms. Chromium desktop ready in 373 ms and mobile emulation in 290 ms, each with one WebSocket and no page errors. These are single local browser observations. Public health returned 200 in 289 ms in the security review. Public browser loading, WebSocket and mobile latency were not measured after the access-control blocker was identified. Public probing was stopped.

Across 30 sequential genuine model calls, end-to-end workflow median was 1,773 ms and maximum 6,207 ms. The first recorded response reported 3.567 s model load and 6.207 s workflow time. This is an observed load, not a forced cold-start benchmark. Median accepted generation throughput was 18.9 tokens/s from Ollama eval_count/eval_duration. Workflow latency includes validation and local inference. Rejected-call throughput was not captured.

Controlled isolated 1/2/3 simultaneous synthetic requests took 2.743/1.616/1.470 s respectively. Each group generated one answer; remaining requests returned inference_busy fallback. The lock is process-local. This is a small functional concurrency check, not a capacity benchmark.

Sixty two-second process samples captured Streamlit processes only. Peak summed sampled RSS was 302.7 MiB and peak summed reported CPU 17.4%. This excludes Ollama memory and GPU utilization; samples overlap other tests and do not establish total host peak RAM or sustained CPU load. macOS unified memory and other applications affect capacity. See resource_samples.json and controlled_concurrency.json.
