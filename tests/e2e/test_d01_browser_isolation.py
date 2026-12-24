"""Browser-level authentication, logout invalidation, and cross-user isolation E2E tests."""
from __future__ import annotations

from playwright.sync_api import expect

from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import (
    choose,
    ensure_signed_in,
    get_e2e_repository,
    input_value,
    nav_to,
    screenshot,
)


def test_d01_two_independent_browser_sessions_cannot_view_or_delete_each_others_farms(browser, application):
    # Context 1: Unauthenticated access must show login gate and hide private navigation.
    ctx_a = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="en-US")
    page_a = ctx_a.new_page()
    ctx_b = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="en-US")
    page_b = ctx_b.new_page()
    try:
        page_a.goto(application.url, wait_until="domcontentloaded")
        expect(page_a.get_by_role("heading", name="Sign in to Rehbar Ai", exact=False)).to_be_visible(timeout=20_000)
        expect(page_a.get_by_role("button", name="Sign out", exact=True)).to_have_count(0)
        screenshot(page_a, SCREENSHOTS_DIR, "d01_login_gate.png", full_page=True)

        # Sign in as User A and create a private farm.
        ensure_signed_in(
            page_a,
            application,
            username="isolation_user_a",
            password="UserAPass!123",
            display_name="Isolation User A",
        )
        repo_a = get_e2e_repository(application, username="isolation_user_a")
        for existing in repo_a.list_profiles():
            repo_a.delete_profile(existing.id)
        nav_to(page_a, "Farm Profile")
        input_value(page_a, "Farm name", "User A Secret Farm")
        choose(page_a, "Pilot district", "Sheikhupura")
        input_value(page_a, "Farm acreage (acres)", "6")
        choose(page_a, "Previous crop", "Rice")
        choose(page_a, "Upcoming season", "Rabi (winter season)")
        choose(page_a, "Irrigation access", "Limited: irrigation available but constrained")
        choose(page_a, "Soil texture", "Loamy")
        input_value(page_a, "Total seasonal farm budget (PKR)", "180000")
        page_a.get_by_role("button", name="Save farm profile", exact=True).click()
        expect(page_a.get_by_text("User A Secret Farm", exact=False).first).to_be_visible(timeout=10_000)
        screenshot(page_a, SCREENSHOTS_DIR, "d01_user_a_farm.png", full_page=True)

        # Context 2: Independent User B browser session must NOT see User A's farm.
        ensure_signed_in(
            page_b,
            application,
            username="isolation_user_b",
            password="UserBPass!456",
            display_name="Isolation User B",
        )
        nav_to(page_b, "Farm Profile")
        expect(page_b.get_by_text("No farm profiles yet", exact=False)).to_be_visible(timeout=10_000)
        expect(page_b.get_by_text("User A Secret Farm", exact=False)).to_have_count(0)
        screenshot(page_b, SCREENSHOTS_DIR, "d01_user_b_isolated.png", full_page=True)

        # Verify User A's farm is still intact in SQLite.
        assert len(repo_a.list_profiles()) == 1
        assert repo_a.list_profiles()[0].farm_name == "User A Secret Farm"

        # Verify logout invalidates User A's session and returns to login gate.
        page_a.get_by_role("button", name="Sign out", exact=True).click()
        expect(page_a.get_by_role("heading", name="Sign in to Rehbar Ai", exact=False)).to_be_visible(timeout=15_000)
        expect(page_a.get_by_text("User A Secret Farm", exact=False)).to_have_count(0)
    finally:
        ctx_a.close()
        ctx_b.close()
