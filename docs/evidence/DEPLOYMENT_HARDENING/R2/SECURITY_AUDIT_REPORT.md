# Security Audit Report (R2-B)

## Audited Components
- `services/auth.py`: Salted OpenSSL `hashlib.scrypt` (`N=16384, r=8, p=1, dklen=64`), `hmac.compare_digest`, 32-byte `secrets.token_urlsafe` session tokens stored as SHA-256 digests, TTL expiration, logout revocation, 5-attempt / 15-min account lockout, generic error messages, SQLite `BEGIN IMMEDIATE` sliding-window rate limiter.
- `storage/database.py`: Schema v3 with `users`, `user_sessions`, `user_settings`, `user_conversations`, `rate_limit_events`, `farm_profiles.owner_id`, foreign keys enabled, automatic `.v2.bak` online backup, legacy records quarantined (`owner_id IS NULL`).
- `storage/farm_repository.py` & `storage/conversation_repository.py`: Owner-scoped queries; cross-owner override raises `PermissionError`.
- `app.py`, `views/*`, `services/*`: All production call sites verified to pass `owner_id=owner_id`; tightened the sole remaining unscoped call site in `services/climate.py:39` (`resolve_climate_location`).

## Verification Results
- `tests/test_auth_isolation.py`, `tests/test_database.py`, `tests/test_farm_repository.py`: **21/21 passed** (concurrent 8-thread rate-limit atomicity, v2 migration backup+restore+quarantine, spoofed session rejection, SQL-injection-like IDs).
- `tests/e2e/test_d01_browser_isolation.py`: **Passed** in real Chromium with two independent browser contexts (`d01_login_gate.png`, `d01_user_a_farm.png`, `d01_user_b_isolated.png`).
- **Remaining Risk:** External TLS termination, WAF, and Cloudflare Zero Trust Access policy are external infrastructure requirements not provided by Streamlit alone.
