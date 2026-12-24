"""Complete synthetic farmer workflow through current dashboard and PDF export."""
from playwright.sync_api import expect

from models.farm_profile import validate_profile_input
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import ensure_signed_in, get_e2e_repository, input_value, language_to, nav_to, screenshot


def test_current_m02_m04_m05_m06_evidence_reaches_assistant_dashboard_and_pdf(page, application, tmp_path):
    repo = get_e2e_repository(application)
    # The shared browser application may retain prior M05 fixtures. This test
    # owns that isolated database, so reset only its synthetic profiles.
    for existing in repo.list_profiles():
        repo.delete_profile(existing.id)
    repo.create_profile(validate_profile_input({
        "farm_name": "Synthetic End-to-End Farm", "district_id": "sheikhupura",
        "acreage": "2.5", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy",
        "seasonal_budget_pkr": "300000",
    }))
    ensure_signed_in(page, application)

    nav_to(page, "Climate Intelligence")
    page.get_by_text("Offline / cached-data-only mode", exact=True).click()
    page.get_by_role("button", name="Load historical data").click()
    expect(page.get_by_text("Offline verified snapshot", exact=False)).to_be_visible(timeout=30_000)

    nav_to(page, "Crop Rotation")
    page.get_by_role("button", name="Compare crops").click()
    expect(page.get_by_role("heading", name="Ranking unavailable", exact=True)).to_be_visible(timeout=15_000)
    expect(page.get_by_text("no numerical suitability ranking is authorized", exact=False).first).to_be_visible(timeout=15_000)

    nav_to(page, "Farm Economics")
    input_value(page, "Expected yield per acre", "35")
    input_value(page, "Selling price per unit (PKR)", "3000")
    for label, amount in (("Seed", "8000"), ("Fertilizer", "20000"), ("Irrigation", "12000"),
                          ("Land preparation", "7000"), ("Labour", "8000"),
                          ("Crop protection", "5000"), ("Harvesting", "10000"),
                          ("Transportation", "5000"), ("Land rent", "0"), ("Other", "0")):
        input_value(page, label, amount)
    page.get_by_role("button", name="Calculate economics").click()
    expect(page.get_by_role("heading", name="Economic results")).to_be_visible(timeout=20_000)

    nav_to(page, "AI Farm Assistant")
    expect(page.get_by_text("Validated evidence ready", exact=False)).to_be_visible(timeout=20_000)
    nav_to(page, "Planning Dashboard")
    expect(page.get_by_text("Current evidence validated", exact=False)).to_be_visible(timeout=20_000)
    screenshot(page, SCREENSHOTS_DIR, "dashboard_current_integrated_evidence.png", full_page=True)

    nav_to(page, "Farm Report")
    page.get_by_role("button", name="Prepare PDF report").click()
    expect(page.get_by_text("The report is ready to download.", exact=False)).to_be_visible(timeout=30_000)
    with page.expect_download() as download_info:
        page.get_by_role("button", name="Download PDF").click()
    artifact = tmp_path / "synthetic-farm-report.pdf"
    download_info.value.save_as(artifact)
    assert artifact.read_bytes().startswith(b"%PDF-")
    assert artifact.stat().st_size > 1_000
    screenshot(page, SCREENSHOTS_DIR, "report_download_ready.png", full_page=True)

    for language, prepare, download in (("اردو", "PDF رپورٹ تیار کریں", "PDF ڈاؤن لوڈ کریں"),
                                       ("پنجابی", "PDF رپورٹ تیار کرو", "PDF ڈاؤن لوڈ کرو")):
        language_to(page, language)
        page.get_by_role("button", name=prepare).click()
        expect(page.get_by_role("button", name=download)).to_be_visible(timeout=30_000)
        with page.expect_download() as download_info:
            page.get_by_role("button", name=download).click()
        artifact = tmp_path / ("synthetic-report-" + language + ".pdf")
        download_info.value.save_as(artifact)
        assert artifact.read_bytes().startswith(b"%PDF-") and artifact.stat().st_size > 1_000
