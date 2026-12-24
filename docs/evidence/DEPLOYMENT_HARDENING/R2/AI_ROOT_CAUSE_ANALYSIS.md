# AI Root Cause Analysis (R2)

## Iterative Root-Cause Fixes Verified Against Genuine `qwen2.5:7b`
1. **R2 v1 (`r2_eval_qwen2_5_7b.json`):** Only **9/30** accepted on `original_30` (30.0%) and **4/30** complete (13.3%). Root causes: `economics` (6,591 B) and `knowledge_base` (4,828 B) exceeded `CONTEXT_LIMIT=4096`, causing 12 preflight `required_evidence_omitted` fallbacks; valid source-ID citations (`NASA_POWER`, `fao_water_needs`) were rejected because domain names were absent.
2. **R2 v2 (`r2_eval_qwen2_5_7b_v2.json`):** After compacting `economics` & `knowledge_base` and adding a compact `Claims(domain)` guide, genuine calls jumped **18 → 28/30 (93.3%)**, accepted **9 → 13/30 (43.3%)**, complete **4 → 9/30 (30.0%)**. Remaining root causes: base economics claims were all named `economics_sensitivity_01/02/03`, and Qwen2.5:7B still cited source IDs without repeating domain names.
3. **R2 v3 (`r2_eval_qwen2_5_7b_v3.json`):** After renaming base economics codes semantically and permitting strictly same-domain `source_id` citations, accepted jumped to **25/30 (83.3%)**, complete to **19/30 (63.3%)**, and avoidable fallback dropped to **5/30 (16.7%)**.

## Remaining Failures in R2 v3
- **`en-08`, `ur-08`, `pa-08` (budget balance):** Rejected because Qwen2.5:7B returned `evidence_refs: ["farm_profile", "economics"]` (cross-domain extra ref).
- **`ur-07`, `pa-07` (production cost):** Preflight `required_evidence_omitted` (multi-byte UTF-8 overhead slightly exceeds budget when combining domains).
- **`en-02`/`ur-02`/`pa-02` & `en-10`/`ur-10`/`pa-10` (multipart):** Model returned the first matching claim accurately and omitted the second in `additional_claims`.
