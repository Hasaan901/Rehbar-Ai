# Regression Stability Report (R2-E)

- **Three consecutive full runs (R1):** `505 passed, 0 failed` (`109.13s`, `109.15s`, `110.62s`) — logs in `docs/evidence/DEPLOYMENT_HARDENING/regression_run_{1,2,3}.log`.
- **Full regression after R2 fixes (`services/climate.py`, `services/assistant_workflow.py`, `tests/test_m05_runtime_scope.py`, plus 2 new security/validation tests):**
  - `regression_after_r2_fixes.log`: **507 passed, 0 failed** in `112.10s`.
- **Runtime scope guard (`tests/test_m05_runtime_scope.py`):** Exact file paths only (no broad globs).
- **Climate snapshots:** **9/9** SHA-256 hashes verified unchanged.
- **Release tag:** `v1.0.0-hackathon` (`590b495c8f1bce209e77078430690d606de4458c`) unchanged.
