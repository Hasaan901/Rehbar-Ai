"""Browser checks for the public entry and the farmer voice companion."""
from playwright.sync_api import expect

from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import ensure_e2e_user, screenshot


def sign_in_farmer(page, application, username):
    password = "LocalDesignQA!123"
    ensure_e2e_user(application.database_path, username=username, password=password)
    sign_in = page.get_by_role("tabpanel", name="Sign in")
    sign_in.get_by_label("Username", exact=True).fill(username)
    sign_in.get_by_label("Password", exact=True).fill(password)
    sign_in.get_by_role("button", name="Continue to workspace").click()


def test_public_entry_and_farmer_companion_at_320px(page, application):
    page.set_viewport_size({"width": 320, "height": 720})
    page.goto(application.url)
    sign_in = page.get_by_role("tabpanel", name="Sign in")
    username = sign_in.get_by_label("Username", exact=True)
    expect(username).to_be_visible(timeout=20_000)
    assert username.bounding_box()["y"] < 600

    picker = page.locator(".st-key-public_language")
    picker.get_by_text("اردو", exact=True).click()
    expect(page.locator("html")).to_have_attribute("lang", "ur")
    picker.get_by_text("پنجابی", exact=True).click()
    expect(page.locator("html")).to_have_attribute("lang", "pa-Arab")
    picker.get_by_text("English", exact=True).click()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    screenshot(page, SCREENSHOTS_DIR, "workspace_ui_landing_320.png", full_page=False)

    sign_in_farmer(page, application, "e2e_companion")
    welcome = page.get_by_role("dialog")
    expect(welcome).to_be_visible(timeout=20_000)
    expect(welcome.locator("audio")).to_have_count(0)
    welcome.get_by_role("button", name="Open My Dashboard").click()
    expect(welcome).to_have_count(0)

    launcher = page.get_by_role("button", name="Ask Rehbar")
    expect(launcher).to_be_visible()
    page.wait_for_function("""() => {
        const main = document.querySelector('[data-testid="stMain"]');
        const launcher = document.querySelector('.st-key-voice_launcher button');
        return main && launcher && main.getBoundingClientRect().bottom <= launcher.getBoundingClientRect().top;
    }""")

    launcher.focus()
    expect(launcher).to_be_focused()
    launcher.press("Enter")
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_label("Or type a quick question")).to_be_attached()
    bounds = dialog.bounding_box()
    assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= 320
    assert bounds["y"] >= 0 and bounds["y"] + bounds["height"] <= 720
    screenshot(page, SCREENSHOTS_DIR, "workspace_ui_voice_320.png", full_page=False)

    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(launcher).to_be_focused()
    page.get_by_role("button", name="Profile: 0% · Edit").click()
    expect(page.get_by_role("heading", name="Personal Information")).to_be_visible()
    expect(page.get_by_test_id("stException")).to_have_count(0)


def test_welcome_language_picker_tracks_sidebar(page, application):
    page.goto(application.url)
    expect(page.get_by_role("button", name="Explore demo")).to_be_visible(timeout=20_000)
    sign_in_farmer(page, application, "e2e_locale")
    welcome = page.get_by_role("dialog")
    welcome.get_by_role("button", name="Open My Dashboard").click()
    sidebar = page.get_by_test_id("stSidebar")
    sidebar.get_by_text("Welcome Assistant", exact=True).click()
    sidebar.get_by_text("اردو", exact=True).click()
    expect(page.locator("html")).to_have_attribute("lang", "ur")
    picker = page.locator(".st-key-welcome_language")
    expect(picker.get_by_role("radio", name="اردو")).to_be_checked()
    expect(page.get_by_role("button", name="سوال پوچھیں", exact=True)).to_be_visible()
    sidebar.get_by_text("کلاسک ٹولز", exact=True).click()
    expect(page.get_by_role("heading", name="بہتر فصلیں۔", exact=False)).to_be_visible()
    sidebar.get_by_text("English", exact=True).click()
    expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible()



def test_public_demo_only_exposes_sample_planning_pages(page, application):
    page.goto(application.url)
    page.get_by_role("button", name="Explore demo").click(timeout=20_000)
    expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible(timeout=20_000)
    sidebar = page.get_by_test_id("stSidebar")
    for label in ("Government Officer Portal", "Extension Worker Portal", "Guided Farmer Onboarding", "Farm Profile"):
        expect(sidebar.get_by_role("radio", name=label, exact=True)).to_have_count(0)
    expect(sidebar.get_by_role("radio", name="Crop Rotation", exact=True)).to_be_visible()
