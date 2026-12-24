# M10 Final Integration, Hardening and Release

**Status: READY FOR FINAL RELEASE REVIEW. No milestone approval is claimed.**

## Scope and architecture

M10 completes release packaging and runtime/documentation integration around the existing local-first Streamlit app. Application pages continue to use M02–M07 producer contracts; M05 and M06 calculation engines and the immutable M04 climate snapshots are unchanged. The PDF service uses Playwright with a locally installed Chromium binary and makes no remote rendering request. Ollama remains local and user-triggered; deterministic localized fallback remains available when inference is unavailable or rejected.

## Implemented changes

- Classified pinned `playwright==1.66.0` as a runtime dependency in `requirements.txt`; removed the duplicate from development-only requirements. Test assertion coverage remains intact; the M05 runtime scope guard's exact allowlist now recognizes these two M10 dependency manifests only.
- Documented Python environment setup, `python -m playwright install chromium`, the single startup command `python -m streamlit run app.py`, and Ollama/model setup.
- Corrected README assistant behavior: opening the page checks local Ollama availability, while generation occurs only after explicit submission; documented deterministic fallback.
- Reconciled approval status using repository reports and review references. M05 remains unapproved because its current implementation report says final verification is pending and no final independent approval decision was found in checked-in evidence. M06-A/B-R2 is documented approved at 98/100; M06-R4 approval remains pending. No approval was inferred from tests.
- Updated the feature matrix, five-minute synthetic demo guide, offline backup flow, latest genuine inference result and limitations. The earlier 2/3 inference result is retained as historical evidence.

## Verification results

- Runtime environment installation and `pip check`: pass; no broken requirements.
- Documented Chromium installation command: pass; Chromium 160.0.8195.19 launched; local HTML returned a valid PDF signature.
- Documented Streamlit startup command: pass using an isolated temporary SQLite database; `/_stcore/health` returned HTTP 200 `ok`.
- Integrated browser workflow: 1 passed. It used a synthetic farm and offline verified climate snapshot; preserved M05 abstention, calculated indicative M06 economics, exposed current evidence to the assistant, rendered the current dashboard and downloaded a PDF with a `%PDF-` signature. No provider request audit was emitted by this workflow.
- Genuine local inference: 3/3 model calls accepted in this M10 synthetic evaluation (English, Urdu and Shahmukhi Punjabi). The evaluator also contains 15 controlled mock and 6 adversarial cases; these are not counted as genuine calls. The earlier 2/3 genuine result remains preserved.
- Focused integration regression: 15 passed.
- Complete repository regression, including Chromium coverage: 492 passed, zero failures on final rerun. An initial run was 491 passed / 1 failed because the M05 runtime-scope assertion did not allow the newly authorized requirements manifest edits. The test's original scope assertion remains; its allowlist was expanded only for `requirements.txt` and `requirements-dev.txt`, then the focused and complete suites passed. Both logs are retained.
- Navigation, assistant deterministic fallback, PDF privacy/content, stale evidence, M05 abstention, and multilingual interface checks are included in the complete suite. No screenshots or failed test evidence were suppressed.

Run-specific logs, synthetic inference output, browser captures, runtime checks and the initial failed regression are under `docs/evidence/M10/final_run_20261218T104140Z/`.

No independent M10 score or recommendation was produced in this run because the delegated reviewer handoff lacked repository and test tools. The package is prepared for an external independent review; no score or approval is claimed.

## Limitations

- M05 may abstain when evidence does not support a crop ranking. Hypothetical M05 scenario scores are synthetic arithmetic, not agronomic evidence or validated suitability.
- M06 economics are indicative outputs from explicit entered values and assumptions, not observed market data or forecasts.
- Historical climate snapshots are representative descriptive district references and are not field measurements. Live forecast availability requires network connectivity; the demonstration does not.
- Genuine local model output is variable. The 3/3 result is one small run and does not establish reliability; deterministic fallback remains required.
- Urdu and Shahmukhi Punjabi PDF direction is RTL, but glyph shaping depends on host fonts and has not received native-speaker typography review.
- Agricultural suitability and terminology have not received production-grade field validation or native-speaker sign-off.
- M05 and M06-R4 formal approval records remain unresolved/pending as described above; M07-B, M08 and M09 remain not formally approved. M10 is ready for final release review only.

## Source and preservation

M10 did not modify M02–M06 engines, climate snapshots, M07 evidence contracts, or assistant generation logic. At task start, unrelated M05/M06 working-tree edits were present. A separate repository commit `79eb11166ac3d120332b1296f2851bcc64884704` was created concurrently while the task was beginning; it captured those existing M05/M06 documentation, QA script, test and evidence changes before the M10 changes were committed. The M10 commit itself contains only the authorized M10 dependency, scope-test and release-documentation changes. The release archive is built from the final committed HEAD, with historical review evidence and unnecessary browser traces omitted; its inventory records every included file. The concurrent pre-existing commit is called out in `git_metadata.txt` so the repository history is transparent.
