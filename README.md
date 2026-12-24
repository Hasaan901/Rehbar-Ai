# Rehbar Ai (رہبر)

Rehbar Ai is a local-first, climate-informed agricultural decision-support prototype for Punjab, Pakistan. M01 supplies the foundation and M02 adds farm profiles in local SQLite. M03 adds an offline, evidence-traceable catalog for six crops and English, Urdu and Punjabi Shahmukhi interface localization. M04 adds descriptive NASA POWER historical climate analysis, Open-Meteo forecasts, and offline district snapshots. M05 adds an evidence-first crop rotation comparison and an explicitly hypothetical arithmetic demonstration; no sourced crop suitability score or agricultural recommendation is produced.

## Requirements

- Tested environment: macOS 26.5.2, Apple M4, ARM64, Python 3.13.9.
- Python 3.11/3.12 were the initial preferred versions, but were not available in the implementation environment. Python 3.13.9 was the native ARM64 version used for setup and verification.
- Compatibility with untested Python versions is not guaranteed.
- 8 GB RAM minimum; 16 GB recommended for the selected 7B model.
- At least 15 GB free before installing dependencies and model weights.
- Ollama is optional for app startup, required for local model inference.
- No Docker, CUDA, cloud API, or paid service is used.

## Setup (macOS)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python scripts/check_environment.py
```

If `python3` is not the intended native Python, select it explicitly (for example `python3.13 -m venv .venv`). Configuration uses process environment variables; `.env.example` is a reference file and is not auto-loaded. Set overrides using `export OLLAMA_MODEL=...` before launch.

## Ollama and model

Install Ollama from [ollama.com/download](https://ollama.com/download), open/start the local service, then run:

```bash
ollama pull qwen2.5:7b
python scripts/benchmark_model.py
```

The app continues to work when Ollama is not installed or running. No cloud fallback exists. Opening the assistant page only checks local Ollama availability; generation occurs only after the user submits a question. If Ollama is unavailable or a response fails grounding, privacy, language or citation validation, the assistant shows a deterministic localized fallback. The fallback is the dependable offline path.

## Run and verify

```bash
python -m pytest -q
python -m streamlit run app.py
```

The single application startup command is `python -m streamlit run app.py` (after activating the virtual environment). Streamlit defaults to http://localhost:8501. PDF export requires the Playwright Python package and the local Chromium browser installed above; it uses no remote PDF service. The sidebar switches between the Overview, Farm Profile, Climate, Crop Rotation, Economics, AI Farm Assistant, Planning Dashboard and Farm Evidence Report pages in English, Urdu or Punjabi Shahmukhi. Farm Profile manages local farm records. Climate Intelligence shows historical climate exposure and an independently cached seven-day forecast; it supports explicit offline mode using verified district snapshots. Crop Rotation presents source-backed crop facts and preserves abstentions where ranking is unsupported. Economics shows indicative calculations and scenarios with their assumptions. The assistant provides bounded evidence explanations with a deterministic fallback. The read-only dashboard and downloadable PDF report use current validated evidence and show missing or stale prerequisites rather than presenting stale results as current. The Overview reports local readiness and available project capabilities.

For a reproducible synthetic demonstration, follow [the local demo guide](docs/DEMO_GUIDE.md). It uses no private farmer data and works with offline climate snapshots. To verify the implementation, run the complete test suite with `python -m pytest -q`; run-specific logs and screenshots are retained under `docs/evidence/`.

## Climate data (M04)

See [Climate data and methods](docs/CLIMATE_DATA.md). Historical data are NASA POWER point-grid daily values for 2006–2025; pilot district references are representative city/district points, not district-wide conditions. Open-Meteo forecast dates use Asia/Karachi and remain separate from NASA Local Solar Time. Historical exposure is descriptive and does not establish crop suitability. The review workflow and actual M04 status are in [Development status](docs/DEVELOPMENT_STATUS.md) and [M04 report](docs/reports/M04_IMPLEMENTATION.md).

## Crop Rotation (M05)

See [rotation engine](docs/ROTATION_ENGINE.md) and [scenario assumptions](docs/SCENARIO_ASSUMPTIONS.md). Evidence-first mode does not score crop suitability. Hypothetical values are synthetic preferences for arithmetic demonstration only.

## Research reproducibility

Research artifacts and the research-ready JSON climate interface are documented in [research/README.md](research/README.md). M04 research artifacts remain separate from M05 scenario outputs; no crop suitability study or completed recommendation experiment is claimed.

## Agricultural knowledge (M03)

The offline catalog is `data/knowledge/crops.json`; registered sources are in `data/knowledge/sources.json`, and descriptive rotation considerations are in `data/knowledge/rotation_rules.json`. Load it through `services.knowledge_base.load_knowledge_base()`. Stable candidate crop IDs are defined once in `models/crop_identity.py` and shared with the M02 farm profile options; fallow, other and unknown remain context-only values. No database migration was needed.

Each agronomic claim has an evidence status and registered sources. Missing knowledge remains null/unavailable. The few FAO water values are global rough total crop-water ranges, not rainfall or local irrigation requirements. Current evidence is not sufficient for reliable six-crop climate-fit scoring; see [catalog evidence](docs/AGRICULTURAL_KNOWLEDGE.md) and [future-module readiness](docs/KNOWLEDGE_READINESS.md). The Crop Knowledge Library presents the same limits and does not rank crops.

Punjabi text is curated in Shahmukhi in `ui/translations_pa.py`, separate from Urdu. Stable IDs are translated for display only. Add future interface strings to all three language dictionaries with matching format placeholders; tests verify coverage. Localized agricultural copy needs native-speaker/farmer review before claiming professional validation ([glossary](docs/PUNJABI_GLOSSARY.md)).

## Farm profiles (M02)

Open **Farm Profile** and choose **Create new farm**. Enter a farm label, one of the pilot districts, acreage in acres, previous crop, upcoming season, irrigation access, soil texture and the total seasonal budget for the complete farm in whole PKR. Soil-test pH and custom decimal-degree coordinates are optional. If custom coordinates are used, both values are required and must fall within the approximate Punjab envelope described in [Architecture](docs/ARCHITECTURE.md). District-level mode stores no invented coordinates. The envelope does not verify district membership.

Unknown soil, crop and irrigation information is retained as unknown; the application does not infer it. Zero PKR is a valid budget. The optional per-acre figure is arithmetic on the entered total and acreage, not a crop-cost or profitability estimate. Saving, editing and deleting require explicit button actions; deletion asks for confirmation. The first saved farm becomes active. Later farms do not silently replace it. Active selection is persistent and deleting the active farm clears it without selecting another.

Profiles are stored on this device in the SQLite file at `KISAN_DATABASE_PATH` or `data/runtime/kisan_ai.sqlite3`. The app uses schema version 2. A supported v1 database migrates transactionally on initialization, preserving metadata and unrelated tables. Future schema versions are rejected without being overwritten. No cloud sync, authentication or encryption is provided. Keep the runtime database private and back it up using a trusted local backup process.

## Layout

- `config.py`: project settings and paths.
- `ui/`, `views/`, `assets/`: shared shell, translations, styling and page content.
- `services/assistant.py`: local Ollama REST client; `services/knowledge_base.py`: offline catalog loader/validator; `services/rotation_service.py`: local M05 orchestration.
- `data/knowledge/`: source registry, crop catalog and rotation notes.
- `models/farm_profile.py`: framework-independent farm-profile validation and value types.
- `storage/database.py`, `storage/farm_repository.py`: schema v2, safe migration, profile lifecycle and active-farm context.
- `views/farm_profile.py`: bilingual profile management UI; `views/rotation.py`: three-language M05 comparison UI; `engine/rotation.py`: deterministic comparison engine.
- `scripts/`: environment diagnostics and genuine local-model benchmark.
- `docs/`: architecture, module status, evidence and implementation report.

## Current limitations

M02 stores local farm information; M03 does not ingest climate data, provide recommendations, compute crop economics, or implement the full assistant. Coordinates use an approximate bounding rectangle, not verified district polygons. Catalog evidence gaps block reliable climate-fit scoring pending agronomic review and locally applicable thresholds. Punjabi strings require native-speaker review. The benchmark uses a synthetic prompt and is a preliminary performance/number-preservation observation, not a guarantee. Runtime data and model weights remain local and are excluded from Git.

## Troubleshooting

- **Ollama unavailable:** open the Ollama app or start `ollama serve`; the UI remains usable without it.
- **Model unavailable:** check disk space, then run `ollama pull qwen2.5:7b`.
- **Port 8501 busy:** run `python -m streamlit run app.py --server.port 8502`.
- **Python package install fails:** use an ARM64 Python build and recreate `.venv` with that interpreter.
- **Database cannot initialize:** verify that the configured `KISAN_DATA_DIR`/`KISAN_DATABASE_PATH` parent is writable.

## Tests

Run `.venv/bin/python -m pytest -q`, `.venv/bin/python -m pip check`, and `.venv/bin/python -m compileall app.py config.py models services storage ui views tests`. Farm tests use isolated temporary SQLite databases.

### M05 scientific boundary

M05 is a local evidence-first comparison prototype with optional explicitly acknowledged hypothetical scoring. It is not a validated crop suitability model. It may abstain from ranking when the evidence does not support one. Hypothetical scenario arithmetic uses synthetic preferences and is not an agricultural recommendation or validated suitability estimate. See `docs/ROTATION_ENGINE.md`, `docs/SCENARIO_ASSUMPTIONS.md` and `docs/AUTOMATED_TESTING.md` for the current contract and verification limits.
