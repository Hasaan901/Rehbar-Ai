from playwright.sync_api import expect

from models.farm_profile import validate_profile_input
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from tests.e2e.helpers import ensure_signed_in, expect_no_horizontal_overflow, get_e2e_repository, language_to, nav_to


def test_m07_assistant_responsive_three_languages_without_current_results(page, application):
    ensure_signed_in(page, application)
    repository=get_e2e_repository(application)
    repository.create_profile(validate_profile_input({
        "farm_name":"Synthetic Browser QA Farm","district_id":"sheikhupura","acreage":"2.5",
        "previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
        "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
    page.set_viewport_size({"width":1280,"height":850})
    nav_to(page,"AI Farm Assistant")
    expect(page.get_by_role("heading",name="Understand the numbers")).to_be_visible(timeout=15000)
    expect(page.get_by_label("Your question",exact=True)).to_be_visible()
    expect(page.get_by_text("Evidence is incomplete or stale",exact=False)).to_be_visible()
    expect_no_horizontal_overflow(page)

    language_to(page,"اردو")
    expect(page.get_by_role("heading",name="شواہد پر مبنی کھیتی کی وضاحت")).to_be_visible()
    assert page.locator('[data-testid="stMain"]').evaluate("el => getComputedStyle(el).direction") == "rtl"
    language_to(page,"پنجابی")
    expect(page.get_by_role("heading",name="ثبوتاں نال کھیتی دی وضاحت")).to_be_visible()
    assert page.locator('[data-testid="stMain"]').evaluate("el => getComputedStyle(el).direction") == "rtl"
    expect_no_horizontal_overflow(page)

    page.set_viewport_size({"width":390,"height":844})
    page.wait_for_timeout(300)
    expect_no_horizontal_overflow(page)
    expect(page.get_by_label("تہاڈا سوال",exact=True)).to_be_visible()
