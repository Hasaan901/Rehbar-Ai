"""End-to-end farm lifecycle using visible Chromium controls and isolated SQLite."""
from __future__ import annotations

from decimal import Decimal
import re

from playwright.sync_api import expect

from storage.farm_repository import FarmRepository
from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import choose, combo, ensure_signed_in, expect_no_horizontal_overflow, get_e2e_repository, input_value, language_to, nav_to, screenshot, selected_option_text


def _repository(application) -> FarmRepository:
    return get_e2e_repository(application)


def _assert_snapshot_unchanged(repo: FarmRepository, profile_id: str, before) -> None:
    assert repo.get_profile(profile_id) == before


def _create_demo_a(page, repo):
    input_value(page, "Farm name", "Demo Farm A")
    choose(page, "Pilot district", "Sheikhupura")
    input_value(page, "Farm acreage (acres)", "5")
    choose(page, "Previous crop", "Rice")
    choose(page, "Upcoming season", "Rabi (winter season)")
    choose(page, "Irrigation access", "Limited: irrigation available but constrained")
    choose(page, "Soil texture", "Loamy")
    input_value(page, "Total seasonal farm budget (PKR)", "150000")
    expect(page.get_by_label("Soil-test pH (optional)", exact=True)).to_have_value("")
    screenshot(page, SCREENSHOTS_DIR, "farm_create_english.png", full_page=True)
    page.get_by_role("button", name="Save farm profile", exact=True).click()
    expect(page.get_by_role("heading", name="Edit farm profile", exact=True)).to_be_visible(timeout=10_000)
    profile = repo.list_profiles()
    assert len(profile) == 1
    saved = profile[0]
    assert saved.farm_name == "Demo Farm A"
    assert saved.district_id == "sheikhupura"
    assert saved.acreage == Decimal("5")
    assert saved.location_mode == "district_default"
    assert saved.latitude is None and saved.longitude is None
    assert saved.previous_crop == "rice" and saved.previous_crop_other is None
    assert saved.next_season == "rabi"
    assert saved.irrigation_access == "limited" and saved.soil_texture == "loamy"
    assert saved.seasonal_budget_pkr == 150000 and saved.soil_ph is None
    assert repo.get_active_profile().id == saved.id
    return saved


def test_m02_real_browser_profile_lifecycle_language_validation_delete_and_restart(page, application, request):
    ensure_signed_in(page, application)
    nav_to(page, "Farm Profile")
    expect(page.get_by_text("No farm profiles yet", exact=False)).to_be_visible()
    assert _repository(application).list_profiles() == []
    screenshot(page, SCREENSHOTS_DIR, "farm_empty_english.png", full_page=True)

    repo = _repository(application)
    original = _create_demo_a(page, repo)
    expect(page.get_by_text("Demo Farm A", exact=False).first).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "farm_saved_english.png", full_page=True)

    # Newly saved profile is open for editing; verify every field before changing it.
    expect(page.get_by_role("heading", name="Edit farm profile", exact=True)).to_be_visible()
    expect(page.get_by_label("Farm name", exact=True)).to_have_value("Demo Farm A")
    expect(page.get_by_label("Farm acreage (acres)", exact=True)).to_have_value("5.0")
    expect(page.get_by_label("Total seasonal farm budget (PKR)", exact=True)).to_have_value("150000")
    input_value(page, "Farm acreage (acres)", "7.5")
    input_value(page, "Total seasonal farm budget (PKR)", "225000")
    screenshot(page, SCREENSHOTS_DIR, "farm_edit_english.png", full_page=True)
    page.get_by_role("button", name="Update farm profile", exact=True).click()
    updated = None
    for _ in range(50):
        updated = repo.get_profile(original.id)
        if updated and updated.acreage == Decimal("7.5"):
            break
        page.wait_for_timeout(100)
    assert updated and updated.acreage == Decimal("7.5"), "Update click did not persist the edited acreage"
    assert updated.seasonal_budget_pkr == 225000
    assert updated.id == original.id and updated.created_at == original.created_at
    # Reopen from the rendered list to confirm the saved summary and fields refresh from SQLite.
    ensure_signed_in(page, application)
    nav_to(page, "Farm Profile")
    assert "7.5 acres" in (combo(page, "Select a farm").get_attribute("aria-label") or "")
    if not page.get_by_role("heading", name="Edit farm profile", exact=True).is_visible():
        page.get_by_role("button", name="Edit selected farm", exact=True).click()
        expect(page.get_by_role("heading", name="Edit farm profile", exact=True)).to_be_visible()

    # Draft several changes, then use the actual language controls without saving.
    input_value(page, "Farm acreage (acres)", "8.25")
    input_value(page, "Total seasonal farm budget (PKR)", "240000")
    input_value(page, "Soil-test pH (optional)", "6.5")
    choose(page, "Irrigation access", "Reliable: regular irrigation access")
    choose(page, "Soil texture", "Clayey")
    language_to(page, "اردو")
    nav_to(page, "فارم پروفائل")
    expect(page.get_by_role("heading", name="فارم پروفائل میں ترمیم", exact=True)).to_be_visible()
    expect(page.get_by_text(f"شناخت …{original.id[:8]}", exact=False)).to_be_visible()
    expect(page.get_by_label("فارم کا نام", exact=True)).to_have_value("Demo Farm A")
    expect(page.get_by_label("فارم کا رقبہ (ایکڑ)", exact=True)).to_have_value("8.25")
    expect(page.get_by_label("پورے موسم کا فارم بجٹ (روپے)", exact=True)).to_have_value("240000")
    expect(page.get_by_label("مٹی کی جانچ کا pH (اختیاری)", exact=True)).to_have_value("6.5")
    acreage_input = page.get_by_label("فارم کا رقبہ (ایکڑ)", exact=True)
    assert acreage_input.evaluate("el => getComputedStyle(el).direction") == "ltr"
    assert acreage_input.evaluate("el => getComputedStyle(el).textAlign") == "left"
    assert "شیخوپورہ" in selected_option_text(page, "ابتدائی ضلع")
    assert "چاول" in selected_option_text(page, "پچھلی فصل")
    assert "ربیع" in selected_option_text(page, "آنے والا موسم")
    assert "موسم منتخب کریں" not in selected_option_text(page, "آنے والا موسم")
    assert "قابلِ اعتماد" in selected_option_text(page, "آبپاشی کی دستیابی")
    assert "چکنی" in selected_option_text(page, "مٹی کی ساخت")

    district = combo(page, "ابتدائی ضلع")
    district.click()
    expect(page.get_by_role("option", name="بہاولپور", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    crop = combo(page, "پچھلی فصل")
    crop.click()
    expect(page.get_by_role("option", name="نامعلوم", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    screenshot(page, SCREENSHOTS_DIR, "farm_profile_urdu.png", full_page=True)
    expect_no_horizontal_overflow(page)
    headings = page.locator("[data-testid='stMain'] h4")
    for index in range(headings.count()):
        heading = headings.nth(index)
        if heading.is_visible():
            assert heading.evaluate("el => getComputedStyle(el).textAlign") == "right"

    # Switching back retains all underlying selections and edited values.
    language_to(page, "English")
    nav_to(page, "Farm Profile")
    expect(page.get_by_label("Farm acreage (acres)", exact=True)).to_have_value("8.25")
    expect(page.get_by_label("Total seasonal farm budget (PKR)", exact=True)).to_have_value("240000")
    expect(page.get_by_label("Soil-test pH (optional)", exact=True)).to_have_value("6.5")
    assert "Sheikhupura" in selected_option_text(page, "Pilot district")
    assert "Rice" in selected_option_text(page, "Previous crop")
    assert "Rabi" in selected_option_text(page, "Upcoming season")
    assert "Reliable" in selected_option_text(page, "Irrigation access")
    assert "Clayey" in selected_option_text(page, "Soil texture")
    page.get_by_role("button", name="Update farm profile", exact=True).click()
    saved_draft = None
    for _ in range(50):
        saved_draft = repo.get_profile(original.id)
        if saved_draft and saved_draft.acreage == Decimal("8.25") and saved_draft.seasonal_budget_pkr == 240000:
            break
        page.wait_for_timeout(100)
    assert saved_draft and len(repo.list_profiles()) == 1
    assert saved_draft.id == original.id and saved_draft.created_at == original.created_at
    assert saved_draft.acreage == Decimal("8.25") and saved_draft.seasonal_budget_pkr == 240000
    assert saved_draft.soil_ph == Decimal("6.5") and saved_draft.irrigation_access == "reliable"
    assert saved_draft.soil_texture == "clayey" and repo.get_active_profile().id == original.id
    language_to(page, "اردو")
    nav_to(page, "فارم پروفائل")
    screenshot(page, SCREENSHOTS_DIR, "farm_saved_urdu.png", full_page=True)

    # Each invalid submission must leave the complete SQLite record unchanged.
    invalid_baseline = repo.get_profile(original.id)
    language_to(page, "English")
    nav_to(page, "Farm Profile")
    invalid_cases = (
        ("name", lambda: input_value(page, "Farm name", ""), "Farm name"),
        ("acreage", lambda: input_value(page, "Farm acreage (acres)", "0"), "Acreage"),
        ("budget", lambda: input_value(page, "Total seasonal farm budget (PKR)", "-1"), "Budget"),
        ("pH", lambda: input_value(page, "Soil-test pH (optional)", "15"), "pH"),
    )
    for _, mutate, expected_error in invalid_cases:
        mutate()
        page.get_by_role("button", name="Update farm profile", exact=True).click()
        expect(page.get_by_text(expected_error, exact=False).last).to_be_visible()
        _assert_snapshot_unchanged(repo, original.id, invalid_baseline)
    choose(page, "Location detail", "Custom coordinates")
    input_value(page, "Latitude (decimal degrees)", "31.5")
    input_value(page, "Longitude (decimal degrees)", "")
    page.get_by_role("button", name="Update farm profile", exact=True).click()
    expect(page.get_by_text("Coordinates", exact=False).last).to_be_visible()
    _assert_snapshot_unchanged(repo, original.id, invalid_baseline)
    screenshot(page, SCREENSHOTS_DIR, "farm_validation_error.png", full_page=True)

    # Restore values and clear hidden coordinates before creating a second synthetic farm.
    choose(page, "Location detail", "Custom coordinates")
    input_value(page, "Latitude (decimal degrees)", "")
    input_value(page, "Longitude (decimal degrees)", "")
    choose(page, "Location detail", "District-level location")
    input_value(page, "Farm name", "Demo Farm A")
    input_value(page, "Farm acreage (acres)", "8.25")
    input_value(page, "Total seasonal farm budget (PKR)", "240000")
    input_value(page, "Soil-test pH (optional)", "6.5")
    page.get_by_role("button", name="Create new farm", exact=True).click()
    expect(page.get_by_role("heading", name="Create a farm profile", exact=True)).to_be_visible(timeout=10_000)
    input_value(page, "Farm name", "Demo Farm B")
    choose(page, "Pilot district", "Bahawalpur")
    input_value(page, "Farm acreage (acres)", "2.5")
    choose(page, "Previous crop", "Unknown")
    choose(page, "Upcoming season", "Kharif (summer/monsoon season)")
    choose(page, "Irrigation access", "Unknown: not established")
    choose(page, "Soil texture", "Unknown")
    input_value(page, "Total seasonal farm budget (PKR)", "0")
    expect(page.get_by_label("Soil-test pH (optional)", exact=True)).to_have_value("")
    page.get_by_role("button", name="Save farm profile", exact=True).click()
    expect(page.get_by_text("Demo Farm B", exact=False).first).to_be_visible(timeout=10_000)
    profiles = repo.list_profiles()
    assert len(profiles) == 2
    farm_b = next(profile for profile in profiles if profile.farm_name == "Demo Farm B")
    assert farm_b.district_id == "bahawalpur" and farm_b.acreage == Decimal("2.5")
    assert farm_b.previous_crop == "unknown" and farm_b.next_season == "kharif"
    assert farm_b.irrigation_access == "unknown" and farm_b.soil_texture == "unknown"
    assert farm_b.seasonal_budget_pkr == 0 and farm_b.soil_ph is None
    assert repo.get_active_profile().id == original.id

    page.get_by_role("button", name="Set as active", exact=True).click()
    expect(page.get_by_text("This is your active farm.", exact=True)).to_be_visible()
    assert repo.get_active_profile().id == farm_b.id
    page.get_by_role("button", name="Delete selected farm", exact=True).click()
    expect(page.get_by_text("Delete “Demo Farm B”?", exact=False)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "farm_delete_confirmation.png", full_page=True)
    page.get_by_role("button", name="Keep farm", exact=True).click()
    assert repo.get_profile(farm_b.id) is not None
    page.get_by_role("button", name="Delete selected farm", exact=True).click()
    page.get_by_role("button", name="Confirm delete", exact=True).click()
    # Wait for SQLite deletion and the rerun selectbox to drop Demo Farm B deterministically.
    for _ in range(50):
        if repo.get_profile(farm_b.id) is None:
            break
        page.wait_for_timeout(100)
    expect(page.get_by_role("button", name="Confirm delete", exact=True)).not_to_be_visible(timeout=10_000)
    expect(combo(page, "Select a farm")).to_have_attribute("aria-label", re.compile(r"^(?!.*Demo Farm B).*"), timeout=10_000)
    assert repo.get_profile(farm_b.id) is None
    assert repo.get_profile(original.id) is not None
    assert repo.get_active_profile() is None

    # Re-select the remaining farm, stop the exact test-owned server, and relaunch on the same DB.
    expect(page.get_by_text("Demo Farm A", exact=False).first).to_be_visible()
    page.get_by_role("button", name="Set as active", exact=True).click()
    expect(page.get_by_text("This is your active farm.", exact=True)).to_be_visible(timeout=10_000)
    assert repo.get_active_profile().id == original.id
    application.restart()
    ensure_signed_in(page, application)
    nav_to(page, "Farm Profile")
    expect(page.get_by_text("Demo Farm A", exact=False).first).to_be_visible()
    reopened = _repository(application)
    remaining = reopened.list_profiles()
    assert len(remaining) == 1 and remaining[0].id == original.id
    assert remaining[0].acreage == Decimal("8.25") and remaining[0].seasonal_budget_pkr == 240000
    assert remaining[0].soil_ph == Decimal("6.5")
    assert reopened.get_active_profile().id == original.id
    screenshot(page, SCREENSHOTS_DIR, "farm_restart_persistence.png", full_page=True)
    page.set_viewport_size({"width": 390, "height": 844})
    expect_no_horizontal_overflow(page)
    expect(page.get_by_label("Farm name", exact=True)).to_be_visible()
    page.set_viewport_size({"width": 1440, "height": 1000})
    assert not [item for item in application.diagnostics
                if item.get("kind") in ("console_error", "page_error")]
