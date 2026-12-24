# Feature availability matrix

This matrix describes the accelerated delivery and its verification state. “Available” does not imply formal milestone approval.

| Feature | Previous status | Current status | Prerequisites | Verification evidence | Remaining limits |
|---|---|---|---|---|---|
| Farm Profile (M02) | Implemented | Available | Local database | Existing M02 unit and Chromium workflow regressions; full-suite log in the current run evidence | One historical intermittent Chromium deletion failure remains documented as a reliability concern |
| Agricultural knowledge (M03) | Implemented | Available | Local catalog | Existing catalog tests and M05/M07 producer integration | Catalog coverage varies by crop; it does not establish local suitability |
| Climate Intelligence (M04) | Implemented | Available | Supported district or explicit custom location; network for live forecast, or offline snapshot | Existing climate tests and M07 producer integration | Historical climate is representative and descriptive; forecast may be unavailable offline |
| Crop Rotation (M05) | Implemented; module approval pending | Available with abstention | Active farm, current climate and knowledge evidence | Existing M05 regression tests and M07 producer integration | No unsupported suitability ranking; preserve abstentions |
| Economics (M06) | Implemented; module approval pending | Available as indicative calculation | Valid profile and explicit economic inputs | Existing M06 tests and full M02–M06 evidence pipeline | User inputs and scenarios are not market data or forecasts |
| Local assistant (M07-B) | Implemented; independent approval pending | Available with deterministic fallback | Current validated evidence; local Ollama/model for generation | Genuine local Qwen2.5 7B run at `docs/evidence/M07/implementation/final_delivery_run_20261218T094701Z/genuine_inference_24_cases.json` | Latest recorded genuine run accepted English, Urdu and Shahmukhi Punjabi (3/3); earlier R2 run accepted 2/3 and remains historical; this does not guarantee future output |
| Planning dashboard (M08) | Placeholder | Implemented, review pending | Active farm and collectively current M02–M06 results | Dashboard tests and full suite in current run evidence | Hides domain results when full cross-module evidence is incomplete or stale |
| PDF farm report (M09) | No export | Implemented, review pending | Playwright runtime dependency, locally installed Chromium, and current validated evidence | PDF signature, content, multilingual generation and integrated browser download tests in current run evidence | RTL direction is set; Urdu/Shahmukhi glyph shaping depends on installed system fonts and has not received native typography review |
| English, Urdu and Shahmukhi Punjabi UI | Implemented unevenly | Available across navigation and new views | None | Translation and RTL UI regressions in current run evidence | Agricultural wording merits native-speaker review |

Run the app using the [demo guide](DEMO_GUIDE.md). Run `python -m pytest -q` for the complete repository regression suite; M10 release verification is recorded under `docs/evidence/M10/final_run_20261218T104140Z/`.

M05 may abstain from a numerical crop ranking when evidence is insufficient. Its optional scenario arithmetic is hypothetical and does not establish agronomic suitability. M06 monetary outcomes are indicative calculations from explicit user inputs and scenario assumptions; they are not market observations, forecasts or guaranteed profit.
