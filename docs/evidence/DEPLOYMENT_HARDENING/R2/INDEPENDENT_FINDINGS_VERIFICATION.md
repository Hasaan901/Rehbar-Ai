# Independent Findings Verification (R2)

| Finding | Verified Against Source | Status |
|---|---|---|
| **A1** Invalid `calculate_farm_economics` import | Confirmed in `docs/evidence/DEPLOYMENT_HARDENING/run_live_ai_eval.py:23` (`ImportError`). Replaced in `R2/run_r2_ai_eval.py` with real `calculate_base`, `run_scenarios`, `run_sensitivity`, `compare_crop_inputs`, `dependency_fingerprint`. | **FIXED & VERIFIED** (`--smoke-only` passed) |
| **A2** Incomplete evaluation methodology | Confirmed; added deterministic rubrics, per-language summaries, numerical grounding, unit/citation checks, privacy & abstention metrics, and median/P95/max latency. | **FIXED & VERIFIED** |
| **A3** No multi-turn conversation eval | Confirmed; added 10 multi-turn scenarios (`conv-01`..`conv-10`) using `ConversationRepository` covering follow-ups, language switches, privacy mid-conversation, reset, and cross-user isolation. | **FIXED & VERIFIED** (10/10 passed) |
| **A4** Python-only memory measurement | Confirmed; implemented macOS `ps`, `sysctl vm.swapusage`, and `memory_pressure -Q` before/mid/after sampling in `R2/run_r2_ai_eval.py`. | **FIXED & VERIFIED** |
| **B1** Unscoped `resolve_climate_location` | Found in `services/climate.py:39` (`get_active_farm_context()` with no `owner_id`). Updated to accept and forward `owner_id=owner_id`. | **FIXED & VERIFIED** |
| **C1** `economics` / `knowledge_base` payload bloat | Measured `economics=6,591 B`, `knowledge_base=4,828 B` — always exceeded `CONTEXT_LIMIT=4096`. Compacted both payloads while preserving provenance/values. | **FIXED & VERIFIED** |
| **C2** Base economics misnamed `economics_sensitivity_01/02/03` | Confirmed in `services/assistant_workflow.py:337`. Renamed to `economics_base_profit`, `economics_base_cost`, `economics_base_revenue`, `economics_budget_balance`. | **FIXED & VERIFIED** |
| **C3** Valid same-domain `source_id` citations rejected | Confirmed in live `qwen2.5:7b` raw responses (`["NASA_POWER"]`, `["fao_water_needs", ...]`). Updated `_validate_response` to accept exact same-domain source IDs while rejecting cross-domain/unknown refs. | **FIXED & VERIFIED** |
| **E1** Runtime scope allowlist | Inspected `tests/test_m05_runtime_scope.py`: uses exact file paths only (no broad globs). Added `services/climate.py`. | **VERIFIED** |
