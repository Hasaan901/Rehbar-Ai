from decimal import (Decimal as D, ROUND_DOWN, ROUND_HALF_UP,
                     Inexact, Rounded, getcontext, localcontext)
import socket

import pytest

from engine.economics import calculate_economics, export_economic_result
from models.economics import (CostCategory, EconomicInput, EconomicValidationError,
    InputProvenance, ProductionCost, ProvenanceType, YieldUnit)


SYNTHETIC = InputProvenance(ProvenanceType.SYNTHETIC_DEMO, assumptions=("Synthetic software control fixture.",),
                            limitations=("Not real agricultural data.",))
COSTS = tuple(ProductionCost(cat, D(amount), SYNTHETIC) for cat, amount in (
    (CostCategory.SEED, "8000"), (CostCategory.FERTILIZER, "20000"), (CostCategory.IRRIGATION, "12000"),
    (CostCategory.LAND_PREPARATION, "7000"), (CostCategory.LABOUR, "8000"),
    (CostCategory.CROP_PROTECTION, "5000"), (CostCategory.HARVESTING, "10000"),
    (CostCategory.TRANSPORTATION, "5000"), (CostCategory.LAND_RENT, "0"), (CostCategory.OTHER, "0")))


def fixture(**changes):
    values = dict(crop_id="wheat", acreage=D("3.5"), seasonal_budget_pkr=D("300000"),
                  expected_yield_per_acre=D("35"), yield_unit=YieldUnit.MAUND,
                  selling_price_pkr_per_yield_unit=D("3000"), costs_per_acre=COSTS, provenance=SYNTHETIC)
    values.update(changes)
    return EconomicInput(**values)


def val(result, name):
    return result.metrics[name].value


def test_synthetic_arithmetic_control_fixture_independent_expected_values():
    result = calculate_economics(fixture())
    assert val(result, "production_cost_per_acre") == D("75000")
    assert val(result, "total_production_cost") == D("262500.0")
    assert val(result, "expected_production_per_acre") == D("35")
    assert val(result, "total_expected_production") == D("122.5")
    assert val(result, "total_expected_production_kg") == D("4900.0")
    assert val(result, "gross_revenue_per_acre") == D("105000")
    assert val(result, "total_gross_revenue") == D("367500.0")
    assert val(result, "net_profit_per_acre") == D("30000")
    assert val(result, "total_net_profit") == D("105000.0")
    assert val(result, "roi_percent") == D("40")
    with localcontext() as ctx:
        ctx.prec = 50
        assert val(result, "break_even_price_per_yield_unit") == D("262500.0") / D("122.5")
    assert val(result, "break_even_yield_per_acre") == D("25")
    assert val(result, "seasonal_budget_balance") == D("37500.0")
    assert val(result, "budget_feasibility") == "within_budget"
    assert result.provenance["provenance_type"] == "synthetic_demo"


def test_missing_cost_is_not_zero_and_revenue_remains_independent():
    result = calculate_economics(fixture(costs_per_acre=COSTS[:-1]))
    for metric in ("production_cost_per_acre", "total_production_cost", "net_profit_per_acre", "roi_percent",
                   "break_even_price_per_yield_unit", "break_even_yield_per_acre", "budget_feasibility"):
        assert not result.metrics[metric].available
    assert val(result, "total_gross_revenue") == D("367500.0")
    assert result.metrics["production_cost_per_acre"].reason_code == "PRODUCTION_COST_INCOMPLETE"


@pytest.mark.parametrize("changes,metric", [
    ({"expected_yield_per_acre": None}, "total_expected_production"),
    ({"selling_price_pkr_per_yield_unit": None}, "total_gross_revenue"),
    ({"seasonal_budget_pkr": None}, "seasonal_budget_balance"),
])
def test_missing_inputs_only_disable_dependent_metrics(changes, metric):
    result = calculate_economics(fixture(**changes))
    assert not result.metrics[metric].available
    assert result.metrics["total_production_cost"].available


def test_zero_production_and_zero_price_denominators():
    zero_yield = calculate_economics(fixture(expected_yield_per_acre=D("0")))
    assert val(zero_yield, "total_expected_production") == 0
    assert val(zero_yield, "total_gross_revenue") == 0
    assert val(zero_yield, "total_net_profit") == D("-262500.0")
    assert val(zero_yield, "roi_percent") == D("-100")
    assert not zero_yield.metrics["break_even_price_per_yield_unit"].available
    zero_price = calculate_economics(fixture(selling_price_pkr_per_yield_unit=D("0")))
    assert val(zero_price, "total_gross_revenue") == 0
    assert not zero_price.metrics["break_even_yield_per_acre"].available


def test_zero_complete_cost_and_missing_yield_preserve_independent_metrics():
    zero_costs = tuple(ProductionCost(cat, D("0"), SYNTHETIC) for cat in CostCategory)
    zero = calculate_economics(fixture(costs_per_acre=zero_costs))
    assert val(zero, "total_net_profit") == val(zero, "total_gross_revenue")
    assert not zero.metrics["roi_percent"].available
    missing_yield = calculate_economics(fixture(expected_yield_per_acre=None))
    assert val(missing_yield, "break_even_yield_per_acre") == D("25")
    assert not missing_yield.metrics["break_even_price_per_yield_unit"].available


def test_budget_boundary_and_deficit():
    assert val(calculate_economics(fixture(seasonal_budget_pkr=D("262500"))), "budget_feasibility") == "exact_budget"
    assert val(calculate_economics(fixture(seasonal_budget_pkr=D("1"))), "budget_feasibility") == "over_budget"


@pytest.mark.parametrize("field,value", [
    ("acreage", 0), ("acreage", -1), ("acreage", True), ("acreage", "NaN"), ("acreage", "Infinity"),
    ("seasonal_budget_pkr", -1), ("expected_yield_per_acre", -1),
    ("selling_price_pkr_per_yield_unit", -1), ("crop_id", "barley"), ("yield_unit", "tonne"),
])
def test_invalid_input_rejected(field, value):
    with pytest.raises(EconomicValidationError):
        fixture(**{field: value})


def test_cost_duplicate_and_cost_negative_rejected():
    with pytest.raises(EconomicValidationError):
        fixture(costs_per_acre=COSTS + (COSTS[0],))
    with pytest.raises(EconomicValidationError):
        ProductionCost(CostCategory.SEED, D("-1"), SYNTHETIC)


def test_provenance_reference_metadata_and_serialization():
    with pytest.raises(EconomicValidationError):
        InputProvenance(ProvenanceType.DOCUMENTED_REFERENCE)
    result = calculate_economics(fixture())
    exported = export_economic_result(result)
    assert exported["metrics"]["total_net_profit"]["value"] == "105000.0"
    assert exported["provenance"]["provenance_type"] == "synthetic_demo"
    assert export_economic_result(calculate_economics(fixture())) == exported


def test_provenance_is_preserved_and_mixed_sources_are_explicit():
    documented = InputProvenance(ProvenanceType.DOCUMENTED_REFERENCE, source_reference="catalog:test",
                                 assumptions=("documented assumption",), limitations=("limited scope",))
    homogeneous = calculate_economics(fixture(provenance=documented,
        costs_per_acre=tuple(ProductionCost(cost.category, cost.amount_pkr_per_acre, documented) for cost in COSTS)))
    assert homogeneous.provenance["calculation_classification"] == "documented_reference"
    assert homogeneous.input_provenance["costs_per_acre"]["seed"]["source_reference"] == "catalog:test"
    mixed = calculate_economics(fixture(provenance=documented))
    assert mixed.provenance["calculation_classification"] == "mixed_source"
    assert set(mixed.provenance["source_types"]) == {"documented_reference", "synthetic_demo"}
    assert mixed.input_provenance["costs_per_acre"]["seed"]["provenance_type"] == "synthetic_demo"


def test_decimal_context_does_not_change_result_or_serialization():
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 6, ROUND_DOWN
        low = export_economic_result(calculate_economics(fixture()))
    with localcontext() as ctx:
        ctx.prec, ctx.rounding = 28, ROUND_HALF_UP
        high = export_economic_result(calculate_economics(fixture()))
    assert low == high
    assert low["metrics"]["break_even_price_per_yield_unit"]["value"] == "2142.8571428571428571428571428571428571428571428571"


def test_consistent_maund_kg_conversion_preserves_economics():
    maund = calculate_economics(fixture())
    kg = calculate_economics(fixture(expected_yield_per_acre=D("1400"), yield_unit=YieldUnit.KG,
                                     selling_price_pkr_per_yield_unit=D("75")))
    for metric in ("total_gross_revenue", "total_net_profit", "roi_percent"):
        assert val(maund, metric) == val(kg, metric)
    assert val(kg, "total_expected_production") == D("4900.0")


@pytest.mark.parametrize("field,value", [
    ("acreage", "1e41"), ("seasonal_budget_pkr", "1e41"),
    ("expected_yield_per_acre", "1e41"), ("selling_price_pkr_per_yield_unit", "1e41"),
])
def test_extreme_finite_numbers_rejected(field, value):
    with pytest.raises(EconomicValidationError):
        fixture(**{field: D(value)})


def test_small_positive_values_are_preserved_and_too_fine_exponents_rejected():
    tiny = D("1e-40")
    assert fixture(acreage=tiny).acreage == tiny
    with pytest.raises(EconomicValidationError):
        fixture(acreage=D("1e-41"))


def test_unavailable_reason_codes_distinguish_dependencies_and_zero_denominators():
    missing_yield = calculate_economics(fixture(expected_yield_per_acre=None))
    assert missing_yield.metrics["roi_percent"].reason_code == "NET_PROFIT_UNAVAILABLE"
    assert missing_yield.metrics["break_even_price_per_yield_unit"].reason_code == "EXPECTED_YIELD_UNAVAILABLE"
    assert missing_yield.metrics["break_even_yield_per_acre"].available
    missing_price = calculate_economics(fixture(selling_price_pkr_per_yield_unit=None))
    assert missing_price.metrics["roi_percent"].reason_code == "NET_PROFIT_UNAVAILABLE"
    assert missing_price.metrics["break_even_yield_per_acre"].reason_code == "SELLING_PRICE_UNAVAILABLE"
    zero_yield = calculate_economics(fixture(expected_yield_per_acre=D("0")))
    assert zero_yield.metrics["break_even_price_per_yield_unit"].reason_code == "ZERO_TOTAL_PRODUCTION"
    zero_price = calculate_economics(fixture(selling_price_pkr_per_yield_unit=D("0")))
    assert zero_price.metrics["break_even_yield_per_acre"].reason_code == "ZERO_SELLING_PRICE"


def test_exact_zero_profit_break_even():
    result = calculate_economics(fixture(expected_yield_per_acre=D("30"), selling_price_pkr_per_yield_unit=D("2500")))
    assert val(result, "net_profit_per_acre") == 0
    assert val(result, "total_net_profit") == 0


def test_engine_has_no_network_or_ollama_dependencies():
    import ast
    from pathlib import Path
    tree = ast.parse(Path("engine/economics.py").read_text())
    imports = {alias.name.split(".")[0] for node in ast.walk(tree)
               if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}
    assert not imports.intersection({"requests", "httpx", "urllib", "socket", "ollama"})


def test_exact_large_operand_multiplication_and_wide_magnitude_budget_balance():
    huge = D("9" * 40)
    result = calculate_economics(fixture(acreage=huge, expected_yield_per_acre=huge,
        selling_price_pkr_per_yield_unit=huge))
    with localcontext() as context:
        context.prec = 200
        expected_product = huge * huge * huge
    assert val(result, "total_gross_revenue") == expected_product
    small_costs = tuple(ProductionCost(cat, D("1e-40") if cat is CostCategory.OTHER else
        D("1e40") if cat is CostCategory.SEED else D("0"), SYNTHETIC) for cat in CostCategory)
    boundary = calculate_economics(fixture(acreage=D("1"), seasonal_budget_pkr=D("1e40"),
                                            costs_per_acre=small_costs))
    assert val(boundary, "seasonal_budget_balance") == D("-1e-40")
    assert val(boundary, "budget_feasibility") == "over_budget"


def test_exact_fractional_input_arithmetic():
    result = calculate_economics(fixture(acreage=D("0.125"), expected_yield_per_acre=D("0.25"),
        selling_price_pkr_per_yield_unit=D("0.5")))
    assert val(result, "total_expected_production") == D("0.03125")
    assert val(result, "total_gross_revenue") == D("0.015625")


@pytest.mark.parametrize("settings", [
    {"prec": 6, "rounding": ROUND_DOWN},
    {"prec": 9, "rounding": ROUND_HALF_UP, "Emin": -2, "Emax": 2},
    {"prec": 12, "traps": [Inexact]},
    {"prec": 15, "traps": [Rounded]},
    {"prec": 7, "clamp": 1},
])
def test_fully_isolated_decimal_context_preserves_serialized_result(settings):
    expected = export_economic_result(calculate_economics(fixture()))
    with localcontext() as external:
        external.prec = settings.get("prec", external.prec)
        external.rounding = settings.get("rounding", external.rounding)
        external.Emin = settings.get("Emin", external.Emin)
        external.Emax = settings.get("Emax", external.Emax)
        external.clamp = settings.get("clamp", external.clamp)
        for signal in settings.get("traps", []):
            external.traps[signal] = True
        external.clear_flags()
        before = external.copy()
        actual = export_economic_result(calculate_economics(fixture()))
        assert actual == expected
        assert external.prec == before.prec and external.rounding == before.rounding
        assert external.Emin == before.Emin and external.Emax == before.Emax
        assert external.clamp == before.clamp
        assert external.traps == before.traps and external.flags == before.flags


def test_runtime_network_isolation_for_complete_and_missing_inputs(monkeypatch):
    attempted = []
    def blocked(*args, **kwargs):
        attempted.append((args, kwargs))
        raise AssertionError("Economic engine attempted a network operation")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    complete = calculate_economics(fixture())
    incomplete = calculate_economics(fixture(expected_yield_per_acre=None, costs_per_acre=COSTS[:-1]))
    assert val(complete, "total_net_profit") == D("105000.0")
    assert not incomplete.metrics["total_production_cost"].available
    assert not attempted
