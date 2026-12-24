# M09-R1 final independent rereview

Recommendation — APPROVE, 92/100. This is advisory pending architectural approval.

Independent focused and integrated Chromium tests passed 18/18 in 19.33s. See final_rereview_retry.log. The initial 17/18 failure is preserved in final_rereview_tests.log. The English display-value change that caused it was corrected.

views/report.py:26-35 now rebuilds evidence and invalidates cached PDF on dependency change or unavailable evidence. tests/test_farm_report.py:128-141 exercises unavailable evidence. services/farm_report.py:42-89 localizes recognized descriptive values and retains identifiers. tests/test_farm_report.py:144-151 verifies both RTL languages and numeric/code preservation. Body labels and font embedding, RTL shaping and missing font behavior are covered by existing focused tests. Integrated test downloads all three PDFs at tests/e2e/test_m08_m09_workflow.py:53-73.

Rendered sample pages show connected Arabic script and no obvious clipping in the inspected examples. The sample images are limited evidence and may predate final translation changes. Noto Nastaliq Urdu is bundled with SIL OFL 1.1 at assets/fonts/OFL.txt. Unknown source text and identifiers remain as supplied. No native speaker review was performed. Deducted points for limited print rendering coverage and unverified linguistic quality.
