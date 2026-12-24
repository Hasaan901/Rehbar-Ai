# Kisan AI user guide

Kisan AI brings a local farm profile, historical climate, crop evidence, illustrative economics and a grounded assistant together. Results support exploration and planning. They do not establish crop suitability or guarantee yields or prices.

## Start and navigate

From the project directory, activate the environment and run

```bash
cd /Users/hasaanahmed/Desktop/lums-Hack
source .venv/bin/activate
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (`http://127.0.0.1:8501`). You will first see the **Sign in to Kisan AI** screen ([Login gate](../evidence/M02/automated/current/screenshots/d01_login_gate.png)). Each account's farm profiles, active farm selection, and AI assistant conversation history are isolated by authenticated user identity (`owner_id`).

### Account provisioning and authentication

To provision an account from the terminal (recommended when `KISAN_ALLOW_SELF_REGISTRATION=false`):

```bash
python scripts/manage_users.py create-user demo_farmer --display-name "Demo Farmer"
```

When self-registration is enabled (default for local demos), you can also register directly on the **Create account** tab. Passwords require at least 8 characters and are stored using salted `scrypt` hashing. Failed login attempts are throttled (5 attempts → 15-minute lockout). Use **Sign out** in the sidebar to revoke your session token and clear cached session state.

To inspect or assign quarantined legacy (v2) farms after migrating to schema v3:

```bash
python scripts/manage_users.py list-legacy-farms
python scripts/manage_users.py claim-legacy-farms demo_farmer
```

Start the local Ollama service with `qwen2.5:7b` installed for genuine inference. The application can use deterministic fallback without Ollama. Use the sidebar language selector for English, اردو or پنجابی. The navigation is Overview, Farm Profile, Climate Intelligence, Crop Rotation, Farm Economics, AI Farm Assistant, Planning Dashboard and Farm Report. Keep the application local with synthetic data for demonstrations.

## Synthetic walkthrough

1. **Overview** shows local readiness, including database and Ollama status. Check the model indicator. [Overview](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/overview_english.png)
2. **Farm Profile** lets you create a farm, select saved farms, activate one, edit it or confirm deletion. Create a synthetic farm named Demo Farm with district Sheikhupura, 3.5 acres, previous crop Rice, next season Rabi, limited irrigation, loamy soil and seasonal budget 300,000 PKR. Use the district default location. Save and ensure it is active. Validation prompts appear for invalid inputs. After edits, rerun dependent analyses. Delete only disposable synthetic records. [Farm saved](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/farm_saved_english.png)
3. **Climate Intelligence** selects a district and location. Choose the active farm when appropriate, enable offline/cached-data-only mode and select **Load historical data** for the verified district snapshot. The charts show historical precipitation and temperature, with coverage, units and sources. Inspect seasonal and monthly views. Disable offline mode and use **Refresh 7-day forecast** for a separate provider forecast when connected. Custom coordinates require explicit consent for external requests. [Climate](../evidence/POST_DEPLOYMENT_QA/regression/screenshots/climate_overview_english.png)
4. **Crop Rotation** select the intended crop, such as wheat, and evidence-first mode. Run the comparison. Review candidate evidence, missing factors, limitations and sensitivity. The crop knowledge library is an expander on this page, with crop calendars, requirements and source references. Open hypothetical scenario mode only when you can state and acknowledge assumptions. A missing ranking or abstention means evidence is insufficient. A conditional scenario leader depends on assumptions and is not an agronomic recommendation. [Abstention](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/rotation_abstention.png) · [Crop library](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/crop_knowledge_english.png)
5. **Farm Economics** choose the crop and enter cultivated acreage (no greater than total farm area), expected yield, unit, selling price, budget and each cost category. For an illustrative wheat example use 3.5 acres, 35 maund/acre and 3,000 PKR/maund. Per-acre costs in PKR are seed 8,000, fertilizer 20,000, irrigation 12,000, land preparation 7,000, labour 8,000, crop protection 5,000, harvesting 10,000, transportation 5,000, land rent 0 and other 0. Use the synthetic demonstration inputs where available or label your own values and assumptions accurately. Calculate and inspect scenarios, sensitivity and comparison. These values imply cost 262,500 PKR, production 122.5 maund, revenue 367,500 PKR, profit 105,000 PKR, ROI 40%, break-even price about 2,142.86 PKR/maund, break-even yield 25 maund/acre and budget balance 37,500 PKR. Display rounding may differ. These are indicative arithmetic outputs from inputs, not observed prices. Missing costs are unavailable rather than zero. [Economics](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/economics_base_result.png)
6. **AI Farm Assistant** requires current evidence. Select a suggested question or enter your own, then press the ask button. The generated label indicates a validated local model response. The fallback label indicates deterministic evidence-based output, including when the model is unavailable or a question cannot be supported. Check the evidence values and limitations. Some multipart questions receive only one part, and some economic questions fall back. Ask one specific question at a time.
7. **Planning Dashboard** is a read-only view of current evidence, including sources, warnings and missing prerequisites. If farm or inputs changed, reload climate and rerun rotation and economics as prompted. [Dashboard](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/dashboard_current_integrated_evidence.png)
8. **Farm Report** select the language, then **Prepare PDF report** and **Download PDF**. Current validated results are required. The report omits farm names, precise coordinates and internal identifiers. Review the source and limitation text. Urdu and Punjabi use right-to-left shaping; some catalog source text remains English. [Report](../evidence/POST_DEPLOYMENT_QA/functional_review/screenshots/report_download_ready.png)

## Example assistant questions

English

- What is the historical rainfall?
- What is the historical temperature?
- What is the farm acreage?
- Why did crop rotation abstain?
- What is the economic profit?

Urdu

- تاریخی بارش کتنی ہے؟
- تاریخی درجہ حرارت کیا ہے؟
- فارم کا رقبہ کتنا ہے؟
- فصلوں کی گردش نے درجہ بندی کیوں روکی؟
- معاشی منافع کتنا ہے؟

Shahmukhi Punjabi

- پچھلی بارش کنی اے؟
- پچھلا اوسط درجہ حرارت کنا اے؟
- کھیت دا رقبہ کنا اے؟
- فصل دی واری دی درجہ بندی کیوں رکی؟
- معاشی منافع کنا اے؟

Answers depend on available evidence. A generated answer can miss the requested field or part of a question. Compare it with the displayed authoritative values. The language labels do not imply native-speaker validation.

## Troubleshooting and limitations

- **No current evidence** — select the active farm, load the matching climate data, rerun Crop Rotation and Farm Economics after changes.
- **No crop leader** — inspect missing evidence, ties and sensitivity. Do not interpret abstention as unsuitability.
- **Fallback** — check Ollama and `ollama list` for qwen2.5:7b. Check the question and evidence availability. Offline fallback remains available.
- **PDF unavailable** — install local Chromium with `python -m playwright install chromium` and verify current evidence.
- **Forecast unavailable** — check connectivity and consent. Offline historical snapshots remain available for supported district references. Forecasts and historical observations cover different periods.
- **Public access & hardened deployment** — `.streamlit/config.toml` binds to `127.0.0.1:8501` with XSRF protection (`enableXsrfProtection = true`), CORS enabled, upload size capped at 5 MB, and error details hidden. For authenticated external demos, place the loopback server behind Cloudflare Zero Trust Access (`cloudflared tunnel`) and set `KISAN_ALLOW_SELF_REGISTRATION=false`. Do not expose an unauthenticated tunnel.
- **Account lockout** — after 5 failed login attempts, wait 15 minutes or reset via `python scripts/manage_users.py reset-password <username>`.
- **Assistant rate limit** — default limit is 20 requests per 60 seconds per user (`KISAN_ASSISTANT_RATE_LIMIT_REQUESTS`). Use **Reset conversation** on the Assistant page to clear your account's farm conversation history.
- Climate grids do not establish field-level conditions. Economic scenarios are hypothetical. Multilingual outputs and PDFs may contain English source terms.

## Five-minute demonstration

- 0:00–0:30 — Overview, local readiness and language selection.
- 0:30–1:15 — Create or activate Demo Farm with the synthetic inputs above.
- 1:15–2:00 — Load the offline historical snapshot and show coverage and units.
- 2:00–2:45 — Run evidence-first crop comparison and explain abstention.
- 2:45–3:30 — Calculate synthetic economics and explain profit and budget balance.
- 3:30–4:15 — Ask a single climate question, identify generated or fallback output and switch language.
- 4:15–5:00 — Show current dashboard evidence and prepare and download the PDF.
