# Kisan AI synthetic demonstration guide

This five-minute walkthrough uses only synthetic farm inputs. It does not use private farmer data, claim crop suitability, or treat indicative economics as a forecast. Offline climate mode reads the verified local district snapshots and does not require an external weather service.

## Install and start

Install Python 3.13 on macOS or a compatible Python version, then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
```

Install the development/test packages only when running tests:

```bash
python -m pip install -r requirements-dev.txt
```

For a clean disposable demo database, launch the application with this single command:

```bash
KISAN_DATABASE_PATH=./demo-kisan.sqlite3 python -m streamlit run app.py
```

Open the local address printed by Streamlit (normally `http://localhost:8501`). To verify PDF export after installation, create a current report and use its Download PDF button. Chromium can be installed or repaired with `python -m playwright install chromium`.

## Five-minute demonstration

1. **Farm (30 seconds):** open Farm Profile and create `Synthetic Demo Farm` in Sheikhupura: 2.5 acres, previous crop rice, next season Rabi, limited irrigation, loamy soil, and PKR 300,000 seasonal budget.
2. **Climate (40 seconds):** open Climate Intelligence, enable **Offline / cached-data-only mode**, then load historical data. Show the snapshot source and its limits. The optional live forecast may be unavailable offline; do not imply it is a locally observed forecast.
3. **Rotation (45 seconds):** compare crops. Preserve the displayed abstention when ranking is unavailable. Explain that the knowledge catalog has insufficient local agronomic support for a validated suitability score. Any opt-in scenario arithmetic uses hypothetical synthetic preferences only.
4. **Economics (45 seconds):** enter explicit yield, price and cost assumptions and calculate. Describe results as indicative arithmetic from those inputs, not market data or forecast profit. Review coverage and limitations.
5. **Assistant (60 seconds):** open AI Farm Assistant and submit a short question about the current evidence. Genuine generation requires the local Ollama service and `qwen2.5:7b`; it is initiated only by the user pressing the ask button. Show returned evidence references. If generation is unavailable or validation rejects a response, show the deterministic localized fallback without changing safeguards.
6. **Dashboard and report (60 seconds):** show the current evidence dashboard and its freshness/coverage. Prepare the Farm Report and download the actual PDF. The report is based on validated local evidence and excludes private farmer identity and exact private coordinates.
7. **Languages (20 seconds):** switch to Urdu and Shahmukhi Punjabi and point out right-to-left layout. The PDF sets RTL direction, while glyph shaping depends on host fonts and may vary.

## Model setup and fallback

Install and start Ollama locally using the official Ollama installer, then run:

```bash
ollama pull qwen2.5:7b
ollama serve
```

If the service is already running as a desktop app, do not start a second server. Confirm readiness with `ollama list`. No cloud inference or paid API is used. Without Ollama, complete the farm, offline climate, rotation, economics, dashboard and PDF steps; the assistant uses a deterministic fallback. A prior genuine local evaluation recorded 3/3 accepted outputs across English, Urdu and Shahmukhi Punjabi in one run. An earlier run recorded 2/3 and remains preserved as historical evidence; neither result guarantees future model output. The remaining 21 cases in the 24-case evaluator were mocks or controlled adversarial checks, not genuine model calls.

## Backup offline demonstration

If Ollama or network access is unavailable, use a fresh synthetic database, keep Climate Intelligence in offline/cached-data-only mode, and complete farm setup, climate snapshot load, M05 comparison, M06 calculation, dashboard, and PDF. On the assistant page, demonstrate that the localized deterministic fallback is available when generation is unavailable. Do not attempt live forecast refresh. The local verified historical snapshot is sufficient for the supported workflow.

## Verification records and limitations

The successful integrated browser workflow, PDF download, screenshots and full test logs are recorded in the run-specific M10 evidence directory. Earlier failed manual demonstration records remain preserved in their original M07 evidence folders. A browser workflow test verifies navigation and integrated evidence freshness; the assistant's genuine local inference is a separate synthetic evaluation.

M05 is evidence-first and can abstain; no unsupported crop ranking should be presented. Its hypothetical scenario values are not agronomic evidence. M06 results are indicative, based on user-entered values and explicit assumptions. Climate snapshots are representative, descriptive district references, not measurements for every field. Urdu and Shahmukhi Punjabi PDF text direction is set RTL, but shaping quality depends on installed fonts. Local language and agricultural wording needs native-speaker and farmer review.
