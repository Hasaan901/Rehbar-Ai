"""Capture genuine Playwright runtime screenshots for M11-A Voice Accessibility."""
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

OUT_DIR = Path(__file__).resolve().parent / "screenshots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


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
    raise RuntimeError(f"Streamlit server did not start on port {port}")


def _capture_session(*, voice_enabled: bool, db_path: Path, captures: list[dict]) -> list[dict]:
    port = _free_port()
    env = os.environ.copy()
    env["KISAN_DATABASE_PATH"] = str(db_path)
    env["KISAN_VOICE_ENABLED"] = "true" if voice_enabled else "false"
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(ROOT / "app.py"),
            "--server.port",
            str(port),
            "--server.headless",
            "true",
            "--server.address",
            "127.0.0.1",
            "--browser.gatherUsageStats",
            "false",
        ],
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    results: list[dict] = []
    try:
        _wait_ready(port)
        base_url = f"http://127.0.0.1:{port}"
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for spec in captures:
                context = browser.new_context(viewport=spec["viewport"])
                page = context.new_page()
                console_errors: list[str] = []
                page.on("pageerror", lambda err: console_errors.append(str(err)))
                page.goto(base_url, wait_until="networkidle", timeout=30000)
                page.wait_for_selector("input[type='text']", timeout=15000)
                if spec["viewport"]["width"] <= 768:
                    collapse = page.locator("[data-testid='stSidebarCollapseButton'] button")
                    if collapse.count() > 0 and collapse.first.is_visible():
                        collapse.first.click()
                        page.wait_for_timeout(500)
                page.locator("input[type='text']").first.fill("voice_qa_user")
                page.locator("input[type='password']").first.fill("VoiceQaPass!123")
                page.locator("button[kind='primaryFormSubmit'], form button").first.click()
                if spec["viewport"]["width"] <= 768:
                    expand = page.locator("[data-testid='stExpandSidebarButton']")
                    if expand.count() > 0 and expand.first.is_visible():
                        expand.first.click()
                        page.wait_for_timeout(500)
                page.wait_for_selector("[data-testid='stSidebar'] [role='radiogroup']", timeout=15000)
                page.wait_for_timeout(1200)

                if spec["lang"] != "English":
                    page.locator("[data-testid='stSidebar']").get_by_text(spec["lang"], exact=True).click()
                    page.wait_for_timeout(900)

                page.locator("[data-testid='stSidebar']").get_by_text(spec["nav_label"], exact=True).click()
                page.wait_for_timeout(1500)
                if spec["viewport"]["width"] <= 768:
                    collapse = page.locator("[data-testid='stSidebarCollapseButton'] button")
                    if collapse.count() > 0 and collapse.first.is_visible():
                        collapse.first.click()
                        page.wait_for_timeout(600)

                shot_path = OUT_DIR / spec["filename"]
                page.screenshot(path=str(shot_path), full_page=True)
                body_text = page.inner_text("body")
                assert spec["expected_text"] in body_text, (spec["filename"], spec["expected_text"])
                results.append(
                    {
                        "screenshot": shot_path.name,
                        "viewport": spec["viewport"],
                        "language": spec["lang"],
                        "voice_enabled": voice_enabled,
                        "page_errors": console_errors,
                        "expected_text_found": True,
                    }
                )
                context.close()
            browser.close()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    return results


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "m11a_qa.sqlite3"
        initialize_database(db_path)
        create_user("voice_qa_user", "VoiceQaPass!123", "Voice QA Farmer", path=db_path)

        all_results: list[dict] = []
        all_results.extend(
            _capture_session(
                voice_enabled=True,
                db_path=db_path,
                captures=[
                    {
                        "filename": "voice_english_desktop.png",
                        "viewport": {"width": 1280, "height": 900},
                        "lang": "English",
                        "nav_label": "Voice Assistant",
                        "expected_text": "Speak to Kisan AI",
                    },
                    {
                        "filename": "voice_urdu_rtl_desktop.png",
                        "viewport": {"width": 1280, "height": 900},
                        "lang": "اردو",
                        "nav_label": "آواز معاون",
                        "expected_text": "کسان اے آئی سے بات کریں",
                    },
                    {
                        "filename": "voice_punjabi_rtl_desktop.png",
                        "viewport": {"width": 1280, "height": 900},
                        "lang": "پنجابی",
                        "nav_label": "آواز مددگار",
                        "expected_text": "کسان اے آئی نال گل کرو",
                    },
                    {
                        "filename": "voice_urdu_mobile.png",
                        "viewport": {"width": 390, "height": 844},
                        "lang": "اردو",
                        "nav_label": "آواز معاون",
                        "expected_text": "کسان اے آئی سے بات کریں",
                    },
                ],
            )
        )
        all_results.extend(
            _capture_session(
                voice_enabled=False,
                db_path=db_path,
                captures=[
                    {
                        "filename": "voice_feature_disabled.png",
                        "viewport": {"width": 1280, "height": 800},
                        "lang": "English",
                        "nav_label": "Voice Assistant",
                        "expected_text": "KISAN_VOICE_ENABLED",
                    },
                ],
            )
        )

        report_path = Path(__file__).resolve().parent / "browser_verification.json"
        report_path.write_text(json.dumps(all_results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Captured {len(all_results)} screenshots -> {report_path}")


if __name__ == "__main__":
    main()
