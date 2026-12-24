# Deployment Security Report (D05)

## Hardened Configuration
- **`.streamlit/config.toml`:** `headless = true`, `address = "127.0.0.1"`, `port = 8501`, `enableXsrfProtection = true`, `enableCORS = true`, `maxUploadSize = 5`, `gatherUsageStats = false`, `showErrorDetails = false`.
- **Ollama binding:** Loopback-only (`127.0.0.1` / `::1`) with redirects rejected (`services/assistant.py`).
- **Database:** Parameterized SQLite queries, foreign keys enabled, schema v3 with salted scrypt passwords, hashed session tokens, login throttling, and per-user rate limiting.

## Readiness Verdicts
- **Controlled Local Hackathon Demonstration:** **GO** (with synthetic data, authenticated login, and deterministic fallback).
- **Authenticated External Deployment:** **CONDITIONAL / NO-GO** pending live Ollama 30+30 benchmark execution outside the sandbox and external TLS/tunnel access policy (e.g., Cloudflare Zero Trust Access).
- **Unrestricted Public Deployment:** **NO-GO** (self-authorization prohibited; requires external WAF/TLS/rate-limiting and independent review).
