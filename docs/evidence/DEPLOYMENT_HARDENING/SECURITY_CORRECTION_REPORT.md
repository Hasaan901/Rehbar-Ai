# Security Correction Report (D01)

## Baseline Critical & Major Findings
1. **Critical — Missing Application Authentication & Ownership:** `views/farm_profile.py` and `storage/farm_repository.py` listed, edited, and deleted all farms globally without user accounts or `owner_id` checks.
2. **Major — Unbounded Shared Resource Access:** No per-user rate limiting or conversation isolation existed.

## Implemented Corrections
- **`services/auth.py`:**
  - `hash_password` / `verify_password`: OpenSSL `hashlib.scrypt` (`N=16384, r=8, p=1, dklen=64`, per-user 16-byte random salt) + `hmac.compare_digest`.
  - `create_session` / `validate_session` / `revoke_session`: 32-byte `secrets.token_urlsafe` opaque tokens stored only as SHA-256 digests in `user_sessions`, with TTL expiration and immediate logout revocation.
  - `authenticate_user`: Generic error message (`"Invalid username or password."`), dummy scrypt timing equalization for unknown usernames, and account lockout after 5 failed attempts (`KISAN_LOCKOUT_SECONDS=900`).
  - `check_and_record_rate_limit`: SQLite `BEGIN IMMEDIATE` sliding-window per-user rate limiter (`20 req / 60s` default).
  - `clear_per_user_session_state`: Clears all cached user state on logout/login, preserving only `language`.
- **`storage/database.py` (Schema v3):**
  - Added `users`, `user_sessions`, `user_settings`, `user_conversations`, `rate_limit_events`, and `farm_profiles.owner_id` with foreign keys and indexes.
  - Automatic `.v2.bak` online backup before v2 → v3 migration.
  - Quarantines legacy unowned records (`owner_id IS NULL`) rather than auto-assigning them.
- **`storage/farm_repository.py` & `storage/conversation_repository.py`:**
  - All CRUD, active-farm, and conversation operations are `owner_id`-scoped and raise `PermissionError` on cross-owner argument overrides.
- **`views/auth.py`, `app.py`, `scripts/manage_users.py`, and all views/services:**
  - Gated `app.py` behind `get_session_user(st.session_state)` (never trusting bare `user_id`/`username` keys).
  - Propagated `owner_id` across `overview`, `farm_profile`, `climate`, `rotation`, `economics`, `assistant`, `dashboard`, and `report`.

## Verification Results
- `tests/test_auth_isolation.py`, `tests/test_database.py`, `tests/test_farm_repository.py`: **21/21 passed** (including concurrent `ThreadPoolExecutor` rate-limiter atomicity, v2 migration quarantine + backup, spoofed session rejection, login throttling, and SQL-injection-like IDs).
- `tests/e2e/test_d01_browser_isolation.py`: Verified in real Chromium with two independent browser contexts (`d01_login_gate.png`, `d01_user_a_farm.png`, `d01_user_b_isolated.png`). User B cannot view or delete User A's farm; logout returns to login gate.
