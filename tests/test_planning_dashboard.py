from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import app
from models.assistant_evidence import build_evidence
from models.farm_profile import validate_profile_input
from services import planning_dashboard
from storage.farm_repository import FarmRepository
from storage.database import initialize_database
from tests.test_assistant_evidence import fixture as evidence_fixture


def _farm(path):
    initialize_database(path)
    repository = FarmRepository(path)
    profile = repository.create_profile(validate_profile_input({
        "farm_name": "Dashboard farm", "district_id": "faisalabad", "acreage": "3.500",
        "previous_crop": "wheat", "next_season": "kharif", "irrigation_access": "limited",
        "soil_texture": "loamy", "soil_ph": "7.1", "seasonal_budget_pkr": "120000",
    }))
    return repository, profile


def test_missing_active_farm_is_explicit(tmp_path):
    result = planning_dashboard.build_planning_dashboard({}, database_path=str(tmp_path / "empty.sqlite3"))
    assert result["farm"] is None
    assert result["reason"] == "no_active_farm"
    assert not result["ready"]
    assert result["needs"] == ("farm_profile",)


def test_incomplete_or_stale_dependencies_hide_result_payloads(monkeypatch, tmp_path):
    db = tmp_path / "farm.sqlite3"
    _farm(db)
    def stale(*_args, **_kwargs):
        raise planning_dashboard.AssistantReadinessError("stale_rotation:private diagnostic detail")
    monkeypatch.setattr(planning_dashboard, "build_current_evidence", stale)
    result = planning_dashboard.build_planning_dashboard({}, database_path=str(db))
    assert result["farm"]["name"] == "Dashboard farm"
    assert result["ready"] is False
    assert result["reason"] == "stale_rotation"
    assert result["needs"] == ("rotation", "climate", "knowledge_base")
    assert result["evidence"] == ()
    assert "private diagnostic" not in repr(result)


def test_current_contract_summary_tracks_context_omissions_and_evidence_metadata(monkeypatch, tmp_path):
    db = tmp_path / "farm.sqlite3"
    _farm(db)
    contract = build_evidence(**evidence_fixture())
    monkeypatch.setattr(planning_dashboard, "build_current_evidence", lambda *_args, **_kwargs: contract)
    result = planning_dashboard.build_planning_dashboard({}, database_path=str(db), max_context_bytes=2048, language="ur")
    assert result["ready"] is True
    assert "climate" in {item["domain"] for item in result["evidence"]}
    climate = next(item for item in result["evidence"] if item["domain"] == "climate")
    assert climate["data"]["historical_precipitation_mean_mm"] == 1.23
    assert climate["limitations"] == ["regional"]
    assert climate["provenance"]["module"] == "M04"
    assert "کھیت کے شواہد" in result["summary"]
    assert set(result["omitted"]) == {"economics", "knowledge_base"}


def test_dashboard_small_context_limit_reports_omitted_domains(monkeypatch, tmp_path):
    db = tmp_path / "farm.sqlite3"
    _farm(db)
    contract = build_evidence(**evidence_fixture())
    monkeypatch.setattr(planning_dashboard, "build_current_evidence", lambda *_args, **_kwargs: contract)
    result = planning_dashboard.build_planning_dashboard({}, database_path=str(db), max_context_bytes=600)
    assert result["ready"] is True
    assert result["omitted"]
    assert "Omitted:" in result["summary"]
    assert not ({item["domain"] for item in result["evidence"]} & set(result["omitted"]))


@pytest.mark.parametrize(("language", "expected"), [("اردو", "منصوبہ بندی ڈیش بورڈ"),
                                                        ("پنجابی", "منصوبہ بندی ڈیش بورڈ")])
def test_dashboard_route_and_rtl_localization(monkeypatch, tmp_path, language, expected):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db = tmp_path / "app.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.run()
    test.radio(key="navigation_page").set_value("dashboard").run()
    assert not test.exception
    assert test.radio(key="navigation_page").value == "dashboard"
    assert "dashboard_open_farm_profile" in {button.key for button in test.button}
    test.radio(key="language").set_value(language).run()
    assert not test.exception
    assert expected in " ".join(title.value for title in test.title)


def test_report_route_is_reachable_and_uses_existing_report_view(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db = tmp_path / "app.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.run()
    test.radio(key="navigation_page").set_value("report").run()
    assert not test.exception
    assert "Farm evidence report" in " ".join(title.value for title in test.title)
    assert "farm_report_prepare" in {button.key for button in test.button}
    test.button(key="farm_report_prepare").click().run()
    assert not test.exception
