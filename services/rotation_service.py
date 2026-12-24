"""Local orchestration for the deterministic M05 engine."""
from __future__ import annotations

from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import mean
from typing import Any, Mapping, Sequence

import config
from engine.rotation import (analyze_rotation, load_comparison_policy, FACTOR_IDS,
                             ENGINE_VERSION, SCHEMA_VERSION, _validate_climate_for_engine)
from models.crop_identity import RECOMMENDATION_CROP_IDS, FARM_CONTEXT_CROPS
from models.climate import SeasonWindow
from models.farm_profile import ProfileValidationError, validate_profile_input
from models.rotation import FarmContextSnapshot
from services.climate import (get_historical_dataset, get_quality_report, get_seasonal_summary,
                              resolve_climate_location)
from storage.farm_repository import get_active_farm_context
from services.knowledge_base import KnowledgeBaseError, load_knowledge_base

SCENARIO_PATH = config.PROJECT_ROOT / "data/scenarios/rotation_demo.json"
WINDOWS_PATH = config.PROJECT_ROOT / "data/climate/reporting_windows.json"


@lru_cache(maxsize=2)
def load_demo_scenario(path: str = str(SCENARIO_PATH)) -> dict[str, Any]:
    try:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("The local demonstration assumptions are unavailable or malformed.") from exc
    if payload.get("schema_version") != 1 or payload.get("enabled_by_default") is not False:
        raise ValueError("Unsupported or silently enabled demonstration scenario.")
    return payload


def get_validated_active_farm(database_path: str | Path | None = None, *, owner_id: str | None = None) -> FarmContextSnapshot | None:
    profile = get_active_farm_context(database_path, owner_id=owner_id)
    if profile is None:
        return None
    validated = validate_profile_input(profile)
    # Freeze a validated input-only snapshot. No repository write methods are called.
    return FarmContextSnapshot.from_profile(profile if validated else profile)


def _window_for_season(season: str, path: str | Path = WINDOWS_PATH) -> tuple[SeasonWindow, dict[str, Any]]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    season_id = f"{season}_reporting"
    item = next((window for window in payload.get("windows", []) if window.get("season_id") == season_id), None)
    if item is None:
        raise ValueError("No approved descriptive climate reporting window is configured for this season.")
    obj = SeasonWindow(item["season_id"], item["start_month"], item["start_day"],
                       item["end_month"], item["end_day"], item["evidence_status"], item["applicability_notes"])
    return obj, item


def load_offline_climate_context(farm: FarmContextSnapshot, *, use_district_reference: bool = False,
                                 cache_dir: str | Path | None = None,
                                 climate_loader=get_historical_dataset) -> dict[str, Any]:
    """Load the farm-matching cache or verified district snapshot without network access."""
    profile_like = type("FarmLocationInput", (), {
        "id": farm.profile_id, "farm_name": farm.farm_name, "district_id": farm.district_id,
        "location_mode": farm.location_mode,
        "latitude": None if farm.latitude is None else float(farm.latitude),
        "longitude": None if farm.longitude is None else float(farm.longitude),
    })()
    location = (resolve_climate_location(farm.district_id) if use_district_reference
                else resolve_climate_location(farm.district_id, use_active_farm=True, active_farm=profile_like))
    result = climate_loader(location, offline=True, cache_dir=cache_dir)
    records = result.get("records", [])
    manifest = result.get("manifest", {})
    status = result.get("cache_status", "data_unavailable_offline")
    substituted = bool(use_district_reference and farm.location_mode == "custom_coordinates")
    try:
        window, window_record = _window_for_season(farm.next_season)
    except (OSError, json.JSONDecodeError, KeyError, ValueError):
        return {"available": False, "reason_code": "CLIMATE_DATA_UNAVAILABLE", "cache_status": status,
                "district_id": farm.district_id, "location_type": location.location_type}
    if not records:
        return {"available": False, "reason_code": "CLIMATE_DATA_UNAVAILABLE", "cache_status": status,
                "district_id": farm.district_id, "location_type": location.location_type,
                "location_substitution": {"used": substituted, "from": "custom_farm_coordinates" if substituted else None,
                                          "to": "district_reference" if substituted else None,
                                          "explicitly_selected": substituted}}
    quality = get_quality_report(result)
    required = ("T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR")
    expected_values = [quality.get(name, {}).get("expected_days", 0) for name in required]
    expected = expected_values[0] if expected_values and all(v == expected_values[0] for v in expected_values) else 0
    coverage = quality.get("dates_with_all_required_variables_valid", 0)
    if isinstance(coverage, bool) or not isinstance(coverage, int) or coverage < 0 or coverage > expected:
        coverage = 0
    seasonal = get_seasonal_summary(result, window)
    complete = seasonal.get("seasons", [])
    rain = [row["precipitation_total_mm"] for row in complete if row.get("precipitation_total_mm") is not None]
    temperature = [row["temperature_mean_c_mean"] for row in complete if row.get("temperature_mean_c_mean") is not None]
    normalized_hash = manifest.get("normalized_sha256") or manifest.get("normalized_file_sha256")
    dataset_identity = manifest.get("dataset_id") or f"{manifest.get('provider', 'unknown')}_{farm.district_id}"
    context = {
        "available": True, "dataset_identity": dataset_identity,
        "dataset_checksum": normalized_hash or sha256(json.dumps(records, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest(),
        "selected_location": farm.district_id,
        "requested_coordinates": manifest.get("requested_coordinates"),
        "district_id": farm.district_id,
        "location_type": location.location_type,
        "location_substitution": {"used": substituted,
                                  "from": "custom_farm_coordinates" if substituted else None,
                                  "to": "district_reference" if substituted else None,
                                  "explicitly_selected": substituted,
                                  "limitation_code": "DISTRICT_REFERENCE_NOT_EXACT_FARM" if substituted else None},
        "period_start": manifest.get("date_start", "2006-01-01"),
        "period_end": manifest.get("date_end", "2025-12-31"),
        "retrieved_at": manifest.get("retrieved_at"), "data_source": manifest.get("provider", "NASA POWER"),
        "cache_status": status, "historical_coverage_pct": round(100 * coverage / expected, 4) if expected else 0.0,
        "valid_required_days": coverage, "joint_valid_observation_days": coverage, "expected_days": expected,
        "season_id": window.season_id, "reporting_window": dict(window_record),
        "complete_period_count": seasonal.get("valid_season_count", len(complete)),
        "historical_precipitation_mean_mm": round(mean(rain), 4) if rain else None,
        "historical_temperature_mean_c": round(mean(temperature), 4) if temperature else None,
        "seasonal_summary": {"complete_period_count": len(complete), "precipitation_total_values_mm": rain,
                             "temperature_mean_values_c": temperature},
        "limitations": ["Descriptive regional reporting window, not crop-specific suitability.",
                        "Gridded climate exposure is not a measurement at every field.",
                        "Historical precipitation and temperature do not generate factor scores."],
    }
    return context


def compare_farm_rotation(
    farm: FarmContextSnapshot | None, *, intended_crop_id: str | None,
    analysis_mode: str, climate_context: Mapping[str, Any] | None,
    scenario: Mapping[str, Any] | None = None, scenario_assumptions: Sequence[Mapping[str, Any]] = (),
    assumptions_acknowledged: bool = False, knowledge_root: str | Path | None = None,
    policy_path: str | Path | None = None,
) -> dict[str, Any]:
    if farm is None:
        return {"schema_version": SCHEMA_VERSION, "engine_version": ENGINE_VERSION, "analysis_mode": analysis_mode,
                "ranking_status": "ranking_unavailable", "candidate_results": [],
                "blocking_reason_codes": ["NO_ACTIVE_FARM"], "warning_codes": [],
                "limitations": ["An active validated farm profile is required for personalized comparison."]}
    knowledge = load_knowledge_base(knowledge_root) if knowledge_root else load_knowledge_base()
    policy = load_comparison_policy(policy_path) if policy_path else load_comparison_policy()
    return analyze_rotation(
        farm, intended_crop_id=intended_crop_id, knowledge_base=knowledge, climate_context=climate_context,
        analysis_mode=analysis_mode,
        scenario_id=None if scenario is None else scenario.get("scenario_id"),
        scenario_version=None if scenario is None else scenario.get("scenario_version"),
        scenario_assumptions=scenario_assumptions,
        assumptions_acknowledged=assumptions_acknowledged, policy=policy,
    )


def validate_climate_context(context: Mapping[str, Any] | None, *, farm: FarmContextSnapshot,
                             minimum_joint_coverage_pct: float = 90.0,
                             minimum_complete_periods: int = 10) -> list[str]:
    """Return engineering-policy failure codes for ranking eligibility."""
    return _validate_climate_for_engine(context, farm.to_dict(), {
        "minimum_joint_climate_coverage_pct": minimum_joint_coverage_pct,
        "minimum_complete_climate_periods": minimum_complete_periods,
    })


# Public exports are projections, not recursive copies or anonymization.
_PUBLIC_CROPS = frozenset(RECOMMENDATION_CROP_IDS)
_PUBLIC_FACTORS = frozenset(FACTOR_IDS)
_PUBLIC_REASONS = frozenset("""APPLICATION_SCOPE_ONLY ASSUMPTION_NOT_ACKNOWLEDGED
BASELINE_OUTSIDE_MVP_SCOPE CLIMATE_DATASET_INVALID CLIMATE_DATA_INSUFFICIENT
CLIMATE_DATA_UNAVAILABLE CLIMATE_LOCATION_MISMATCH CLIMATE_REPORTING_WINDOW_MISMATCH
ECONOMIC_ASSESSMENT_PENDING ESSENTIAL_FACTOR_MISSING HIGH_SCENARIO_SENSITIVITY
INCONSISTENT_FACTOR_PROVENANCE INSUFFICIENT_CANDIDATES INSUFFICIENT_WEIGHT_COVERAGE
NO_ACTIVE_FARM NO_CANDIDATES NO_CLEAR_SCENARIO_LEADER NO_COMMON_COMPARABLE_FACTORS
PREVIOUS_CROP_UNRESOLVED UNKNOWN_IRRIGATION UNKNOWN_SOIL UNSUPPORTED_AGRONOMIC_COMPUTATION
UNSUPPORTED_SEASON STALE_COMPARISON""".split())


def _public_enum(value: Any, allowed: Sequence[str] | set[str] | frozenset[str]) -> str | None:
    return value if isinstance(value, str) and value in allowed else None


def _public_enum_list(value: Any, allowed: Any) -> list[str]:
    return [item for item in value if _public_enum(item, allowed) is not None] if isinstance(value, (list, tuple)) else []


def _public_number(value: Any, low: float = 0, high: float = 100) -> int | float | None:
    return value if type(value) in (int, float) and low <= value <= high and math.isfinite(value) else None


def _public_factor_map(value: Any) -> dict[str, Any]:
    return {key: _public_number(value[key]) for key in FACTOR_IDS if key in value} if isinstance(value, Mapping) else {}


def _public_candidate(row: Mapping[str, Any]) -> dict[str, Any]:
    assessments = row.get("factor_assessments", {})
    safe_assessments = {}
    if isinstance(assessments, Mapping):
        for factor in FACTOR_IDS:
            item = assessments.get(factor)
            if not isinstance(item, Mapping):
                continue
            safe_assessments[factor] = {
                "factor_id": factor,
                "original_weight": _public_number(item.get("original_weight")),
                "score": _public_number(item.get("score")),
                "score_status": _public_enum(item.get("score_status"), {"unavailable", "descriptive_only", "hypothetical"}),
                "provenance_type": _public_enum(item.get("provenance_type"), {"sourced_descriptive", "unavailable", "synthetic_demo", "user_supplied", "explicitly_configured_policy"}),
                "evidence_status": _public_enum(item.get("evidence_status"), {"sourced", "derived", "unavailable"}),
                "reason_codes": _public_enum_list(item.get("reason_codes"), _PUBLIC_REASONS),
            }
    return {"crop_id": _public_enum(row.get("crop_id"), _PUBLIC_CROPS),
            "scenario_index": _public_number(row.get("scenario_index")),
            "weighted_contributions": _public_factor_map(row.get("weighted_contributions")),
            "factor_assessments": safe_assessments}


def _public_sensitivity(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    changes = value.get("rank_changes", [])
    safe_changes = []
    if isinstance(changes, (list, tuple)):
        for row in changes:
            if isinstance(row, Mapping):
                safe_changes.append({"crop_id": _public_enum(row.get("crop_id"), _PUBLIC_CROPS),
                                     "factor_id": _public_enum(row.get("factor_id"), _PUBLIC_FACTORS),
                                     "delta": _public_number(row.get("delta"), -100, 100),
                                     "leader_after_perturbation": _public_enum(row.get("leader_after_perturbation"), _PUBLIC_CROPS)})
    return {"evaluated_perturbation_count": _public_number(value.get("evaluated_perturbation_count"), 0, 10000),
            "perturbation_points": _public_number(value.get("perturbation_points")),
            "near_tie_margin_index_points": _public_number(value.get("near_tie_margin_index_points")),
            "leader_stable_under_tested_perturbations": value.get("leader_stable_under_tested_perturbations") if type(value.get("leader_stable_under_tested_perturbations")) is bool else None,
            "sensitive": value.get("sensitive") if type(value.get("sensitive")) is bool else None,
            "rank_changes": safe_changes}


def export_rotation_result(result: Mapping[str, Any], *, include_private_identity: bool = False) -> dict[str, Any]:
    """Reduced sharing output; numeric results may still be sensitive.

    No free text, arbitrary IDs, fingerprints, or farm/climate objects cross this
    boundary. Public research artifacts must use synthetic profiles. The explicit
    private option is for local callers only and must not be published.
    """
    if include_private_identity:
        return json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False))
    rows = result.get("candidate_results", [])
    candidates = [_public_candidate(row) for row in rows if isinstance(row, Mapping) and _public_enum(row.get("crop_id"), _PUBLIC_CROPS)] if isinstance(rows, (list, tuple)) else []
    payload = {
        "schema_version": SCHEMA_VERSION, "engine_version": ENGINE_VERSION,
        "analysis_mode": _public_enum(result.get("analysis_mode"), {"evidence_first", "hypothetical_scenario"}),
        "baseline_status": _public_enum(result.get("baseline_status"), {"not_decided", "in_mvp_scope", "outside_mvp_scope"}),
        "baseline_crop_id": _public_enum(result.get("baseline_crop_id"), _PUBLIC_CROPS),
        "previous_crop_id": _public_enum(result.get("previous_crop_id"), _PUBLIC_CROPS | frozenset(FARM_CONTEXT_CROPS)),
        "next_season": _public_enum(result.get("next_season"), {"rabi", "kharif"}),
        "candidate_results": candidates,
        "weights": _public_factor_map(result.get("weights")),
        "comparable_factor_ids": _public_enum_list(result.get("comparable_factor_ids"), _PUBLIC_FACTORS),
        "ranking_status": _public_enum(result.get("ranking_status"), {"unranked_evidence_first", "ranking_unavailable", "no_clear_scenario_leader", "conditional_scenario_leader", "sensitive_scenario"}),
        "sensitivity_report": _public_sensitivity(result.get("sensitivity_report")),
        "limitations": ["Reduced output is not anonymized. Numeric results may still be sensitive. Use synthetic profiles for public research.", "Hypothetical indices are not validated suitability or planting advice."],
    }
    for key in ("evaluated_weight_coverage", "sourced_computational_coverage", "hypothetical_coverage"):
        payload[key] = _public_number(result.get(key))
    for key in ("ordered_candidates", "tied_candidates"):
        payload[key] = _public_enum_list(result.get(key), _PUBLIC_CROPS)
    for key in ("scenario_leader", "highest_index_candidate"):
        payload[key] = _public_enum(result.get(key), _PUBLIC_CROPS)
    if payload["ranking_status"] != "conditional_scenario_leader":
        payload["scenario_leader"] = None
    for key in ("blocking_reason_codes", "warning_codes"):
        payload[key] = _public_enum_list(result.get(key), _PUBLIC_REASONS)
    return payload
