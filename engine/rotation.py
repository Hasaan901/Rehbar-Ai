"""Deterministic, Streamlit-independent M05 rotation comparison engine.

Evidence-first output is descriptive and abstains from agronomic ranking. Numeric
indices are available only from validated, explicitly acknowledged hypothetical
scenario assumptions and never imply probability or scientific suitability.
"""
from __future__ import annotations

from hashlib import sha256
import json
import math
import re
from pathlib import Path
from typing import Any, Mapping, Sequence

from models.crop_identity import RECOMMENDATION_CROP_IDS
from models.rotation import FarmContextSnapshot

ENGINE_VERSION = "1.0.1"
SCHEMA_VERSION = 1
FACTOR_IDS = ("climate", "water", "soil", "profitability", "rotation")
SCENARIO_FACTOR_IDS = tuple(f for f in FACTOR_IDS if f != "profitability")
PROVENANCE_TYPES = {"user_supplied", "synthetic_demo", "explicitly_configured_policy"}
POLICY_PATH = Path(__file__).resolve().parents[1] / "data/policies/rotation_policy.json"


class RotationValidationError(ValueError):
    """Invalid policy, request or hypothetical assumption input."""


def validate_weights(raw: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    """Validate the central original 100-point framework without normalization."""
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        raise RotationValidationError("Weights must be a list of factor/weight records.")
    result: dict[str, float] = {}
    for item in raw:
        if not isinstance(item, Mapping):
            raise RotationValidationError("Every weight entry must be an object.")
        factor = item.get("factor_id")
        weight = item.get("weight")
        if factor not in FACTOR_IDS:
            raise RotationValidationError(f"Unknown factor identifier: {factor!r}.")
        if factor in result:
            raise RotationValidationError(f"Duplicate factor identifier: {factor}.")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or not math.isfinite(float(weight)) or weight < 0:
            raise RotationValidationError(f"Weight for {factor} must be finite and nonnegative.")
        result[str(factor)] = float(weight)
    if set(result) != set(FACTOR_IDS):
        raise RotationValidationError("Weights must define every known factor exactly once.")
    if not math.isclose(sum(result.values()), 100.0, rel_tol=0, abs_tol=1e-9):
        raise RotationValidationError("Original factor weights must total exactly 100.")
    return result


def load_comparison_policy(path: str | Path = POLICY_PATH) -> dict[str, Any]:
    try:
        policy = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RotationValidationError("The local comparison policy is unavailable or malformed.") from exc
    return _validate_policy_object(policy)


def _validate_policy_object(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Apply the same validation to file-backed and direct policies."""
    if not isinstance(raw, Mapping):
        raise RotationValidationError("Comparison policy must be an object.")
    policy = dict(raw)
    if type(policy.get("schema_version", 1)) is not int or policy.get("schema_version", 1) != 1:
        raise RotationValidationError("Unsupported comparison policy schema.")
    version = policy.get("policy_version", "direct-policy")
    if not isinstance(version, str) or not version.strip():
        raise RotationValidationError("Policy version must be nonempty.")
    policy.setdefault("schema_version", 1)
    policy.setdefault("policy_version", version)
    weights = policy.get("weights")
    if weights is None and isinstance(policy.get("weight_map"), Mapping):
        weights = [{"factor_id": key, "weight": value} for key, value in policy["weight_map"].items()]
    validated = validate_weights(weights)
    if "weight_map" in policy:
        supplied = policy["weight_map"]
        if not isinstance(supplied, Mapping) or validate_weights(
            [{"factor_id": key, "weight": value} for key, value in supplied.items()]
        ) != validated:
            raise RotationValidationError("Conflicting weight representations.")
    policy["weights"] = weights
    policy["weight_map"] = validated
    essential = policy.get("essential_scenario_factors", ["climate", "water"])
    if (not isinstance(essential, list) or any(not isinstance(f, str) or f not in SCENARIO_FACTOR_IDS for f in essential)
            or len(set(essential)) != len(essential) or not {"climate", "water"} <= set(essential)):
        raise RotationValidationError("Essential factors are invalid.")
    policy["essential_scenario_factors"] = essential
    if policy.get("profitability_available_in_m05", False) is not False:
        raise RotationValidationError("Profitability must remain unavailable in M05.")
    policy["profitability_available_in_m05"] = False
    defaults = {"minimum_evaluated_weight_coverage_pct": 60, "minimum_joint_climate_coverage_pct": 90,
                "tie_tolerance": 1e-6, "near_tie_margin_index_points": 5,
                "sensitivity_perturbation_points": 10}
    for key, fallback in defaults.items():
        value = _finite_score(policy.get(key, fallback), key)
        if value is None:
            raise RotationValidationError(f"Invalid {key}.")
        policy[key] = value
    periods = policy.get("minimum_complete_climate_periods", 10)
    if type(periods) is not int or periods < 1:
        raise RotationValidationError("Minimum complete climate periods must be a positive integer.")
    policy["minimum_complete_climate_periods"] = periods
    return policy


def _finite_score(value: Any, label: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
        raise RotationValidationError(f"{label} must be a finite number from 0 to 100, or unavailable.")
    value = float(value)
    if not 0 <= value <= 100:
        raise RotationValidationError(f"{label} must be between 0 and 100.")
    return value


def validate_scenario_assumptions(
    assumptions: Sequence[Mapping[str, Any]], *, scenario_id: str, scenario_version: str,
    applicable_crop_ids: Sequence[str],
) -> dict[tuple[str, str], dict[str, Any]]:
    if any(not isinstance(v, str) or not v.strip() for v in (scenario_id, scenario_version)):
        raise RotationValidationError("Scenario identity and version are required.")
    if not isinstance(assumptions, Sequence) or isinstance(assumptions, (str, bytes)):
        raise RotationValidationError("Scenario assumptions must be a list.")
    valid_crops = set(RECOMMENDATION_CROP_IDS)
    applicable = set(applicable_crop_ids)
    result: dict[tuple[str, str], dict[str, Any]] = {}
    assumption_ids: set[str] = set()
    assignments: set[tuple[str, str]] = set()
    for source in assumptions:
        if not isinstance(source, Mapping):
            raise RotationValidationError("Each scenario assumption must be an object.")
        item = dict(source)
        crop_id, factor_id = item.get("crop_id"), item.get("factor_id")
        assumption_id = item.get("assumption_id")
        if not isinstance(crop_id, str) or crop_id not in valid_crops:
            raise RotationValidationError(f"Unknown crop identifier: {crop_id!r}.")
        if factor_id not in SCENARIO_FACTOR_IDS:
            raise RotationValidationError(f"Unknown or unavailable M05 factor: {factor_id!r}.")
        if not isinstance(assumption_id, str) or not assumption_id.strip() or assumption_id in assumption_ids:
            raise RotationValidationError("Assumption identifiers must be nonempty and unique.")
        assumption_ids.add(assumption_id)
        provenance = item.get("provenance_type")
        if not isinstance(provenance, str) or provenance not in PROVENANCE_TYPES:
            raise RotationValidationError(f"Assumption {assumption_id} has missing or invalid provenance.")
        if not isinstance(item.get("rationale"), str) or not item["rationale"].strip():
            raise RotationValidationError(f"Assumption {assumption_id} requires a rationale.")
        limitations = item.get("limitations")
        if not ((isinstance(limitations, str) and limitations.strip()) or
                (isinstance(limitations, list) and limitations and all(isinstance(v, str) and v.strip() for v in limitations))):
            raise RotationValidationError(f"Assumption {assumption_id} requires limitations.")
        for field, expected in (("scenario_id", scenario_id), ("scenario_version", scenario_version)):
            if field in item and item[field] != expected:
                raise RotationValidationError(f"Assumption {assumption_id} has inconsistent {field}.")
        key = (crop_id, factor_id)
        if key in assignments:
            raise RotationValidationError(f"Duplicate crop/factor assumption: {key}.")
        assignments.add(key)
        score = _finite_score(item.get("score"), assumption_id)
        item.update({"scenario_id": scenario_id, "scenario_version": scenario_version,
                     "score": score, "evidence_status": "prototype_assumption"})
        if crop_id not in applicable:
            continue
        key = (str(crop_id), str(factor_id))
        if key in result:
            raise RotationValidationError(f"Duplicate crop/factor assumption: {key}.")
        result[key] = item
    return result


def _stable_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return sha256(payload.encode("utf-8")).hexdigest()


def canonical_dependency_fingerprint(payload: Mapping[str, Any]) -> str:
    """Canonical local-only fingerprint shared by engine and UI freshness checks."""
    return _stable_hash(payload)


def build_dependency_payload(*, farm: Mapping[str, Any], intended_crop_id: str | None, analysis_mode: str,
                             climate_context: Mapping[str, Any] | None, knowledge_base: Any,
                             policy: Mapping[str, Any], scenario_id: str | None = None,
                             scenario_version: str | None = None, scenario_assumptions: Sequence[Mapping[str, Any]] = (),
                             assumptions_acknowledged: bool = False) -> dict[str, Any]:
    """The single canonical dependency contract used for comparison and freshness."""
    knowledge = {"crops": knowledge_base.crops, "sources": knowledge_base.sources, "rotation": knowledge_base.rotation}
    return {"farm": dict(farm), "active_farm_identity": farm.get("profile_id"),
        "intended_crop_id": intended_crop_id, "analysis_mode": analysis_mode,
        "climate": _climate_fingerprint(climate_context), "knowledge": knowledge,
        "policy": {k:v for k,v in policy.items() if k != "weight_map"},
        "effective_weights": policy.get("weight_map") or validate_weights(policy.get("weights", [])),
        "scenario_id": scenario_id, "scenario_version": scenario_version,
        "scenario_assumptions": list(scenario_assumptions),
        "assumptions_acknowledged": bool(assumptions_acknowledged), "engine_version": ENGINE_VERSION}


def _climate_fingerprint(context: Mapping[str, Any] | None) -> Any:
    if not context:
        return None
    return {key: context.get(key) for key in (
        "available", "dataset_identity", "dataset_checksum", "district_id", "location_type",
        "period_start", "period_end", "season_id", "reporting_window", "complete_period_count", "historical_coverage_pct", "joint_valid_observation_days", "expected_days",
        "location_substitution", "selected_location", "requested_coordinates",
    )}


def climate_location_matches(context: Mapping[str, Any], farm: Mapping[str, Any]) -> bool:
    """Match requested coordinates, not the provider's returned grid point."""
    if context.get("district_id") != farm.get("district_id"):
        return False
    if context.get("selected_location") != farm.get("district_id"):
        return False
    sub = context.get("location_substitution", {})
    if not isinstance(sub, Mapping):
        return False
    kind = context.get("location_type")
    mode = farm.get("location_mode")
    if mode == "district_default":
        return kind == "district_reference" and sub.get("used", False) is False
    if mode != "custom_coordinates":
        return False
    if kind == "district_reference":
        return (sub.get("used") is True and sub.get("explicitly_selected") is True
                and sub.get("from") == "custom_farm_coordinates"
                and sub.get("to") == "district_reference")
    if kind != "custom_farm_coordinates" or sub.get("used", False) is not False:
        return False
    coords = context.get("requested_coordinates")
    if not isinstance(coords, Mapping):
        return False
    try:
        from models.climate import validate_coordinates
        if any(isinstance(value, bool) for value in (
            coords.get("latitude"), coords.get("longitude"),
            farm.get("latitude"), farm.get("longitude"),
        )):
            return False
        actual = validate_coordinates(coords.get("latitude"), coords.get("longitude"))
        expected = validate_coordinates(farm.get("latitude"), farm.get("longitude"))
        return actual == expected
    except (ValueError, TypeError):
        return False


def climate_reporting_window_matches(context: Mapping[str, Any], season: Any) -> bool:
    """Require exact typed boundaries from the approved reporting-window catalog."""
    if season not in ("rabi", "kharif"):
        return False
    season_id = f"{season}_reporting"
    window = context.get("reporting_window")
    if context.get("season_id") != season_id or not isinstance(window, Mapping):
        return False
    try:
        catalog = json.loads((POLICY_PATH.parents[1] / "climate/reporting_windows.json").read_text(encoding="utf-8"))
        matches = [row for row in catalog["windows"] if row["season_id"] == season_id]
        if len(matches) != 1:
            return False
        expected = matches[0]
        keys = ("season_id", "start_month", "start_day", "end_month", "end_day", "crosses_year")
        return all(type(window.get(key)) is type(expected[key]) and window.get(key) == expected[key] for key in keys)
    except (OSError, ValueError, KeyError, TypeError):
        return False


def _validate_climate_for_engine(context: Mapping[str, Any] | None, farm: Mapping[str, Any], policy: Mapping[str, Any]) -> list[str]:
    if not context or not context.get("available"):
        return ["CLIMATE_DATA_UNAVAILABLE"]
    codes=[]
    if not isinstance(context.get("dataset_identity"),str) or not context["dataset_identity"].strip() or not isinstance(context.get("dataset_checksum"),str) or re.fullmatch(r"[0-9a-fA-F]{64}", context["dataset_checksum"]) is None:
        codes.append("CLIMATE_DATASET_INVALID")
    if not climate_location_matches(context, farm):
        codes.append("CLIMATE_LOCATION_MISMATCH")
    expected=context.get("expected_days"); valid=context.get("joint_valid_observation_days",context.get("valid_required_days"))
    if isinstance(expected,bool) or not isinstance(expected,int) or expected<=0 or isinstance(valid,bool) or not isinstance(valid,int) or not 0<=valid<=expected:
        codes.append("CLIMATE_DATASET_INVALID")
    elif 100*valid/expected < policy.get("minimum_joint_climate_coverage_pct",90): codes.append("CLIMATE_DATA_INSUFFICIENT")
    periods=context.get("complete_period_count")
    if isinstance(periods,bool) or not isinstance(periods,int) or periods < policy.get("minimum_complete_climate_periods",10): codes.append("CLIMATE_DATA_INSUFFICIENT")
    season=farm.get("next_season")
    if not climate_reporting_window_matches(context, season):
        codes.append("CLIMATE_REPORTING_WINDOW_MISMATCH")
    return sorted(set(codes))


def _candidate_order(scores: Mapping[str, float], crop_ids: Sequence[str]) -> list[str]:
    return sorted(crop_ids, key=lambda crop_id: (-scores[crop_id], crop_id))


def _indices(scores: Mapping[str, Mapping[str, float]], factor_ids: Sequence[str], weights: Mapping[str, float]) -> dict[str, float]:
    denominator = sum(weights[factor] for factor in factor_ids)
    if denominator <= 0:
        return {}
    return {crop_id: sum(weights[factor] * factors[factor] for factor in factor_ids) / denominator
            for crop_id, factors in scores.items()}


def _sensitivity(scores: Mapping[str, Mapping[str, float]], factor_ids: Sequence[str], weights: Mapping[str, float], policy: Mapping[str, Any]) -> dict[str, Any]:
    base_indices = _indices(scores, factor_ids, weights)
    if len(base_indices) < 2 or not factor_ids:
        return {"evaluated_perturbation_count": 0, "perturbation_points": policy["sensitivity_perturbation_points"],
                "leader_stable_under_tested_perturbations": None, "sensitive": False,
                "rank_changes": [], "limitations": "No comparable score matrix was available."}
    margin = float(policy["near_tie_margin_index_points"])

    def leader(values: Mapping[str, float]) -> str | None:
        ordered = _candidate_order(values, list(values))
        if len(ordered) > 1 and values[ordered[0]] - values[ordered[1]] < margin:
            return None
        return ordered[0]

    base_leader = leader(base_indices)
    perturbation = float(policy["sensitivity_perturbation_points"])
    changes = []
    evaluations = 0
    for crop_id in sorted(scores):
        for factor_id in factor_ids:
            for delta in (-perturbation, perturbation):
                altered = {cid: dict(values) for cid, values in scores.items()}
                altered[crop_id][factor_id] = min(100.0, max(0.0, altered[crop_id][factor_id] + delta))
                result = _indices(altered, factor_ids, weights)
                new_leader = leader(result)
                evaluations += 1
                if new_leader != base_leader:
                    changes.append({"crop_id": crop_id, "factor_id": factor_id, "delta": delta,
                                    "leader_after_perturbation": new_leader})
    return {"evaluated_perturbation_count": evaluations, "perturbation_points": perturbation,
            "leader_stable_under_tested_perturbations": len(changes) == 0,
            "sensitive": len(changes) > 0,
            "rank_changes": changes,
            "limitations": "One-at-a-time bounded tests only; no probabilistic or exhaustive joint uncertainty analysis.",
            "near_tie_margin_index_points": margin}


def analyze_rotation(
    farm: FarmContextSnapshot | Mapping[str, Any], *, intended_crop_id: str | None,
    knowledge_base: Any, climate_context: Mapping[str, Any] | None,
    analysis_mode: str = "evidence_first", scenario_id: str | None = None,
    scenario_version: str | None = None, scenario_assumptions: Sequence[Mapping[str, Any]] = (),
    assumptions_acknowledged: bool = False, policy: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    policy = load_comparison_policy() if policy is None else _validate_policy_object(policy)
    weights = policy.get("weight_map") or validate_weights(policy.get("weights", []))
    if analysis_mode not in {"evidence_first", "hypothetical_scenario"}:
        raise RotationValidationError("Unknown analysis mode.")
    farm_dict = farm.to_dict() if isinstance(farm, FarmContextSnapshot) else dict(farm)
    season = str(farm_dict.get("next_season", ""))
    all_crops = knowledge_base.list_supported_crops()
    all_ids = [crop["crop_id"] for crop in all_crops]
    supported = knowledge_base.list_supported_crops(season)
    candidates = [crop for crop in all_crops if crop in supported]
    candidate_ids = [crop["crop_id"] for crop in candidates]
    blocking: list[str] = []
    warnings: list[str] = []
    if season not in {"rabi", "kharif"}:
        blocking.append("UNSUPPORTED_SEASON")
    if not candidate_ids:
        blocking.append("NO_CANDIDATES")
    if intended_crop_id not in {None, "not_decided", *all_ids}:
        raise RotationValidationError("Intended crop identifier is unknown.")
    intended = None if intended_crop_id in {None, "not_decided"} else intended_crop_id
    baseline_status = "not_decided" if intended is None else ("in_mvp_scope" if intended in candidate_ids else "outside_mvp_scope")
    if baseline_status == "outside_mvp_scope":
        warnings.append("BASELINE_OUTSIDE_MVP_SCOPE")
    if farm_dict.get("previous_crop_id") in {None, "unknown", "other"}:
        warnings.append("PREVIOUS_CROP_UNRESOLVED")
    if farm_dict.get("irrigation_access") == "unknown":
        warnings.append("UNKNOWN_IRRIGATION")
    if farm_dict.get("soil_texture") == "unknown":
        warnings.append("UNKNOWN_SOIL")
    warnings.append("ECONOMIC_ASSESSMENT_PENDING")
    climate_reasons = _validate_climate_for_engine(climate_context, farm_dict, policy)
    if climate_reasons:
        warnings.extend(climate_reasons)
        warnings.append("CLIMATE_DATA_UNAVAILABLE")

    assumption_map: dict[tuple[str, str], dict[str, Any]] = {}
    if analysis_mode == "hypothetical_scenario":
        assumption_map = validate_scenario_assumptions(
            scenario_assumptions, scenario_id=scenario_id or "", scenario_version=scenario_version or "",
            applicable_crop_ids=candidate_ids,
        )

    candidate_results: list[dict[str, Any]] = []
    factor_by_candidate: dict[str, dict[str, dict[str, Any]]] = {}
    evidence_references: set[str] = set()
    for crop in candidates:
        crop_id = crop["crop_id"]
        evidence = crop.get("evidence", {})
        computational = crop.get("computational_use", {})
        factor_map: dict[str, dict[str, Any]] = {}
        for factor, evidence_key in (("climate", "temperature"), ("water", "water"), ("soil", "soil"),
                                     ("rotation", "rotation")):
            item = evidence.get(evidence_key, {})
            refs = list(item.get("source_ids", []))
            evidence_references.update(refs)
            factor_map[factor] = {
                "factor_id": factor, "original_weight": weights[factor], "score": None,
                "score_status": "unavailable" if item.get("status") == "unavailable" else "descriptive_only",
                "provenance_type": "sourced_descriptive" if item.get("status") in {"sourced", "derived"} else "unavailable",
                "evidence_status": item.get("status", "unavailable"), "source_ids": refs,
                "support": item.get("support"),
                "computational_use_allowed": bool(computational.get(evidence_key, {}).get("allowed", False)),
                "computational_use": computational.get(evidence_key, {}).get("use", "not authorized"),
                "reason_codes": ["UNSUPPORTED_AGRONOMIC_COMPUTATION"],
                "limitations": list(computational.get(evidence_key, {}).get("abstain_when", [])),
            }
        factor_map["profitability"] = {
            "factor_id": "profitability", "original_weight": weights["profitability"], "score": None,
            "score_status": "unavailable", "provenance_type": "unavailable", "evidence_status": "unavailable",
            "source_ids": [], "reason_codes": ["ECONOMIC_ASSESSMENT_PENDING"],
            "limitations": ["Crop costs, revenue and profits are calculated separately on the Farm Economics page."],
        }
        rules = [rule for rule in knowledge_base.rotation_knowledge(farm_dict.get("previous_crop_id"))
                 if rule.get("candidate_crop_id") == crop_id]
        for rule in rules:
            evidence_references.update(rule.get("source_ids", []))
            factor_map["rotation"].setdefault("rotation_considerations", []).append(rule)
        factor_by_candidate[crop_id] = factor_map
        candidate_results.append({
            "crop_id": crop_id, "scope_status": "included_in_mvp_seasonal_scope",
            "transition": {"previous_crop_id": farm_dict.get("previous_crop_id", "unknown"),
                           "next_crop_id": crop_id, "role": "baseline" if crop_id == intended else "alternative"},
            "intended_crop_status": "not_decided" if intended is None else baseline_status,
            "crop_family": crop.get("crop_family"), "crop_scope": crop.get("crop_scope"),
            "cultivation_notes": crop.get("cultivation_notes", {}),
            "growing_windows": crop.get("growing_windows", []),
            "documented_evidence": evidence, "factor_assessments": factor_map,
            "rotation_considerations": rules, "warnings": [], "limitations": [
                "Seasonal inclusion describes application scope only, not agronomic suitability.",
                "Descriptive source statements are not converted into numerical scores.",
            ], "scenario_index": None, "weighted_contributions": {},
        })
    scope_exclusions = [{"crop_id": crop["crop_id"], "scope_status": "outside_current_mvp_seasonal_scope",
                         "reason_code": "APPLICATION_SCOPE_ONLY", "agronomic_unsuitability": False}
                        for crop in all_crops if crop["crop_id"] not in candidate_ids]

    comparable: list[str] = []
    evaluated_coverage = sourced_coverage = hypothetical_coverage = 0.0
    sensitivity: dict[str, Any] | None = None
    ordered: list[str] = []
    scenario_leader: str | None = None
    highest_index_candidate: str | None = None
    tied: list[str] = []
    ranking_status = "unranked_evidence_first"
    if analysis_mode == "evidence_first":
        blocking.append("UNSUPPORTED_AGRONOMIC_COMPUTATION")
    else:
        if not assumptions_acknowledged:
            blocking.append("ASSUMPTION_NOT_ACKNOWLEDGED")
        blocking.extend(climate_reasons)
        if baseline_status == "outside_mvp_scope":
            blocking.append("BASELINE_OUTSIDE_MVP_SCOPE")
        if len(candidate_ids) < 2:
            blocking.append("INSUFFICIENT_CANDIDATES")
        provenance_by_factor: dict[str, set[str]] = {}
        for factor in SCENARIO_FACTOR_IDS:
            values = [assumption_map.get((crop_id, factor)) for crop_id in candidate_ids]
            if values and all(item is not None and item.get("score") is not None for item in values):
                provenances = {item["provenance_type"] for item in values if item is not None}
                # All validated M05 provenance types are hypothetical scores on
                # the same scale. Editing one crop does not make that factor incomparable.
                if provenances <= PROVENANCE_TYPES:
                    comparable.append(factor)
                    provenance_by_factor[factor] = provenances
                else:
                    warnings.append("INCONSISTENT_FACTOR_PROVENANCE")
        required = set(policy.get("essential_scenario_factors", []))
        if not required <= set(comparable):
            blocking.append("ESSENTIAL_FACTOR_MISSING")
        if not comparable:
            blocking.append("NO_COMMON_COMPARABLE_FACTORS")
        evaluated_coverage = sum(weights[factor] for factor in comparable)
        if evaluated_coverage <= 0 or evaluated_coverage < float(policy["minimum_evaluated_weight_coverage_pct"]):
            blocking.append("INSUFFICIENT_WEIGHT_COVERAGE")
        for crop in candidate_results:
            cid = crop["crop_id"]
            for factor in SCENARIO_FACTOR_IDS:
                item = assumption_map.get((cid, factor))
                if item is not None:
                    crop["factor_assessments"][factor].update({
                        "score": item["score"], "score_status": "hypothetical" if item["score"] is not None else "unavailable",
                        "provenance_type": item["provenance_type"], "assumption_ids": [item["assumption_id"]],
                        "scenario_id": item["scenario_id"], "scenario_version": item["scenario_version"],
                        "rationale": item["rationale"], "limitations": item["limitations"],
                    })
        # Profitability is excluded in M05 regardless of supplied input.
        if "profitability" in comparable:
            comparable.remove("profitability")
        if comparable:
            common_scores = {cid: {factor: float(assumption_map[(cid, factor)]["score"]) for factor in comparable}
                             for cid in candidate_ids}
            hypothetical_coverage = sum(weights[factor] for factor in comparable
                                        if provenance_by_factor.get(factor, set()) <= {"synthetic_demo", "user_supplied", "explicitly_configured_policy"})
            sourced_coverage = sum(weights[factor] for factor in comparable
                                   if provenance_by_factor.get(factor) == {"sourced_computation"})
            if not blocking:
                indices = _indices(common_scores, comparable, weights)
                ordered = _candidate_order(indices, candidate_ids)
                top = indices[ordered[0]]
                tied = [cid for cid in ordered if abs(indices[cid] - top) <= float(policy["tie_tolerance"])]
                near_tie = len(ordered) > 1 and top - indices[ordered[1]] < float(policy["near_tie_margin_index_points"])
                highest_index_candidate = ordered[0]
                if len(tied) > 1 or near_tie:
                    ranking_status = "no_clear_scenario_leader"
                    tied = [cid for cid in ordered if top - indices[cid] < float(policy["near_tie_margin_index_points"])]
                    warnings.append("NO_CLEAR_SCENARIO_LEADER")
                else:
                    scenario_leader = ordered[0]
                    ranking_status = "conditional_scenario_leader"
                for crop in candidate_results:
                    cid = crop["crop_id"]
                    crop["scenario_index"] = indices[cid]
                    crop["weighted_contributions"] = {factor: weights[factor] * common_scores[cid][factor] / 100.0
                                                       for factor in comparable}
                sensitivity = _sensitivity(common_scores, comparable, weights, policy)
                if sensitivity["sensitive"]:
                    ranking_status = "sensitive_scenario" if scenario_leader else "no_clear_scenario_leader"
                    scenario_leader = None
                    warnings.append("HIGH_SCENARIO_SENSITIVITY")
        if blocking:
            ranking_status = "ranking_unavailable"

    # Stable input digest excludes language and execution timestamps, but includes farm identity,
    # all relevant profile inputs, climate identity/checksum, knowledge, policy and assumptions.
    fingerprint_payload = build_dependency_payload(farm=farm_dict, intended_crop_id=intended, analysis_mode=analysis_mode,
        climate_context=climate_context, knowledge_base=knowledge_base, policy=policy, scenario_id=scenario_id,
        scenario_version=scenario_version, scenario_assumptions=scenario_assumptions,
        assumptions_acknowledged=assumptions_acknowledged)
    knowledge_digest = _stable_hash(fingerprint_payload["knowledge"])
    fingerprint = canonical_dependency_fingerprint(fingerprint_payload)
    for candidate in candidate_results:
        candidate["transition"]["description_code"] = (
            "UNKNOWN_PREVIOUS_TO_CANDIDATE" if farm_dict.get("previous_crop_id") in {None, "unknown", "other"}
            else "PREVIOUS_TO_BASELINE" if candidate["crop_id"] == intended else "PREVIOUS_TO_ALTERNATIVE")
    return {
        "schema_version": SCHEMA_VERSION, "engine_version": ENGINE_VERSION,
        "comparison_id": "rotation_" + fingerprint[:16], "input_fingerprint": fingerprint,
        "analysis_mode": analysis_mode, "farm_context": farm_dict,
        "baseline_crop_id": intended, "baseline_status": baseline_status,
        "previous_crop_id": farm_dict.get("previous_crop_id", "unknown"), "next_season": season,
        "climate_context": dict(climate_context or {"available": False}),
        "knowledge_catalog_version": knowledge_digest,
        "comparison_policy_version": policy.get("policy_version"),
        "scenario_id": scenario_id if analysis_mode == "hypothetical_scenario" else None,
        "scenario_version": scenario_version if analysis_mode == "hypothetical_scenario" else None,
        "candidate_results": candidate_results, "scope_exclusions": scope_exclusions,
        "comparable_factor_ids": comparable, "weights": weights,
        "evaluated_weight_coverage": evaluated_coverage,
        "sourced_computational_coverage": sourced_coverage,
        "hypothetical_coverage": hypothetical_coverage,
        "ranking_status": ranking_status, "ordered_candidates": ordered,
        "scenario_leader": scenario_leader, "tied_candidates": tied,
        "highest_index_candidate": highest_index_candidate,
        "sensitivity_report": sensitivity, "blocking_reason_codes": sorted(set(blocking)),
        "warning_codes": sorted(set(warnings)), "evidence_references": sorted(evidence_references),
        "assumption_references": sorted(item.get("assumption_id", "") for item in assumption_map.values()),
        "limitations": [
            "MVP seasonal inclusion is not a crop suitability determination.",
            "Historical climate is descriptive exposure and is not used as a crop-fit score.",
            "Hypothetical scores are preferences for arithmetic demonstration, not agronomic evidence.",
            "Profitability is calculated separately on the Farm Economics page.",
        ],
    }
