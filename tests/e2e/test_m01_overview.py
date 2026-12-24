"""Real Chromium checks for the approved M01 shell and Overview."""
from __future__ import annotations

from playwright.sync_api import expect

from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import ensure_signed_in, expect_no_horizontal_overflow, language_to, nav_to, screenshot


def test_m01_overview_navigation_local_diagnostics_and_urdu(page, application):
    ensure_signed_in(page, application)
    expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible(timeout=30_000)
    expect(page.locator(".status-card")).to_have_count(4)
    for district in ("Sheikhupura", "Faisalabad", "Bahawalpur"):
        expect(page.get_by_text(district, exact=False).first).to_be_visible()
    expect(page.get_by_text("Ollama is unavailable", exact=False)).to_be_visible(timeout=10_000)
    screenshot(page, SCREENSHOTS_DIR, "overview_english.png", full_page=True)
    readiness = page.get_by_role("heading", name="System readiness")
    readiness.scroll_into_view_if_needed()
    screenshot(page, SCREENSHOTS_DIR, "overview_diagnostics.png", full_page=False)

    english_pages = (
        ("Overview", "Plan with evidence."), ("Farm Profile", "Your farm profile"),
        ("Climate Intelligence", "Climate intelligence"), ("Crop Rotation", "Plan your next crop"),
        ("AI Farm Assistant", "Understand the numbers"), ("Planning Dashboard", "Planning dashboard"),
        ("Farm Economics", "Farm Economics"), ("Farm Report", "Farm evidence report"),
    )
    for nav_name, page_heading in english_pages:
        nav_to(page, nav_name)
        expect(page.get_by_role("heading", name=page_heading, exact=False)).to_be_visible()

    # A genuine language toggle while Farm Profile is selected must retain the page ID.
    nav_to(page, "Farm Profile")
    language_to(page, "اردو")
    nav_to(page, "فارم پروفائل")
    expect(page.get_by_role("heading", name="آپ کا فارم پروفائل", exact=False)).to_be_visible()

    nav_to(page, "جائزہ")
    overview = page.locator("main.kisan-overview")
    expect(overview).to_have_attribute("dir", "rtl")
    expect(overview.get_by_text("شیخوپورہ", exact=False)).to_be_visible()
    screenshot(page, SCREENSHOTS_DIR, "overview_urdu.png", full_page=True)
    expect_no_horizontal_overflow(page)
    heading_box = overview.get_by_role("heading", name="بہتر فصلیں۔", exact=False).bounding_box()
    assert heading_box and heading_box["x"] + heading_box["width"] <= page.locator("body").evaluate("el => el.clientWidth") + 1
    assert overview.get_by_role("heading", name="بہتر فصلیں۔", exact=False).evaluate(
        "el => getComputedStyle(el).textAlign"
    ) == "right"

    language_to(page, "English")
    nav_to(page, "Overview")
    # Inspect all implemented destinations after switching back too.
    navigation = page.get_by_role("radiogroup", name="Navigation")
    for nav_name, _ in english_pages:
        expect(navigation.get_by_text(nav_name, exact=True)).to_be_visible()
    assert not [item for item in application.diagnostics
                if item.get("kind") in ("console_error", "page_error")]
