import copy
import json
import math
from pathlib import Path

import pytest

from engine.rotation import (RotationValidationError, analyze_rotation, load_comparison_policy,
                             validate_scenario_assumptions, validate_weights)
from models.crop_identity import RECOMMENDATION_CROP_IDS
from services.knowledge_base import load_knowledge_base
from services.rotation_service import export_rotation_result, load_demo_scenario


FARM = {"profile_id": "private-uuid", "farm_name": "Private farm", "district_id": "sheikhupura",
        "location_mode": "district_default", "latitude": None, "longitude": None,
        "acreage": "5", "previous_crop_id": "rice", "previous_crop_other": None,
        "next_season": "rabi", "irrigation_access": "limited", "soil_texture": "loamy",
        "soil_ph": "7", "seasonal_budget_pkr": 100000}
CLIMATE = {"available": True, "district_id": "sheikhupura", "dataset_identity": "fixture",
           "dataset_checksum": "a" * 64, "location_type":"district_reference", "selected_location":"sheikhupura",
           "period_start": "2006-01-01", "period_end": "2025-12-31", "season_id":"rabi_reporting",
           "reporting_window":{"season_id":"rabi_reporting", "start_month":11, "start_day":1, "end_month":4, "end_day":30, "crosses_year":True}, "expected_days":7305,
           "joint_valid_observation_days":7305, "historical_coverage_pct":100,
           "complete_period_count":19,"location_substitution":{"used":False}}


def scenario_rows(scores):
    rows = []
    for crop, values in scores.items():
        for factor, score in values.items():
            rows.append({"assumption_id": f"{crop}_{factor}", "crop_id": crop, "factor_id": factor,
                         "score": score, "provenance_type": "synthetic_demo", "rationale": "Visible user preference",
                         "limitations": ["Synthetic preference; not agronomic evidence."]})
    return rows


def test_supported_crop_identity_and_seasonal_candidate_scope_are_exact():
    kb = load_knowledge_base()
    assert set(RECOMMENDATION_CROP_IDS) == {"wheat", "chickpea", "mustard", "rice", "maize", "mung_bean"}
    rabi = analyze_rotation(FARM, intended_crop_id="wheat", knowledge_base=kb,
                           climate_context=CLIMATE)
    assert [item["crop_id"] for item in rabi["candidate_results"]] == ["wheat", "chickpea", "mustard"]
    assert all(item["factor_assessments"][f]["score"] is None
               for item in rabi["candidate_results"] for f in ("climate", "water", "soil", "rotation"))
    assert rabi["ranking_status"] == "unranked_evidence_first"
    assert rabi["ordered_candidates"] == []
    assert all(item["agronomic_unsuitability"] is False for item in rabi["scope_exclusions"])


def test_intended_baseline_is_separate_and_out_of_scope_is_not_replaced():
    result = analyze_rotation(FARM, intended_crop_id="rice", knowledge_base=load_knowledge_base(), climate_context=CLIMATE)
    assert result["baseline_crop_id"] == "rice"
    assert result["baseline_status"] == "outside_mvp_scope"
    assert "BASELINE_OUTSIDE_MVP_SCOPE" in result["warning_codes"]
    assert all(item["transition"]["role"] == "alternative" for item in result["candidate_results"])


def test_hypothetical_weighted_index_coverage_and_profitability_exclusion():
    scores = {
        "wheat": {"climate": 80, "water": 60, "soil": 90},
        "chickpea": {"climate": 70, "water": 80, "soil": 60},
        "mustard": {"climate": 60, "water": 70, "soil": 80},
    }
    result = analyze_rotation(FARM, intended_crop_id="wheat", knowledge_base=load_knowledge_base(),
        climate_context=CLIMATE, analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=scenario_rows(scores), assumptions_acknowledged=True)
    assert result["ranking_status"] in {"conditional_scenario_leader", "sensitive_scenario", "no_clear_scenario_leader"}
    assert result["comparable_factor_ids"] == ["climate", "water", "soil"]
    assert result["evaluated_weight_coverage"] == 75
    assert result["hypothetical_coverage"] == 75
    assert result["sourced_computational_coverage"] == 0
    by_crop = {c["crop_id"]: c for c in result["candidate_results"]}
    expected = (30 * 80 + 25 * 60 + 20 * 90) / 75
    assert by_crop["wheat"]["scenario_index"] == pytest.approx(expected)
    assert by_crop["wheat"]["weighted_contributions"] == {"climate": 24, "water": 15, "soil": 18}
    assert by_crop["wheat"]["factor_assessments"]["profitability"]["score"] is None
    assert "profitability" not in result["comparable_factor_ids"]


def test_common_factor_set_prevents_per_candidate_normalization_and_abstains_below_60():
    scores = {"wheat": {"climate": 80, "water": 50, "soil": 80},
              "chickpea": {"climate": 70, "water": 60},
              "mustard": {"climate": 60, "water": 70, "soil": 50}}
    result = analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(), climate_context=CLIMATE,
        analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=scenario_rows(scores), assumptions_acknowledged=True)
    assert result["comparable_factor_ids"] == ["climate", "water"]
    assert result["evaluated_weight_coverage"] == 55
    assert "INSUFFICIENT_WEIGHT_COVERAGE" in result["blocking_reason_codes"]
    assert result["ordered_candidates"] == []
    assert all(c["scenario_index"] is None for c in result["candidate_results"])


def test_missing_essential_factors_and_climate_cause_useful_abstention():
    scores = {crop: {"soil": 80, "rotation": 50} for crop in ("wheat", "chickpea", "mustard")}
    result = analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(), climate_context=None,
        analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=scenario_rows(scores), assumptions_acknowledged=True)
    assert {"ESSENTIAL_FACTOR_MISSING", "CLIMATE_DATA_UNAVAILABLE", "INSUFFICIENT_WEIGHT_COVERAGE"} <= set(result["blocking_reason_codes"])
    assert result["ranking_status"] == "ranking_unavailable"


def test_unacknowledged_scenario_cannot_rank():
    rows = scenario_rows({crop: {"climate": 50, "water": 50, "soil": 50} for crop in ("wheat", "chickpea", "mustard")})
    result = analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(), climate_context=CLIMATE,
        analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=rows, assumptions_acknowledged=False)
    assert "ASSUMPTION_NOT_ACKNOWLEDGED" in result["blocking_reason_codes"]
    assert result["ordered_candidates"] == []


@pytest.mark.parametrize("bad", [-0.01, 100.01, True, math.nan, math.inf, "7"])
def test_invalid_scenario_scores_are_rejected(bad):
    rows = scenario_rows({"wheat": {"climate": bad}})
    with pytest.raises(RotationValidationError):
        validate_scenario_assumptions(rows, scenario_id="test", scenario_version="1", applicable_crop_ids=["wheat"])


def test_missing_assumption_provenance_and_duplicate_entries_are_rejected():
    base = scenario_rows({"wheat": {"climate": 50}})[0]
    for field in ("assumption_id", "provenance_type", "rationale", "limitations"):
        row = dict(base); row.pop(field)
        with pytest.raises(RotationValidationError):
            validate_scenario_assumptions([row], scenario_id="t", scenario_version="1", applicable_crop_ids=["wheat"])
    with pytest.raises(RotationValidationError):
        validate_scenario_assumptions([base, dict(base)], scenario_id="t", scenario_version="1", applicable_crop_ids=["wheat"])


def test_assumptions_for_excluded_candidates_are_validated_before_ignored():
    invalid = scenario_rows({"rice": {"climate": 50}})[0]
    invalid.pop("rationale")
    with pytest.raises(RotationValidationError):
        validate_scenario_assumptions([invalid], scenario_id="t", scenario_version="1", applicable_crop_ids=["wheat"])


def test_central_weights_are_exact_and_policy_limits_are_explicit():
    policy = load_comparison_policy()
    assert policy["weight_map"] == {"climate": 30, "water": 25, "soil": 20, "profitability": 15, "rotation": 10}
    assert policy["minimum_evaluated_weight_coverage_pct"] == 60
    assert policy["essential_scenario_factors"] == ["climate", "water"]
    assert policy["profitability_available_in_m05"] is False
    bad = copy.deepcopy(policy["weights"]); bad[0]["weight"] += 1
    with pytest.raises(RotationValidationError): validate_weights(bad)
    bad = copy.deepcopy(policy["weights"]); bad[0]["weight"] = -1
    with pytest.raises(RotationValidationError): validate_weights(bad)


def test_near_tie_is_not_presented_as_a_clear_winner():
    rows = scenario_rows({"wheat": {"climate": 80, "water": 70, "soil": 70},
                          "chickpea": {"climate": 79, "water": 70, "soil": 70},
                          "mustard": {"climate": 20, "water": 30, "soil": 30}})
    result = analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(), climate_context=CLIMATE,
        analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=rows, assumptions_acknowledged=True)
    assert result["ranking_status"] == "no_clear_scenario_leader"
    assert result["scenario_leader"] is None
    assert result["highest_index_candidate"] == "wheat"
    assert set(result["tied_candidates"]) == {"wheat", "chickpea"}


def test_input_fingerprint_is_stable_and_public_result_removes_farm_identity():
    kwargs = dict(intended_crop_id="wheat", knowledge_base=load_knowledge_base(), climate_context=CLIMATE)
    one = analyze_rotation(FARM, **kwargs); two = analyze_rotation(dict(FARM), **kwargs)
    assert one["input_fingerprint"] == two["input_fingerprint"]
    public = export_rotation_result(one)
    assert "farm_context" not in public and "input_fingerprint" not in public


def test_demo_assumptions_are_disabled_until_explicit_activation_and_are_synthetic():
    demo = load_demo_scenario()
    assert demo["enabled_by_default"] is False
    assert len(demo["assumptions"]) == 24
    assert all(item["score"] is None or 0 <= item["score"] <= 100 for item in demo["assumptions"])
    assert "synthetic" in " ".join(demo["limitations"]).lower()


@pytest.mark.parametrize("key,value", [
    ("minimum_evaluated_weight_coverage_pct", -1),
    ("minimum_evaluated_weight_coverage_pct", 101),
    ("minimum_evaluated_weight_coverage_pct", math.nan),
    ("minimum_joint_climate_coverage_pct", math.inf),
    ("minimum_complete_climate_periods", 1.5),
    ("minimum_complete_climate_periods", 0),
    ("tie_tolerance", 101),
    ("near_tie_margin_index_points", 101),
    ("sensitivity_perturbation_points", 101),
    ("essential_scenario_factors", ["climate", "climate", "water"]),
    ("essential_scenario_factors", ["climate", {}]),
    ("essential_scenario_factors", []),
    ("profitability_available_in_m05", True),
    ("schema_version", 2),
    ("policy_version", " "),
])
def test_invalid_policy_rejected_at_file_and_engine_boundaries(tmp_path, key, value):
    policy = load_comparison_policy()
    policy[key] = value
    path = tmp_path / "policy.json"
    path.write_text(json.dumps(policy))
    with pytest.raises(RotationValidationError):
        load_comparison_policy(path)
    with pytest.raises(RotationValidationError):
        analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(),
                         climate_context=CLIMATE, policy=policy)


@pytest.mark.parametrize("key,value", [("scenario_id", "other"), ("scenario_version", "2"),
    ("limitations", " "), ("limitations", [None]), ("limitations", [" "]),
    ("crop_id", []), ("provenance_type", [])])
def test_malformed_assumption_metadata_rejected(key, value):
    row = scenario_rows({"wheat": {"climate": 0}})[0]
    row[key] = value
    with pytest.raises(RotationValidationError):
        validate_scenario_assumptions([row], scenario_id="test", scenario_version="1", applicable_crop_ids=["wheat"])


def test_duplicate_assignment_outside_season_rejected():
    row = scenario_rows({"rice": {"climate": 0}})[0]
    with pytest.raises(RotationValidationError):
        validate_scenario_assumptions([row, dict(row, assumption_id="different")], scenario_id="test",
                                      scenario_version="1", applicable_crop_ids=["wheat"])


def test_conflicting_weight_map_rejected():
    policy = load_comparison_policy()
    policy["weight_map"]["climate"] -= 1
    policy["weight_map"]["water"] += 1
    with pytest.raises(RotationValidationError):
        analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(),
                         climate_context=CLIMATE, policy=policy)


def test_zero_weight_denominator_abstains_even_with_zero_minimum():
    policy = load_comparison_policy()
    policy.pop("weight_map")
    for row in policy["weights"]:
        row["weight"] = 100 if row["factor_id"] == "profitability" else 0
    policy["minimum_evaluated_weight_coverage_pct"] = 0
    rows = scenario_rows({crop: {"climate": 0, "water": 0} for crop in ("wheat", "chickpea", "mustard")})
    result = analyze_rotation(FARM, intended_crop_id=None, knowledge_base=load_knowledge_base(), climate_context=CLIMATE,
        analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1", scenario_assumptions=rows,
        assumptions_acknowledged=True, policy=policy)
    assert result["scenario_leader"] is None
    assert "INSUFFICIENT_WEIGHT_COVERAGE" in result["blocking_reason_codes"]
    assert all(c["scenario_index"] is None for c in result["candidate_results"])


def test_mixed_hypothetical_provenance_preserves_common_denominator_and_export():
    rows = scenario_rows({crop: {factor: 80 if crop == "wheat" else 30
                                 for factor in ("climate", "water", "soil", "rotation")}
                          for crop in ("wheat", "chickpea", "mustard")})
    rows[0]["provenance_type"] = "user_supplied"
    rows[4]["provenance_type"] = "explicitly_configured_policy"
    result = analyze_rotation(FARM, intended_crop_id="wheat", knowledge_base=load_knowledge_base(),
        climate_context=CLIMATE, analysis_mode="hypothetical_scenario", scenario_id="test", scenario_version="1",
        scenario_assumptions=rows, assumptions_acknowledged=True)
    assert result["evaluated_weight_coverage"] == 85
    assert result["hypothetical_coverage"] == 85
    assert result["sourced_computational_coverage"] == 0
    assert result["scenario_leader"] == "wheat"
    for payload in (result, export_rotation_result(result)):
        candidates = {row["crop_id"]: row for row in payload["candidate_results"]}
        assert candidates["wheat"]["scenario_index"] == pytest.approx(80)
        assert candidates["wheat"]["factor_assessments"]["climate"]["provenance_type"] == "user_supplied"
        assert candidates["wheat"]["factor_assessments"]["water"]["provenance_type"] == "synthetic_demo"
        assert candidates["chickpea"]["factor_assessments"]["climate"]["provenance_type"] == "explicitly_configured_policy"


@pytest.mark.parametrize('changes,reason', [
    ({'complete_period_count': 0}, 'CLIMATE_DATA_INSUFFICIENT'),
    ({'joint_valid_observation_days': 73}, 'CLIMATE_DATA_INSUFFICIENT'),
    ({'season_id': 'kharif_reporting'}, 'CLIMATE_REPORTING_WINDOW_MISMATCH'),
    ({'district_id': 'faisalabad'}, 'CLIMATE_LOCATION_MISMATCH'),
    ({'dataset_checksum': 'bad'}, 'CLIMATE_DATASET_INVALID'),
])
def test_engine_rejects_insufficient_climate_context(changes, reason):
    rows = scenario_rows({crop: {factor: 90 if crop == 'wheat' else 20
                                 for factor in ('climate', 'water', 'soil', 'rotation')}
                          for crop in ('wheat', 'chickpea', 'mustard')})
    result = analyze_rotation(FARM, intended_crop_id='wheat', knowledge_base=load_knowledge_base(),
        climate_context={**CLIMATE, **changes}, analysis_mode='hypothetical_scenario',
        scenario_id='test', scenario_version='1', scenario_assumptions=rows, assumptions_acknowledged=True)
    assert reason in result['blocking_reason_codes']
    assert result['scenario_leader'] is None
    assert not result['ordered_candidates']


def test_sensitivity_clears_accepted_leader():
    rows = scenario_rows({crop: {factor: score for factor in ('climate', 'water', 'soil', 'rotation')}
                          for crop, score in [('wheat', 80), ('chickpea', 74), ('mustard', 20)]})
    result = analyze_rotation(FARM, intended_crop_id='wheat', knowledge_base=load_knowledge_base(),
        climate_context=CLIMATE, analysis_mode='hypothetical_scenario', scenario_id='test',
        scenario_version='1', scenario_assumptions=rows, assumptions_acknowledged=True)
    assert result['highest_index_candidate'] == 'wheat'
    assert result['ranking_status'] == 'sensitive_scenario'
    assert result['sensitivity_report']['rank_changes']
    assert result['scenario_leader'] is None
    policy = load_comparison_policy()
    policy['sensitivity_perturbation_points'] = 40
    changed = analyze_rotation(FARM, intended_crop_id='wheat', knowledge_base=load_knowledge_base(),
        climate_context=CLIMATE, analysis_mode='hypothetical_scenario', scenario_id='test',
        scenario_version='1', scenario_assumptions=rows, assumptions_acknowledged=True, policy=policy)
    assert any(change['leader_after_perturbation'] == 'chickpea' for change in changed['sensitivity_report']['rank_changes'])
    assert changed['scenario_leader'] is None


@pytest.mark.parametrize("kind,coords,sub,blocked", [
    ("custom_farm_coordinates", {"latitude":31.2,"longitude":73.9}, {}, False),
    ("custom_farm_coordinates", {"latitude":31.3,"longitude":73.9}, {}, True),
    ("custom_farm_coordinates", None, {}, True),
    ("district_reference", None, {}, True),
    ("district_reference", None, {"used":True,"explicitly_selected":False,
        "from":"custom_farm_coordinates","to":"district_reference"}, True),
    ("district_reference", None, {"used":True,"explicitly_selected":True,
        "from":"custom_farm_coordinates","to":"district_reference"}, False),
])
def test_direct_engine_custom_location_identity(kind, coords, sub, blocked):
    farm = {**FARM, "location_mode":"custom_coordinates", "latitude":"31.2", "longitude":"73.9"}
    climate = {**CLIMATE, "location_type":kind, "requested_coordinates":coords,
               "location_substitution":sub}
    rows = scenario_rows({crop: {"climate":80,"water":70,"soil":60}
                          for crop in ("wheat","chickpea","mustard")})
    result = analyze_rotation(farm, intended_crop_id=None, knowledge_base=load_knowledge_base(),
        climate_context=climate, analysis_mode="hypothetical_scenario", scenario_id="test",
        scenario_version="1", scenario_assumptions=rows, assumptions_acknowledged=True)
    assert ("CLIMATE_LOCATION_MISMATCH" in result["blocking_reason_codes"]) == blocked
    if blocked:
        assert not result["ordered_candidates"]
        assert result["scenario_leader"] is None
    else:
        assert result["evaluated_weight_coverage"] == 75
        assert result["ordered_candidates"]
