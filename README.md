<div align="center">

# 🌿 Rehbar Ai (رہبر)

**Offline-first, climate-informed agricultural decision support — built on regional packs to scale worldwide.**

[![Live App](https://img.shields.io/badge/Live%20App-rehbar--ai.streamlit.app-FF4B4B?logo=streamlit&logoColor=white)](https://rehbar-ai.streamlit.app)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/Storage-Local%20SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Ollama](https://img.shields.io/badge/Local%20AI-Ollama%20%7C%20qwen2.5%3A7b-1B5E3C)](https://ollama.com/)
[![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20%D8%A7%D8%B1%D8%AF%D9%88%20%7C%20%D9%BE%D9%86%D8%AC%D8%A7%D8%A8%DB%8C-2F7A53)](#-key-features)
[![Zero Cloud APIs](https://img.shields.io/badge/Cloud%20APIs-None%20Required-success)](#-offline-first-architecture)

[🌐 **Live Demo**](https://rehbar-ai.streamlit.app) · [Project Proposal](docs/reports/Project%20Proposal.pdf) · [Pitch Deck](docs/reports/Rehbar_Presentation.pptx) · [QA Report](docs/reports/REHBAR_QA_REPORT.md) · [Demo Guide](docs/DEMO_GUIDE.md) · [Architecture](docs/ARCHITECTURE.md)

</div>

---

## Why Rehbar Ai?

Most smallholder farmers plan an entire season on word of mouth, rough guesses about heat and rain, and advice that never shows actual costs for their own plot size and budget.

**Rehbar Ai** puts a farmer's own land profile, **20 years of local climate history**, source-backed crop facts, transparent break-even math, and spoken Q&A in one tool — running **locally on-device with zero paid cloud APIs** and working in **English, Urdu, and Punjabi (Shahmukhi)**.

---

## 🌍 Built to Scale Globally — Region Packs

Instead of hardcoding one country, Rehbar Ai separates its shared engine from local configuration in [`data/regions.yaml`](data/regions.yaml) and [`services/global_units.py`](services/global_units.py). Adding a new region means swapping in a config pack — no rewrite of the core app.

| Region Pack | Status | Currency | Land Unit | Yield Unit | Languages |
|---|---|---|---|---|---|
| **Punjab, Pakistan** *(Sheikhupura, Faisalabad, Bahawalpur)* | `LIVE PILOT` | `PKR` | Acres | Maund (~40 kg) | English · اردو · پنجابی |
| **Northern India** | `Adapter-ready` | `INR` | Acres | kg | English *(pack ready for local data)* |
| **Kenya / East Africa** | `Adapter-ready` | `KES` | Hectares | kg | English *(pack ready for local data)* |
| **Global Custom Farm** | `Adapter-ready` | `USD` | Hectares | Metric ton | English |

- **Global Weather Coverage:** NASA POWER historical climate (2006–2025) and Open-Meteo 7-day forecasts work for any coordinate worldwide.
- **Built-in Unit & Currency Helpers:** 7 currencies (`PKR`, `USD`, `EUR`, `INR`, `BDT`, `KES`, `NGN`), 4 land units (`acres`, `hectares`, `kanals`, `bighas`), and 4 yield units (`maund`, `kg`, `ton`, `bushel`).

> *Note:* Currency conversions are clearly labeled indicative reference rates (not live FX). Verified offline climate snapshots currently ship for the 3 Punjab pilot districts.

---

## ✨ Key Features

| Module | What It Does |
|---|---|
| **Farm Profile** | Stores land size, district, previous crop, upcoming season, irrigation access, soil texture, optional pH/coordinates, and budget in local SQLite (schema v2). |
| **Climate Intelligence** | 2006–2025 historical climate exposure (NASA POWER), 7-day forecast (Open-Meteo, `Asia/Karachi`), and verified offline district snapshots. |
| **Crop Rotation** | Evidence-first catalog for 6 core crops (`wheat`, `chickpea`, `mustard`, `rice`, `maize`, `mung_bean`) with transparent abstentions where local thresholds aren't verified. |
| **Season Planner** | Multi-crop side-by-side comparison with illustrative cost presets, break-even arithmetic, and indicative unit/currency conversion. |
| **Economics Engine** | Clear input cost, revenue, and break-even scenarios with every assumption visible. |
| **AI Farm Assistant** | Grounded Q&A via local Ollama (`qwen2.5:7b`) with citation/privacy/language validation and a **deterministic offline fallback** when Ollama isn't running. |
| **Call Rehbar Ai** | Guided voice-first session in EN/UR/PA with built-in browser speech playback (Web Speech API, zero API cost). |
| **Govt Portal** | Two-way portal connecting farmers with partner agriculture offices for seasonal advisories and support requests. |
| **Planning Dashboard & PDF Report** | Read-only summary dashboard and downloadable A4 PDF evidence report in English, Urdu, or Punjabi (Shahmukhi). |

---

## 🏗 Offline-First Architecture

```mermaid
flowchart LR
    A[Farm Profile<br/>SQLite v2] --> D[Shared Core Engine]
    B[Global Climate<br/>NASA POWER + Open-Meteo] --> D
    C[Region Pack<br/>regions.yaml + 6-Crop Catalog] --> D
    D --> E[Season Planner<br/>& Economics]
    D --> F[Crop Rotation<br/>Evidence-First]
    D --> G[Local AI Assistant<br/>Ollama qwen2.5:7b + Fallback]
    E & F & G --> H[Streamlit UI<br/>EN · اردو · پنجابی]
    H --> I[Call Rehbar Ai<br/>Browser Speech]
    H --> J[Read-Only PDF<br/>Evidence Report]
    H --> K[Two-Way<br/>Govt Portal]
```

No Docker, CUDA, paid API keys, or cloud database required. Opening the assistant never silently calls an external server; if Ollama is unavailable or validation fails, Rehbar Ai cleanly falls back to deterministic localized responses.

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.13** (tested on macOS 26.5.2, Apple M4, ARM64)
- **8 GB RAM** minimum (16 GB recommended for local 7B inference)
- **~15 GB free disk** if installing local model weights
- **Ollama** *(optional — app works without it via deterministic fallback)*

### 2. Install & Run

```bash
git clone https://github.com/Hasaan901/Rehbar-Ai.git
cd Rehbar-Ai

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium   # required only for PDF export

python scripts/check_environment.py
python -m streamlit run app.py
```

Open **https://rehbar-ai.streamlit.app** in your browser for the live hosted app (or run locally on port `8501`; if busy, pass `--server.port 8502`).

### 3. Optional — Enable Local AI Model

```bash
ollama pull qwen2.5:7b
python scripts/benchmark_model.py
```

### 4. Run Tests

```bash
.venv/bin/python -m pytest -q --ignore=tests/e2e
.venv/bin/python -m compileall app.py config.py models services storage ui views tests
```

---

## 📁 Project Layout

```text
Rehbar-Ai/
├── app.py                  # Streamlit entrypoint & sidebar navigation
├── config.py               # App name, paths, and env-var settings
├── data/
│   ├── regions.yaml        # Config-driven regional packs
│   ├── knowledge/          # 6-crop catalog, sources, and rotation rules
│   └── climate/            # Verified offline pilot district snapshots
├── models/                 # Domain value types & validation
├── storage/                # SQLite schema v2, migrations & repositories
├── engine/                 # Deterministic rotation & economics engines
├── services/               # Climate, Season Planner, AI, Call Agent, Govt Bridge
├── ui/                     # Shared shell & EN / UR / PA localization
├── views/                  # Streamlit pages (Profile, Climate, Planner, Call, Portal...)
├── scripts/                # Environment diagnostics, benchmarks & alert worker
├── tests/                  # Unit, integration & E2E suites
└── docs/                   # Architecture, reports, presentation & QA evidence
```

---

## 📊 Verification & Honest Boundaries

Latest QA verification ([`REHBAR_QA_REPORT.md`](docs/reports/REHBAR_QA_REPORT.md)):
- **`compileall`:** Exit `0` across all Python modules.
- **Unit & integration suite:** **678 passed, 5 failed** (683 executed; 3 PDF tests require Playwright Chromium binary, 2 climate tests differ on populated cache label vs. offline snapshot label).

**What Rehbar Ai does NOT claim yet:**
- **No live telephony bridge yet:** Connecting *Call Rehbar Ai* to real keypad mobile phones requires a telecom/IVR provider number.
- **No bundled offline UR/PA ASR weights:** Local Whisper weights and native-speaker recorded prompts are not included in this repo.
- **No invented suitability scores:** Crop Rotation intentionally abstains from ranking where district-level soil/water evidence is missing.
- **Pilot-stage datasets:** Verified offline climate snapshots cover 3 Punjab districts; international packs are adapter-ready awaiting local verified data and partner onboarding.

---

## 📚 Key Documentation

| Document | Link |
|---|---|
| 1-Page Project Proposal | [`docs/reports/Project Proposal.pdf`](docs/reports/Project%20Proposal.pdf) |
| Pitch Presentation (22 slides) | [`docs/reports/Rehbar_Presentation.pptx`](docs/reports/Rehbar_Presentation.pptx) |
| QA & Fix Verification Report | [`docs/reports/REHBAR_QA_REPORT.md`](docs/reports/REHBAR_QA_REPORT.md) |
| Reproducible Demo Guide | [`docs/DEMO_GUIDE.md`](docs/DEMO_GUIDE.md) |
| System Architecture | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) |
| Climate Data & Methods | [`docs/CLIMATE_DATA.md`](docs/CLIMATE_DATA.md) |
| Rotation Engine Contract | [`docs/ROTATION_ENGINE.md`](docs/ROTATION_ENGINE.md) |
| Agricultural Knowledge Gaps | [`docs/AGRICULTURAL_KNOWLEDGE.md`](docs/AGRICULTURAL_KNOWLEDGE.md) |
| Punjabi Glossary | [`docs/PUNJABI_GLOSSARY.md`](docs/PUNJABI_GLOSSARY.md) |

---

<div align="center">
<sub>Built with care for smallholder farmers — private, local-first, and honest about what the evidence supports.</sub>
</div>
