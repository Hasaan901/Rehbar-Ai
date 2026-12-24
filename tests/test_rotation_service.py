import json

import pytest

from models.rotation import FarmContextSnapshot
from models.farm_profile import validate_profile_input
from services.rotation_service import (compare_farm_rotation, export_rotation_result, validate_climate_context,
                                       get_validated_active_farm, load_offline_climate_context)
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from services.rotation_service import load_offline_climate_context


def profile(**changes):
    values = {"farm_name": "Evidence farm", "district_id": "sheikhupura", "acreage": "2.5",
              "previous_crop": "rice", "next_season": "rabi", "irrigation_access": "limited",
              "soil_texture": "loamy", "seasonal_budget_pkr": "50000"}
    values.update(changes)
    return validate_profile_input(values)


def test_missing_active_farm_returns_explicit_structured_state(tmp_path):
    db = tmp_path / "empty.sqlite3"; initialize_database(db)
    assert get_validated_active_farm(db) is None
    result = compare_farm_rotation(None, intended_crop_id=None, analysis_mode="evidence_first", climate_context=None)
    assert result["blocking_reason_codes"] == ["NO_ACTIVE_FARM"]
    assert result["candidate_results"] == []


def test_rotation_reads_active_farm_without_modifying_saved_profile(tmp_path):
    db = tmp_path / "farm.sqlite3"; initialize_database(db)
    repo = FarmRepository(db); saved = repo.create_profile(profile())
    before = repo.get_profile(saved.id)
    snapshot = get_validated_active_farm(db)
    climate = load_offline_climate_context(snapshot, cache_dir=tmp_path / "empty-cache")
    result = compare_farm_rotation(snapshot, intended_crop_id="wheat", analysis_mode="evidence_first", climate_context=climate)
    assert result["farm_context"]["profile_id"] == saved.id
    assert result["climate_context"]["available"]
    assert result["climate_context"]["complete_period_count"] == 19
    assert result["climate_context"]["historical_coverage_pct"] == 100
    assert repo.get_profile(saved.id) == before
    assert len(repo.list_profiles()) == 1


def test_custom_coordinates_never_silently_substitute_district_and_opt_in_is_explicit(tmp_path):
    db = tmp_path / "custom.sqlite3"; initialize_database(db)
    repo = FarmRepository(db)
    saved = repo.create_profile(profile(location_mode="custom_coordinates", latitude="31.2", longitude="73.9"))
    farm = get_validated_active_farm(db)
    none = load_offline_climate_context(farm, cache_dir=tmp_path / "no-cache")
    assert not none["available"]
    assert none["location_type"] == "custom_farm_coordinates"
    assert not none.get("location_substitution", {}).get("used", False)
    district = load_offline_climate_context(farm, use_district_reference=True, cache_dir=tmp_path / "no-cache")
    assert district["available"]
    assert district["location_substitution"] == {
        "used": True, "from": "custom_farm_coordinates", "to": "district_reference",
        "explicitly_selected": True, "limitation_code": "DISTRICT_REFERENCE_NOT_EXACT_FARM"}
    assert repo.get_profile(saved.id).latitude == saved.latitude


def test_privacy_reduced_export_omits_direct_identifiers_and_coordinates():
    farm = FarmContextSnapshot("secret-id", "Secret farm", "sheikhupura", "custom_coordinates",
        "31.2", "73.9", "2", "rice", None, "rabi", "limited", "loamy", None, 50000)
    climate = {"available": False, "district_id": "sheikhupura"}
    result = compare_farm_rotation(farm, intended_crop_id=None, analysis_mode="evidence_first", climate_context=climate)
    exported = export_rotation_result(result)
    assert "farm_context" not in exported and "input_fingerprint" not in exported
    assert set(exported) <= {"schema_version", "engine_version", "comparison_id", "analysis_mode", "baseline_status", "baseline_crop_id", "previous_crop_id", "next_season", "candidate_results", "scope_exclusions", "comparable_factor_ids", "weights", "evaluated_weight_coverage", "sourced_computational_coverage", "hypothetical_coverage", "ranking_status", "ordered_candidates", "highest_index_candidate", "scenario_leader", "tied_candidates", "sensitivity_report", "blocking_reason_codes", "warning_codes", "evidence_references", "assumption_references", "limitations"}
    assert json.dumps(exported, allow_nan=False)


def test_climate_validator_blocks_insufficient_wrong_season_and_identity():
    farm = FarmContextSnapshot("id", "Farm", "sheikhupura", "district_default", None, None, "2", "rice", None, "rabi", "limited", "loamy", None, 500)
    base = {"available": True, "dataset_identity": "dataset", "dataset_checksum": "a"*64, "district_id": "sheikhupura", "selected_location": "sheikhupura", "location_type": "district_reference", "season_id": "rabi_reporting", "reporting_window": {"season_id":"rabi_reporting", "start_month":11, "start_day":1, "end_month":4, "end_day":30, "crosses_year":True}, "expected_days":1000, "joint_valid_observation_days":950, "complete_period_count":10}
    assert validate_climate_context(base, farm=farm) == []
    assert "CLIMATE_DATA_INSUFFICIENT" in validate_climate_context({**base,"joint_valid_observation_days":10}, farm=farm)
    assert "CLIMATE_DATA_INSUFFICIENT" in validate_climate_context({**base,"complete_period_count":0}, farm=farm)
    assert "CLIMATE_REPORTING_WINDOW_MISMATCH" in validate_climate_context({**base,"season_id":"kharif_reporting"}, farm=farm)
    assert "CLIMATE_LOCATION_MISMATCH" in validate_climate_context({**base,"district_id":"faisalabad"}, farm=farm)
    assert "CLIMATE_DATASET_INVALID" in validate_climate_context({**base,"dataset_checksum":"bad"}, farm=farm)
    assert "CLIMATE_DATASET_INVALID" in validate_climate_context({**base, "dataset_checksum": "!"*64}, farm=farm)
    assert validate_climate_context({**base, "dataset_checksum": "A"*64}, farm=farm) == []
    for invalid_window in (None, [], {"season_id": "rabi_reporting"},
                           {**base["reporting_window"], "start_month": 5},
                           {**base["reporting_window"], "start_day": True},
                           {**base["reporting_window"], "crosses_year": False}):
        assert "CLIMATE_REPORTING_WINDOW_MISMATCH" in validate_climate_context({**base, "reporting_window": invalid_window}, farm=farm)


def test_joint_coverage_value_not_individual_minimum():
    farm = FarmContextSnapshot("id", "Synthetic farm", "sheikhupura", "district_default",
        None, None, "2", "rice", None, "rabi", "limited", "loamy", None, 500)
    records = [
        {"date": "2024-01-01", "temperature_mean_c": 20, "temperature_max_c": 25,
         "temperature_min_c": 15, "precipitation_mm": None},
        {"date": "2024-01-02", "temperature_mean_c": None, "temperature_max_c": None,
         "temperature_min_c": None, "precipitation_mm": 1},
    ]
    dataset = {"records": records, "manifest": {"date_start": "2024-01-01", "date_end": "2024-01-02"}}
    from services.climate import get_quality_report
    quality = get_quality_report(dataset)
    assert all(quality[key]["coverage_pct"] == 50 for key in ("T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR"))
    context = load_offline_climate_context(farm, climate_loader=lambda *args, **kwargs: dataset)
    assert context["expected_days"] == 2
    assert context["joint_valid_observation_days"] == 0
    assert context["historical_coverage_pct"] == 0


def test_public_export_rejects_nested_and_free_text_identity():
    secret = "PRIVATE_NAME_COORDINATES_AND_UUID"
    result = {"comparison_id": secret, "input_fingerprint": secret,
              "farm_context": {"name": secret}, "climate_context": {"location": secret},
              "analysis_mode": "hypothetical_scenario", "ranking_status": "conditional_scenario_leader",
              "scenario_leader": "wheat", "previous_crop_id": secret,
              "assumption_references": [secret], "evidence_references": [secret], "limitations": [secret],
              "warning_codes": ["UNKNOWN_SOIL", secret, {"name": secret}],
              "weights": {"climate": 30, secret: 70, "water": {"name": secret}},
              "candidate_results": [{"crop_id": "wheat", "scenario_index": 90,
                  "documented_evidence": {"private": secret}, "transition": {"private": secret},
                  "weighted_contributions": {"climate": 27, secret: 20},
                  "factor_assessments": {"climate": {"score": 90, "provenance_type": "user_supplied",
                      "rationale": secret, "limitations": [secret], "assumption_ids": [secret],
                      "source_ids": [secret], "support": {"name": secret}, "reason_codes": [secret]}}},
                  {"crop_id": secret}],
              "sensitivity_report": {"sensitive": False, "limitations": secret,
                  "rank_changes": [{"crop_id": "wheat", "factor_id": "climate", "delta": -10,
                                    "leader_after_perturbation": secret, "private": secret}]}}
    public = export_rotation_result(result)
    assert secret not in json.dumps(public, allow_nan=False)
    assert "comparison_id" not in public and "input_fingerprint" not in public
    assert public["warning_codes"] == ["UNKNOWN_SOIL"]
    assert public["scenario_leader"] == "wheat"
    assert len(public["candidate_results"]) == 1
    assert public["candidate_results"][0]["weighted_contributions"] == {"climate": 27}
    assert public["candidate_results"][0]["factor_assessments"]["climate"]["score"] == 90
    assert export_rotation_result(result, include_private_identity=True) == result
    assert result["comparison_id"] == secret


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), -1, 101, True, "90", {"secret": "private"}])
def test_public_export_rejects_invalid_numeric_values(invalid):
    result = {"candidate_results": [{"crop_id": "wheat", "scenario_index": invalid,
              "factor_assessments": {"climate": {"score": invalid}}}],
              "evaluated_weight_coverage": invalid}
    public = export_rotation_result(result)
    assert public["evaluated_weight_coverage"] is None
    assert public["candidate_results"][0]["scenario_index"] is None
    assert public["candidate_results"][0]["factor_assessments"]["climate"]["score"] is None
    json.dumps(public, allow_nan=False)


def test_public_export_does_not_revive_stale_leader():
    public = export_rotation_result({"ranking_status": "ranking_unavailable", "scenario_leader": "wheat",
                                    "blocking_reason_codes": ["STALE_COMPARISON"]})
    assert public["scenario_leader"] is None
    assert public["blocking_reason_codes"] == ["STALE_COMPARISON"]


def test_comparison_offline_network_and_ollama_audit(monkeypatch, tmp_path):
    import requests
    import socket
    from services.rotation_service import load_demo_scenario
    attempts = []
    def deny(*args, **kwargs):
        attempts.append("network attempt")
        raise AssertionError("Comparison must remain offline")
    monkeypatch.setattr(requests.sessions.Session, "request", deny)
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket.socket, "connect_ex", deny)
    for mode in ("district_default", "custom_coordinates"):
        farm = FarmContextSnapshot("id", "Synthetic farm", "sheikhupura", mode,
            "31.2" if mode == "custom_coordinates" else None,
            "73.9" if mode == "custom_coordinates" else None,
            "2", "rice", None, "rabi", "limited", "loamy", None, 500)
        for substitute in (False, True):
            climate = load_offline_climate_context(farm, use_district_reference=substitute,
                cache_dir=tmp_path / "empty-cache")
            scenario = load_demo_scenario()
            for analysis_mode in ("evidence_first", "hypothetical_scenario"):
                result = compare_farm_rotation(farm, intended_crop_id=None,
                    analysis_mode=analysis_mode, climate_context=climate,
                    scenario=scenario, scenario_assumptions=[{**row, "provenance_type":scenario["provenance_type"], "rationale":scenario["rationale"], "limitations":scenario["limitations"]} for row in scenario["assumptions"]],
                    assumptions_acknowledged=True)
                assert result["candidate_results"]
                assert not attempts
