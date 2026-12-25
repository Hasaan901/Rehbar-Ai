"""Comprehensive tests for Rehbar AI Next-Gen platform (Stages 1-6)."""
from __future__ import annotations

import pytest

from services.auth import create_user
from services.early_warnings import generate_location_warnings, list_notifications, persist_warning_notification
from services.extension_service import (
    create_extension_assignment,
    create_support_request,
    get_regional_registration_aggregates,
    list_anonymized_pest_reports,
    list_extension_assignments,
    list_field_visits,
    list_support_messages,
    list_support_requests,
    record_field_visit,
    send_support_message,
    submit_pest_report,
    update_support_request_status,
)
from services.onboarding_service import (
    add_field,
    calculate_profile_completeness,
    complete_onboarding,
    delete_field,
    get_onboarding_profile,
    is_onboarding_completed,
    list_fields,
    parse_conversational_answer,
    save_onboarding_draft,
)
from services.rbac import assign_user_role, get_effective_role, has_permission
from services.schemes_service import list_schemes_for_farmer, save_scheme_bookmark
from storage.database import SCHEMA_VERSION, initialize_database
from storage.farm_repository import FarmRepository
from views.central_assistant import _generate_evidence_reply


def test_rbac_keeps_schema_v3_and_enforces_permissions(tmp_path):
    db = tmp_path / "nextgen.sqlite3"
    initialize_database(db)
    assert SCHEMA_VERSION == 3

    farmer = create_user("farmer1", "StrongPass!1", "Farmer One", path=db)
    officer = create_user("officer1", "StrongPass!2", "Officer One", path=db)
    worker = create_user("worker1", "StrongPass!3", "Worker One", path=db)

    assign_user_role(user_id=officer.id, role="government_officer", assigned_district="sheikhupura", db_path=db)
    assign_user_role(user_id=worker.id, role="extension_worker", assigned_district="faisalabad", db_path=db)

    assert get_effective_role(farmer, db_path=db) == "farmer"
    assert get_effective_role(officer, db_path=db) == "government_officer"
    assert get_effective_role(worker, db_path=db) == "extension_worker"

    assert has_permission("farmer", "edit_own_farm")
    assert not has_permission("farmer", "approve_relief_dispatch")
    assert has_permission("government_officer", "approve_relief_dispatch")
    assert has_permission("extension_worker", "record_field_visits")
    assert not has_permission("extension_worker", "manage_extension_assignments")


def test_onboarding_draft_consent_gps_privacy_and_sync(tmp_path):
    db = tmp_path / "onb.sqlite3"
    initialize_database(db)
    farmer = create_user("ali_farmer", "StrongPass!1", "Ali Hassan", path=db)

    # Save partial draft without GPS consent — coordinates must NOT be persisted.
    draft = save_onboarding_draft(
        farmer.id,
        {
            "full_name": "Ali Hassan",
            "district_id": "sheikhupura",
            "tehsil": "Muridke",
            "village": "Chak 12",
            "total_land_acres": 6.5,
            "land_ownership": "owner",
            "soil_type": "unknown",
            "gps_consent": False,
            "latitude": 31.7167,
            "longitude": 73.9850,
            "water_source": "canal",
            "water_availability": "limited",
            "current_crops": ["wheat"],
            "previous_crops": ["rice"],
            "farming_budget_pkr": 220000,
            "challenges": ["Water shortages"],
        },
        current_step=4,
        onboarding_mode="conversational",
        db_path=db,
    )
    assert draft["latitude"] is None
    assert draft["longitude"] is None
    assert draft["soil_type"] == "unknown"
    assert draft["onboarding_status"] == "in_progress"
    assert not is_onboarding_completed(farmer.id, db_path=db)

    pct, missing = calculate_profile_completeness(draft)
    assert pct >= 70
    assert "Resources & Livestock" in missing

    # Completion without explicit consent MUST raise ValueError.
    with pytest.raises(ValueError, match="Explicit permission"):
        complete_onboarding(farmer.id, consent_granted=False, db_path=db)

    completed = complete_onboarding(farmer.id, consent_granted=True, db_path=db)
    assert completed["onboarding_status"] == "completed"
    assert completed["consent_granted"] is True
    assert completed["linked_farm_profile_id"]
    assert is_onboarding_completed(farmer.id, db_path=db)

    # Confirm synced into authoritative M02 FarmRepository!
    repo = FarmRepository(db, owner_id=farmer.id)
    active = repo.get_active_profile()
    assert active is not None
    assert active.district_id == "sheikhupura"
    assert float(active.acreage) == pytest.approx(6.5)


def test_field_management_crud_and_isolation(tmp_path):
    db = tmp_path / "fields.sqlite3"
    initialize_database(db)
    f1 = create_user("f_one", "StrongPass!1", "F1", path=db)
    f2 = create_user("f_two", "StrongPass!2", "F2", path=db)

    rec = add_field(f1.id, field_name="North Canal Plot", acreage=3.0, current_crop="wheat", db_path=db)
    assert len(list_fields(f1.id, db_path=db)) == 1
    assert len(list_fields(f2.id, db_path=db)) == 0
    # Other farmer cannot delete f1's field.
    assert not delete_field(f2.id, rec["id"], db_path=db)
    assert delete_field(f1.id, rec["id"], db_path=db)
    assert len(list_fields(f1.id, db_path=db)) == 0


def test_conversational_parser_multilingual_and_skip():
    assert parse_conversational_answer("soil", "skip") == {"_skipped": True}
    assert parse_conversational_answer("soil", "pata nahi") == {"_skipped": True}
    loc = parse_conversational_answer("location", "شیخوپورہ, Chak 4")
    assert loc["district_id"] == "sheikhupura"
    land = parse_conversational_answer("land", "5.5 acres batai")
    assert land["total_land_acres"] == 5.5
    assert land["land_ownership"] == "tenant"
    crops = parse_conversational_answer("crops", "gandum aur chawal")
    assert "wheat" in crops["current_crops"] and "rice" in crops["current_crops"]
    fin = parse_conversational_answer("financial", "3 lakh budget")
    assert fin["farming_budget_pkr"] == 300000


def test_extension_workflows_anonymized_reports_and_regional_aggregates(tmp_path):
    db = tmp_path / "ext.sqlite3"
    initialize_database(db)
    farmer = create_user("f_ext", "StrongPass!1", "Sara Bibi", path=db)
    worker = create_user("w_ext", "StrongPass!2", "Tariq Ext", path=db)

    save_onboarding_draft(
        farmer.id,
        {
            "full_name": "Sara Bibi",
            "district_id": "faisalabad",
            "tehsil": "Jaranwala",
            "total_land_acres": 4.0,
            "soil_type": "loamy",
            "water_source": "tubewell",
            "water_availability": "limited",
            "current_crops": ["wheat", "cotton"],
        },
        db_path=db,
    )
    complete_onboarding(farmer.id, consent_granted=True, db_path=db)

    sr = create_support_request(
        owner_id=farmer.id,
        district_id="faisalabad",
        tehsil="Jaranwala",
        category="Pest / Disease",
        subject="Yellow spots on wheat",
        description="Leaves turning yellow near channel.",
        priority="high",
        db_path=db,
    )
    assert len(list_support_requests(owner_id=farmer.id, db_path=db)) == 1
    assert update_support_request_status(request_id=sr["id"], status="in_progress", assigned_worker_id=worker.id, assigned_worker_name="Tariq Ext", db_path=db)

    create_extension_assignment(worker_user_id=worker.id, worker_name="Tariq Ext", farmer_owner_id=farmer.id, district_id="faisalabad", assigned_by="Officer A", db_path=db)
    assert len(list_extension_assignments(worker_user_id=worker.id, db_path=db)) == 1

    record_field_visit(
        worker_user_id=worker.id,
        worker_name="Tariq Ext",
        farmer_owner_id=farmer.id,
        district_id="faisalabad",
        crop_observed="wheat",
        observations="Minor aphid colony observed on edge rows.",
        recommendations="Monitor threshold before spraying; encourage beneficial insects.",
        db_path=db,
    )
    assert len(list_field_visits(worker_user_id=worker.id, db_path=db)) == 1

    # Pest reports scrub PII and omit reporter_user_id.
    submit_pest_report(
        reporter_user_id=farmer.id,
        reporter_role="farmer",
        district_id="faisalabad",
        crop_id="wheat",
        issue_type="Aphids",
        symptom_summary="Call 0300-1234567 at 31.45, 73.13 near farm.",
        severity="high",
        db_path=db,
    )
    anon = list_anonymized_pest_reports(district_id="faisalabad", db_path=db)
    assert len(anon) == 1
    assert "reporter_user_id" not in anon[0]
    assert "0300-1234567" not in anon[0]["symptom_summary"]
    assert "31.45, 73.13" not in anon[0]["symptom_summary"]

    # Farmer <-> worker messages.
    send_support_message(farmer_owner_id=farmer.id, sender_user_id=worker.id, sender_role="extension_worker", sender_name="Tariq Ext", body="Visiting tomorrow morning.", db_path=db)
    assert len(list_support_messages(farmer.id, db_path=db)) == 1

    # Regional aggregates contain ZERO PII or exact GPS.
    agg = get_regional_registration_aggregates(district_id="faisalabad", db_path=db)
    assert agg["total_registered_farmers"] == 1
    assert agg["total_registered_acres"] == 4.0
    assert agg["water_shortage_farmers"] == 1
    assert "NOT total official regional statistics" in agg["data_scope_note"]
    assert "Sara Bibi" not in str(agg)


def test_schemes_warnings_and_assistant_confirmation_gate(tmp_path):
    db = tmp_path / "adv.sqlite3"
    initialize_database(db)
    farmer = create_user("f_adv", "StrongPass!1", "Adv Farmer", path=db)
    profile = {
        "district_id": "bahawalpur",
        "total_land_acres": 5.0,
        "land_ownership": "owner",
        "water_source": "tubewell",
        "water_availability": "limited",
        "soil_type": "sandy",
        "current_crops": ["cotton"],
        "farming_budget_pkr": 180000,
    }
    schemes = list_schemes_for_farmer(farmer.id, profile, db_path=db)
    assert any(s["id"] == "punjab_kissan_card" and s["match_level"] == "Potentially Relevant" for s in schemes)
    assert all("No official API integrated" in s["integration_status"] for s in schemes)
    save_scheme_bookmark(farmer.id, "punjab_kissan_card", local_status="preparing_documents", db_path=db)

    warns = generate_location_warnings(owner_id=farmer.id, district_id="bahawalpur", profile=profile)
    assert any(w["warning_type"] == "water_shortage" for w in warns)
    assert all(w["source_label"] and w["limitations"] and w["issued_date"] for w in warns)

    persist_warning_notification(
        owner_id=farmer.id,
        district_id="bahawalpur",
        warning_type="heatwave_threshold",
        severity="amber",
        title="Test Heat Advisory",
        message="Irrigate at dawn.",
        source_label="Unit test",
        limitations="Local only",
        db_path=db,
    )
    notes = list_notifications(owner_id=farmer.id, district_id="bahawalpur", db_path=db)
    assert notes[0]["sms_status"] == "not_configured_local_only"

    # Assistant MUST propose profile updates rather than auto-mutating DB.
    reply, src, proposal = _generate_evidence_reply("update my land to 9 acres", farmer.id, profile, "en")
    assert proposal == {"total_land_acres": 9.0}
    assert "confirmation" in src.lower()
    assert get_onboarding_profile(farmer.id, db_path=db) is None
