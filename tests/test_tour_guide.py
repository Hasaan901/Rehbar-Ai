"""Tests for Step 1 Welcome Assistant (views/tour_guide.py)."""
from __future__ import annotations

from pathlib import Path
from streamlit.testing.v1 import AppTest

import app
from services.voice.cloud_speech import CloudTTSResult
from tests.auth_helpers import provision_and_authenticate_apptest
from views.tour_guide import route_from_welcome_text


def test_route_from_welcome_text_multilingual():
    assert route_from_welcome_text("Fill my farm details") == "onboarding"
    assert route_from_welcome_text("کھیت کی تفصیل") == "onboarding"
    assert route_from_welcome_text("Ask a question") == "ai_advisor"
    assert route_from_welcome_text("سوال پوچھنا ہے") == "ai_advisor"
    assert route_from_welcome_text("Open dashboard") == "farmer_platform"
    assert route_from_welcome_text("ڈیش بورڈ") == "farmer_platform"
    assert route_from_welcome_text("hello") is None


def test_welcome_assistant_renders_and_routes(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "views.tour_guide.synthesize_speech_edge",
        lambda _t, _l: CloudTTSResult(status="ok", audio_bytes=b"ID3fake", voice="en-US-AriaNeural"),
    )
    db = tmp_path / "tg.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.session_state["app_mode"] = "welcome_assistant"
    test.run()
    assert not test.exception

    # Click Fill Farm Details -> onboarding
    btn = [b for b in test.button if b.key == "tg_go_details"]
    assert btn
    btn[0].click().run()
    assert not test.exception
    assert test.session_state["app_mode"] == "onboarding"
    assert test.session_state["welcome_completed"] is True


def test_welcome_assistant_urdu_rtl_renders(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "views.tour_guide.synthesize_speech_edge",
        lambda _t, _l: CloudTTSResult(status="ok", audio_bytes=b"ID3fake", voice="ur-PK-UzmaNeural"),
    )
    db = tmp_path / "tg_ur.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.session_state["app_mode"] = "welcome_assistant"
    test.session_state["language"] = "اردو"
    test.run()
    assert not test.exception
    rendered = "\n".join(m.value for m in test.markdown)
    assert "direction:rtl" in rendered
    assert "آپ کیا کرنا چاہتے ہیں؟" in rendered
