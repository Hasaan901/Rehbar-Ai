"""Automated unit, integration, privacy, and adversarial tests for the Agentic Upgrades."""
from __future__ import annotations

import pytest

from services.alert_engine import (
    evaluate_weather_alert,
    list_owner_alerts,
    respond_to_alert,
    trigger_outbound_alert,
)
from services.batai import (
    calculate_tenure_settlement,
    render_settlement_sheet_html,
)
from services.copilot_orchestrator import parse_farmer_utterance, run_copilot_plan
from services.govt_bridge import (
    approve_relief_dispatch,
    get_district_demand_summary,
    list_anonymized_tickets,
    list_relief_dispatches,
    scrub_pii,
    submit_crisis_ticket,
    submit_demand_signal,
)
from services.regions import get_default_region_id, get_region_pack, list_region_ids
from services.watchdog_agent import run_watchdog_check
from storage.extension_tables import get_farm_tenure, set_farm_tenure


# ---------------------------------------------------------------------------
# 1. Config-driven Regional Packs (Pakistan <-> UAE)
# ---------------------------------------------------------------------------

def test_regional_packs_load_pk_and_uae():
    ids = list_region_ids()
    assert "pk_punjab" in ids
    assert "ae_uae" in ids
    assert get_default_region_id() == "pk_punjab"

    pk = get_region_pack("pk_punjab")
    assert pk.currency == "PKR"
    assert pk.yield_unit == "maund"
    assert "sheikhupura" in pk.districts
    assert pk.thresholds["heatwave_c"] == 42.0

    uae = get_region_pack("ae_uae")
    assert uae.currency == "AED"
    assert "al_ain" in uae.districts
    assert uae.thresholds["heatwave_c"] == 48.0


def test_unknown_region_falls_back_to_default():
    pack = get_region_pack("nonexistent_region_xyz")
    assert pack.id == "pk_punjab"


# ---------------------------------------------------------------------------
# 2. Input & Mandi Watchdog Agent (Upgrade A)
# ---------------------------------------------------------------------------

def test_watchdog_flags_overcharge_and_underpay():
    report = run_watchdog_check(
        district_id="sheikhupura",
        crop_id="wheat",
        acreage=3.5,
        region_id="pk_punjab",
        quoted_urea_rate=5500.0,  # 1,100 PKR above 4,400 ref
        offered_mandi_rate=3200.0,  # 700 PKR below 3,900 ref
        climate_max_temp_c=44.5,
        climate_rain_24h_mm=10.0,
    )
    codes = {a.code for a in report.alerts}
    assert "UREA_OVERCHARGE" in codes
    assert "MANDI_UNDERPAY" in codes
    assert "HEATWAVE_RISK" in codes
    assert report.overall_status == "red"
    assert report.requires_human_confirmation is True
    assert report.estimated_overcharge_total == pytest.approx(1100.0 * 7.0)
    assert report.green_impact is not None
    assert report.green_impact.recommended_legume == "chickpea"
    assert "en" in report.spoken_summary and "ur" in report.spoken_summary and "pa" in report.spoken_summary


def test_watchdog_fair_rates_and_legume_bonus():
    report = run_watchdog_check(
        district_id="faisalabad",
        crop_id="chickpea",
        acreage=2.0,
        region_id="pk_punjab",
        quoted_urea_rate=4400.0,
        offered_mandi_rate=6600.0,
        climate_max_temp_c=30.0,
        climate_rain_24h_mm=5.0,
    )
    assert report.overall_status == "green"
    assert report.green_impact is not None
    assert report.green_impact.is_nitrogen_fixer is True


def test_watchdog_rejects_nonpositive_acreage():
    with pytest.raises(ValueError, match="Acreage"):
        run_watchdog_check(district_id="sheikhupura", crop_id="wheat", acreage=0)


# ---------------------------------------------------------------------------
# 3. Sharecropper (Batai 50/50) & Tenant Protection (Upgrade B)
# ---------------------------------------------------------------------------

def test_batai_50_50_split_and_html_sheet():
    settlement = calculate_tenure_settlement(
        tenure_type="batai_50_50",
        gross_revenue=400_000.0,
        total_input_cost=120_000.0,
        acreage=3.5,
        crop_id="wheat",
        district_name="Sheikhupura",
        currency="PKR",
        generated_at="2026-12-23T12:00:00Z",
    )
    assert settlement.farmer_revenue_share == 200_000.0
    assert settlement.landlord_revenue_share == 200_000.0
    assert settlement.farmer_cost_share == 60_000.0
    assert settlement.landlord_cost_share == 60_000.0
    assert settlement.farmer_net_income == 140_000.0
    assert settlement.landlord_net_income == 140_000.0
    assert settlement.verification_hash.startswith("BATAI-")

    html_ur = render_settlement_sheet_html(settlement, lang_code="ur")
    assert 'dir="rtl"' in html_ur
    assert settlement.verification_hash in html_ur
    assert "بٹائی" in html_ur


def test_lease_and_owner_settlement_math():
    lease = calculate_tenure_settlement(
        tenure_type="lease",
        gross_revenue=500_000.0,
        total_input_cost=150_000.0,
        lease_rent=100_000.0,
        acreage=4.0,
        crop_id="rice",
        district_name="Faisalabad",
    )
    assert lease.farmer_net_income == 250_000.0
    assert lease.landlord_net_income == 100_000.0

    owner = calculate_tenure_settlement(
        tenure_type="owner",
        gross_revenue=500_000.0,
        total_input_cost=150_000.0,
        acreage=4.0,
        crop_id="rice",
        district_name="Faisalabad",
    )
    assert owner.farmer_net_income == 350_000.0
    assert owner.landlord_net_income == 0.0


def test_tenure_storage_owner_isolated(tmp_path):
    db = tmp_path / "ext.sqlite3"
    set_farm_tenure(
        farm_id="farm-1",
        owner_id="user-a",
        tenure_type="batai_50_50",
        opt_in_govt_bridge=True,
        updated_at="2026-12-23T12:00:00Z",
        db_path=db,
    )
    assert get_farm_tenure("farm-1", "user-a", db_path=db)["tenure_type"] == "batai_50_50"
    assert get_farm_tenure("farm-1", "user-b", db_path=db) is None


# ---------------------------------------------------------------------------
# 4. Outbound Flood & Heatwave Voice-Call Engine (Addition 3)
# ---------------------------------------------------------------------------

def test_outbound_alert_regional_thresholds_and_human_gate(tmp_path):
    db = tmp_path / "alerts.sqlite3"
    # 45°C triggers Punjab (42°C) but NOT UAE (48°C)
    assert evaluate_weather_alert(region_id="pk_punjab", district_id="sheikhupura", forecast_max_temp_c=45.0) is not None
    assert evaluate_weather_alert(region_id="ae_uae", district_id="al_ain", forecast_max_temp_c=45.0) is None
    assert evaluate_weather_alert(region_id="ae_uae", district_id="al_ain", forecast_max_temp_c=49.0) is not None

    alert = trigger_outbound_alert(
        owner_id="farmer-1",
        region_id="pk_punjab",
        district_id="sheikhupura",
        forecast_rain_24h_mm=80.0,
        db_path=db,
    )
    assert alert is not None
    assert alert["alert_type"] == "flood_warning"
    assert alert["status"] == "pending"

    # Cross-user isolation: farmer-2 cannot see or respond to farmer-1's alert
    assert list_owner_alerts("farmer-2", db_path=db) == []
    assert respond_to_alert(alert_id=alert["id"], owner_id="farmer-2", action="acknowledge", db_path=db) is None

    # Owner responds with press 2 (escalate)
    updated = respond_to_alert(alert_id=alert["id"], owner_id="farmer-1", action="escalate", db_path=db)
    assert updated["status"] == "escalated"


# ---------------------------------------------------------------------------
# 5. Two-Way Privacy-Scrubbed Govt / Co-op Bridge (Upgrade C / Addition 4)
# ---------------------------------------------------------------------------

def test_pii_scrubber_and_two_way_govt_bridge(tmp_path):
    db = tmp_path / "govt.sqlite3"
    raw = "Flood at field of Ali Ahmed, email ali@example.com, phone 0300-1234567, CNIC 35202-1234567-1, coords 31.7167, 73.9850"
    scrubbed = scrub_pii(raw, strip_names=("Ali Ahmed",))
    assert "ali@example.com" not in scrubbed
    assert "0300-1234567" not in scrubbed
    assert "35202-1234567-1" not in scrubbed
    assert "31.7167" not in scrubbed
    assert "Ali Ahmed" not in scrubbed
    assert "[EMAIL_REDACTED]" in scrubbed
    assert "[PHONE_REDACTED]" in scrubbed
    assert "[ID_REDACTED]" in scrubbed
    assert "[COORDS_REDACTED]" in scrubbed
    assert "[NAME_REDACTED]" in scrubbed

    ticket = submit_crisis_ticket(
        owner_id="secret-owner-uuid",
        region_id="pk_punjab",
        district_id="sheikhupura",
        crisis_type="flood",
        description=raw,
        strip_names=("Ali Ahmed",),
        forecast_rain_mm=70.0,
        db_path=db,
    )
    assert "reporter_owner_id" not in ticket
    assert ticket["weather_plausibility"] == "corroborated_by_weather"

    tickets = list_anonymized_tickets(region_id="pk_punjab", db_path=db)
    assert len(tickets) == 1
    assert "reporter_owner_id" not in tickets[0]

    submit_demand_signal(
        owner_id="secret-owner-uuid",
        region_id="pk_punjab",
        district_id="sheikhupura",
        crop_id="chickpea",
        urea_bags_needed=3.0,
        dap_bags_needed=2.0,
        legume_interest=True,
        db_path=db,
    )
    summary = get_district_demand_summary("pk_punjab", db_path=db)
    assert summary[0]["district_id"] == "sheikhupura"
    assert summary[0]["total_urea_bags"] == 3.0
    assert summary[0]["legume_requests"] == 1

    dispatch = approve_relief_dispatch(
        region_id="pk_punjab",
        district_id="sheikhupura",
        relief_type="Subsidized Urea Quota",
        approved_by="Extension Officer",
        ticket_id=ticket["id"],
        db_path=db,
    )
    assert dispatch["relief_type"] == "Subsidized Urea Quota"
    assert list_anonymized_tickets("pk_punjab", db_path=db)[0]["status"] == "approved_relief"
    assert len(list_relief_dispatches("pk_punjab", "sheikhupura", db_path=db)) == 1


# ---------------------------------------------------------------------------
# 6. Voice Co-Pilot Orchestrator (Addition 1)
# ---------------------------------------------------------------------------

def test_copilot_utterance_parsing_and_orchestration():
    parsed = parse_farmer_utterance("3.5 acres wheat in Sheikhupura batai 50/50", region_id="pk_punjab")
    assert parsed.intent == "plan"
    assert parsed.district_id == "sheikhupura"
    assert parsed.crop_id == "wheat"
    assert parsed.acreage == 3.5
    assert parsed.tenure_type == "batai_50_50"

    parsed_em = parse_farmer_utterance("سیلاب فیصل آباد میں", region_id="pk_punjab")
    assert parsed_em.intent == "emergency"
    assert parsed_em.crisis_type == "flood"
    assert parsed_em.district_id == "faisalabad"

    report, settlement = run_copilot_plan(
        region_id="pk_punjab",
        district_id="sheikhupura",
        crop_id="wheat",
        acreage=3.5,
        tenure_type="batai_50_50",
        quoted_urea_rate=5500.0,
    )
    assert report.overall_status == "red"
    assert settlement.tenure_type == "batai_50_50"
    assert settlement.farmer_revenue_share == pytest.approx(settlement.landlord_revenue_share)


# ---------------------------------------------------------------------------
# 7. Default Landing Screen & Govt Portal AppTest Smoke
# ---------------------------------------------------------------------------

def test_default_landing_is_voice_copilot_and_govt_portal_renders(monkeypatch, tmp_path):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    import app
    from tests.auth_helpers import provision_and_authenticate_apptest

    db = tmp_path / "ui_smoke.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)

    test = AppTest.from_file(str(Path(app.__file__)))
    # app_mode=None verifies the TRUE default landing experience.
    user, _ = provision_and_authenticate_apptest(test, db, app_mode=None)
    test.run()
    assert not test.exception
    assert test.session_state["app_mode"] == "farmer_voice"
    rendered = "\n".join(m.value for m in test.markdown)
    assert "Rehbar Ai Voice-First Agentic Co-Pilot" in rendered

    # Verify the UAE officer view after an authorized role grant.
    from services.rbac import assign_user_role

    assign_user_role(user_id=user.id, role="government_officer", db_path=db)
    test.session_state["active_region_id"] = "ae_uae"
    test.session_state["_pending_app_mode"] = "govt_portal"
    test.run()
    assert not test.exception
    rendered_govt = "\n".join(m.value for m in test.markdown)
    assert "MOCCAE / ADAFSA" in rendered_govt
    assert "ZERO PII EXPOSED" in rendered_govt


# ---------------------------------------------------------------------------
# 8. Regression Tests for Independent QA Findings
# ---------------------------------------------------------------------------

def test_adversarial_pii_scrubbing_formats():
    cases = [
        ("Call 0300 123 4567", "0300 123 4567"),
        ("UAE +971 50 123 4567", "123 4567"),
        ("PK (+92) 300-1234567", "300-1234567"),
        ("CNIC 3520212345671", "3520212345671"),
        ("CNIC 35202 1234567 1", "1234567"),
        ("Coords 31.72, 73.99", "31.72"),
        ("lat: 31.7167 lon: 73.9850", "31.7167"),
    ]
    for raw, secret in cases:
        cleaned = scrub_pii(raw)
        assert secret not in cleaned, f"Leaked {secret!r} in {cleaned!r}"


def test_adversarial_utterance_parsing_ignores_non_area_numbers_and_html():
    assert parse_farmer_utterance("flood in 2026 near Sheikhupura wheat field").acreage == 3.5
    assert parse_farmer_utterance("5 bags urea for 3 acres wheat").acreage == 3.0
    assert parse_farmer_utterance("-5 acres wheat").acreage == 3.5
    assert parse_farmer_utterance("sheikhupura wheat 3 acres <script>alert(1)</script>").intent == "plan"


def test_watchdog_slight_dap_and_mandi_amber_alerts():
    report = run_watchdog_check(
        district_id="sheikhupura",
        crop_id="wheat",
        acreage=2.0,
        region_id="pk_punjab",
        quoted_dap_rate=12500.0,   # +4.2% above 12,000
        offered_mandi_rate=3700.0, # -5.1% below 3,900
        climate_max_temp_c=30.0,
        climate_rain_24h_mm=0.0,
    )
    codes = {a.code for a in report.alerts}
    assert "DAP_SLIGHT_MARKUP" in codes
    assert "MANDI_SLIGHT_UNDERPAY" in codes
    assert report.overall_status == "amber"
    assert report.estimated_overcharge_total == pytest.approx(500.0 * 2.0)
    assert report.estimated_underpay_total == pytest.approx(200.0 * 38.0 * 2.0)
