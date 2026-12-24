# M09-R1 independent review

Recommendation — REJECT, 88/100 pending closure of stale download and localized message coverage. Baseline HEAD a2b8c237d80ef26ab37537a46046a5ede141a490 with uncommitted M09 changes reviewed directly.

Focused execution — 14 passed in 1.97s, see independent_tests.log. Command was KISAN_REVIEW_NO_LIVE_WEATHER=1 .venv/bin/pytest -q tests/test_farm_report.py tests/test_translation_completeness.py.

| Criterion | Result |
|---|---|
| Body labels, English and two RTL languages | PASS for tested labels, tests/test_farm_report.py:50-68 |
| Font licensing and missing font | PASS, assets/fonts/OFL.txt:1-3 and services/farm_report.py:199-209 |
| Font shaping/direction | PASS for browser font check, joined width and viewport horizontal bounds at tests/test_farm_report.py:82-108. These checks do not establish every glyph or PDF page clipping. |
| Privacy and escaping | PASS for existing projection tests; HTML escaping at services/farm_report.py:231-242 |
| Freshness | FAIL for cached download. views/report.py:26-41 rebuilds only on prepare, then retains PDF in session and offers it on subsequent renders without checking current evidence. A farm/dependency change can leave the old download available. |
| Localized body messages | PARTIAL. services/farm_report.py:13-36 returns unrecognized evidence strings unchanged; generated Urdu preview contains English 'catalog identity' and status codes. Check translations for warnings, limitations, analysis mode and nested values before claiming all labels localized. |
| PDF visual inspection | Generated samples exist under R1; browser layout test checks viewport bounds, not printed page bounds. Inspect both pages in each language. |

Deductions reflect stale download risk and incomplete localization/render verification. No native-speaker validation was performed. No production or test changes made by reviewer.
