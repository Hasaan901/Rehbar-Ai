"""Browser helpers using visible labels and real Playwright interactions."""
from __future__ import annotations

from pathlib import Path
import re
import sqlite3

from playwright.sync_api import Page, expect

from services.auth import create_user
from storage.database import initialize_database
from storage.farm_repository import FarmRepository


def ensure_e2e_user(
    database_path: Path,
    *,
    username: str = "e2e_farmer",
    password: str = "E2ePass!123",
    display_name: str = "E2E Farmer",
) -> str:
    """Provision a synthetic E2E user if absent and return its owner_id."""
    initialize_database(database_path)
    with sqlite3.connect(database_path) as conn:
        row = conn.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
    if row is not None:
        return str(row[0])
    return create_user(username, password, display_name, path=database_path).id


def get_e2e_repository(application, *, username: str = "e2e_farmer") -> FarmRepository:
    owner_id = ensure_e2e_user(application.database_path, username=username)
    return FarmRepository(application.database_path, owner_id=owner_id)


def ensure_signed_in(
    page: Page,
    application,
    *,
    username: str = "e2e_farmer",
    password: str = "E2ePass!123",
    display_name: str = "E2E Farmer",
) -> str:
    """Sign in through the real browser login UI and return the user's owner_id."""
    owner_id = ensure_e2e_user(application.database_path, username=username, password=password, display_name=display_name)
    page.goto(application.url, wait_until="domcontentloaded")
    login_heading = page.get_by_role("heading", name="Welcome back", exact=True)
    logout_btn = page.get_by_role("button", name="Sign out", exact=True)
    expect(login_heading.or_(logout_btn).first).to_be_visible(timeout=30_000)
    signed_in_here = login_heading.is_visible()
    if signed_in_here:
        panel = page.get_by_role("tabpanel", name="Sign in")
        panel.get_by_label("Username", exact=True).fill(username)
        panel.get_by_label("Password", exact=True).fill(password)
        panel.get_by_role("button", name="Continue to workspace", exact=True).click()
        expect(logout_btn).to_be_visible(timeout=20_000)
    classic_tools = page.get_by_text("Classic Tools", exact=True)
    welcome = page.get_by_role("dialog")
    if signed_in_here:
        expect(welcome).to_be_visible(timeout=15_000)
    if welcome.is_visible():
        welcome.get_by_role("button", name="Close", exact=True).click()
    classic_tools.click()
    expect(page.locator(".st-key-navigation_page")).to_be_visible(timeout=15_000)
    return owner_id


def nav_to(page: Page, name: str) -> None:
    group = page.locator(".st-key-navigation_page").get_by_role("radiogroup")
    group.get_by_text(name, exact=True).click()
    expect(group.get_by_role("radio", name=name, exact=True)).to_be_checked(timeout=10_000)


def language_to(page: Page, name: str) -> None:
    group = page.get_by_role("radiogroup").nth(0)
    group.get_by_text(name, exact=True).click()
    expect(group.get_by_role("radio", name=name, exact=True)).to_be_checked()


def combo(page: Page, label: str):
    # Streamlit includes its selected option in the combobox accessible name.
    return page.get_by_role("combobox", name=re.compile(re.escape(label)))


def choose(page: Page, label: str, option: str) -> None:
    combobox = combo(page, label)
    combobox.click()
    page.get_by_role("option", name=option, exact=True).click()
    assert option in (combobox.get_attribute("aria-label") or "")
    page.wait_for_timeout(100)


def input_value(page: Page, label: str, value: str) -> None:
    field = page.get_by_label(label, exact=True)
    field.fill(value)
    expect(field).to_have_value(value)
    # Streamlit applies text drafts on blur; tab out so the next widget cannot race it.
    field.press("Tab")
    page.wait_for_timeout(100)


def selected_option_text(page: Page, label: str) -> str:
    return combo(page, label).get_attribute("aria-label") or ""


def screenshot(page: Page, directory: Path, filename: str, *, full_page: bool = True) -> Path:
    # Wait for a completed Streamlit rerun and Plotly's SVG tree before taking evidence.
    page.wait_for_function("""() => {
      const main = document.querySelector('[data-testid="stMain"]');
      if (!main || main.querySelector('[data-testid="stSpinner"]')) return false;
      return Array.from(main.querySelectorAll('.js-plotly-plot')).every(plot => plot.querySelector('.main-svg'));
    }""", timeout=15_000)
    page.wait_for_timeout(150)
    target = directory / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    original_viewport = page.viewport_size
    original_scroll = page.evaluate("""() => ({
      window: window.scrollY,
      main: document.querySelector('[data-testid="stMain"]')?.scrollTop ?? 0
    })""")
    if full_page and original_viewport:
        content_height = page.evaluate("""() => {
          const block = document.querySelector('[data-testid="stMainBlockContainer"]');
          const main = document.querySelector('[data-testid="stMain"]');
          const app = document.querySelector('[data-testid="stAppViewContainer"]');
          const nestedHeight = block ? Math.max(block.scrollHeight, ...Array.from(block.querySelectorAll('*'), el => el.scrollHeight)) : 0;
          return Math.max(document.documentElement.scrollHeight, document.body.scrollHeight,
            main?.scrollHeight ?? 0, block?.scrollHeight ?? 0, nestedHeight, app?.scrollHeight ?? 0);
        }""")
        # Streamlit can keep the main block in its own scroll container. Make
        # that content participate in document height for full-page evidence.
        capture_height = min(content_height + 1800, 7000)
        page.evaluate("""(height) => {
          for (const selector of ['[data-testid="stMain"]','[data-testid="stMainBlockContainer"]',
                                  '[data-testid="stAppViewContainer"]']) {
            const el = document.querySelector(selector);
            if (el) { el.style.setProperty('overflow', 'visible', 'important'); el.style.setProperty('height', 'auto', 'important');
                      el.style.setProperty('max-height', 'none', 'important'); }
          }
          const block = document.querySelector('[data-testid="stMainBlockContainer"]');
          if (block) block.style.setProperty('min-height', `${height}px`, 'important');
          document.body.style.setProperty('min-height', `${height + 100}px`, 'important');
          document.documentElement.style.setProperty('min-height', `${height + 100}px`, 'important');
        }""", capture_height)
        page.mouse.move(1, 1)
        page.evaluate("document.activeElement?.blur()")
        page.wait_for_timeout(300)
        page.set_viewport_size({"width": original_viewport["width"],
                                "height": max(original_viewport["height"], capture_height)})
        page.evaluate("""() => {
          document.querySelector('[data-testid="stMain"]')?.scrollTo(0, 0);
          window.scrollTo(0, 0);
        }""")
    try:
        page.screenshot(path=str(target), full_page=full_page, animations="disabled")
    finally:
        if full_page and original_viewport:
            page.set_viewport_size(original_viewport)
            page.evaluate("""(scroll) => {
              document.querySelector('[data-testid="stMain"]')?.scrollTo(0, scroll.main);
              window.scrollTo(0, scroll.window);
            }""", original_scroll)
    return target


def expect_no_horizontal_overflow(page: Page) -> None:
    measurements = page.evaluate("""() => ({
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
      body: document.body.scrollWidth
    })""")
    assert measurements["document"] <= measurements["viewport"] + 1, measurements
    assert measurements["body"] <= measurements["viewport"] + 1, measurements


def selector_for_text(page: Page, text: str):
    return page.get_by_text(re.compile(re.escape(text)), exact=False)
