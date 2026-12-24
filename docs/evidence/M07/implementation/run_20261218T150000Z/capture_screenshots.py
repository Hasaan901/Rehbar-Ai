"""Capture synthetic-data assistant UI evidence without browser traces."""
from __future__ import annotations
import os
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright
sys.path.insert(0,str(Path(__file__).resolve().parents[5]))
from models.farm_profile import validate_profile_input
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from tests.e2e.conftest import IsolatedApplication
from tests.e2e.helpers import language_to, nav_to, expect_no_horizontal_overflow

out=Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"screenshots"
out.mkdir(parents=True,exist_ok=True)
app=IsolatedApplication()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":1280,"height":850})
        page.goto(app.url,wait_until="domcontentloaded")
        initialize_database(app.database_path)
        FarmRepository(app.database_path).create_profile(validate_profile_input({
          "farm_name":"Synthetic Screenshot QA Farm","district_id":"sheikhupura","acreage":"2.5",
          "previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
          "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
        page.reload(wait_until="domcontentloaded")
        nav_to(page,"AI Farm Assistant")
        page.get_by_role("heading",name="Understand the numbers").wait_for()
        expect_no_horizontal_overflow(page)
        page.screenshot(path=str(out/"assistant_desktop_en.png"),full_page=True)
        language_to(page,"اردو")
        page.get_by_role("heading",name="شواہد پر مبنی کھیتی کی وضاحت").wait_for()
        page.screenshot(path=str(out/"assistant_desktop_ur.png"),full_page=True)
        language_to(page,"پنجابی")
        page.get_by_role("heading",name="ثبوتاں نال کھیتی دی وضاحت").wait_for()
        page.screenshot(path=str(out/"assistant_desktop_pa.png"),full_page=True)
        page.set_viewport_size({"width":390,"height":844})
        page.wait_for_timeout(300)
        expect_no_horizontal_overflow(page)
        page.screenshot(path=str(out/"assistant_mobile_pa.png"),full_page=True)
        browser.close()
finally:
    app.stop()
print("Captured 4 synthetic-data M07 assistant screenshots; no browser traces written.")
