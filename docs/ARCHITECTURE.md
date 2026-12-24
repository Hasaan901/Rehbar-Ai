# Architecture

## Module boundaries

- `app.py` composes the Streamlit shell and routes page state.
- `config.py` is the source of application settings and runtime paths.
- `ui/` owns shared layout, three-language translations and reusable presentation pieces. Language IDs are canonicalized separately from the visible label.
- `views/` contains page-level rendering. Overview, Farm Profile, Climate Intelligence and evidence-first Crop Rotation are functional; the Crop Knowledge Library remains available within Crop Rotation.
- `services/` wraps outside/local services. The assistant service talks only to the local Ollama REST API.
- `models/assistant_evidence.py` and `services/assistant_evidence.py` define M07-A-R5's read-only, versioned evidence boundary. It validates cross-module M02–M06 dependencies as one current chain, binds climate location/reporting and catalog/rotation/economic dependencies, recomputes scenario availability and ranking evidence, stores invalidation digests and validated dataset checksums locally, and serializes immutable context through closed data/provenance/top-level schemas without invoking generation.
- `engine/` is reserved for deterministic crop-rotation and scoring logic in later modules.
- `models/farm_profile.py` defines Streamlit-independent profile input types, enumerated values and validation.
- `models/crop_identity.py` is the single source of recommendation crop IDs; M02 context options are separate. `services/knowledge_base.py` loads and validates the local catalog without Streamlit.
- `data/knowledge/crops.json`, `sources.json` and `rotation_rules.json` are versioned offline data; every claim has an evidence status and source IDs. Unknown numerical evidence stays null.
- `storage/database.py` owns schema initialization, schema-version checks and the v1-to-v2 migration. `storage/farm_repository.py` owns parameterized profile CRUD and the reusable active-farm context.
- `views/farm_profile.py` renders the bilingual profile workflow; it does not execute agricultural rules or call Ollama.
- `data/cache/` is for regenerable caches; `data/runtime/` is for local databases and runtime state.

## Planned data flow

Later modules can call `get_active_farm_context()` from `storage.farm_repository` to retrieve a typed active profile. They should not inspect Streamlit session state or query SQLite directly. Climate and crop reference data can later be passed to deterministic recommendation logic. No future recommendation calculations are part of M02.

## Storage and local execution

SQLite is the local structured store; standard-library `sqlite3` is used with explicitly closed, short-lived connections and foreign-key enforcement. Schema v2 adds `farm_profiles` plus a singleton `app_settings` row that references the active farm with `ON DELETE SET NULL`. The profile table stores UUID identity, UTC timestamps, stable district/crop/season/irrigation/soil identifiers, decimal values and whole PKR budget. CHECK constraints reinforce validation. Translated labels are presentation-only.

Fresh databases are created directly at schema v2. Initialization migrates a supported v1 metadata database inside `BEGIN IMMEDIATE`; schema creation and the version update commit together. Metadata and unrelated tables are retained. A failed transaction rolls back. Unsupported versions and malformed schemas fail explicitly, and future schema versions are never rewritten or downgraded. Repeated v2 initialization verifies required tables, columns and the active-farm foreign key. Runtime paths derive from the project location and optional environment overrides. The Streamlit app runs locally. Ollama is optional and accessed on `127.0.0.1:11434`; farm-profile operations do not call it or any remote service.

Custom farm coordinates are bounded by the approximate Punjab extent 27.4–34.1° N, 69.8–75.3° E. The envelope rounds outward the reported decimal-coordinate extent in Khan et al., *Pakistan Geographical Review* 76(2), 2021 ([University of the Punjab PDF](https://pu.edu.pk/images/journal/geography/pdf/7_V76_No2_2021.pdf#page=3)), which gives 27.42–34.02° N and 69.81–75.23° E. This is a broad rectangle for rejecting clearly out-of-region input, not a province polygon and not a test of whether coordinates lie inside the selected district. Farmers are warned to check district-coordinate consistency. District-default mode stores no coordinates because verified district reference points are not part of M02.

## Planned integrations

The catalog offers partial seasonal windows and selected descriptive FAO/temperature reference data only. It does not provide enough locally applicable evidence for reliable climate-fit scoring; M05 exposes missing factors and abstains from unsupported scoring. Water values describe global total crop-water need, never rainfall or field irrigation need. Punjabi uses Shahmukhi with the existing local Nastaliq-capable fonts; no font CDN or runtime translation API is used. Future farmer-facing translation keys must exist in English, Urdu and Punjabi with identical placeholders.

## M04 Climate Intelligence

The Climate page uses a pure daily-data pipeline in services/climate_provider.py, services/climate_analytics.py and services/climate.py. NASA POWER historical records are normalized into JSON values with per-field quality flags and saved under a coordinate/request/schema-derived cache key. Public district snapshots are immutable review inputs; private runtime cache paths are ignored and excluded from review archives. Open-Meteo daily forecast cache and validity dates are separate from NASA historical records.

SQLite remains schema v2. Active farm resolution calls the existing repository contract. Farm identifiers and unrelated farm fields are not sent to weather providers; an explicit UI action sends coordinates only. Reference points are documented in data/climate/district_locations.json and are not district centroids. Offline analysis verifies SHA-256 before reading curated snapshots and does not silently substitute a custom coordinate.

The service returns location, provenance, data quality, annual/monthly/seasonal summaries and a machine-readable research export without relying on rendered UI values. Prototype Rabi/Kharif windows are marked assumptions. No crop score, suitability percentage, ranking, recommendation or M05 behavior is implemented. See docs/CLIMATE_DATA.md for units, policy and limitations.


## M05 Crop Rotation

The local `services/rotation_service.py` reads the active farm through the repository context contract, validates and freezes a snapshot, and resolves matching offline climate data using M04. The pure `engine/rotation.py` consumes catalog facts only descriptively in evidence-first mode. An explicitly activated synthetic scenario may demonstrate a common-factor weighted index after acknowledgement, essential-factor checks and minimum coverage. Result fingerprints, source/assumption IDs, coverage and abstention codes support M06/M07 integration; research exports remove farm identifiers and custom coordinates. No database schema change, provider request or LLM call is part of M05.

## M06 Economic Intelligence

The approved `engine/economics.py` performs deterministic Decimal calculations. `engine/economic_scenarios.py` applies explicitly acknowledged adjustments and one-factor sensitivity through that engine. `services/economics_service.py` owns farm-context validation, crop-comparison eligibility, dependency fingerprints, warnings and privacy-reduced exports. `views/economics.py` is an English/Urdu/Shahmukhi Punjabi interface; it does not query SQLite directly or call external services. Missing economic data stays unavailable. Economic profit remains independent from M05 agronomic scoring and does not change M05's profitability factor. There is no M07 inference or Ollama call.

## M05-R1 boundaries

The local deterministic engine owns comparison arithmetic and location/sufficiency guards. The rotation service loads matching offline climate context and projects a nested privacy-reduced export. The UI handles explicit scenario acknowledgement, localized evidence, dependency invalidation and next actions. No Ollama or provider call is needed for rotation comparison. The overview readiness check is separate from the comparison path. M06 and subsequent modules remain outside this implementation.
