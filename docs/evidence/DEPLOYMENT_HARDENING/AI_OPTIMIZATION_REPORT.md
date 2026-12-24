# AI Optimization Report (D02-B/D/F)

## Implemented Optimizations
1. **Context & Schema Budget (`services/assistant.py`, `services/assistant_workflow.py`):**
   - Increased `CONTEXT_LIMIT` from `2048` → `4096` and `MAX_RESPONSE_STATEMENTS` from `8` → `16`.
   - Compacted `rotation` domain payload to essential summary + provenance fields so it fits alongside `farm_profile` or `economics` without domain omission.
2. **Granular Claim Codes & Multipart Support:**
   - Split `farm_profile` into per-field claim codes (`farm_profile_district_id`, `farm_profile_acreage`, `farm_profile_previous_crop`, `farm_profile_next_season`, `farm_profile_irrigation_access`, `farm_profile_soil_texture`, `farm_profile_soil_ph`, `farm_profile_seasonal_budget_pkr`).
   - Added granular `economics` base metrics (`total_net_profit`, `total_production_cost`, `total_gross_revenue`, `budget_feasibility`).
   - Added optional `additional_claims` array to `RESPONSE_SCHEMA` for multipart questions.
3. **Validation Hardening (`_validate_response`):**
   - Every claim in `explanation` and `additional_claims` is validated against `allowed_citations`, per-claim `evidence_refs` domain binding, exact numeric subset check, unit matching (including `acre`/`acres`/`ایکڑ` and `pkr`/`روپے`), recommendation rejection, and privacy checks.
   - Adversarial test `test_additional_claims_multipart_and_adversarial_validation` caught and fixed two edge cases: `acreage`/`pkr` unit recognition and per-claim citation enforcement.
4. **Domain Keyword Expansion:**
   - Expanded `_DOMAIN_TERMS` across English, Urdu, and Shahmukhi Punjabi.

## Verification Status
- **Automated unit & adversarial workflow tests:** `tests/test_assistant.py`, `tests/test_assistant_context.py`, `tests/test_assistant_evidence.py`, `tests/test_assistant_workflow.py` → **135/135 passed**.
- **Live Ollama (`qwen2.5:7b`) 30+30 benchmark:** **Pending outside-sandbox execution** because the sandbox blocks TCP connections to `127.0.0.1:11434`. Run `.venv/bin/python docs/evidence/DEPLOYMENT_HARDENING/run_live_ai_eval.py` outside the sandbox to record live metrics.
