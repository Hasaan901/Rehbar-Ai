"""Deterministic scenario and one-factor sensitivity analysis for M06-C."""
from __future__ import annotations

from dataclasses import replace
from decimal import Decimal, ROUND_HALF_EVEN, Context, localcontext
from hashlib import sha256
import json
from datetime import date
from typing import Any, Sequence

from engine.economics import calculate_economics
from models.economics import EconomicInput, EconomicValidationError, ProductionCost
from models.economic_scenarios import ScenarioAdjustment, ScenarioId, ScenarioOutcome, SensitivitySetting

TRANSFORM_CONTEXT = Context(prec=200, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
                            capitals=1, clamp=0, traps=[])
ENGINE_VERSION = "1.0.0"
DEMO_ADJUSTMENTS = {
    ScenarioId.ADVERSE: (Decimal("-20"), Decimal("-25"), Decimal("10")),
    ScenarioId.BASE: (Decimal("0"), Decimal("0"), Decimal("0")),
    ScenarioId.FAVORABLE: (Decimal("20"), Decimal("10"), Decimal("-10")),
}


def demo_adjustments(provenance) -> tuple[ScenarioAdjustment, ...]:
    return tuple(ScenarioAdjustment(sid, *values, provenance) for sid, values in DEMO_ADJUSTMENTS.items())


def _scale(value: Decimal | None, pct: Decimal) -> Decimal | None:
    if value is None:
        return None
    return value * (Decimal("1") + pct / Decimal("100"))


def transform_input(inputs: EconomicInput, adjustment: ScenarioAdjustment) -> EconomicInput:
    if adjustment.scenario_id is ScenarioId.BASE:
        return inputs
    with localcontext(TRANSFORM_CONTEXT):
        yield_value = _scale(inputs.expected_yield_per_acre, adjustment.yield_adjustment_pct)
        price = _scale(inputs.selling_price_pkr_per_yield_unit, adjustment.selling_price_adjustment_pct)
        costs = tuple(ProductionCost(cost.category, _scale(cost.amount_pkr_per_acre,
            adjustment.production_cost_adjustment_pct), cost.provenance) for cost in inputs.costs_per_acre)
        return replace(inputs, expected_yield_per_acre=yield_value,
                       selling_price_pkr_per_yield_unit=price, costs_per_acre=costs)


def evaluate_scenario(inputs: EconomicInput, adjustment: ScenarioAdjustment) -> ScenarioOutcome:
    assumptions = adjustment.provenance.assumptions + (
        f"Yield adjustment: {adjustment.yield_adjustment_pct}%.",
        f"Selling price adjustment: {adjustment.selling_price_adjustment_pct}%.",
        f"Production cost adjustment: {adjustment.production_cost_adjustment_pct}%.")
    limitations = adjustment.provenance.limitations + (
        "Scenario adjustments are conditional demonstrations, not forecasts or probabilities.",)
    adjustment_provenance = {
        "provenance_type": adjustment.provenance.provenance_type.value,
        "reference_date": adjustment.provenance.reference_date.isoformat() if adjustment.provenance.reference_date else None,
        "source_reference": adjustment.provenance.source_reference,
    }
    try:
        adjusted = transform_input(inputs, adjustment)
        result = calculate_economics(adjusted)
        return ScenarioOutcome(adjustment.scenario_id, result, adjusted, True, None, None, assumptions, limitations,
                               adjustment_provenance)
    except EconomicValidationError as exc:
        return ScenarioOutcome(adjustment.scenario_id, None, None, False, "ADJUSTED_INPUT_OUT_OF_RANGE",
                               str(exc), assumptions, limitations, adjustment_provenance)


def _metric(result, key):
    return None if result is None else result.metrics[key].value


def compare_scenarios(outcomes: Sequence[ScenarioOutcome]) -> dict[str, Any]:
    ids = [outcome.scenario_id for outcome in outcomes]
    if len(ids) != len(set(ids)):
        raise EconomicValidationError({"scenarios": "Duplicate scenario identifiers are not allowed."})
    by_id = {item.scenario_id.value: item for item in outcomes}
    base = by_id.get("base")
    base_result = base.economic_result if base and base.available else None
    profits = [_metric(item.economic_result, "total_net_profit") for item in outcomes if item.available]
    profits = [value for value in profits if value is not None]
    def delta(key: str, outcome: ScenarioOutcome):
        current, original = _metric(outcome.economic_result, key), _metric(base_result, key)
        if current is None or original is None:
            return None
        with localcontext(TRANSFORM_CONTEXT):
            return current - original
    loss_count = sum(1 for item in outcomes if item.available and
                     (_metric(item.economic_result, "total_net_profit") is not None and
                      _metric(item.economic_result, "total_net_profit") < 0))
    over_budget_count = sum(1 for item in outcomes if item.available and
                            _metric(item.economic_result, "budget_feasibility") == "over_budget")
    required_profit_coverage = all(item.available and _metric(item.economic_result, "total_net_profit") is not None
                                   for item in outcomes)
    return {
        "schema_version": 1, "engine_version": ENGINE_VERSION,
        "scenario_count": len(outcomes), "evaluated_count": sum(item.available for item in outcomes),
        "coverage_complete": set(ids) == set(ScenarioId) and required_profit_coverage,
        "scenarios": {item.scenario_id.value: {
            "available": item.available, "reason_code": item.reason_code, "reason": item.reason,
            "metrics": {key: _metric(item.economic_result, key) for key in (
                "total_production_cost", "total_expected_production", "total_gross_revenue",
                "total_net_profit", "roi_percent", "break_even_price_per_yield_unit",
                "break_even_yield_per_acre", "seasonal_budget_balance", "budget_feasibility")},
            "assumptions": list(item.assumptions), "limitations": list(item.limitations),
            "provenance": item.economic_result.provenance if item.available else None,
            "adjustment_provenance": dict(item.adjustment_provenance),
        } for item in outcomes},
        "profit_range": {"minimum": min(profits) if set(ids) == set(ScenarioId) and profits and len(profits) == len(outcomes) else None,
                         "maximum": max(profits) if set(ids) == set(ScenarioId) and profits and len(profits) == len(outcomes) else None,
                         "available": set(ids) == set(ScenarioId) and bool(profits) and len(profits) == len(outcomes)},
        "profit_difference_from_base": {item.scenario_id.value: delta("total_net_profit", item) for item in outcomes},
        "revenue_difference_from_base": {item.scenario_id.value: delta("total_gross_revenue", item) for item in outcomes},
        "cost_difference_from_base": {item.scenario_id.value: delta("total_production_cost", item) for item in outcomes},
        "additional_funding_required": {item.scenario_id.value: _funding(item)
            for item in outcomes},
        "loss_scenario_count": loss_count, "over_budget_scenario_count": over_budget_count,
        "limitations": ["Counts describe evaluated conditional scenarios, not statistical probabilities."],
    }


def _funding(outcome: ScenarioOutcome):
    balance = _metric(outcome.economic_result, "seasonal_budget_balance") if outcome.available else None
    if balance is None:
        return None
    with localcontext(TRANSFORM_CONTEXT):
        return max(Decimal("0"), Decimal("0") - balance)


def run_scenarios(inputs: EconomicInput, adjustments: Sequence[ScenarioAdjustment]) -> dict[str, Any]:
    if len({item.scenario_id for item in adjustments}) != len(adjustments):
        raise EconomicValidationError({"scenarios": "Duplicate scenario identifiers are not allowed."})
    outcomes = tuple(evaluate_scenario(inputs, item) for item in adjustments)
    return compare_scenarios(outcomes)


def run_sensitivity(inputs: EconomicInput, setting: SensitivitySetting) -> dict[str, Any]:
    base_result = calculate_economics(inputs)
    specs = {
        "yield": (setting.adjustment_pct, Decimal("0"), Decimal("0")),
        "selling_price": (Decimal("0"), setting.adjustment_pct, Decimal("0")),
        "production_cost": (Decimal("0"), Decimal("0"), setting.adjustment_pct),
    }
    output = {}
    for factor, signs in specs.items():
        output[factor] = {}
        for direction, multiplier in (("negative", Decimal("-1")), ("positive", Decimal("1"))):
            with localcontext(TRANSFORM_CONTEXT):
                pct = tuple(value * multiplier for value in signs)
            adjustment = ScenarioAdjustment(ScenarioId.ADVERSE if multiplier < 0 else ScenarioId.FAVORABLE,
                *pct, inputs.provenance)
            outcome = evaluate_scenario(inputs, adjustment)
            profit = _metric(outcome.economic_result, "total_net_profit") if outcome.available else None
            base_profit = _metric(base_result, "total_net_profit")
            base_budget = _metric(base_result, "budget_feasibility")
            adjusted_budget = _metric(outcome.economic_result, "budget_feasibility") if outcome.available else None
            output[factor][direction] = {
                "available": outcome.available and profit is not None,
                "reason_code": outcome.reason_code or ("REQUIRED_METRIC_UNAVAILABLE" if profit is None else None),
                "profit_or_loss": profit,
                "profit_change_from_base": _delta(profit, base_profit),
                "budget_feasibility": adjusted_budget,
                "budget_feasibility_changed": adjusted_budget != base_budget if adjusted_budget is not None and base_budget is not None else None,
                "adjustment_pct": pct,
            }
    return {"schema_version": 1, "adjustment_pct": setting.adjustment_pct,
            "analysis_type": "one_factor_at_a_time", "factors": output,
            "limitations": ["Each factor changes independently; results are not a combined scenario or forecast."]}


def _delta(current, base):
    if current is None or base is None:
        return None
    with localcontext(TRANSFORM_CONTEXT):
        return current - base


def input_fingerprint(payload: Any) -> str:
    def encode(obj):
        if isinstance(obj, Decimal): return format(obj, "f")
        if isinstance(obj, date): return obj.isoformat()
        if hasattr(obj, "value"): return obj.value
        if hasattr(obj, "__dataclass_fields__"):
            return {key: encode(value) for key, value in obj.__dict__.items()}
        if isinstance(obj, dict): return {str(k): encode(v) for k, v in obj.items()}
        if isinstance(obj, (tuple, list)): return [encode(value) for value in obj]
        return obj
    return sha256(json.dumps(encode(payload), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
