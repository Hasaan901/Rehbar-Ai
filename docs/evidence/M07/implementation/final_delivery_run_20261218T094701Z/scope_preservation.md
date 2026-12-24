# Scope preservation and working-tree evidence

## Base and implementation scope

- Base HEAD before this delivery: `1173cc46d52de3d1587f801be0e0eba8b4c28a66`.
- Authorized production additions: dashboard service/view, privacy-reduced report service/view, navigation and Overview copy, and the M07/M06 UI dependency-fingerprint alignment required for current-evidence validation.
- No agricultural calculation engine, economic calculation engine, climate snapshot, runtime database, model weights, or credential file is part of the implementation change.
- The M06 UI edit changes only which existing M05 identity is recorded in the dependency fingerprint. It does not change an input, formula, scenario or calculated value.

## Pre-existing unrelated work preserved

The following pre-existing dirty files were excluded from the implementation commit and final source diff:

- `docs/reports/M05_IMPLEMENTATION.md`
- `docs/reports/M06_IMPLEMENTATION.md`
- `scripts/assess_m06.py`
- `scripts/run_review.py`
- `tests/e2e/test_m06_economics.py`

The untracked `AGENTS.md` and untracked historical M05/M06/M07 evidence directories were also excluded from the implementation commit. They remain in the working tree for the user.

Exact staged paths, commit hash, and final working-tree state are recorded in `git_metadata.txt` after commit.
