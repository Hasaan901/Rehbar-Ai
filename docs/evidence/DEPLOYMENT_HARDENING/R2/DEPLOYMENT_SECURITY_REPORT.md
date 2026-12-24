# Deployment Security Report (R2-F)

- **`.streamlit/config.toml`:** `address = "127.0.0.1"`, `port = 8501`, `headless = true`, `enableXsrfProtection = true`, `enableCORS = true`, `maxUploadSize = 5`, `gatherUsageStats = false`, `showErrorDetails = false`.
- **Ollama binding:** Loopback-only (`127.0.0.1` / `::1`) with redirects rejected.
- **SQLite isolation:** Parameterized queries, foreign keys enabled, schema v3 with `owner_id`, automatic `.v2.bak` backup, legacy records quarantined.
- **External deployment guidance:** Run Streamlit on `127.0.0.1:8501`, set `KISAN_ALLOW_SELF_REGISTRATION=false`, provision accounts via `scripts/manage_users.py`, and terminate TLS/SSO externally via Cloudflare Tunnel + Cloudflare Zero Trust Access (never bare `trycloudflare.com`).
