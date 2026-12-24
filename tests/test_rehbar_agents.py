"""Unit tests for Rehbar Season Planner, Calling Session, and Global Units."""
from __future__ import annotations

from decimal import Decimal

from services.call_agent import end_call, start_call, submit_call_turn
from services.global_units import (
    REGION_PACKS,
    acres_to_area,
    area_to_acres,
    convert_from_pkr,
    format_money,
    yield_to_kg,
)
from services.season_planner import approve_and_save_plan, run_season_planner
from storage.database import initialize_database
from storage.farm_repository import FarmRepository


def test_global_units_conversions_and_formatting():
    assert area_to_acres(28, "kanals") == Decimal("3.5000")
    assert acres_to_area(Decimal("2.47105"), "hectares") == Decimal("1.00")
    assert yield_to_kg(10, "maund") == Decimal("400.00")
    assert format_money(262500, "PKR") == "262,500 PKR"
    assert format_money(1234.5, "USD") == "1,234.5 USD"
    assert convert_from_pkr(27800, "USD") == Decimal("100.00")
    assert convert_from_pkr(262500, "PKR") == Decimal("262500.00")
    assert REGION_PACKS["pk_punjab"].data_status == "verified_pilot"
    assert REGION_PACKS["ke_rift"].default_currency == "KES"


def test_season_planner_compares_all_kharif_crops_and_converts_currency():
    goal = "I have 4 acres in Bahawalpur, kharif season, budget 500000"
    plan = run_season_planner(goal, include_demo_wheat=True, currency_code="USD")
    assert len(plan.economics_comparison) == 3
    ids = {row["crop_id"] for row in plan.economics_comparison}
    assert ids == {"rice", "maize", "mung_bean"}
    assert all(row["currency_code"] == "USD" for row in plan.economics_comparison)
    assert any("USD" in w and "not live FX" in w for w in plan.warnings)


def test_season_planner_parses_single_goal_and_saves_only_on_approval(tmp_path):
    db_path = tmp_path / "rehbar_test.sqlite3"
    initialize_database(db_path)

    goal = "I have 28 kanals in Sheikhupura, last crop rice, rabi season, limited water, loamy soil, budget 3 lakh"
    plan = run_season_planner(goal, include_demo_wheat=True, currency_code="PKR")

    assert plan.can_save_profile is True
    assert not plan.missing_fields
    assert Decimal(str(plan.farm_draft["acreage"])) == Decimal("3.5")
    assert plan.farm_draft["district_id"] == "sheikhupura"
    assert plan.farm_draft["seasonal_budget_pkr"] == 300000
    assert plan.economics_summary is not None
    assert len(plan.steps) == 5

    # Nothing persisted until explicit approval
    repo = FarmRepository(db_path)
    assert repo.list_profiles() == []

    saved = approve_and_save_plan(plan, owner_id=None, db_path=db_path, farm_name_override="Rehbar Demo")
    assert saved.farm_name == "Rehbar Demo"
    assert len(repo.list_profiles()) == 1


def test_season_planner_abstains_when_critical_fields_missing():
    plan = run_season_planner("I want to grow something next season", include_demo_wheat=False)
    assert plan.can_save_profile is False
    assert "district_id" in plan.missing_fields
    assert "acreage" in plan.missing_fields
    assert "seasonal_budget_pkr" in plan.missing_fields


def test_calling_session_full_guided_flow_in_urdu(tmp_path):
    db_path = tmp_path / "rehbar_call.sqlite3"
    initialize_database(db_path)

    # Create a real owner user so foreign-key/owner isolation passes
    from services.auth import create_user
    user = create_user("caller_demo", "safePass123", display_name="Demo Caller", path=db_path)

    session = start_call("ur")
    assert session.active is True
    assert len(session.transcript) == 1

    answers = [
        "سبز کھیت",
        "شیخوپورہ",
        "28 کنال",
        "چاول",
        "ربیع",
        "محدود پانی",
        "میرا مٹی",
        "3 لاکھ",
        "نہیں",
        "جی ہاں",
    ]
    for ans in answers:
        session = submit_call_turn(session, ans, owner_id=user.id, db_path=db_path)

    assert session.last_plan is not None
    assert session.ended_summary is not None
    session = end_call(session)
    assert session.active is False
    assert any(t.speaker == "rehbar" and "اللہ حافظ" in t.text for t in session.transcript)
