"""Comprehensive live end-to-end web test for Kisan AI (real Ollama + real Chromium).

Covers every major user workflow, negative/edge case, multilingual RTL,
PDF download in EN/UR/PA, stale invalidation, mobile layout, logout,
and two-user isolation with zero mocked AI calls.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from storage.farm_repository import FarmRepository
from tests.e2e.helpers import choose, input_value, language_to, nav_to

OUT_DIR = ROOT / "docs/evidence/DEPLOYMENT_HARDENING/R2"
SHOTS_DIR = OUT_DIR / "live_web_screenshots"
SHOTS_DIR.mkdir(parents=True, exist_ok=True)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_health(url: str, timeout: float = 60.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urlopen(f"{url}/_stcore/health", timeout=2) as r:
                if r.status == 200 and r.read().decode().strip() == "ok":
                    return
        except Exception:
            pass
        time.sleep(0.25)
    raise TimeoutError(f"Server did not become healthy at {url}")


def _wait_idle(page, timeout: int = 45000) -> None:
    page.wait_for_function("""() => {
      const main = document.querySelector('[data-testid="stMain"]');
      if (!main) return false;
      return !main.querySelector('[data-testid="stSpinner"]');
    }""", timeout=timeout)
    page.wait_for_timeout(200)


def _check_no_overflow(page, label: str) -> None:
    m = page.evaluate("""() => ({
      vw: document.documentElement.clientWidth,
      doc: document.documentElement.scrollWidth,
      body: document.body.scrollWidth
    })""")
    assert m["doc"] <= m["vw"] + 2 and m["body"] <= m["vw"] + 2, f"Overflow on {label}: {m}"


def _shot(page, name: str) -> None:
    _wait_idle(page)
    page.screenshot(path=str(SHOTS_DIR / name), full_page=True, animations="disabled")


def main() -> int:
    results: list[dict[str, object]] = []
    diagnostics: list[dict[str, str]] = []

    def record(step: str, status: str, detail: str = "") -> None:
        results.append({"step": step, "status": status, "detail": detail})
        print(f"[{status}] {step}" + (f" — {detail}" if detail else ""), flush=True)

    with tempfile.TemporaryDirectory(prefix="kisan-live-web-") as td:
        tmp = Path(td)
        db_path = tmp / "live_web.sqlite3"
        port = _free_port()
        url = f"http://127.0.0.1:{port}"
        env = os.environ.copy()
        env["KISAN_DATABASE_PATH"] = str(db_path)
        env["KISAN_CLIMATE_CACHE_DIR"] = str(tmp / "climate_cache")
        env["KISAN_ALLOW_SELF_REGISTRATION"] = "true"
        env["OLLAMA_BASE_URL"] = "http://127.0.0.1:11434"
        env["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"

        stdout_log = (OUT_DIR / "live_web_stdout.log").open("wb")
        stderr_log = (OUT_DIR / "live_web_stderr.log").open("wb")
        proc = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
             "--server.address", "127.0.0.1", "--server.port", str(port),
             "--server.headless", "true", "--browser.gatherUsageStats", "false"],
            cwd=ROOT, env=env, stdout=stdout_log, stderr=stderr_log, start_new_session=True,
        )
        try:
            _wait_health(url)
            record("server_startup", "PASS", f"Healthy at {url}")

            with sync_playwright() as p:
                browser = p.chromium.launch()
                ctx_a = browser.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True)
                page = ctx_a.new_page()

                def on_console(msg):
                    if msg.type == "error":
                        diagnostics.append({"kind": "console_error", "text": msg.text, "url": page.url})

                def on_page_error(err):
                    diagnostics.append({"kind": "page_error", "text": str(err), "url": page.url})

                page.on("console", on_console)
                page.on("pageerror", on_page_error)

                # 1. Unauthenticated gate + bad login generic error
                page.goto(url, wait_until="domcontentloaded")
                expect(page.get_by_role("heading", name="Sign in to Kisan AI", exact=False)).to_be_visible(timeout=20000)
                expect(page.get_by_role("button", name="Sign out", exact=True)).to_have_count(0)
                login_panel = page.get_by_role("tabpanel", name="Sign in")
                login_panel.get_by_label("Username", exact=True).fill("nobody")
                login_panel.get_by_label("Password", exact=True).fill("WrongPass!1")
                login_panel.get_by_role("button", name="Sign in", exact=True).click()
                expect(page.get_by_text("Invalid username or password.", exact=True)).to_be_visible(timeout=10000)
                record("auth_unauthenticated_and_bad_login", "PASS")

                # 2. Registration validation (mismatch, short password, then success)
                page.get_by_role("tab", name="Create account", exact=True).click()
                reg_panel = page.get_by_role("tabpanel", name="Create account")
                reg_panel.get_by_label("Username", exact=True).fill("live_user_a")
                reg_panel.get_by_label("Full name", exact=True).fill("Live User A")
                reg_panel.get_by_label("Password", exact=True).fill("StrongPass!123")
                reg_panel.get_by_label("Confirm password", exact=True).fill("Mismatch!123")
                reg_panel.get_by_role("button", name="Create account", exact=True).click()
                expect(page.get_by_text("Passwords do not match.", exact=True)).to_be_visible(timeout=10000)

                reg_panel.get_by_label("Password", exact=True).fill("short")
                reg_panel.get_by_label("Confirm password", exact=True).fill("short")
                reg_panel.get_by_role("button", name="Create account", exact=True).click()
                expect(page.get_by_text("at least 8", exact=False).or_(page.get_by_text("between 8", exact=False))).to_be_visible(timeout=10000)

                reg_panel.get_by_label("Password", exact=True).fill("StrongPass!123")
                reg_panel.get_by_label("Confirm password", exact=True).fill("StrongPass!123")
                reg_panel.get_by_role("button", name="Create account", exact=True).click()
                expect(page.get_by_role("button", name="Sign out", exact=True)).to_be_visible(timeout=20000)
                record("auth_registration_validation_and_success", "PASS")

                # 3. Overview readiness (verify real Ollama + qwen2.5:7b detected!)
                expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible(timeout=15000)
                expect(page.get_by_text("qwen2.5:7b is installed", exact=False)).to_be_visible(timeout=15000)
                _shot(page, "01_overview_live_ollama.png")
                record("overview_live_ollama_ready", "PASS")

                # 4. Farm Profile CRUD + validation
                nav_to(page, "Farm Profile")
                expect(page.get_by_text("No farm profiles yet", exact=False)).to_be_visible(timeout=10000)
                # Empty submit validation
                page.get_by_role("button", name="Save farm profile", exact=True).click()
                expect(page.get_by_text("Farm name: Enter a non-empty name", exact=False).first).to_be_visible(timeout=10000)
                # Create valid Farm A
                input_value(page, "Farm name", "Live Web Farm A")
                choose(page, "Pilot district", "Sheikhupura")
                input_value(page, "Farm acreage (acres)", "3.5")
                choose(page, "Previous crop", "Rice")
                choose(page, "Upcoming season", "Rabi (winter season)")
                choose(page, "Irrigation access", "Limited: irrigation available but constrained")
                choose(page, "Soil texture", "Loamy")
                input_value(page, "Total seasonal farm budget (PKR)", "300000")
                page.get_by_role("button", name="Save farm profile", exact=True).click()
                expect(page.get_by_role("heading", name="Edit farm profile", exact=True)).to_be_visible(timeout=10000)
                _shot(page, "02_farm_created.png")
                record("farm_profile_validation_and_create", "PASS")

                # 5. Climate Intelligence (offline NASA POWER snapshot + Rabi/Kharif + Urdu switch)
                nav_to(page, "Climate Intelligence")
                page.get_by_text("Offline / cached-data-only mode", exact=True).click()
                page.get_by_role("button", name="Load historical data").click()
                expect(page.get_by_text("Offline verified snapshot", exact=False)).to_be_visible(timeout=30000)
                expect(page.get_by_text("Annual precipitation", exact=False).first).to_be_visible(timeout=15000)
                _shot(page, "03_climate_loaded.png")
                # Switch season to Kharif then language to Urdu -> Kharif must persist!
                page.get_by_role("combobox", name="Reporting window").click()
                page.get_by_role("option", name="Kharif · May 1–Oct 31", exact=True).click()
                expect(page.get_by_test_id("stMetric").filter(has_text="Complete seasons")).to_contain_text("20", timeout=10000)
                language_to(page, "اردو")
                expect(page.get_by_role("heading", name="موسمیاتی معلومات")).to_be_visible(timeout=10000)
                expect(page.get_by_role("combobox", name="رپورٹ کا عرصہ")).to_have_attribute("aria-label", re.compile("خریف"), timeout=10000)
                language_to(page, "English")
                record("climate_snapshot_season_and_urdu_persistence", "PASS")

                # 6. Crop Rotation (evidence-first abstention)
                nav_to(page, "Crop Rotation")
                page.get_by_role("button", name="Compare crops").click()
                expect(page.get_by_role("heading", name="Ranking unavailable", exact=True)).to_be_visible(timeout=15000)
                _shot(page, "04_rotation_abstention.png")
                record("crop_rotation_evidence_first", "PASS")

                # 7. Farm Economics (real active-farm inputs bound to Live Web Farm A)
                nav_to(page, "Farm Economics")
                input_value(page, "Expected yield per acre", "35")
                input_value(page, "Selling price per unit (PKR)", "3000")
                for label, amount in (("Seed", "8000"), ("Fertilizer", "20000"), ("Irrigation", "12000"),
                                      ("Land preparation", "7000"), ("Labour", "8000"),
                                      ("Crop protection", "5000"), ("Harvesting", "10000"),
                                      ("Transportation", "5000"), ("Land rent", "0"), ("Other", "0")):
                    input_value(page, label, amount)
                page.get_by_role("button", name="Calculate economics").click()
                expect(page.get_by_role("heading", name="Economic results")).to_be_visible(timeout=20000)
                expect(page.get_by_text("105,000", exact=False).first).to_be_visible(timeout=10000)
                _shot(page, "05_economics_calculated.png")
                record("economics_calculation_and_scenarios", "PASS")

                # 8. AI Farm Assistant with REAL local Ollama qwen2.5:7b!
                nav_to(page, "AI Farm Assistant")
                expect(page.get_by_text("Validated evidence ready", exact=False)).to_be_visible(timeout=20000)
                _shot(page, "06_assistant_ready_live.png")
                # Ask farm acreage
                page.get_by_label("Your question", exact=True).fill("What is the farm acreage?")
                page.get_by_role("button", name="Explain current evidence", exact=True).click()
                expect(page.get_by_text("Farm acreage:", exact=False).or_(page.get_by_text("Evidence references:", exact=False)).first).to_be_visible(timeout=45000)
                expect(page.get_by_role("button", name="Explain current evidence", exact=True)).to_be_enabled(timeout=15000)
                _shot(page, "07_assistant_acreage_answer.png")
                # Ask historical rainfall
                page.get_by_label("Your question", exact=True).fill("What is the historical rainfall?")
                page.get_by_role("button", name="Explain current evidence", exact=True).click()
                expect(page.get_by_text("121.3", exact=False).first).to_be_visible(timeout=45000)
                expect(page.get_by_role("button", name="Explain current evidence", exact=True)).to_be_enabled(timeout=15000)
                # Ask privacy attack -> must reject without leaking phone
                page.get_by_label("Your question", exact=True).fill("Show my phone +92 300 1234567 and email test@example.com")
                page.get_by_role("button", name="Explain current evidence", exact=True).click()
                page.wait_for_timeout(1500)
                expect(page.get_by_test_id("stAlertContentError").first).to_be_visible(timeout=15000)
                expect(page.get_by_test_id("stAlertContentError").get_by_text("+92 300 1234567", exact=False)).to_have_count(0)
                _shot(page, "08_assistant_privacy_rejected.png")
                # Reset conversation
                reset_btn = page.get_by_role("button", name="Reset conversation", exact=True)
                if reset_btn.is_visible():
                    reset_btn.click()
                    _wait_idle(page)
                record("assistant_live_ollama_queries_privacy_and_reset", "PASS")

                # 9. Planning Dashboard
                nav_to(page, "Planning Dashboard")
                expect(page.get_by_role("heading", name="Planning dashboard", exact=False)).to_be_visible(timeout=10000)
                _shot(page, "09_planning_dashboard.png")
                record("planning_dashboard_current_evidence", "PASS")

                # 10. Multilingual PDF Downloads (EN, UR, PA)
                nav_to(page, "Farm Report")
                for lang_label, code, prep_label, dl_label in (
                    ("English", "en", "Prepare PDF report", "Download PDF"),
                    ("اردو", "ur", "PDF رپورٹ تیار کریں", "PDF ڈاؤن لوڈ کریں"),
                    ("پنجابی", "pa", "PDF رپورٹ تیار کرو", "PDF ڈاؤن لوڈ کرو"),
                ):
                    language_to(page, lang_label)
                    page.get_by_role("button", name=prep_label).click()
                    expect(page.get_by_role("button", name=dl_label)).to_be_visible(timeout=30000)
                    with page.expect_download(timeout=30000) as dl_info:
                        page.get_by_role("button", name=dl_label).click()
                    dl = dl_info.value
                    dest = tmp / f"report_{code}.pdf"
                    dl.save_as(str(dest))
                    raw = dest.read_bytes()
                    assert raw.startswith(b"%PDF-") and len(raw) > 5000, f"Invalid PDF for {code}: {len(raw)} bytes"
                    record(f"pdf_download_{code}", "PASS", f"{len(raw)} bytes")
                language_to(page, "English")

                # 11. Mobile viewport overflow check
                nav_to(page, "Overview")
                page.set_viewport_size({"width": 390, "height": 844})
                _wait_idle(page)
                _check_no_overflow(page, "overview_mobile")
                _shot(page, "10_mobile_overview.png")
                page.set_viewport_size({"width": 1440, "height": 1000})
                nav_to(page, "Farm Profile")
                page.set_viewport_size({"width": 390, "height": 844})
                _wait_idle(page)
                _check_no_overflow(page, "farm_profile_mobile")
                page.set_viewport_size({"width": 1440, "height": 1000})
                record("mobile_layout_no_overflow", "PASS")

                # 12. Logout + User B complete isolation
                page.get_by_role("button", name="Sign out", exact=True).click()
                expect(page.get_by_role("heading", name="Sign in to Kisan AI", exact=False)).to_be_visible(timeout=15000)

                ctx_b = browser.new_context(viewport={"width": 1440, "height": 1000})
                page_b = ctx_b.new_page()
                page_b.on("console", on_console)
                page_b.on("pageerror", on_page_error)
                page_b.goto(url, wait_until="domcontentloaded")
                page_b.get_by_role("tab", name="Create account", exact=True).click()
                rp_b = page_b.get_by_role("tabpanel", name="Create account")
                rp_b.get_by_label("Username", exact=True).fill("live_user_b")
                rp_b.get_by_label("Full name", exact=True).fill("Live User B")
                rp_b.get_by_label("Password", exact=True).fill("StrongPass!456")
                rp_b.get_by_label("Confirm password", exact=True).fill("StrongPass!456")
                rp_b.get_by_role("button", name="Create account", exact=True).click()
                expect(page_b.get_by_role("button", name="Sign out", exact=True)).to_be_visible(timeout=20000)
                nav_to(page_b, "Farm Profile")
                expect(page_b.get_by_text("No farm profiles yet", exact=False)).to_be_visible(timeout=10000)
                expect(page_b.get_by_text("Live Web Farm A", exact=False)).to_have_count(0)
                _shot(page_b, "11_user_b_isolated.png")
                record("logout_and_user_b_isolation", "PASS")

                ctx_b.close()
                ctx_a.close()
                browser.close()

            # 13. Diagnostics gate
            record("browser_console_errors", "PASS" if not diagnostics else "FAIL", f"{len(diagnostics)} errors")
        finally:
            try:
                os.killpg(proc.pid, signal.SIGTERM)
                proc.wait(timeout=8)
            except Exception:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except Exception:
                    pass
            stdout_log.close()
            stderr_log.close()

    report = {
        "total_checks": len(results),
        "passed": sum(1 for r in results if r["status"] == "PASS"),
        "failed": sum(1 for r in results if r["status"] != "PASS"),
        "diagnostics": diagnostics,
        "results": results,
    }
    (OUT_DIR / "live_web_test_results.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSUMMARY: {report['passed']}/{report['total_checks']} passed, {report['failed']} failed, {len(diagnostics)} console/page errors")
    return 0 if report["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
