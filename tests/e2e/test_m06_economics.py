from playwright.sync_api import expect
import json
from hashlib import sha256

from tests.e2e.conftest import IsolatedApplication, SCREENSHOTS_DIR, TRACES_DIR
from tests.e2e.helpers import ensure_signed_in, get_e2e_repository, language_to, nav_to, screenshot


def _select(page, label, option):
    field = page.get_by_role("combobox", name=label)
    field.click()
    page.get_by_role("option", name=option, exact=True).click()


def _fill(page, label, value):
    field = page.get_by_label(label, exact=True)
    field.fill(value)
    field.press("Tab")


def test_m06_no_active_farm_genuine_capture(browser):
    from storage.farm_repository import FarmRepository
    from storage.database import initialize_database
    isolated = IsolatedApplication()
    context = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="en-US")
    page = context.new_page()
    try:
        initialize_database(isolated.database_path)
        repo = get_e2e_repository(isolated)
        assert repo.list_profiles() == []
        assert repo.get_active_profile() is None
        ensure_signed_in(page, isolated)
        nav_to(page, "Farm Economics")
        expect(page.get_by_role("heading", name="Farm economics")).to_be_visible()
        expect(page.get_by_text("Create or select a farm in Farm Profile, or choose the synthetic demonstration.", exact=True)).to_be_visible()
        expect(page.get_by_text("Active farm", exact=True)).to_have_count(0)
        screenshot(page, SCREENSHOTS_DIR, "economics_no_active_farm.png", full_page=True)
    finally:
        context.close()
        isolated.close()


def test_m06_incomplete_inputs_genuine_capture(page, application):
    ensure_signed_in(page, application)
    nav_to(page, "Farm Economics")
    expect(page.get_by_role("heading", name="Farm economics")).to_be_visible()
    page.get_by_role("checkbox", name="Use synthetic demonstration fixture", exact=True).locator("xpath=..").click(force=True)
    expect(page.get_by_test_id("stAlertContentWarning").get_by_text("SYNTHETIC DEMONSTRATION", exact=True)).to_be_visible()
    expect(page.get_by_text("Enter all applicable inputs, including explicit zero costs, then calculate.", exact=True)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "economics_incomplete_inputs.png", full_page=True)
    no_farm = SCREENSHOTS_DIR / "economics_no_active_farm.png"
    incomplete = SCREENSHOTS_DIR / "economics_incomplete_inputs.png"
    (SCREENSHOTS_DIR.parent / "screenshot_state_verification.json").write_text(json.dumps({
        "no_active_farm": {"guidance_visible": True, "active_farm_displayed": False,
            "sha256": sha256(no_farm.read_bytes()).hexdigest()},
        "incomplete_inputs": {"guidance_visible": True,
            "sha256": sha256(incomplete.read_bytes()).hexdigest()},
    }, indent=2), encoding="utf-8")
    assert sha256(no_farm.read_bytes()).digest() != sha256(incomplete.read_bytes()).digest()


def test_m06_economic_workflow_and_review_screenshots(page, application, request):
    ensure_signed_in(page, application)
    nav_to(page, "Farm Economics")
    expect(page.get_by_role("heading", name="Farm economics")).to_be_visible()
    expect(page.locator("body")).to_contain_text("Enter all applicable inputs")

    page.get_by_role("checkbox", name="Use synthetic demonstration fixture", exact=True).locator("xpath=..").click(force=True)
    page.get_by_role("checkbox", name="I understand these values and adjustments are synthetic demonstrations, not market data or forecasts.", exact=True).locator("xpath=..").click(force=True)
    expect(page.get_by_test_id("stAlertContentWarning").get_by_text("SYNTHETIC DEMONSTRATION", exact=True)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "economics_input_form.png", full_page=False)
    page.get_by_role("heading", name="Production costs per acre (PKR)").scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_itemized_costs.png", full_page=False)
    page.get_by_role("button", name="Calculate economics").click()
    result_heading = page.get_by_role("heading", name="Economic results")
    expect(result_heading).to_be_visible(timeout=15000)
    page.get_by_text("Total net profit/loss", exact=True).scroll_into_view_if_needed()
    assert "105,000" in page.locator("body").inner_text()
    screenshot(page, SCREENSHOTS_DIR, "economics_base_result.png", full_page=False)
    page.get_by_role("heading", name="Input provenance").scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_provenance.png", full_page=False)

    page.get_by_role("checkbox", name="Apply the illustrative adverse and favorable adjustments.", exact=True).locator("xpath=..").click(force=True)
    expect(page.get_by_text("Inputs changed. The previous result is stale", exact=False)).to_be_visible(timeout=15000)
    page.get_by_role("button", name="Calculate economics").click()
    expect(page.get_by_text("Inputs changed. The previous result is stale", exact=False)).to_have_count(0, timeout=15000)
    expect(page.get_by_role("heading", name="Economic results")).to_be_visible(timeout=15000)
    scenario_text = page.get_by_role("table").all_inner_texts()
    assert any("-68,250" in row for row in scenario_text)
    page.get_by_role("heading", name="Scenario adjustments (%)").last.scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_scenario_comparison.png", full_page=False)
    screenshot(page, SCREENSHOTS_DIR, "economics_adverse_loss.png", full_page=False)
    page.get_by_role("heading", name="One-factor sensitivity").scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_sensitivity_analysis.png", full_page=False)

    _fill(page, "Seasonal budget (PKR)", "200000")
    page.get_by_role("button", name="Calculate economics").click()
    expect(page.get_by_text("Over budget", exact=True).first).to_be_visible(timeout=15000)
    page.get_by_text("Over budget", exact=True).first.scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_budget_deficit.png", full_page=False)

    crop_picker = page.get_by_role("combobox", name="Multi-crop comparison")
    crop_picker.click()
    page.get_by_role("option", name="rice", exact=True).click()
    page.keyboard.press("Escape")
    page.get_by_text("Crop: rice", exact=True).click()
    _fill(page, "rice · Expected yield per acre", "35")
    _fill(page, "rice · Selling price per unit (PKR)", "3000")
    for label, amount in (("Seed", "8000"), ("Fertilizer", "20000"), ("Irrigation", "12000"),
                          ("Land preparation", "7000"), ("Labour", "8000"), ("Crop protection", "5000"),
                          ("Harvesting", "10000"), ("Transportation", "5000"), ("Land rent", "0"), ("Other", "0")):
        _fill(page, f"rice · {label}", amount)
    page.get_by_role("button", name="Calculate economics").click()
    page.get_by_role("heading", name="Multi-crop comparison").last.scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_multi_crop_comparison.png", full_page=False)

    _fill(page, "Selling price per unit (PKR)", "3200")
    expect(page.get_by_text("Inputs changed. The previous result is stale", exact=False)).to_be_visible(timeout=10000)
    page.get_by_text("Inputs changed. The previous result is stale", exact=False).scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_stale_result.png", full_page=False)
    page.get_by_role("button", name="Calculate economics").click()
    language_to(page, "اردو")
    expect(page.get_by_role("heading", name="فارم کی معاشیات")).to_be_visible()
    page.get_by_role("heading", name="فارم کی معاشیات").scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_urdu.png", full_page=False)
    language_to(page, "پنجابی")
    expect(page.get_by_role("heading", name="فارم دی معاشیات")).to_be_visible()
    page.get_by_role("heading", name="فارم دی معاشیات").scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_punjabi.png", full_page=False)
    language_to(page, "English")
    page.get_by_role("button", name="Download privacy-reduced JSON").click()
    download_button = page.get_by_role("button", name="Download export")
    expect(download_button).to_be_visible()
    with page.expect_download() as download_event:
        download_button.click()
    download = download_event.value
    assert download.suggested_filename == "rehbar_ai_economic_summary.json"
    download_button.scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "economics_public_export.png", full_page=False)
    context = request.node._kisan_context
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    context.tracing.stop(path=str(TRACES_DIR / "economics_workflow.zip"))
    request.node._kisan_trace_saved = True
