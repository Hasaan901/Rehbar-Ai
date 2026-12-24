# AI Benchmark Corrections (R2-A)

- Replaced broken `calculate_farm_economics` import in `docs/evidence/DEPLOYMENT_HARDENING/run_live_ai_eval.py` with real production APIs in `docs/evidence/DEPLOYMENT_HARDENING/R2/run_r2_ai_eval.py` (`calculate_base`, `run_scenarios`, `run_sensitivity`, `compare_crop_inputs`, `dependency_fingerprint`, `build_current_evidence`).
- Added `--smoke-only` initialization check: `SMOKE OK: built contract with domains: ['farm_profile', 'knowledge_base', 'climate', 'rotation', 'economics']`.
- Added explicit deterministic rubrics for **30 original** + **30 unseen** questions across EN/UR/PA and **10 multi-turn conversation scenarios**.
- Replaced Python-only `ru_maxrss` with macOS `ps`, `sysctl vm.swapusage`, and `memory_pressure -Q` snapshots before, mid, and after inference.
