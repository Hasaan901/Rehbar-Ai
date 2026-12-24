"""Pure deterministic calculations for the M06 economic contract."""
from __future__ import annotations

from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from typing import Any

from models.economics import EconomicInput, EconomicResult, Metric, YieldUnit

ZERO = Decimal("0")
HUNDRED = Decimal("100")
MAUND_KG = Decimal("40")
RATIO_PRECISION = 50
MAX_INPUT_DIGITS = 40
MAX_INPUT_EXPONENT_SPAN = 80
# Three 40-digit factors yield at most 120 significant digits. Exact addition
# across the full input exponent span and intermediate range needs under 200.
WORKING_PRECISION = 200
WORKING_CONTEXT = Context(prec=WORKING_PRECISION, rounding=ROUND_HALF_EVEN,
                          Emin=-999999, Emax=999999, capitals=1, clamp=0, traps=[])
DIVISION_CONTEXT = Context(prec=RATIO_PRECISION, rounding=ROUND_HALF_EVEN,
                           Emin=-999999, Emax=999999, capitals=1, clamp=0, traps=[])


def _provenance_dict(provenance):
    return {
        "provenance_type": provenance.provenance_type.value,
        "reference_date": provenance.reference_date.isoformat() if provenance.reference_date else None,
        "source_reference": provenance.source_reference,
        "assumptions": list(provenance.assumptions),
        "limitations": list(provenance.limitations),
    }


def _metric(value: Decimal | str | None, unit: str, reason: str | None = None) -> Metric:
    return Metric(value, unit, value is not None, reason if value is None else None)


def _divide(numerator: Decimal, denominator: Decimal) -> Decimal:
    with localcontext(DIVISION_CONTEXT):
        return numerator / denominator


def calculate_economics(inputs: EconomicInput) -> EconomicResult:
    """Calculate available metrics; unknown cost components never imply zero."""
    if not isinstance(inputs, EconomicInput):
        raise TypeError("inputs must be an EconomicInput")
    with localcontext(WORKING_CONTEXT):
        complete_cost = len(inputs.costs_per_acre) == 10
        cost_acre = sum((cost.amount_pkr_per_acre for cost in inputs.costs_per_acre), ZERO) if complete_cost else None
        total_cost = cost_acre * inputs.acreage if cost_acre is not None else None
        yield_acre = inputs.expected_yield_per_acre
        total_yield = yield_acre * inputs.acreage if yield_acre is not None else None
        price = inputs.selling_price_pkr_per_yield_unit
        revenue_acre = yield_acre * price if yield_acre is not None and price is not None else None
        revenue_total = total_yield * price if total_yield is not None and price is not None else None
        profit_acre = revenue_acre - cost_acre if revenue_acre is not None and cost_acre is not None else None
        profit_total = revenue_total - total_cost if revenue_total is not None and total_cost is not None else None
        roi = _divide(profit_total, total_cost) * HUNDRED if profit_total is not None and total_cost not in (None, ZERO) else None
        break_even_price = _divide(total_cost, total_yield) if total_cost is not None and total_yield not in (None, ZERO) else None
        break_even_yield = _divide(cost_acre, price) if cost_acre is not None and price not in (None, ZERO) else None
        balance = inputs.seasonal_budget_pkr - total_cost if inputs.seasonal_budget_pkr is not None and total_cost is not None else None
        production_kg = total_yield * (MAUND_KG if inputs.yield_unit is YieldUnit.MAUND else Decimal("1")) if total_yield is not None else None
    feasible = "within_budget" if balance is not None and balance > ZERO else (
        "exact_budget" if balance == ZERO and balance is not None else (
            "over_budget" if balance is not None else None))
    cost_reason = None if complete_cost else "PRODUCTION_COST_INCOMPLETE"
    roi_reason = ("PRODUCTION_COST_UNAVAILABLE" if total_cost is None else
                  "NET_PROFIT_UNAVAILABLE" if profit_total is None else "ZERO_PRODUCTION_COST")
    price_be_reason = ("PRODUCTION_COST_UNAVAILABLE" if total_cost is None else
                       "EXPECTED_YIELD_UNAVAILABLE" if total_yield is None else "ZERO_TOTAL_PRODUCTION")
    yield_be_reason = ("PRODUCTION_COST_UNAVAILABLE" if cost_acre is None else
                       "SELLING_PRICE_UNAVAILABLE" if price is None else "ZERO_SELLING_PRICE")
    metrics = {
        "production_cost_per_acre": _metric(cost_acre, "PKR", cost_reason),
        "total_production_cost": _metric(total_cost, "PKR", cost_reason),
        "expected_production_per_acre": _metric(yield_acre, inputs.yield_unit.value, "EXPECTED_YIELD_UNAVAILABLE"),
        "total_expected_production": _metric(total_yield, inputs.yield_unit.value, "EXPECTED_YIELD_UNAVAILABLE"),
        "total_expected_production_kg": _metric(production_kg, "kg", "EXPECTED_YIELD_UNAVAILABLE"),
        "gross_revenue_per_acre": _metric(revenue_acre, "PKR", "YIELD_OR_PRICE_UNAVAILABLE"),
        "total_gross_revenue": _metric(revenue_total, "PKR", "YIELD_OR_PRICE_UNAVAILABLE"),
        "net_profit_per_acre": _metric(profit_acre, "PKR", "COST_YIELD_OR_PRICE_UNAVAILABLE" if cost_acre is None or yield_acre is None or price is None else None),
        "total_net_profit": _metric(profit_total, "PKR", "COST_YIELD_OR_PRICE_UNAVAILABLE" if total_cost is None or revenue_total is None else None),
        "roi_percent": _metric(roi, "%", roi_reason),
        "break_even_price_per_yield_unit": _metric(break_even_price, f"PKR/{inputs.yield_unit.value}", price_be_reason),
        "break_even_yield_per_acre": _metric(break_even_yield, inputs.yield_unit.value + "/acre", yield_be_reason),
        "seasonal_budget_balance": _metric(balance, "PKR", "BUDGET_OR_COMPLETE_COST_UNAVAILABLE" if balance is None else None),
        "budget_feasibility": _metric(feasible, "status", "BUDGET_OR_COMPLETE_COST_UNAVAILABLE" if feasible is None else None),
    }
    all_provenance = [_provenance_dict(inputs.provenance)] + [_provenance_dict(cost.provenance) for cost in inputs.costs_per_acre]
    provenance_types = {item["provenance_type"] for item in all_provenance}
    classification = next(iter(provenance_types)) if len(provenance_types) == 1 else "mixed_source"
    overall = _provenance_dict(inputs.provenance)
    overall["calculation_classification"] = classification
    overall["source_types"] = sorted(provenance_types)
    cost_provenance = {cost.category.value: _provenance_dict(cost.provenance) for cost in inputs.costs_per_acre}
    return EconomicResult(1, inputs.crop_id, inputs.acreage, "PKR", inputs.yield_unit.value,
                          overall, {"economic_input": _provenance_dict(inputs.provenance), "costs_per_acre": cost_provenance}, metrics)


def export_economic_result(result: EconomicResult) -> dict[str, Any]:
    return result.to_dict()
