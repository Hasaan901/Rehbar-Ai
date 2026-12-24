# Runtime verification

- Runtime install command: `.venv/bin/python -m pip install -r requirements.txt` — exited 0.
- Dependency consistency: `.venv/bin/python -m pip check` — `No broken requirements found.`
- Browser install command: `.venv/bin/python -m playwright install chromium` — exited 0; installed Chromium launch verified (version 160.0.8195.19).
- PDF smoke: Chromium returned `%PDF-` and 10,260 bytes for local HTML.
- Documented application command: `.venv/bin/python -m streamlit run app.py` — started with a temporary isolated SQLite database; `GET /_stcore/health` returned HTTP 200 / `ok`.
- Local model: `ollama list` showed `qwen2.5:7b`; the fresh genuine inference evaluation completed three real local calls and accepted all three language outputs.
- Offline/fallback: integrated workflow selected cached-only historical climate mode; full regression suite covers assistant deterministic fallback.
