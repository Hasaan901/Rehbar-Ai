"""Versioned, immutable and privacy-allowlisted evidence contract for M07-A."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from types import MappingProxyType
import json
import math
import re
import unicodedata
from typing import Any, Mapping
from models.farm_profile import validate_profile_input, ProfileValidationError
from engine.rotation import climate_location_matches, climate_reporting_window_matches
from models.economic_scenarios import ScenarioId

CONTRACT_VERSION = "1.4"
DOMAINS = ("farm_profile", "knowledge_base", "climate", "rotation", "economics")
ORIGINS = frozenset({"documented", "farmer_entered", "synthetic", "forecast", "unavailable", "derived"})
RANKING_STATUSES = frozenset({"unranked_evidence_first", "ranking_unavailable", "no_clear_scenario_leader", "conditional_scenario_leader", "sensitive_scenario"})
_RANK_FIELDS = ("ordered_candidates", "scenario_leader", "tied_candidates", "highest_index_candidate")
_DEPENDENCY_FIELDS = {
    "climate": frozenset({"dataset_identity","dataset_checksum","district_id","season_id","period_start","period_end","location_mode","latitude","longitude"}),
    "knowledge_base": frozenset({"catalog_identity","catalog_version","knowledge_catalog_version"}),
    "rotation": frozenset({"dataset_identity","dataset_checksum","catalog_identity","catalog_version","knowledge_catalog_version","comparison_policy_version","analysis_mode","baseline_crop_id","candidate_crop_ids"}),
    "economics": frozenset({"result_fingerprint","base_crop_id","cultivated_acreage","scenario_ids","sensitivity_adjustment_pct","comparison_crop_ids","rotation_identity","farm_acreage"}),
}
_FACTOR_IDS = frozenset({"climate","water","soil","profitability","rotation"})

class EvidenceError(ValueError):
    """Evidence is invalid, stale, mismatched, or unsafe to expose."""

def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping): return MappingProxyType({str(k): _freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)): return tuple(_freeze(v) for v in value)
    if isinstance(value, set): return frozenset(_freeze(v) for v in value)
    return value

def _thaw(value: Any) -> Any:
    if isinstance(value, Mapping): return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)): return [_thaw(v) for v in value]
    if isinstance(value, Decimal): return str(value)
    return value

def _validate_json(value: Any, path: str = "evidence") -> None:
    if value is None or isinstance(value, (str, bool, int)): return
    if isinstance(value, Decimal):
        if not value.is_finite(): raise EvidenceError(f"Non-finite number in {path}")
        return
    if isinstance(value, float):
        if not math.isfinite(value): raise EvidenceError(f"Non-finite number in {path}")
        return
    if isinstance(value, Mapping):
        for key, child in value.items():
            if not isinstance(key, str): raise EvidenceError(f"Invalid key in {path}")
            _validate_json(child, f"{path}.{key}")
        return
    if isinstance(value, (list, tuple)):
        for index, child in enumerate(value): _validate_json(child, f"{path}[{index}]")
        return
    raise EvidenceError(f"Unsupported value in {path}: {type(value).__name__}")

def _validate_dataset_checksum(value: Any, label: str = "dataset checksum") -> str:
    if type(value) is not str or re.fullmatch(r"[0-9a-f]{64}",value) is None:
        raise EvidenceError(f"{label} must be a canonical lowercase SHA-256 string")
    return value

# Schemas are deliberately closed. Unknown fields and unknown nested keys are dropped.
# `*` allows keys only where the values themselves have a fixed schema (e.g. crop IDs).
_COMMON_PROVENANCE = {"module", "schema_version", "engine_version", "source_ids", "assumption_ids", "dataset_id", "dataset_checksum", "retrieved_at", "classification", "evidence_status", "transformation", "source_type", "provider", "cache_status", "reference_id", "recorded_at"}
_LOCAL_PROVENANCE_SCHEMA = {key:1 for key in _COMMON_PROVENANCE | {"reason_code"}}
_LOCAL_PROVENANCE_SCHEMA.update(source_ids=[1],assumption_ids=[1])
_MODEL_PROVENANCE_SCHEMA = {key:schema for key,schema in _LOCAL_PROVENANCE_SCHEMA.items() if key!="dataset_checksum"}
_DYNAMIC_KEYS = frozenset({
 "identity","crop_family","mvp_supported_seasons","growing_windows","temperature","water","soil","rotation","climate",
 "season","sowing","harvest","duration_days","previous_crop","irrigation","profitability","water_availability",
 "drainage","soil_ph","salinity","yield","production_cost","total_cost","total_revenue","net_profit",
 "total_yield","break_even_price","break_even_yield","budget_surplus","roi_pct","temperature_2m",
 "temperature_2m_max","temperature_2m_min","precipitation_sum","precipitation_probability_max","wind_speed_10m_max",
 "mean","min","max","valid_days","expected_days","coverage_pct","quality_flags","source_type",
 "status","source_ids","support","transformation","applicability_notes","allowed","use","required_inputs","abstain_when",
 "factor_id","original_weight","score","score_status","provenance_type","evidence_status","reason_codes","assumption_ids","limitations",
 "value","unit","reason_code","scenario_id","adjustments","warnings","temperature_mean_c","temperature_max_c","temperature_min_c","precipitation_mm",
 "base","adverse","favorable","selling_price","available","profit_or_loss","profit_change_from_base","budget_feasibility_changed","adjustment_pct","analysis_type","factors","scenario_count","evaluated_count","coverage_complete","profit_range","minimum","maximum","profit_difference_from_base","revenue_difference_from_base","cost_difference_from_base","additional_funding_required","loss_scenario_count","over_budget_scenario_count","comparable","leader_crop_id","tied_crop_ids","results","scenario_coverage","crop_comparison","input_provenance","economic_input","costs_per_acre","provenance_type","reference_date","source_reference","assumptions","currency","yield_unit","production_cost_per_acre","total_production_cost","expected_production_per_acre","total_expected_production","total_expected_production_kg","gross_revenue_per_acre","total_gross_revenue","net_profit_per_acre","total_net_profit","roi_percent","break_even_price_per_yield_unit","break_even_yield_per_acre","seasonal_budget_balance","land_preparation","fertilizer","irrigation","seed","labour","crop_protection","harvesting","transportation","land_rent","other","sensitivity","scenario_leader","schema_version","engine_version","crop_id","reference_date","source_types","calculation_classification","budget_feasibility","computational_use_allowed","computational_use","scope_status","transition","intended_crop_status","crop_scope","cultivation_notes","documented_evidence","rotation_considerations","warnings","factor_id","leader_after_perturbation","rank_changes","evaluated_perturbation_count","perturbation_points","leader_stable_under_tested_perturbations","sensitive","near_tie_margin_index_points","scenario_index","tied_candidates","ordered_candidates","highest_index_candidate","baseline_status","baseline_crop_id","previous_crop_id","next_season","blocking_reason_codes","evidence_references","assumption_references","evaluated_weight_coverage","sourced_computational_coverage","hypothetical_coverage","candidate_results","weighted_contributions","analysis_mode","scenario_version","scenario_id","candidate_crop_ids","comparison_policy_version","knowledge_catalog_version","dataset_identity","dataset_checksum","period_start","period_end","is_current","ranking_status","factor_assessments","sensitivity_report","reporting_window","selected_location","historical_coverage_pct","location_type","climate_context","current",
 "wheat","rice","maize","cotton","sugarcane","chickpea","mustard","mung_bean","potato","onion","tomato","favorable","adverse","base",
})
_METRIC_KEYS={"production_cost_per_acre","total_production_cost","expected_production_per_acre","total_expected_production","total_expected_production_kg","gross_revenue_per_acre","total_gross_revenue","net_profit_per_acre","total_net_profit","roi_percent","break_even_price_per_yield_unit","break_even_yield_per_acre","seasonal_budget_balance","budget_feasibility"}
_PROVENANCE_SCHEMA={"provenance_type":1,"reference_date":1,"assumptions":[1],"limitations":[1],"calculation_classification":1,"source_types":[1]}
_ECONOMIC_RESULT_SCHEMA={"schema_version":1,"crop_id":1,"acreage":1,"currency":1,"yield_unit":1,"provenance":_PROVENANCE_SCHEMA,"input_provenance":{"economic_input":_PROVENANCE_SCHEMA,"costs_per_acre":{"*":_PROVENANCE_SCHEMA}},"metrics":{"*":{"value":1,"unit":1,"available":1,"reason_code":1}}}
_SCENARIO_ITEM_SCHEMA={"available":1,"reason_code":1,"metrics":{"*":{"value":1,"unit":1,"available":1,"reason_code":1}},"assumptions":[1],"limitations":[1],"provenance":_PROVENANCE_SCHEMA,"adjustment_provenance":{"provenance_type":1,"reference_date":1}}
_SENSITIVITY_ITEM_SCHEMA={"available":1,"reason_code":1,"profit_or_loss":1,"profit_change_from_base":1,"budget_feasibility":1,"budget_feasibility_changed":1,"adjustment_pct":1}
_M05_FACTOR_SCHEMA={"factor_id":1,"original_weight":1,"score":1,"score_status":1,"provenance_type":1,"evidence_status":1,"source_ids":[1],"assumption_ids":[1],"reason_codes":[1],"limitations":[1],"support":1,"computational_use_allowed":1,"computational_use":1,"rotation_considerations":[{"previous_crop_id":1,"candidate_crop_id":1,"seasonal_context":1,"rule_type":1,"description":{"en":1,"ur":1,"pa":1},"evidence_status":1,"source_ids":[1],"applicability_limitations":1}]}
_M05_CANDIDATE_SCHEMA={"crop_id":1,"scope_status":1,"transition":{"previous_crop_id":1,"next_crop_id":1,"role":1},"intended_crop_status":1,"crop_family":1,"crop_scope":1,"cultivation_notes":{"en":1,"ur":1,"pa":1},"growing_windows":[{"window_id":1,"season":1,"activity":1,"sowing":{"start":[1],"end":[1]},"harvest":{"start":[1],"end":[1]},"typical_duration_days":{"min":1,"max":1},"source_ids":[1],"variety_assumption":1,"mvp_eligible":1,"cross_calendar_year":1}],"documented_evidence":{"*":{"status":1,"source_ids":[1],"support":1,"transformation":1,"applicability_notes":1}},"factor_assessments":{"*":_M05_FACTOR_SCHEMA},"rotation_considerations":[{"previous_crop_id":1,"candidate_crop_id":1,"seasonal_context":1,"rule_type":1,"description":{"en":1,"ur":1,"pa":1},"evidence_status":1,"source_ids":[1],"applicability_limitations":1}],"warnings":[1],"limitations":[1],"scenario_index":1,"weighted_contributions":{"*":1}}
_M05_SENSITIVITY_SCHEMA={"evaluated_perturbation_count":1,"perturbation_points":1,"leader_stable_under_tested_perturbations":1,"sensitive":1,"rank_changes":[{"crop_id":1,"factor_id":1,"delta":1,"leader_after_perturbation":1}],"limitations":1,"near_tie_margin_index_points":1}
_SCENARIO_RESULT_SCHEMA={"schema_version":1,"engine_version":1,"scenario_count":1,"evaluated_count":1,"coverage_complete":1,"scenarios":{"*":_SCENARIO_ITEM_SCHEMA},"profit_range":{"minimum":1,"maximum":1,"available":1},"profit_difference_from_base":{"*":1},"revenue_difference_from_base":{"*":1},"cost_difference_from_base":{"*":1},"additional_funding_required":{"*":1},"loss_scenario_count":1,"over_budget_scenario_count":1,"limitations":[1]}
_SCHEMAS: dict[str, Any] = {
 "farm_profile": {"district_id":1,"acreage":1,"previous_crop":1,"next_season":1,"irrigation_access":1,"soil_texture":1,"soil_ph":1,"seasonal_budget_pkr":1},
 "knowledge_base": {"catalog_identity":1,"crop_id":1,"names":{"en":1,"ur":1,"pa":1,"scientific_name":1},"crop_family":1,"mvp_supported_seasons":[1],"evidence":{"*":{"status":1,"source_ids":[1],"support":1,"transformation":1,"applicability_notes":1}},"growing_windows":[{"window_id":1,"season":1,"activity":1,"sowing":{"start":[1],"end":[1]},"harvest":{"start":[1],"end":[1]},"typical_duration_days":{"min":1,"max":1},"source_ids":[1],"variety_assumption":1,"mvp_eligible":1,"cross_calendar_year":1}],"geographical_scope":1,"computational_use":{"*":{"allowed":1,"use":1,"required_inputs":[1],"abstain_when":[1],"source_ids":[1]}},"source_ids":[1],"catalog_version":1,"unavailable_fields":[1],"rotation_rules":[{"previous_crop_id":1,"candidate_crop_id":1,"evidence_status":1,"source_ids":[1],"description":1,"applicability_limitations":[1]}]},
 "climate": {"available":1,"dataset_identity":1,"dataset_id":1,"selected_location":1,"district_id":1,"location_type":1,"period_start":1,"period_end":1,"retrieved_at":1,"data_source":1,"cache_status":1,"forecast":1,"forecast_period_start":1,"forecast_period_end":1,"forecast_retrieved_at":1,"historical_coverage_pct":1,"valid_required_days":1,"joint_valid_observation_days":1,"expected_days":1,"season_id":1,"reporting_window":{"*":1},"complete_period_count":1,"historical_precipitation_mean_mm":1,"historical_temperature_mean_c":1,"precipitation_mm":1,"seasonal_summary":{"complete_period_count":1,"precipitation_total_values_mm":[1],"temperature_mean_values_c":[1]},"forecast_values":{"*":1},"records":[{"date":1,"temperature_mean_c":1,"temperature_max_c":1,"temperature_min_c":1,"precipitation_mm":1,"precipitation_probability_pct":1,"quality_flags":[1]}],"units":{"*":1},"quality":{"*":1},"source_ids":[1],"warnings":[1],"limitations":[1],"uncertainty":[1],"location_substitution":{"used":1,"from":1,"to":1,"explicitly_selected":1,"limitation_code":1}},
 "rotation": {"schema_version":1,"engine_version":1,"analysis_mode":1,"baseline_status":1,"baseline_crop_id":1,"previous_crop_id":1,"next_season":1,"candidate_results":[_M05_CANDIDATE_SCHEMA],"scope_exclusions":[{"crop_id":1,"scope_status":1,"reason_code":1,"agronomic_unsuitability":1}],"weights":{"*":1},"comparable_factor_ids":[1],"ranking_status":1,"ordered_candidates":[1],"scenario_leader":1,"tied_candidates":[1],"highest_index_candidate":1,"evaluated_weight_coverage":1,"sourced_computational_coverage":1,"hypothetical_coverage":1,"sensitivity_report":_M05_SENSITIVITY_SCHEMA,"blocking_reason_codes":[1],"warning_codes":[1],"evidence_references":[1],"assumption_references":[1],"limitations":[1],"source_ids":[1],"knowledge_catalog_version":1,"comparison_policy_version":1,"scenario_id":1,"scenario_version":1,"provenance":{k:1 for k in _COMMON_PROVENANCE}},
 "economics": {"schema_version":1,"engine_version":1,"status":1,"synthetic":1,"calculation_classification":1,"crop_id":1,"acreage":1,"currency":1,"yield_unit":1,"base":_ECONOMIC_RESULT_SCHEMA,"metrics":{"*":{"value":1,"unit":1,"available":1,"reason_code":1}},"scenarios":_SCENARIO_RESULT_SCHEMA,"sensitivity":{"schema_version":1,"adjustment_pct":1,"analysis_type":1,"factors":{"*":{"negative":_SENSITIVITY_ITEM_SCHEMA,"positive":_SENSITIVITY_ITEM_SCHEMA}},"limitations":[1]},"crop_comparison":{"comparable":1,"leader_crop_id":1,"tied_crop_ids":[1],"results":{"*":_ECONOMIC_RESULT_SCHEMA},"scenario_coverage":{"*":_SCENARIO_RESULT_SCHEMA},"limitations":[1]},"profit_pkr":1,"unit":1,"warnings":[1],"limitations":[1],"uncertainty":[1],"assumptions":[1],"source_ids":[1],"assumption_ids":[1],"provenance":_PROVENANCE_SCHEMA}
}

def _project(value: Any, schema: Any) -> Any:
    if schema == 1:
        if isinstance(value, (Mapping, list, tuple, set, frozenset)): return None
        return value
    if isinstance(schema, dict) and isinstance(value, Mapping):
        out = {}
        for key, child in value.items():
            # Catalog content digests are dependency metadata, not model context.
            # Keep ordinary catalog release labels, but never serialize a digest.
            if key in {"catalog_version", "knowledge_catalog_version"} and isinstance(child, str) and re.fullmatch(r"[0-9a-fA-F]{64}", child):
                continue
            child_schema = schema.get(key)
            if child_schema is None and "*" in schema and key in _DYNAMIC_KEYS:
                child_schema = schema["*"]
            if child_schema is not None: out[key] = _project(child, child_schema)
        return out
    if isinstance(schema, list) and isinstance(value, (list, tuple)):
        return [_project(child, schema[0]) for child in value]
    return _thaw(value) if schema == 1 else None

def project_domain(domain: str, value: Mapping[str, Any]) -> dict[str, Any]:
    if domain not in _SCHEMAS: raise EvidenceError("Unknown evidence domain")
    projected = _project(value, _SCHEMAS[domain])
    if not isinstance(projected, dict): raise EvidenceError("Evidence must be an object")
    return projected

def authoritative_fingerprint(value: Mapping[str, Any]) -> str:
    """Digest authoritative current dependency inputs supplied by the caller."""
    if not isinstance(value, Mapping) or not value:
        raise EvidenceError("Authoritative dependency object must be a nonempty mapping")
    _validate_json(value)
    raw = json.dumps(_thaw(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()

def farm_fingerprint(farm: Mapping[str, Any]) -> str:
    return authoritative_fingerprint({"profile":project_domain("farm_profile", farm),
        "location_mode":farm.get("location_mode","district_default"),
        "latitude":farm.get("latitude"),"longitude":farm.get("longitude")})

def _nonempty_strings(value: Any) -> tuple[str, ...]:
    if not isinstance(value, (tuple, list)) or any(not isinstance(x, str) or not x.strip() for x in value):
        raise EvidenceError("Source and assumption identifiers must be nonempty strings")
    return tuple(value)

def _string_list(value: Any, label: str) -> tuple[str, ...]:
    if not isinstance(value,(tuple,list)) or any(not isinstance(x,str) for x in value):
        raise EvidenceError(f"{label} must be a list of strings")
    return tuple(value)

def _decimal_value(value: Any, label: str) -> Decimal:
    if isinstance(value,bool) or value is None: raise EvidenceError(f"{label} must be numeric")
    try: number=value if isinstance(value,Decimal) else Decimal(str(value).strip())
    except Exception as exc: raise EvidenceError(f"{label} must be numeric") from exc
    if not number.is_finite(): raise EvidenceError(f"{label} must be finite")
    return number

_NUMERIC_KEYS=frozenset({
 "acreage","farm_acreage","cultivated_acreage","seasonal_budget_pkr","soil_ph","historical_coverage_pct",
 "valid_required_days","joint_valid_observation_days","expected_days","complete_period_count",
 "historical_precipitation_mean_mm","historical_temperature_mean_c","precipitation_total_values_mm",
 "temperature_mean_values_c","temperature_mean_c","temperature_max_c","temperature_min_c","precipitation_mm",
 "precipitation_probability_pct","precipitation_probability_max","temperature_2m","temperature_2m_max","temperature_2m_min",
 "original_weight","score","scenario_index","evaluated_weight_coverage","sourced_computational_coverage","hypothetical_coverage",
 "coverage_pct","valid_days","scenario_count","evaluated_count","loss_scenario_count","over_budget_scenario_count",
 "scenario_index","profit_or_loss","profit_change_from_base","adjustment_pct","minimum","maximum","delta",
 "total_production_cost","total_expected_production","total_gross_revenue","total_net_profit","roi_percent",
 "break_even_price_per_yield_unit","break_even_yield_per_acre","seasonal_budget_balance","amount_pkr_per_acre",
 "profit_pkr","historical_precipitation_mean_mm","near_tie_margin_index_points","perturbation_points","evaluated_perturbation_count",
 "production_cost_per_acre","total_production_cost","expected_production_per_acre","total_expected_production","total_expected_production_kg","gross_revenue_per_acre","total_gross_revenue","net_profit_per_acre","total_net_profit","roi_pct","break_even_price","break_even_yield","budget_surplus","seasonal_budget_balance",
})
_INTEGER_KEYS=frozenset({"valid_required_days","joint_valid_observation_days","expected_days","complete_period_count","valid_days","scenario_count","evaluated_count","loss_scenario_count","over_budget_scenario_count","evaluated_perturbation_count"})
_PERCENT_KEYS=frozenset({"historical_coverage_pct","coverage_pct","original_weight","score","evaluated_weight_coverage","sourced_computational_coverage","hypothetical_coverage","precipitation_probability_pct","precipitation_probability_max"})

def _validate_numeric_evidence(value: Any, *, domain: str, path: str = "") -> None:
    if isinstance(value,Mapping):
        for key,child in value.items():
            here=f"{path}.{key}" if path else str(key)
            if key in {"precipitation_total_values_mm","temperature_mean_values_c","perturbation_points"} and isinstance(child,(list,tuple)):
                for index, sample in enumerate(child):
                    number=_decimal_value(sample,f"{here}[{index}]")
                    if key=="precipitation_total_values_mm" and number<0: raise EvidenceError(f"{here}[{index}] must be nonnegative")
            if key in _NUMERIC_KEYS and child is not None:
                # budget_feasibility is categorical even though its containing metric is numeric.
                if key in {"precipitation_total_values_mm","temperature_mean_values_c","perturbation_points"} and isinstance(child,(list,tuple)):
                    continue
                numeric_value=child.get("value") if isinstance(child,Mapping) and "value" in child else child
                number=_decimal_value(numeric_value,here)
                if key in {"acreage","farm_acreage","cultivated_acreage"} and number<=0: raise EvidenceError(f"{here} must be positive")
                if key=="seasonal_budget_pkr" and number<0: raise EvidenceError(f"{here} must be nonnegative")
                if key=="soil_ph" and not Decimal(0)<=number<=Decimal(14): raise EvidenceError(f"{here} is outside the pH range")
                if key in _PERCENT_KEYS and not Decimal(0)<=number<=Decimal(100): raise EvidenceError(f"{here} must be between 0 and 100")
                if key in _INTEGER_KEYS and number!=number.to_integral_value(): raise EvidenceError(f"{here} must be a whole number")
                if key in {"valid_required_days","joint_valid_observation_days","expected_days","complete_period_count","valid_days","scenario_count","evaluated_count","loss_scenario_count","over_budget_scenario_count","evaluated_perturbation_count","precipitation_mm","precipitation_sum","precipitation_total_values_mm"} and number<0: raise EvidenceError(f"{here} must be nonnegative")
            if key == "value" and isinstance(value,Mapping) and "unit" in value:
                unit=value.get("unit")
                if unit=="status":
                    if child is not None and not isinstance(child,str): raise EvidenceError(f"{here} must be a status string")
                elif child is not None: _decimal_value(child,here)
            if isinstance(child,(Mapping,list,tuple)): _validate_numeric_evidence(child,domain=domain,path=here)
    elif isinstance(value,(list,tuple)):
        for index,child in enumerate(value): _validate_numeric_evidence(child,domain=domain,path=f"{path}[{index}]")

def _validate_privacy(value: Any, private_values: tuple[str,...] = ()) -> None:
    """Fail closed on sensitive text after Unicode and separator normalization.

    Projection is the primary boundary: this validator is a second, whole-payload
    guard for untrusted text in otherwise permitted catalog and provenance fields.
    """
    strings: list[str] = []
    private_field_keys={"latitude","longitude","coordinates","requestedcoordinates","farmid","farmerid","farmname","farmername","databasepath","dependencyfingerprint","inputfingerprint","resultfingerprint","farmfingerprint","comparisonid","internalid"}
    def collect(node: Any) -> None:
        if isinstance(node, Mapping):
            for key, child in node.items():
                canonical_key=re.sub(r"[^a-z0-9]", "", str(key).casefold())
                if canonical_key in private_field_keys:
                    raise EvidenceError("Private field is not permitted in model-bound evidence")
                strings.append(str(key))
                collect(child)
        elif isinstance(node, (list, tuple, set, frozenset)):
            for child in node: collect(child)
        elif isinstance(node, str):
            strings.append(node)
    collect(value)

    def normalize(raw: str) -> str:
        normalized = unicodedata.normalize("NFKC", raw)
        chars=[]
        for char in normalized:
            if unicodedata.category(char) in {"Cf", "Cc", "Cs"}:
                continue
            try: chars.append(str(unicodedata.digit(char)))
            except (TypeError, ValueError):
                if char in {"٫", "．", "﹒"}: chars.append(".")
                elif char in {"٬", "،", "﹐", "，"}: chars.append(",")
                elif char in {"–", "—", "−", "‐", "‑", "・", "·", "‧"}: chars.append("-")
                else: chars.append(char)
        return "".join(chars).casefold()

    normalized_parts=[normalize(part) for part in strings]
    text="\n".join(normalized_parts)
    def reject_if_private_coordinate_is_text(coordinate: str) -> None:
        try: target=Decimal(normalize(str(coordinate)).strip())
        except Exception: return
        if not target.is_finite(): return
        for numeric in re.finditer(r"(?<![\w.])[+-]?\d+(?:\.\d+)?(?:e[+-]?\d+)?(?![\w.])",text,re.I):
            try: matches=Decimal(numeric.group(0)) == target
            except (InvalidOperation, ValueError): continue
            if matches: raise EvidenceError("Exact farm coordinate found in model-bound evidence")

    for private in private_values:
        if private in (None, ""):
            continue
        normalized_private=normalize(str(private).strip())
        if not normalized_private:
            continue
        name_parts=[part for part in re.split(r"[\W_]+",normalized_private) if part]
        if not name_parts:
            continue
        # Permit punctuation, whitespace or removed format characters between
        # private-name components while requiring token boundaries at both ends.
        private_pattern=r"(?<!\w)"+r"[\W_]*".join(re.escape(part) for part in name_parts)+r"(?!\w)"
        if re.search(private_pattern,text,re.I):
            raise EvidenceError("Private farmer information found in model-bound evidence")
        # Numeric private values (notably coordinates) are compared by value so
        # extra trailing zeros and scientific notation cannot evade exact-match checks.
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?",normalized_private):
            reject_if_private_coordinate_is_text(normalized_private)

    if re.search(r"(?:^|[\s\"'])/(?:users|home|private|tmp|var|volumes)/[^\s\"']+",text,re.I):
        raise EvidenceError("Filesystem path found in model-bound evidence")
    if re.search(r"\b[A-Z]:\\(?:users|home|private|tmp|var|volumes)\\[^\s\"']+",text,re.I) or re.search(r"(?:^|[\s\"'])~[/\\][^\s\"']+",text):
        raise EvidenceError("Filesystem path found in model-bound evidence")
    if re.search(r"\b[0-9a-f]{64}\b",text,re.I):
        raise EvidenceError("Internal dependency fingerprint found in model-bound evidence")
    if re.search(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",text,re.I):
        raise EvidenceError("Private identifier found in model-bound evidence")

    # Unicode compatibility normalization handles fullwidth separators; removal
    # of controls above makes tabs and zero-width separators equivalent to spaces.
    credential_words=("apikey","password","passwd","secret","accesstoken","bearer","credential","privatekey")
    credential_pattern=r"(?<!\w)(?:"+"|".join(r"[\W_]*".join(re.escape(char) for char in word) for word in credential_words)+r")(?!\w)\s*(?::|=|-)?\s*\S+"
    if re.search(credential_pattern,text,re.I):
        raise EvidenceError("Credential-like value found in model-bound evidence")
    if re.search(r"[\w.+-]+\s*(?:@|＠|\[\s*at\s*\]|\(\s*at\s*\))\s*[\w.-]+\s*(?:\.|\[\s*dot\s*\]|\(\s*dot\s*\))\s*[a-z]{2,}",text,re.I):
        raise EvidenceError("Email address found in model-bound evidence")

    # Coordinate pairs accept localized digits and decimal/comma punctuation.
    if re.search(r"(?<!\d)[+-]?\d{1,2}\.\d{1,}(?:\s*[,;/]\s*|\s+)[+-]?\d{1,3}\.\d{1,}(?!\d)",text):
        raise EvidenceError("Coordinate pair found in model-bound evidence")
    # Phone patterns require a phone-like prefix, grouping punctuation, or
    # multiple separators to avoid interpreting ordinary single measurements as phones.
    for match in re.finditer(r"(?<!\w)(?:\+|00)?[\d(][\d\s()./-]{5,}\d(?!\w)",text):
        candidate=match.group(0); digits=re.sub(r"\D", "", candidate)
        if re.fullmatch(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}",candidate.strip()):
            continue
        local_or_country_prefix=digits.startswith(("92", "03")) and 10<=len(digits)<=13
        if 7<=len(digits)<=15 and (candidate.lstrip().startswith(("+", "00", "(")) or len(re.findall(r"[\s()./-]",candidate))>=2 or local_or_country_prefix):
            raise EvidenceError("Phone number found in model-bound evidence")

@dataclass(frozen=True)
class EvidenceItem:
    domain: str
    origin: str
    data: Mapping[str, Any]
    source_ids: tuple[str, ...]
    provenance: Mapping[str, Any]
    warnings: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()
    uncertainty: tuple[str, ...] = ()

    def __post_init__(self):
        if self.domain not in DOMAINS or self.origin not in ORIGINS: raise EvidenceError("Invalid evidence domain or origin")
        if not isinstance(self.provenance, Mapping) or not self.provenance.get("module"):
            raise EvidenceError("Evidence provenance must name its source module")
        expected_module={"farm_profile":"M02","knowledge_base":"M03","climate":"M04","rotation":"M05","economics":"M06"}[self.domain]
        if self.provenance.get("module") != expected_module: raise EvidenceError("Evidence provenance module does not match its domain")
        if self.origin in {"documented", "forecast", "derived"} and not self.source_ids:
            raise EvidenceError("Documented, forecast, and derived evidence require source identifiers")
        if self.origin == "synthetic" and not self.provenance.get("assumption_ids"): raise EvidenceError("Synthetic evidence requires assumption identifiers")
        if self.origin == "unavailable" and not self.provenance.get("reason_code"):
            raise EvidenceError("Unavailable evidence requires a reason code")
        if "dataset_checksum" in self.provenance:
            _validate_dataset_checksum(self.provenance["dataset_checksum"],"provenance dataset checksum")
        if self.provenance.get("source_ids") is not None:
            provenance_sources=_nonempty_strings(self.provenance["source_ids"])
            if self.source_ids and provenance_sources != tuple(self.source_ids): raise EvidenceError("Evidence source provenance does not match source identifiers")
        if self.provenance.get("assumption_ids") is not None:
            assumptions=_nonempty_strings(self.provenance["assumption_ids"])
            object.__setattr__(self,"provenance",{**self.provenance,"assumption_ids":assumptions})
        for name in ("source_ids", "warnings", "limitations", "uncertainty"):
            object.__setattr__(self, name, _nonempty_strings(getattr(self, name)))
        object.__setattr__(self, "data", _freeze(self.data)); object.__setattr__(self, "provenance", _freeze(self.provenance))
        _validate_json(self.data); _validate_json(self.provenance)

    def to_dict(self) -> dict[str, Any]:
        return _model_evidence_item(self)

@dataclass(frozen=True)
class AssistantEvidence:
    contract_version: str
    created_at: str
    farm_fingerprint: str
    evidence: tuple[EvidenceItem, ...]
    omitted: tuple[str, ...] = ()
    dependency_fingerprints: Mapping[str, str] = field(default_factory=dict, repr=False, compare=False)
    def __post_init__(self):
        object.__setattr__(self,"evidence",tuple(self.evidence)); object.__setattr__(self,"omitted",tuple(self.omitted))
        object.__setattr__(self,"dependency_fingerprints",_freeze(self.dependency_fingerprints))
    def to_dict(self) -> dict[str, Any]:
        # The dependency digest is local invalidation metadata and never model-bound.
        return _model_payload(self)

def _model_evidence_item(item: EvidenceItem) -> dict[str,Any]:
    if type(item) is not EvidenceItem: raise EvidenceError("Evidence item type is not supported for serialization")
    raw_data=_thaw(item.data)
    if not isinstance(raw_data,Mapping): raise EvidenceError("Evidence data must be a mapping")
    projected_data=project_domain(item.domain,raw_data)
    if projected_data!=raw_data: raise EvidenceError("Evidence data contains fields outside its closed domain schema")
    raw_provenance=_thaw(item.provenance)
    if not isinstance(raw_provenance,Mapping): raise EvidenceError("Evidence provenance must be a mapping")
    unknown=set(raw_provenance)-set(_LOCAL_PROVENANCE_SCHEMA)
    if unknown: raise EvidenceError("Evidence provenance contains fields outside its closed schema")
    if "dataset_checksum" in raw_provenance:
        _validate_dataset_checksum(raw_provenance["dataset_checksum"],"provenance dataset checksum")
    projected_provenance=_project(raw_provenance,_MODEL_PROVENANCE_SCHEMA)
    expected_model_provenance={key:value for key,value in raw_provenance.items() if key!="dataset_checksum"}
    if projected_provenance!=expected_model_provenance:
        raise EvidenceError("Evidence provenance does not match its model-bound schema")
    return {"domain":item.domain,"origin":item.origin,"data":projected_data,
        "source_ids":list(_nonempty_strings(item.source_ids)),"provenance":projected_provenance,
        "warnings":list(_nonempty_strings(item.warnings)),"limitations":list(_nonempty_strings(item.limitations)),
        "uncertainty":list(_nonempty_strings(item.uncertainty))}

def _model_payload(contract: AssistantEvidence) -> dict[str,Any]:
    if type(contract) is not AssistantEvidence: raise EvidenceError("Unsupported assistant evidence contract type")
    if contract.contract_version!=CONTRACT_VERSION: raise EvidenceError("Unsupported assistant evidence contract version")
    if not isinstance(contract.created_at,str): raise EvidenceError("Evidence timestamp must be a string")
    try:
        created=datetime.fromisoformat(contract.created_at.replace("Z","+00:00"))
        if created.tzinfo is None or created.utcoffset() is None: raise ValueError
    except (ValueError,TypeError) as exc: raise EvidenceError("Evidence timestamp must be timezone-aware") from exc
    if not isinstance(contract.farm_fingerprint,str) or re.fullmatch(r"[0-9a-f]{64}",contract.farm_fingerprint) is None:
        raise EvidenceError("Local farm fingerprint is malformed")
    if not isinstance(contract.evidence,tuple): raise EvidenceError("Evidence items must be immutable")
    if not isinstance(contract.omitted,tuple) or any(domain not in DOMAINS for domain in contract.omitted) or len(set(contract.omitted))!=len(contract.omitted):
        raise EvidenceError("Omitted evidence domains are invalid")
    items=[_model_evidence_item(item) for item in contract.evidence]
    domains=[item["domain"] for item in items]
    if len(domains)!=len(set(domains)): raise EvidenceError("Evidence domains must not be duplicated")
    return {"contract_version":CONTRACT_VERSION,"created_at":contract.created_at,"evidence":items,"omitted":list(contract.omitted)}

def validate_result(result: Mapping[str, Any] | None, *, farm_id: str, expected_farm_fingerprint: str,
                    authoritative_dependencies: Mapping[str, Any], domain: str,
                    now: datetime | None = None, max_age_hours: float = 24*365) -> Mapping[str, Any]:
    if type(max_age_hours) not in (int,float) or not math.isfinite(float(max_age_hours)) or max_age_hours < 0:
        raise EvidenceError("Freshness limit must be finite and nonnegative")
    if now is not None and (not isinstance(now,datetime) or now.tzinfo is None or now.utcoffset() is None):
        raise EvidenceError("Current time must be a timezone-aware datetime")
    if not isinstance(result, Mapping): raise EvidenceError(f"Missing or malformed {domain} result")
    if result.get("status") != "valid": raise EvidenceError(f"{domain} result must have explicit valid status")
    if not isinstance(result.get("farm_id"), str) or result["farm_id"] != farm_id: raise EvidenceError("Missing or mismatched farm identity")
    if not isinstance(result.get("farm_fingerprint"), str) or result["farm_fingerprint"] != expected_farm_fingerprint:
        raise EvidenceError("Missing or mismatched farm fingerprint")
    stamp = result.get("generated_at")
    if not isinstance(stamp, str): raise EvidenceError("Result has no explicit freshness timestamp")
    try:
        when=datetime.fromisoformat(stamp.replace("Z","+00:00"))
        if when.tzinfo is None or when.utcoffset() is None: raise EvidenceError("Result timestamp must include a timezone")
        current=now or datetime.now(timezone.utc); age=(current-when).total_seconds()/3600
        if age < 0 or age > max_age_hours: raise EvidenceError("Result is stale")
    except (ValueError, TypeError) as exc: raise EvidenceError("Invalid result timestamp") from exc
    if domain not in _DEPENDENCY_FIELDS or domain not in authoritative_dependencies:
        raise EvidenceError(f"Missing authoritative current dependencies for {domain}")
    dependencies=authoritative_dependencies[domain]
    if not isinstance(dependencies,Mapping) or not dependencies:
        raise EvidenceError(f"Empty authoritative current dependencies for {domain}")
    missing=_DEPENDENCY_FIELDS[domain]-set(dependencies)
    if missing: raise EvidenceError(f"Incomplete {domain} dependencies: {', '.join(sorted(missing))}")
    expected=authoritative_fingerprint(dependencies)
    if not isinstance(result.get("dependency_fingerprint"),str) or result["dependency_fingerprint"] != expected:
        raise EvidenceError(f"{domain} result does not match authoritative current dependencies")
    _bind_result_to_dependencies(result,dependencies,domain)
    return result

def _metric_number(record: Mapping[str, Any], metric: str) -> Decimal | None:
    metrics=record.get("metrics")
    item=metrics.get(metric) if isinstance(metrics,Mapping) else None
    if isinstance(item,Mapping): item=item.get("value")
    if item is None: return None
    return _decimal_value(item,f"scenario {metric}")

def _validate_scenario_coverage(block: Any, label: str) -> None:
    if not isinstance(block,Mapping): raise EvidenceError(f"{label} scenario evidence is malformed")
    records=block.get("scenarios",{} if block.get("scenario_count")==0 else None)
    if not isinstance(records,Mapping): raise EvidenceError(f"{label} scenario records are malformed")
    count=block.get("scenario_count"); evaluated=block.get("evaluated_count")
    if type(count) is not int or type(evaluated) is not int or count<0 or count!=len(records):
        raise EvidenceError(f"{label} scenario count does not match its records")
    availability=[]
    for scenario_id,record in records.items():
        if not isinstance(scenario_id,str) or not isinstance(record,Mapping) or type(record.get("available")) is not bool:
            raise EvidenceError(f"{label} scenario availability record is invalid")
        producer_available=isinstance(record.get("provenance"),Mapping)
        if record["available"] is not producer_available:
            raise EvidenceError(f"{label} scenario availability contradicts producer result evidence")
        availability.append(producer_available)
    actual_evaluated=sum(availability)
    if evaluated!=actual_evaluated: raise EvidenceError(f"{label} evaluated count differs from actual scenario availability")
    complete=(set(records)=={item.value for item in ScenarioId} and all(availability) and
              all(_metric_number(record,"total_net_profit") is not None for record in records.values()))
    if type(block.get("coverage_complete")) is not bool or block["coverage_complete"] is not complete:
        raise EvidenceError(f"{label} coverage completion flag is inconsistent")

def _validate_economic_leader(comparison: Mapping[str,Any]) -> None:
    comparable=comparison.get("comparable")
    if type(comparable) is not bool: raise EvidenceError("M06 crop comparison comparable flag is invalid")
    results=comparison.get("results"); ties=comparison.get("tied_crop_ids"); leader=comparison.get("leader_crop_id")
    if not isinstance(results,Mapping) or not isinstance(ties,(tuple,list)) or len(ties)!=len(set(ties)):
        raise EvidenceError("M06 crop comparison ranking records are malformed")
    if not comparable:
        if leader is not None or ties: raise EvidenceError("M06 incomparable results cannot report a leader or tie")
        return
    profits={}
    for crop_id,result in results.items():
        if not isinstance(crop_id,str) or not isinstance(result,Mapping): raise EvidenceError("M06 comparison candidate is malformed")
        profit=_metric_number(result,"total_net_profit")
        if profit is None: raise EvidenceError("M06 comparable candidate is missing net-profit evidence")
        profits[crop_id]=profit
    if not profits: raise EvidenceError("M06 comparable results cannot be empty")
    best=max(profits.values()); expected_ties=sorted(crop for crop,value in profits.items() if value==best)
    expected_leader=expected_ties[0] if len(expected_ties)==1 else None
    if list(ties)!=expected_ties or leader!=expected_leader:
        raise EvidenceError("M06 crop comparison leader or ties contradict the result metrics")

def _bind_result_to_dependencies(result: Mapping[str,Any], deps: Mapping[str,Any], domain: str) -> None:
    if domain=="climate":
        for field in ("dataset_identity","dataset_checksum","district_id","season_id","period_start","period_end"):
            observed=result.get(field)
            if observed is None and field in {"dataset_identity","dataset_checksum"}: observed=result.get("dataset_id" if field=="dataset_identity" else "normalized_sha256")
            if field=="dataset_checksum":
                _validate_dataset_checksum(deps[field],"authoritative M04 dataset checksum")
                _validate_dataset_checksum(observed,"M04 result dataset checksum")
            if observed!=deps[field]: raise EvidenceError(f"Climate result {field} differs from current data")
    elif domain=="rotation":
        _validate_dataset_checksum(deps["dataset_checksum"],"authoritative M05 climate checksum")
        if result.get("input_fingerprint")!=deps["input_fingerprint"]: raise EvidenceError("M05 result fingerprint differs from current agronomic dependencies")
        current_climate=result.get("climate_context")
        if isinstance(current_climate,Mapping): _validate_dataset_checksum(current_climate.get("dataset_checksum"),"M05 climate context checksum")
        if not isinstance(current_climate,Mapping) or current_climate.get("dataset_identity")!=deps["dataset_identity"] or current_climate.get("dataset_checksum")!=deps["dataset_checksum"]:
            raise EvidenceError("M05 climate dependency differs from current climate data")
        for field,result_field in (("knowledge_catalog_version","knowledge_catalog_version"),("catalog_identity","catalog_identity"),("catalog_version","catalog_version"),("comparison_policy_version","comparison_policy_version"),("analysis_mode","analysis_mode"),("baseline_crop_id","baseline_crop_id")):
            if result.get(result_field)!=deps[field]:
                if field in {"catalog_identity","catalog_version"}:
                    continue
                raise EvidenceError(f"M05 result {field} differs from current inputs")
        ids=deps["candidate_crop_ids"]
        if not isinstance(ids,(tuple,list)) or not ids or len(ids)!=len(set(ids)) or set(ids)!={row.get("crop_id") for row in result.get("candidate_results",[]) if isinstance(row,Mapping)}:
            raise EvidenceError("M05 candidates differ from current season and catalog")
    elif domain=="economics":
        if result.get("result_fingerprint", result.get("input_fingerprint"))!=deps["result_fingerprint"]: raise EvidenceError("M06 result differs from current calculation inputs")
        base=result.get("base")
        if not isinstance(base,Mapping) or base.get("crop_id")!=deps["base_crop_id"] or _decimal_value(base.get("acreage"),"M06 acreage")!=_decimal_value(deps["cultivated_acreage"],"current cultivated acreage"):
            raise EvidenceError("M06 base result differs from current crop or acreage")
        if _decimal_value(deps["cultivated_acreage"],"M06 cultivated acreage") > _decimal_value(deps["farm_acreage"],"current farm acreage"):
            raise EvidenceError("M06 cultivated acreage exceeds total farm acreage")
        scenarios=result.get("scenarios")
        sensitivity=result.get("sensitivity")
        if not isinstance(scenarios,Mapping) or set((scenarios.get("scenarios") or {}).keys())!=set(deps["scenario_ids"]):
            raise EvidenceError("M06 scenarios differ from current scenario inputs")
        _validate_scenario_coverage(scenarios,"M06")
        if not isinstance(sensitivity,Mapping) or _decimal_value(sensitivity.get("adjustment_pct"),"M06 sensitivity")!=_decimal_value(deps["sensitivity_adjustment_pct"],"current sensitivity"):
            raise EvidenceError("M06 sensitivity differs from current inputs")
        comparison=result.get("crop_comparison")
        comparison_ids=[] if comparison is None else list((comparison.get("results") or {}).keys()) if isinstance(comparison,Mapping) else None
        if comparison_ids is None or set(comparison_ids)!=set(deps["comparison_crop_ids"]):
            raise EvidenceError("M06 crop comparison differs from current selection")
        coverage=(comparison or {}).get("scenario_coverage",{}) if isinstance(comparison,Mapping) else {}
        if not isinstance(coverage,Mapping) or set(coverage)!=set(deps["comparison_crop_ids"]):
            raise EvidenceError("M06 crop comparison scenario coverage differs from current selection")
        for crop_id, result_set in coverage.items():
            _validate_scenario_coverage(result_set,f"M06 {crop_id} comparison")
        if isinstance(comparison,Mapping): _validate_economic_leader(comparison)

def _validate_ranking(rotation: Mapping[str, Any]) -> None:
    status=rotation.get("ranking_status")
    if status not in RANKING_STATUSES: raise EvidenceError("Unsupported M05 ranking status")
    mode=rotation.get("analysis_mode")
    leader=rotation.get("scenario_leader"); ordered=rotation.get("ordered_candidates") or []
    tied=rotation.get("tied_candidates") or []; highest=rotation.get("highest_index_candidate")
    blocking=rotation.get("blocking_reason_codes") or []; warnings=rotation.get("warning_codes") or []
    rows=rotation.get("candidate_results") or []
    candidate_ids=[row.get("crop_id") for row in rows if isinstance(row,Mapping)]
    if len(candidate_ids)!=len(set(candidate_ids)) or any(not isinstance(x,str) or not re.fullmatch(r"[a-z][a-z0-9_]*",x) for x in candidate_ids):
        raise EvidenceError("M05 candidate identities are invalid or duplicated")
    if any(not isinstance(row,Mapping) or row.get("scope_status") not in {"included_in_mvp_seasonal_scope","outside_current_mvp_seasonal_scope"} for row in rows):
        raise EvidenceError("M05 candidate record is invalid")
    if any(row.get("scope_status")!="included_in_mvp_seasonal_scope" for row in rows):
        raise EvidenceError("M05 candidate results must contain only in-scope candidates")
    required_candidate_fields={"transition","factor_assessments","documented_evidence","growing_windows","warnings","limitations"}
    for row in rows:
        if not required_candidate_fields.issubset(row) or not isinstance(row.get("transition"),Mapping) or not isinstance(row.get("factor_assessments"),Mapping) or not isinstance(row.get("documented_evidence"),Mapping) or not isinstance(row.get("growing_windows"),(list,tuple)):
            raise EvidenceError("M05 candidate record is incomplete")
        for factor_id, assessment in row["factor_assessments"].items():
            if factor_id not in _FACTOR_IDS or not isinstance(assessment,Mapping) or assessment.get("factor_id")!=factor_id:
                raise EvidenceError("M05 factor assessment is invalid")
    if not isinstance(ordered,(tuple,list)) or not isinstance(tied,(tuple,list)) or (highest is not None and not isinstance(highest,str)):
        raise EvidenceError("M05 ranking fields are malformed")
    if len(ordered)!=len(set(ordered)) or len(tied)!=len(set(tied)):
        raise EvidenceError("M05 ranking contains duplicate candidate ordering")
    if any(not isinstance(x,str) or x not in candidate_ids for x in [*ordered,*tied]):
        raise EvidenceError("M05 ranking references a crop outside its candidate results")
    if blocking and status not in {"unranked_evidence_first","ranking_unavailable"}:
        raise EvidenceError("M05 active blockers prohibit a ranking")
    if leader is not None and leader not in candidate_ids: raise EvidenceError("M05 leader is not a candidate")
    if highest is not None and highest not in candidate_ids: raise EvidenceError("M05 highest-index reference is not a candidate")
    if status == "unranked_evidence_first":
        if mode != "evidence_first" or "UNSUPPORTED_AGRONOMIC_COMPUTATION" not in blocking or ordered or leader is not None or tied or highest is not None: raise EvidenceError("Evidence-first M05 output must abstain from rankings")
    elif status == "ranking_unavailable":
        if not blocking or ordered or leader is not None or tied or highest is not None: raise EvidenceError("Unavailable M05 ranking must retain blockers and no ranking")
    elif status == "no_clear_scenario_leader":
        if mode != "hypothetical_scenario" or leader is not None or len(ordered)<2 or len(tied)<2 or set(tied)!=set(ordered[:len(tied)]) or highest != ordered[0] or "NO_CLEAR_SCENARIO_LEADER" not in warnings: raise EvidenceError("No-clear-leader result violates M05 abstention invariants")
    elif status == "conditional_scenario_leader":
        if mode != "hypothetical_scenario" or not ordered or leader != ordered[0] or highest != leader or tied: raise EvidenceError("Conditional leader does not match M05 candidate order")
    elif status == "sensitive_scenario":
        if mode != "hypothetical_scenario" or leader is not None or "HIGH_SCENARIO_SENSITIVITY" not in warnings or not ordered or highest != ordered[0]: raise EvidenceError("Sensitive M05 result must abstain from leader selection")
    if status in {"conditional_scenario_leader","no_clear_scenario_leader","sensitive_scenario"}:
        if set(ordered)!=set(candidate_ids):
            raise EvidenceError("M05 ranked order must cover every eligible candidate exactly once")
        factors=rotation.get("comparable_factor_ids"); weights=rotation.get("weights")
        if not isinstance(factors,(tuple,list)) or not factors or len(factors)!=len(set(factors)) or any(f not in _FACTOR_IDS for f in factors) or not isinstance(weights,Mapping):
            raise EvidenceError("M05 ranked result is missing comparable factor evidence")
        if set(weights)!=set(_FACTOR_IDS): raise EvidenceError("M05 ranking weights do not cover the approved factor set")
        weight_values={factor:_decimal_value(weights[factor],f"M05 {factor} weight") for factor in _FACTOR_IDS}
        if any(value<0 for value in weight_values.values()) or abs(sum(weight_values.values(),Decimal(0))-Decimal(100))>Decimal("0.000001"):
            raise EvidenceError("M05 ranking weights are invalid")
        if not rotation.get("evidence_references") and not rotation.get("assumption_references"):
            raise EvidenceError("M05 ranked result has no ranking evidence references")
        indices={}
        for row in rows:
            crop_id=row["crop_id"]
            index=_decimal_value(row.get("scenario_index"),f"M05 {crop_id} scenario index")
            contributions=row.get("weighted_contributions")
            assessments=row.get("factor_assessments")
            if not isinstance(contributions,Mapping) or not isinstance(assessments,Mapping) or set(contributions)!=set(factors):
                raise EvidenceError("M05 ranked candidate is missing weighted factor contributions")
            total=Decimal(0)
            for factor in factors:
                assessment=assessments.get(factor)
                if not isinstance(assessment,Mapping): raise EvidenceError("M05 ranking factor assessment is missing")
                score=_decimal_value(assessment.get("score"),f"M05 {crop_id} {factor} score")
                if not Decimal(0)<=score<=Decimal(100): raise EvidenceError("M05 ranking factor score is outside its approved range")
                weight=_decimal_value(weights.get(factor),f"M05 {factor} weight")
                contribution=_decimal_value(contributions[factor],f"M05 {crop_id} {factor} contribution")
                expected=weight*score/Decimal(100)
                if abs(contribution-expected)>Decimal("0.000001"): raise EvidenceError("M05 weighted contribution contradicts factor score and weight")
                total+=contribution
            if abs(total-index)>Decimal("0.00001"): raise EvidenceError("M05 scenario index contradicts weighted contributions")
            indices[crop_id]=index
        if any(indices[a]<indices[b] for a,b in zip(ordered,ordered[1:])):
            raise EvidenceError("M05 candidate order contradicts scenario indices")
        if status=="conditional_scenario_leader" and len(ordered)>1 and indices[ordered[0]]<=indices[ordered[1]]:
            raise EvidenceError("M05 conditional leader is not uniquely highest")

def _validate_cross_module_dependencies(*, farm: Mapping[str,Any], knowledge: Mapping[str,Any], climate: Mapping[str,Any],
                                        rotation: Mapping[str,Any], economics: Mapping[str,Any], dependencies: Mapping[str,Any]) -> None:
    climate_deps=dependencies["climate"]
    for field in ("location_mode","latitude","longitude"):
        if climate_deps[field]!=farm.get(field, "district_default" if field=="location_mode" else None):
            raise EvidenceError(f"Current M04 {field} dependency differs from active M02 farm")
    if climate.get("district_id")!=farm.get("district_id") or not climate_location_matches(climate,farm):
        raise EvidenceError("M04 climate location does not match active M02 farm")
    if not climate_reporting_window_matches(climate,farm.get("next_season")):
        raise EvidenceError("M04 reporting window does not match active M02 season")
    knowledge_deps=dependencies["knowledge_base"]
    for field in ("catalog_identity","catalog_version"):
        if knowledge.get(field)!=knowledge_deps[field]:
            raise EvidenceError(f"Current M03 {field} differs from authoritative catalog dependency")
        if dependencies["rotation"][field]!=knowledge_deps[field]:
            raise EvidenceError(f"M05 {field} does not match authoritative M03 catalog")
    if dependencies["rotation"]["knowledge_catalog_version"]!=knowledge_deps["knowledge_catalog_version"]:
        raise EvidenceError("M05 catalog content digest differs from authoritative M03 dependency")
    current_identity=climate.get("dataset_identity",climate.get("dataset_id"))
    current_checksum=climate.get("dataset_checksum")
    m05_climate=rotation.get("climate_context")
    if not isinstance(m05_climate,Mapping) or m05_climate.get("dataset_identity")!=current_identity or m05_climate.get("dataset_checksum")!=current_checksum:
        raise EvidenceError("M05 did not use the exact current M04 climate dataset")
    if dependencies["rotation"]["dataset_identity"]!=current_identity or dependencies["rotation"]["dataset_checksum"]!=current_checksum:
        raise EvidenceError("Authoritative M05 climate dependency differs from current M04 dataset")
    if dependencies["economics"]["rotation_identity"]!=rotation.get("input_fingerprint"):
        raise EvidenceError("M06 result is bound to a different M05 rotation comparison")

def build_evidence(*, farm: Mapping[str, Any], knowledge: Mapping[str, Any], climate: Mapping[str, Any],
                   rotation: Mapping[str, Any], economics: Mapping[str, Any],
                   authoritative_dependencies: Mapping[str, Any], now: datetime | None = None,
                   max_age_hours: float = 24*365) -> AssistantEvidence:
    if not isinstance(farm,Mapping) or not farm: raise EvidenceError("Missing farm profile")
    required_farm_fields={"district_id","acreage","previous_crop","next_season","irrigation_access","soil_texture","seasonal_budget_pkr"}
    if not required_farm_fields.issubset(farm) or any(farm.get(k) is None for k in required_farm_fields):
        raise EvidenceError("Farm profile is incomplete")
    try:
        validate_profile_input({key:farm.get(key) for key in ("farm_name","district_id","acreage","previous_crop","previous_crop_other","next_season","irrigation_access","soil_texture","soil_ph","seasonal_budget_pkr","location_mode","latitude","longitude")})
    except ProfileValidationError as exc:
        raise EvidenceError("Farm profile contains unsupported M02 categorical or location values") from exc
    try:
        acreage=Decimal(str(farm["acreage"]))
        if not acreage.is_finite() or acreage <= 0: raise EvidenceError("Farm acreage is invalid")
        if farm.get("soil_ph") is not None:
            ph=Decimal(str(farm["soil_ph"]))
            if not ph.is_finite() or not Decimal(0) <= ph <= Decimal(14): raise EvidenceError("Farm soil pH is invalid")
    except Exception as exc:
        if isinstance(exc,EvidenceError): raise
        raise EvidenceError("Farm numerical evidence is invalid") from exc
    farm_id=farm.get("id"); supplied_fp=farm.get("farm_fingerprint")
    if not isinstance(farm_id,str) or not farm_id.strip(): raise EvidenceError("Farm identity is required")
    fp=farm_fingerprint(farm)
    if not isinstance(supplied_fp,str) or supplied_fp != fp: raise EvidenceError("Explicit farm fingerprint is missing or invalid")
    farm_data=project_domain("farm_profile",farm)
    items=[EvidenceItem("farm_profile","farmer_entered",farm_data,(),{"module":"M02","classification":"farmer_entered"})]
    if not isinstance(knowledge,Mapping) or not knowledge: raise EvidenceError("Missing knowledge evidence")
    knowledge_data=project_domain("knowledge_base",knowledge)
    if not isinstance(authoritative_dependencies,Mapping) or not isinstance(authoritative_dependencies.get("knowledge_base"),Mapping):
        raise EvidenceError("Missing authoritative current M03 catalog dependency")
    missing_kb=_DEPENDENCY_FIELDS["knowledge_base"]-set(authoritative_dependencies["knowledge_base"])
    if missing_kb: raise EvidenceError(f"Incomplete M03 dependencies: {', '.join(sorted(missing_kb))}")
    authoritative_fingerprint(authoritative_dependencies["knowledge_base"])
    knowledge_sources=_nonempty_strings(knowledge_data.get("source_ids",()))
    items.append(EvidenceItem("knowledge_base","documented",knowledge_data,knowledge_sources,{"module":"M03","source_ids":knowledge_sources,"classification":"documented"}))
    validated={}
    for domain, result in (("climate",climate),("rotation",rotation),("economics",economics)):
        validated[domain]=validate_result(result,farm_id=farm_id,expected_farm_fingerprint=fp,authoritative_dependencies=authoritative_dependencies,domain=domain,now=now,max_age_hours=max_age_hours)
    # Bind the authoritative catalog release/digest using source data before the
    # privacy projection omits any internal digest from model-bound evidence.
    _validate_cross_module_dependencies(farm=farm,knowledge=knowledge,climate=validated["climate"],rotation=validated["rotation"],economics=validated["economics"],dependencies=authoritative_dependencies)
    if _decimal_value(authoritative_dependencies["economics"]["farm_acreage"],"current farm acreage") != acreage:
        raise EvidenceError("M06 calculation is bound to a different farm acreage")
    _validate_ranking(validated["rotation"])
    scenario_block=validated["economics"].get("scenarios")
    _validate_scenario_coverage(scenario_block,"M06")
    climate_checksum=_validate_dataset_checksum(validated["climate"].get("dataset_checksum"),"M04 dataset checksum")
    climate_data=project_domain("climate",validated["climate"])
    if not climate_data.get("dataset_identity",climate_data.get("dataset_id")):
        raise EvidenceError("Climate evidence requires dataset identity and checksum")
    climate_origin="forecast" if climate_data.get("forecast") else "documented"
    climate_sources=_nonempty_strings(climate_data.get("source_ids",()))
    items.append(EvidenceItem("climate",climate_origin,climate_data,climate_sources,{"module":"M04","source_ids":climate_sources,"dataset_id":climate_data.get("dataset_id"),"dataset_checksum":climate_checksum,"classification":climate_origin},_string_list(climate_data.get("warnings",()),"Climate warnings"),_string_list(climate_data.get("limitations",()),"Climate limitations"),_string_list(climate_data.get("uncertainty",()),"Climate uncertainty")))
    rotation_data=project_domain("rotation",validated["rotation"])
    rotation_sources=_nonempty_strings(rotation_data.get("evidence_references",rotation_data.get("source_ids",())))
    assumptions=_nonempty_strings(rotation_data.get("assumption_references",()))
    rotation_origin="synthetic" if rotation_data.get("analysis_mode")=="hypothetical_scenario" else "derived"
    items.append(EvidenceItem("rotation",rotation_origin,rotation_data,rotation_sources,{"module":"M05","source_ids":rotation_sources,"assumption_ids":assumptions,"classification":rotation_origin},_string_list(rotation_data.get("warning_codes",()),"M05 warnings"),_string_list(rotation_data.get("limitations",()),"M05 limitations")))
    econ_data=project_domain("economics",validated["economics"])
    econ_sources=_nonempty_strings(econ_data.get("source_ids",()))
    assumptions=_nonempty_strings(econ_data.get("assumption_ids",()))
    econ_origin="synthetic" if econ_data.get("synthetic") else "farmer_entered"
    items.append(EvidenceItem("economics",econ_origin,econ_data,econ_sources,{"module":"M06","source_ids":econ_sources,"assumption_ids":assumptions,"classification":econ_data.get("calculation_classification",econ_origin)},_string_list(econ_data.get("warnings",()),"M06 warnings"),_string_list(econ_data.get("limitations",()),"M06 limitations"),_string_list(econ_data.get("uncertainty",()),"M06 uncertainty")))
    private_values=tuple(str(farm[k]) for k in ("id","farm_id","farm_name","farmer_name","latitude","longitude","database_path") if farm.get(k) not in (None,""))
    private_markers={"farm_id","farmer_id","farm_fingerprint","dependency_fingerprint","input_fingerprint","result_fingerprint","comparison_id","internal_id"}
    def collect_internal_values(node: Any) -> list[str]:
        values=[]
        if isinstance(node,Mapping):
            for key,child in node.items():
                if str(key).casefold() in private_markers and isinstance(child,str) and child:
                    values.append(child)
                values.extend(collect_internal_values(child))
        elif isinstance(node,(list,tuple)):
            for child in node: values.extend(collect_internal_values(child))
        return values
    private_values=(*private_values,*collect_internal_values((climate,rotation,economics,authoritative_dependencies)))
    for item in items:
        _validate_numeric_evidence(item.data,domain=item.domain)
        _validate_privacy(_model_evidence_item(item),private_values)
    stamp=(now or datetime.now(timezone.utc)).isoformat()
    local_fingerprints={"farm":fp}
    for domain in ("climate","knowledge_base","rotation","economics"):
        local_fingerprints[domain]=authoritative_fingerprint(authoritative_dependencies[domain])
    return AssistantEvidence(CONTRACT_VERSION,stamp,fp,tuple(items),dependency_fingerprints=local_fingerprints)

def serialize_context(contract: AssistantEvidence, *, max_tokens: int = 2048) -> str:
    if type(max_tokens) is not int or max_tokens<1: raise EvidenceError("Invalid context limit")
    payload=_model_payload(contract); items=list(payload["evidence"]); omitted=[]
    priority={"farm_profile":0,"rotation":1,"climate":2,"economics":3,"knowledge_base":4}
    def encoded(): return json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(",", ":"))
    while len(encoded().encode("utf-8"))>max_tokens:
        candidates=sorted((x for x in items if x["domain"]!="farm_profile"),key=lambda x:priority.get(x["domain"],99),reverse=True)
        if not candidates: raise EvidenceError("Essential farm evidence exceeds context budget")
        drop=candidates[0]; items.remove(drop); omitted.append(drop["domain"])
        payload["evidence"]=items; payload["omitted"]=sorted(set(omitted))
    output=encoded()
    _validate_privacy(payload)
    return output

_LABELS={"en":{"farm":"Farm evidence","available":"Included","omitted":"Omitted"},"ur":{"farm":"کھیت کے شواہد","available":"شامل","omitted":"شامل نہیں"},"pa":{"farm":"کھیت دے ثبوت","available":"شامل","omitted":"شامل نئیں"}}
def deterministic_summary(evidence: AssistantEvidence | str, language: str = "en") -> str:
    if language not in _LABELS: raise EvidenceError("Unsupported summary language")
    if isinstance(evidence,str):
        try: payload=json.loads(evidence)
        except json.JSONDecodeError as exc: raise EvidenceError("Summary context is malformed") from exc
        domains=[x.get("domain") for x in payload.get("evidence",[]) if isinstance(x,dict)]
        omitted=payload.get("omitted",[])
    elif isinstance(evidence,AssistantEvidence):
        serialized=json.loads(serialize_context(evidence))
        domains=[x.get("domain") for x in serialized.get("evidence",[]) if isinstance(x,dict)]; omitted=serialized.get("omitted",[])
    else: raise EvidenceError("Summary requires a contract or serialized context")
    l=_LABELS[language]
    return f"{l['farm']}. {l['available']}: {', '.join(domains) or '0'}. {l['omitted']}: {', '.join(omitted) or '0'}."
