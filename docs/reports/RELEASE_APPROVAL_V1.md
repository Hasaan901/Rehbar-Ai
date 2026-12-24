# Kisan AI hackathon release approval

## Decision

**GO FOR HACKATHON DEMONSTRATION**. The project is in **FEATURE FREEZE**.

The final architectural authorization approves release candidate `2d1a961dcddba51c697603308159ba3894727021` at **92/100** overall. The release tag `v1.0.0-hackathon` identifies that exact commit. The documentation closure commit records this decision without changing the approved source.

| Milestone | Formal decision | Review reference |
|---|---|---|
| M01 | APPROVED 96/100 | `docs/reports/M01_IMPLEMENTATION.md` |
| M02 | APPROVED 96/100 | `docs/reports/M02_IMPLEMENTATION.md` |
| M03 | APPROVED 93/100 | `docs/reports/M03_IMPLEMENTATION.md` |
| M04 | APPROVED 97/100 | `docs/reports/M04_IMPLEMENTATION.md` |
| M05 | APPROVED 93/100 | `docs/evidence/M05/final_review_run/independent_review.md` |
| M06-R4 | APPROVED 92/100 | `docs/evidence/M06/final_review_run/independent_review.md` |
| M07-A | APPROVED 94/100 | `docs/reports/M07_A_APPROVAL.md` |
| M07-B | APPROVED 92/100 | `docs/DEVELOPMENT_STATUS.md` |
| M08 | APPROVED 92/100 | `docs/DEVELOPMENT_STATUS.md` |
| M09-R1 | APPROVED 92/100 | `docs/evidence/M09/R1/final_independent_rereview.md` |
| M10 | APPROVED 90/100 | `docs/reports/M10_FINAL_CLOSURE.md` |

The architectural decision resolves the pending recommendations in the earlier reports. The independent review reports, initial failures and successful reruns remain in the repository. The final full regression recorded 498 passes and zero failures after an initial run with four failures. See `docs/evidence/M10/final_closure_run/full_regression.log` and `docs/evidence/M10/final_closure_retry/full_regression.log`.

## Startup

From the project root, with the documented environment installed and activated, run

```sh
source .venv/bin/activate
python -m streamlit run app.py
```

The application normally opens at http://localhost:8501. Installation instructions, including `python -m playwright install chromium`, are in `README.md`.

## Pre-demonstration checklist

- Activate the project environment and start Streamlit using the command above.
- Confirm local Chromium is installed for PDF export and the bundled font is present.
- Select a synthetic farm and load the verified offline historical climate snapshot.
- Run rotation comparison and show abstention when evidence is insufficient.
- Enter or load clearly labeled indicative economic assumptions and calculate scenarios.
- Open the planning dashboard and prepare a PDF in each demonstration language.
- Check local Ollama and Qwen2.5 availability if demonstrating inference. Keep deterministic fallback available.

## Known limitations

The application is a hackathon decision-support prototype. Regional climate exposure does not establish field conditions. Rotation can abstain, and economic scenarios use assumptions rather than observed future market facts. Local Qwen responses can omit parts of multipart questions. The recorded three genuine responses do not establish reliability.

Urdu and Shahmukhi PDFs use a bundled OFL-licensed font. Sample pages were visually inspected, but native-speaker validation and exhaustive glyph coverage remain unverified. Unknown source text and identifiers retain their original form. The M02 Chromium deletion test has shown intermittent failures. Privacy controls reduce exposure and do not establish universal anonymity. A clean-machine installation was not repeated during final verification.
