# Kisan AI final release closure

Formal architectural approval — M10, 90/100. Release candidate `2d1a961dcddba51c697603308159ba3894727021` is approved for the hackathon demonstration. See [release approval](RELEASE_APPROVAL_V1.md). The earlier recommendation below is retained as history.

## Decision requested

**GO recommendation for the hackathon demonstration, subject to final architectural approval.** Overall readiness score 92/100. This report does not authorize release. M10 remains conditionally approved pending the architectural decision.

The baseline was `a2b8c237d80ef26ab37537a46046a5ede141a490`. The final candidate is the commit containing this report and the M09-R1 correction. The commit and working-tree state are recorded in the closing Git metadata.

## Module review

| Module | Result | Evidence |
|---|---|---|
| M05 | 93/100 APPROVE recommendation | `docs/evidence/M05/final_review_run/independent_review.md` |
| M06-R4 | 92/100 APPROVE recommendation | `docs/evidence/M06/final_review_run/independent_review.md` |
| M07-A | Existing approval retained, 94/100 | `docs/reports/M07_A_APPROVAL.md` |
| M07-B | Architecturally approved, 92/100 | Architectural decision in the closure authorization |
| M08 | Architecturally approved, 92/100 | Architectural decision in the closure authorization |
| M09-R1 | 92/100 APPROVE recommendation | `docs/evidence/M09/R1/final_independent_rereview.md` |
| M10 | Conditional, 90/100 readiness assessment | Final verification below |

M05 and M06-R4 have positive independent recommendations. M09-R1 also has a positive independent recommendation. Their final architectural approvals remain pending. The overall score is the rounded mean of the seven scores above.

M05 independently verified 124 backend tests, two Chromium tests, the scope check and nine pinned climate file hashes. The historical assessor's AC19 assumes later modules do not exist, so its literal check is inapplicable to the authorized M06–M10 work. The current full-suite result supplies AC17. The scope check permits only the specifically authorized M09 font files in addition to existing exceptions. M06-R4 independently passed 89 focused tests and verified distinct no-farm and incomplete-input browser captures. Earlier evidence remains historical.

## Verification

- Full regression retry — **498 passed, 0 failed**, 99.20s. Log at `docs/evidence/M10/final_closure_retry/full_regression.log`.
- Initial full run — **494 passed, 4 failed**, 108.27s. Log at `docs/evidence/M10/final_closure_run/full_regression.log`. The failures were the intermittent M02 deletion browser assertion, English evidence capitalization, Playwright event-loop use in the new rendering test and the font README scope entry. The latter three were corrected. The M02 test passed unchanged in the focused rerun and full retry. The intermittent reliability concern remains recorded.
- Focused retry — **14 passed**, including M02 Chromium, M09 PDF tests and runtime scope. Log at `docs/evidence/M10/final_closure_retry/focused.log`.
- M09 final independent review — **18 passed** across focused tests and integrated Chromium. The browser downloads PDFs in English, Urdu and Shahmukhi Punjabi. Reports and original failed attempts are retained in `docs/evidence/M09/R1/`.
- Local Qwen2.5:7b evaluation — **3/3 genuine responses accepted** in this run, plus 15 controlled mock cases and six adversarial cases. All three genuine responses selected temperature for a multipart rainfall and temperature question. The values were grounded, and the answers were incomplete. This sample does not establish reliability. Offline fallback and response validation remain covered by regression tests.
- Offline browser evidence records zero NASA POWER and Open-Meteo requests. Live weather verification was not repeated. The isolated browser fixture disables Ollama to exercise offline behavior. Genuine inference was run separately.
- `pip check` passed. The documented Streamlit startup reached its health endpoint in an isolated database environment. Existing installed environment was verified. A clean machine installation was not repeated.
- Chromium produced actual PDFs in all three languages. Both pages of each sample were rendered and visually inspected. Font loading, RTL direction, joining, horizontal bounds and missing-font handling have automated checks. Cached downloads are invalidated when current evidence changes or becomes unavailable.

## Limitations

Noto Nastaliq Urdu is embedded locally under SIL OFL 1.1. Rendering checks cover sample pages and browser measurements. Native speaker validation and exhaustive glyph coverage remain unverified. Source identifiers and unknown supplied text retain their original form. Scientific comparisons can abstain and economic scenarios are indicative assumptions. The application provides decision support and has no production agricultural validation. Local inference can omit parts of questions. The M02 deletion browser test remains intermittently unreliable.

## Outstanding decisions

Architectural approval is pending for M05, M06-R4 and M09-R1. M10 awaits the final architectural release decision. No scientific calculation engine or climate snapshot was modified during closure. No routine release archive was generated.
