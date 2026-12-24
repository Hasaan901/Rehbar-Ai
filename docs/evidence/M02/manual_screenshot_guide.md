# M02 manual visual capture guide

No screenshots are included because the browser automation helper could not be started. Please use the actual Streamlit app and a clearly labeled isolated test database; do not capture or expose private farm records.

1. Start an isolated app: `KISAN_DATABASE_PATH=/tmp/kisan_ai_m02_visual.sqlite3 .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8505`.
2. In the sidebar, open **Farm Profile**. Capture the empty English state as `farm_empty_english.png`.
3. Enter synthetic Scenario A from `persistence_verification.txt` and save. Capture the form before submission as `farm_create_english.png`, then the saved list and active farm as `farm_saved_english.png`.
4. Select **Edit selected farm**, change acreage without saving, and capture `farm_edit_english.png`. Submit a malformed pH or incomplete custom coordinate pair and capture the translated validation message as `farm_validation_error.png`.
5. Click **Delete selected farm**. Capture the explicit name-specific confirmation as `farm_delete_confirmation.png`; cancel first, then confirm if desired.
6. Switch the language selector to Urdu while on Farm Profile. Capture the translated form as `farm_profile_urdu.png` and saved profile list as `farm_saved_urdu.png`. Check heading line spacing, RTL labels, input readability and LTR numeric values.
7. Open Overview and capture `overview_regression.png`. Verify four readiness checks and the active farm or the truthful no-active-farm message.
8. Remove the isolated demo database after review if no longer needed. Never add synthetic profiles to the real runtime DB.

Required owner review: visual/pixel confirmation of English and Urdu typography, RTL alignment, heading overlap, responsive layout and numeric direction. AppTest and CSS presence alone do not establish these visual criteria.
