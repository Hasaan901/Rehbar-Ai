"""Application boundary for M06 economic calculations, context and safe exports."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

from engine.economic_scenarios import compare_scenarios, evaluate_scenario, input_fingerprint, run_scenarios, run_sensitivity
from engine.economics import calculate_economics
from models.economic_scenarios import ScenarioAdjustment, ScenarioId, SensitivitySetting
from models.economics import EconomicInput
from models.crop_identity import RECOMMENDATION_CROP_IDS
from models.economics import YieldUnit

ECONOMIC_SCHEMA_VERSION = 1
PUBLIC_WARNING_CODES = frozenset({
    "BASE_SCENARIO_LOSS", "PRODUCTION_COSTS_EXCEED_BUDGET", "ADDITIONAL_FUNDING_REQUIRED",
    "SELLING_PRICE_BELOW_BREAK_EVEN", "EXPECTED_YIELD_BELOW_BREAK_EVEN",
    "ECONOMIC_INPUTS_INCOMPLETE", "SYNTHETIC_INPUTS_PRESENT", "MIXED_INPUT_PROVENANCE",
    "SCENARIO_CALCULATIONS_UNAVAILABLE", "SCENARIO_ADJUSTMENTS_NOT_ACKNOWLEDGED",
    "ADVERSE_SCENARIO_LOSS", "ECONOMIC_OUTCOME_SENSITIVE",
})
PUBLIC_REASON_CODES = frozenset({
    "PRODUCTION_COST_INCOMPLETE", "PRODUCTION_COST_UNAVAILABLE", "NET_PROFIT_UNAVAILABLE",
    "ZERO_PRODUCTION_COST", "EXPECTED_YIELD_UNAVAILABLE", "ZERO_TOTAL_PRODUCTION",
    "SELLING_PRICE_UNAVAILABLE", "ZERO_SELLING_PRICE", "YIELD_OR_PRICE_UNAVAILABLE",
    "COST_YIELD_OR_PRICE_UNAVAILABLE", "BUDGET_OR_COMPLETE_COST_UNAVAILABLE",
    "ADJUSTED_INPUT_OUT_OF_RANGE", "REQUIRED_METRIC_UNAVAILABLE",
})


def validate_cultivated_area(area: Decimal, farm_acreage: Decimal) -> None:
    if area <= 0 or area > farm_acreage:
        raise ValueError("Cultivated area must be positive and cannot exceed active farm acreage.")


def calculate_base(inputs: EconomicInput, *, farm_context: Mapping[str, Any] | None = None) -> dict[str, Any]:
    result = calculate_economics(inputs)
    return {"schema_version": ECONOMIC_SCHEMA_VERSION, "engine_version": "1.0.0",
            "base": result, "farm_context": dict(farm_context or {}),
            "warnings": economic_warnings(result, inputs),
            "assumptions": list(inputs.provenance.assumptions),
            "limitations": list(inputs.provenance.limitations)}


def economic_warnings(result, inputs: EconomicInput | None = None) -> list[str]:
    warnings = []
    metrics = result.metrics
    missing_reasons = {
        "PRODUCTION_COST_INCOMPLETE", "PRODUCTION_COST_UNAVAILABLE", "EXPECTED_YIELD_UNAVAILABLE",
        "YIELD_OR_PRICE_UNAVAILABLE", "COST_YIELD_OR_PRICE_UNAVAILABLE",
        "BUDGET_OR_COMPLETE_COST_UNAVAILABLE", "NET_PROFIT_UNAVAILABLE", "SELLING_PRICE_UNAVAILABLE",
    }
    profit = metrics["total_net_profit"].value
    if profit is None:
        warnings.append("ECONOMIC_INPUTS_INCOMPLETE")
    elif profit < 0:
        warnings.append("BASE_SCENARIO_LOSS")
    if metrics["budget_feasibility"].value == "over_budget":
        warnings.extend(("PRODUCTION_COSTS_EXCEED_BUDGET", "ADDITIONAL_FUNDING_REQUIRED"))
    break_price = metrics["break_even_price_per_yield_unit"].value
    selling_price = inputs.selling_price_pkr_per_yield_unit if inputs else None
    if break_price is not None and selling_price is not None and selling_price < break_price:
        warnings.append("SELLING_PRICE_BELOW_BREAK_EVEN")
    break_yield = metrics["break_even_yield_per_acre"].value
    actual_yield = metrics["expected_production_per_acre"].value
    if break_yield is not None and actual_yield is not None and actual_yield < break_yield:
        warnings.append("EXPECTED_YIELD_BELOW_BREAK_EVEN")
    if any(metric.reason_code in missing_reasons for metric in metrics.values()):
        warnings.append("ECONOMIC_INPUTS_INCOMPLETE")
    provenance = result.provenance
    if "synthetic_demo" in provenance.get("source_types", []):
        warnings.append("SYNTHETIC_INPUTS_PRESENT")
    if provenance.get("calculation_classification") == "mixed_source":
        warnings.append("MIXED_INPUT_PROVENANCE")
    return list(dict.fromkeys(warnings))


def compare_crop_inputs(inputs_by_crop: Mapping[str, EconomicInput],
                        scenarios: Sequence[ScenarioAdjustment] = ()) -> dict[str, Any]:
    if not 1 <= len(inputs_by_crop) <= 6:
        raise ValueError("Compare between one and six supported crop inputs.")
    for crop_id, value in inputs_by_crop.items():
        if crop_id not in RECOMMENDATION_CROP_IDS or not isinstance(value, EconomicInput) or value.crop_id != crop_id:
            raise ValueError("Each comparison key must match its supported EconomicInput crop identifier.")
    results = {crop: calculate_economics(value) for crop, value in inputs_by_crop.items()}
    scenario_coverage = {crop: run_scenarios(value, scenarios) for crop, value in inputs_by_crop.items()} if scenarios else {
        crop: {"coverage_complete": False, "scenario_count": 0, "evaluated_count": 0,
               "profit_range": {"available": False, "minimum": None, "maximum": None}}
        for crop in inputs_by_crop}
    comparable = len(inputs_by_crop) >= 2 and all(result.metrics["total_net_profit"].available for result in results.values())
    comparable = comparable and len({(item.acreage, item.yield_unit, item.seasonal_budget_pkr) for item in inputs_by_crop.values()}) == 1
    # A comparison cannot treat synthetic and documented assumptions as a common evidence class.
    classes = {(result.provenance.get("calculation_classification"),
                tuple(result.provenance.get("source_types", ()))) for result in results.values()}
    comparable = comparable and len(classes) == 1
    if scenarios:
        scenario_signatures = {tuple((row.scenario_id.value, row.yield_adjustment_pct,
            row.selling_price_adjustment_pct, row.production_cost_adjustment_pct,
            row.provenance.provenance_type.value) for row in scenarios)}
        comparable = comparable and len(scenario_signatures) == 1
    values = {crop: result.metrics["total_net_profit"].value for crop, result in results.items()}
    leader = None
    tie = []
    if comparable:
        best = max(values.values())
        tie = sorted(crop for crop, value in values.items() if value == best)
        leader = tie[0] if len(tie) == 1 else None
    return {"comparable": comparable, "leader_crop_id": leader, "tied_crop_ids": tie,
            "results": results, "scenario_coverage": scenario_coverage,
            "limitations": ["Conditional economics do not establish agronomic suitability or a crop recommendation."]}


def dependency_fingerprint(*, inputs: EconomicInput, farm_id: str | None, farm_acreage: Decimal | None,
                           scenarios: Sequence[ScenarioAdjustment], sensitivity: SensitivitySetting,
                           rotation_identity: str | None = None, comparison_crops: Sequence[str] = (),
                           comparison_inputs: Mapping[str, EconomicInput] | None = None,
                           farm_context: Mapping[str, Any] | None = None) -> str:
    return input_fingerprint({"inputs": inputs, "farm_id": farm_id, "farm_acreage": farm_acreage,
                              "scenarios": tuple(scenarios), "sensitivity": sensitivity,
                              "comparison_crops": tuple(comparison_crops),
                              "comparison_inputs": dict(comparison_inputs or {}),
                              "rotation_identity": rotation_identity,
                              "farm_context": dict(farm_context or {}), "engine_version": "1.0.0"})


def result_is_current(stored_fingerprint: str | None, current_fingerprint: str) -> bool:
    return bool(stored_fingerprint and stored_fingerprint == current_fingerprint)


def public_economic_export(result: Mapping[str, Any], *, current: bool) -> dict[str, Any]:
    if not isinstance(result, Mapping):
        raise ValueError("Economic result must be a structured object.")
    if not current or result.get("status") != "valid":
        raise ValueError("Only a current result with status='valid' can be exported.")
    base = result.get("base")
    if not isinstance(base, Mapping):
        raise ValueError("Base economic result is unavailable.")
    if base.get("schema_version") != ECONOMIC_SCHEMA_VERSION or base.get("currency") != "PKR":
        raise ValueError("Unsupported base result schema or currency.")
    metrics = base.get("metrics")
    if not isinstance(metrics, Mapping):
        raise ValueError("Malformed base metric collection.")
    yield_unit = base.get("yield_unit")
    if yield_unit not in {unit.value for unit in YieldUnit}:
        raise ValueError("Unsupported result yield unit.")
    allowed_metrics = ("production_cost_per_acre", "total_production_cost", "total_expected_production",
        "total_expected_production_kg", "gross_revenue_per_acre", "total_gross_revenue",
        "net_profit_per_acre", "total_net_profit", "roi_percent", "break_even_price_per_yield_unit",
        "break_even_yield_per_acre", "seasonal_budget_balance", "budget_feasibility")
    expected_units = {
        "production_cost_per_acre": "PKR", "total_production_cost": "PKR",
        "total_expected_production": yield_unit,
        "total_expected_production_kg": "kg", "gross_revenue_per_acre": "PKR",
        "total_gross_revenue": "PKR", "net_profit_per_acre": "PKR",
        "total_net_profit": "PKR", "roi_percent": "%",
        "break_even_price_per_yield_unit": f"PKR/{yield_unit}",
        "break_even_yield_per_acre": f"{yield_unit}/acre",
        "seasonal_budget_balance": "PKR", "budget_feasibility": "status",
    }

    def public_number(value):
        if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)):
            raise ValueError("Malformed public numeric metric.")
        try:
            numeric = value if isinstance(value, Decimal) else Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError) as exc:
            raise ValueError("Malformed public numeric metric.") from exc
        # The accepted input exponents are +/-40. Chained acreage/yield/price
        # products reach roughly +/-120; ROI may span roughly +/-201 and the
        # 50-digit quotient exponent may therefore be as low as about -250.
        # These finite output limits cover those derived contracts while
        # bounding both parsing work and fixed-point serialization size.
        if (not numeric.is_finite() or len(numeric.as_tuple().digits) > 200
                or numeric.adjusted() > 210 or numeric.as_tuple().exponent < -260):
            raise ValueError("Public numeric metric exceeds supported bounds.")
        serialized = format(numeric, "f")
        if len(serialized) > 500:
            raise ValueError("Public numeric metric serialization exceeds its size bound.")
        return serialized

    safe_metrics = {}
    for name in allowed_metrics:
        item = metrics.get(name)
        if not isinstance(item, Mapping):
            raise ValueError(f"Missing or malformed metric: {name}.")
        if item.get("unit") != expected_units[name]:
            raise ValueError(f"Unsupported unit for metric: {name}.")
        value = item.get("value")
        if name == "budget_feasibility":
            if value not in (None, "within_budget", "exact_budget", "over_budget"):
                raise ValueError("Invalid budget status.")
        elif value is not None:
            value = public_number(value)
        available = item.get("available")
        if not isinstance(available, bool): raise ValueError("Invalid metric availability.")
        if available != (value is not None):
            raise ValueError(f"Metric value and availability conflict: {name}.")
        reason_code = item.get("reason_code")
        if available and reason_code is not None:
            raise ValueError(f"Available metric has an unavailable reason: {name}.")
        if not available and (not isinstance(reason_code, str) or reason_code not in PUBLIC_REASON_CODES):
            raise ValueError(f"Unavailable metric requires a controlled reason: {name}.")
        safe_metrics[name] = {"value": value, "unit": str(item.get("unit", "")),
                              "available": available, "reason_code": reason_code}
    provenance = base.get("provenance", {})
    provenance_type = provenance.get("calculation_classification") if isinstance(provenance, Mapping) else None
    if not isinstance(provenance_type, str) or provenance_type not in {"user_supplied", "synthetic_demo", "documented_reference", "mixed_source"}:
        raise ValueError("Unsupported provenance classification.")
    safe_scenarios = {}
    scenario_metrics = frozenset({"total_production_cost", "total_expected_production", "total_gross_revenue",
        "total_net_profit", "roi_percent", "break_even_price_per_yield_unit", "break_even_yield_per_acre",
        "seasonal_budget_balance", "budget_feasibility"})
    scenario_payload = result.get("scenarios")
    if scenario_payload is not None:
        if not isinstance(scenario_payload, Mapping) or not isinstance(scenario_payload.get("scenarios"), Mapping):
            raise ValueError("Malformed scenario result structure.")
        for scenario_id in ("adverse", "base", "favorable"):
            record = scenario_payload.get("scenarios").get(scenario_id)
            if record is None: continue
            if not isinstance(record, Mapping) or not isinstance(record.get("available"), bool) or not isinstance(record.get("metrics"), Mapping):
                raise ValueError("Malformed scenario record.")
            clean_metrics = {}
            scenario_units = {"total_production_cost": "PKR", "total_expected_production": yield_unit,
                "total_gross_revenue": "PKR", "total_net_profit": "PKR", "roi_percent": "%",
                "break_even_price_per_yield_unit": f"PKR/{yield_unit}",
                "break_even_yield_per_acre": f"{yield_unit}/acre", "seasonal_budget_balance": "PKR",
                "budget_feasibility": "status"}
            for key, raw in record["metrics"].items():
                if key not in scenario_metrics:
                    continue
                value = raw
                if key not in scenario_units or key not in record["metrics"]:
                    raise ValueError("Unsupported scenario metric.")
                if key == "budget_feasibility":
                    if value not in (None, "within_budget", "exact_budget", "over_budget"):
                        raise ValueError("Invalid scenario budget status.")
                elif value is not None:
                    value = public_number(value)
                clean_metrics[key] = value
            if record["available"] and not clean_metrics:
                raise ValueError("Available scenario must contain metrics.")
            if not record["available"]:
                reason = record.get("reason_code")
                if not isinstance(reason, str) or reason not in PUBLIC_REASON_CODES:
                    raise ValueError("Unavailable scenario requires a controlled reason.")
            reason_code = record.get("reason_code")
            if record["available"] and reason_code is not None:
                raise ValueError("Available scenario has an unavailable reason.")
            if reason_code is not None and (not isinstance(reason_code, str) or reason_code not in PUBLIC_REASON_CODES):
                raise ValueError("Unsupported scenario reason code.")
            safe_scenarios[scenario_id] = {"available": record.get("available") is True,
                "reason_code": reason_code if isinstance(reason_code, str) and reason_code in PUBLIC_REASON_CODES else None,
                "metrics": clean_metrics}
    if base.get("crop_id") not in RECOMMENDATION_CROP_IDS:
        raise ValueError("Unsupported crop identifier in economic result.")
    if not isinstance(result.get("warnings", []), (list, tuple)):
        raise ValueError("Malformed warning collection.")
    if any(not isinstance(code, str) or code not in PUBLIC_WARNING_CODES for code in result.get("warnings", [])):
        raise ValueError("Unsupported warning code.")
    return {"schema_version": ECONOMIC_SCHEMA_VERSION,
            "crop_id": base.get("crop_id") if base.get("crop_id") in RECOMMENDATION_CROP_IDS else "unknown", "currency": "PKR",
            "yield_unit": base.get("yield_unit") if base.get("yield_unit") in {unit.value for unit in YieldUnit} else "unknown", "metrics": safe_metrics,
            "provenance_classification": provenance_type,
            "scenarios": safe_scenarios,
            "warnings": [code for code in result.get("warnings", []) if isinstance(code, str) and code in PUBLIC_WARNING_CODES],
            "limitations": ["Privacy-reduced export; this is not a guarantee of anonymity."]}
