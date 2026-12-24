"""Browser Verification Script: Simulated Microphone, Playback, Isolation & Logout (M11-A)

This script drives the real Streamlit server and Chromium browser using Chromium's
built-in **fake media device** flags:

- `--use-fake-ui-for-media-stream`
- `--use-fake-device-for-media-stream`
- `--use-file-for-fake-audio-capture=<synthetic_tone.wav>`

**Testing boundary:** This verifies genuine browser `MediaRecorder` / `st.audio_input`
capture, WAV upload over Streamlit's websocket, server-side WAV validation, `<audio>`
playback rendering, duplicate prevention, retry/cancel, language switching, logout,
and cross-user isolation. It uses a **simulated microphone** fed with a synthetic
16 kHz sine-tone WAV fixture — it is **NOT** a physical microphone or Android/iOS
hardware test.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from services.auth import create_user
from storage.database import initialize_database

HERE = Path(__file__).resolve().parent
FIXTURE_WAV = HERE / "audio_fixtures" / "valid_mono_16khz_16bit_1_5s.wav"
OUT_JSON = HERE / "browser_voice_flows.json"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_ready(port: int, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1.0):
                return
        except OSError:
            time.sleep(0.25)
    raise RuntimeError(f"Server did not start on port {port}")


def _login(page, username: str, password: str) -> None:
    page.wait_for_selector("input[type='text']", timeout=15000)
    page.locator("input[type='text']").first.fill(username)
    page.locator("input[type='password']").first.fill(password)
    page.locator("button[kind='primaryFormSubmit'], form button").first.click()
    page.wait_for_selector("[data-testid='stSidebar'] [role='radiogroup']", timeout=15000)
    page.wait_for_timeout(1000)


def main() -> None:
    assert FIXTURE_WAV.is_file(), f"Missing synthetic WAV fixture: {FIXTURE_WAV}"
    report: dict = {
        "test_type": "simulated_chromium_fake_microphone",
        "physical_device_tested": False,
        "fixture_used": FIXTURE_WAV.name,
        "checks": {},
        "page_errors": [],
    }

    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "m11a_flows.sqlite3"
        initialize_database(db_path)
        create_user("user_a", "UserAPass!123", "Farmer A", path=db_path)
        create_user("user_b", "UserBPass!123", "Farmer B", path=db_path)

        port = _free_port()
        env = os.environ.copy()
        env["KISAN_DATABASE_PATH"] = str(db_path)
        env["KISAN_VOICE_ENABLED"] = "true"
        proc = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"),
                "--server.port", str(port),
                "--server.headless", "true",
                "--server.address", "127.0.0.1",
                "--browser.gatherUsageStats", "false",
            ],
            cwd=str(ROOT),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            _wait_ready(port)
            url = f"http://127.0.0.1:{port}"
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    args=[
                        "--use-fake-ui-for-media-stream",
                        "--use-fake-device-for-media-stream",
                        f"--use-file-for-fake-audio-capture={FIXTURE_WAV.resolve()}",
                    ]
                )
                ctx = browser.new_context(
                    viewport={"width": 1280, "height": 900},
                    permissions=["microphone"],
                )
                page = ctx.new_page()
                page.on("pageerror", lambda err: report["page_errors"].append(str(err)))

                # 1. Login as User A and open Voice Assistant
                page.goto(url, wait_until="networkidle", timeout=30000)
                _login(page, "user_a", "UserAPass!123")
                page.locator("[data-testid='stSidebar']").get_by_text("Voice Assistant", exact=True).click()
                page.wait_for_timeout(1200)
                report["checks"]["user_a_voice_loaded"] = "Speak to Kisan AI" in page.inner_text("body")

                # 2. Record using simulated microphone via st.audio_input
                audio_input = page.locator("[data-testid='stAudioInput']")
                audio_input.locator("button[aria-label='Record']").first.click()
                page.wait_for_selector("[data-testid='stAudioInput'] button[aria-label='Stop recording']", timeout=10000)
                page.wait_for_timeout(2000)
                audio_input.locator("button[aria-label='Stop recording']").first.click()
                page.wait_for_timeout(2500)

                body_after_rec = page.inner_text("[data-testid='stMain']")
                audio_el_count = page.locator("audio").count()
                report["audio_element_count_after_record"] = audio_el_count
                report["checks"]["recording_validated"] = "Audio passed quality checks!" in body_after_rec
                report["checks"]["audio_playback_element_present"] = audio_el_count >= 1
                page.screenshot(path=str(HERE / "screenshots" / "voice_recorded_validated_simulated_mic.png"), full_page=True)

                # 3. Duplicate submission prevention (click Check audio twice)
                check_btn = page.locator("button").filter(has_text="Check audio")
                if check_btn.count() > 0 and check_btn.first.is_enabled():
                    check_btn.first.click()
                    page.wait_for_timeout(800)
                    check_btn.first.click()
                    page.wait_for_timeout(800)
                    report["checks"]["duplicate_guard_triggered"] = (
                        "already checked in this session" in page.inner_text("[data-testid='stMain']")
                    )
                else:
                    report["checks"]["duplicate_guard_triggered"] = False

                # 4. Language switching preserves validated recording state
                page.locator("[data-testid='stSidebar']").get_by_text("اردو", exact=True).click()
                page.wait_for_timeout(1200)
                ur_body = page.inner_text("[data-testid='stMain']")
                report["checks"]["language_switch_ur_preserves_state"] = (
                    "آواز کی جانچ کامیاب رہی" in ur_body
                )

                page.locator("[data-testid='stSidebar']").get_by_text("پنجابی", exact=True).click()
                page.wait_for_timeout(1200)
                pa_body = page.inner_text("[data-testid='stMain']")
                report["checks"]["language_switch_pa_preserves_state"] = (
                    "آواز جانچ وچ ٹھیک نکلی" in pa_body
                )

                # Switch back to English for deterministic button labels
                page.locator("[data-testid='stSidebar']").get_by_text("English", exact=True).click()
                page.wait_for_timeout(1000)

                # 5. Cancel clears recording & playback element
                cancel_btn = page.locator("button").filter(has_text="Cancel & clear")
                if cancel_btn.count() > 0:
                    cancel_btn.first.click()
                    page.wait_for_timeout(1000)
                    body_cancelled = page.inner_text("[data-testid='stMain']")
                    report["checks"]["cancel_clears_recording"] = (
                        "Recording cleared" in body_cancelled and page.locator("[data-testid='stMain'] [data-testid='stAudio']").count() == 0
                    )
                else:
                    report["checks"]["cancel_clears_recording"] = False

                # 6. Logout clears session and User B sees clean isolated state
                page.locator("[data-testid='stSidebar']").locator("button").filter(has_text="Sign out").first.click()
                page.wait_for_timeout(1200)
                _login(page, "user_b", "UserBPass!123")
                page.locator("[data-testid='stSidebar']").get_by_text("Voice Assistant", exact=True).click()
                page.wait_for_timeout(1200)
                user_b_body = page.inner_text("[data-testid='stMain']")
                report["checks"]["user_b_isolated_clean_state"] = (
                    "Ready to record whenever you are." in user_b_body
                    and "Recording cleared" not in user_b_body
                    and "already checked in this session" not in user_b_body
                    and page.locator("[data-testid='stMain'] [data-testid='stAudio']").count() == 0
                )

                # 7. Session reset button works cleanly
                reset_btn = page.locator("button").filter(has_text="Reset voice session")
                reset_btn.first.click()
                page.wait_for_timeout(800)
                report["checks"]["session_reset_ok"] = "Ready to record whenever you are." in page.inner_text("[data-testid='stMain']")

                ctx.close()
                browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()

    OUT_JSON.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not all(report["checks"].values()) or report["page_errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
