# M09-R1 multilingual PDF correction

Formal architectural approval — M09-R1, 92/100. See [release approval](RELEASE_APPROVAL_V1.md) and [independent review](../evidence/M09/R1/final_independent_rereview.md). Earlier handoff statuses below are historical.

Status — independent reviewer recommends APPROVE at 92/100. Architectural approval remains pending.

The PDF now uses the application translation catalog for body labels, headings, known status values and warning descriptions. Source identifiers and supplied text are retained. Unknown source text is not machine translated. Numeric values, units, provenance, warnings and limitations remain in the report.

Urdu and Shahmukhi exports embed the bundled Noto Nastaliq Urdu font using Chromium. The font and SIL OFL 1.1 license are in `assets/fonts/`. Missing or invalid fonts produce an explicit report error. The PDF page uses RTL layout and bidirectional isolation for mixed text. The report view rebuilds current evidence before offering a cached download and removes it when dependencies change or evidence becomes unavailable.

Regression tests cover localized body labels, values, font loading, direction, shaping, layout bounds, missing fonts, stale downloads and actual browser downloads in three languages. PDFs and page renders are in `docs/evidence/M09/R1/final_render/`. The rendered samples were inspected visually. Chromium layout checks and sample inspection do not establish every glyph or page combination. No native speaker validation was performed.

The initial independent reviews and failed test runs remain under `docs/evidence/M09/R1/` and `docs/evidence/M10/final_closure_run/`. The final independent recommendation is in `docs/evidence/M09/R1/final_independent_rereview.md`.
