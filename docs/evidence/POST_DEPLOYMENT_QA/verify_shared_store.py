"""Demonstrate cross-session access using only an isolated synthetic database."""
import os,sys,json
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
out=Path(__file__).parent
os.environ["KISAN_REVIEW_EVIDENCE_DIR"]=str(out/"shared_store_test")
from tests.e2e.conftest import IsolatedApplication
from tests.e2e.helpers import nav_to
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from models.farm_profile import validate_profile_input
from playwright.sync_api import sync_playwright,expect
app=IsolatedApplication()
try:
 initialize_database(app.database_path)
 repo=FarmRepository(app.database_path)
 p=repo.create_profile(validate_profile_input({"farm_name":"Synthetic Session A","district_id":"sheikhupura",
 "acreage":"2.5","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited","soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
 with sync_playwright() as pw:
  browser=pw.chromium.launch()
  a=browser.new_context(); b=browser.new_context()
  pa=a.new_page(); pb=b.new_page()
  pa.goto(app.url); nav_to(pa,"Farm Profile")
  expect(pa.get_by_text("Synthetic Session A",exact=False).first).to_be_visible()
  pb.goto(app.url); nav_to(pb,"Farm Profile")
  expect(pb.get_by_text("Synthetic Session A",exact=False).first).to_be_visible()
  pb.get_by_role("button",name="Delete selected farm",exact=True).click()
  pb.get_by_role("button",name="Confirm delete",exact=True).click()
  for _ in range(50):
   if repo.get_profile(p.id) is None: break
   pb.wait_for_timeout(100)
  assert repo.get_profile(p.id) is None
  result={"isolated_synthetic_database":True,"distinct_browser_contexts":True,"second_session_can_view":True,"second_session_can_delete":True}
  browser.close()
finally: app.stop(); app.temp.cleanup()
(out/"shared_store_verification.json").write_text(json.dumps(result,indent=2))
print(result)
