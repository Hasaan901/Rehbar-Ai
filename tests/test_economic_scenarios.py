from decimal import Decimal as D
from decimal import Context, ROUND_DOWN, ROUND_UP, Inexact, Rounded, localcontext

import pytest
import socket

from engine.economic_scenarios import (compare_scenarios, demo_adjustments, evaluate_scenario,
    run_scenarios, run_sensitivity)
from models.economic_scenarios import ScenarioAdjustment, ScenarioId, SensitivitySetting
from models.economics import (CostCategory, EconomicInput, EconomicValidationError, InputProvenance,
    ProductionCost, ProvenanceType, YieldUnit)
from services.economics_service import (calculate_base, compare_crop_inputs, dependency_fingerprint,
    economic_warnings, public_economic_export, result_is_current, validate_cultivated_area)
from engine.economics import calculate_economics


def valid_export_result(**extra):
    payload = {"schema_version": "PRIVATE_SCHEMA", "engine_version": "1.0.0", "status": "valid",
        "base": calculate_economics(fixture()).to_dict(), "warnings": []}
    payload.update(extra)
    return payload

SYNTH = InputProvenance(ProvenanceType.SYNTHETIC_DEMO, assumptions=("Synthetic test fixture.",),
                        limitations=("Not real agricultural data.",))
COSTS = tuple(ProductionCost(category, D(amount), SYNTH) for category, amount in zip(CostCategory,
    ("8000", "20000", "12000", "7000", "8000", "5000", "10000", "5000", "0", "0")))


def fixture(**changes):
    values = dict(crop_id="wheat", acreage=D("3.5"), seasonal_budget_pkr=D("300000"),
        expected_yield_per_acre=D("35"), yield_unit=YieldUnit.MAUND,
        selling_price_pkr_per_yield_unit=D("3000"), costs_per_acre=COSTS, provenance=SYNTH)
    values.update(changes)
    return EconomicInput(**values)


def controls():
    return demo_adjustments(InputProvenance(ProvenanceType.SYNTHETIC_DEMO,
        assumptions=("Illustrative adjustments, not empirical estimates.",),
        limitations=("Not forecasts or probabilities.",)))


def test_adverse_base_favorable_synthetic_arithmetic_independent_assertions():
    outcomes = {item.scenario_id.value: evaluate_scenario(fixture(), item) for item in controls()}
    adverse = outcomes["adverse"].economic_result.metrics
    base = outcomes["base"].economic_result.metrics
    favorable = outcomes["favorable"].economic_result.metrics
    assert adverse["total_production_cost"].value == D("288750.0")
    assert adverse["expected_production_per_acre"].value == D("28.00")
    assert adverse["total_expected_production"].value == D("98.000")
    assert adverse["total_gross_revenue"].value == D("220500.00000")
    assert adverse["total_net_profit"].value == D("-68250.00000")
    assert adverse["seasonal_budget_balance"].value == D("11250.0")
    assert base["total_net_profit"].value == D("105000.0")
    assert favorable["total_production_cost"].value == D("236250.00")
    assert favorable["expected_production_per_acre"].value == D("42.00")
    assert favorable["total_expected_production"].value == D("147.000")
    assert favorable["total_gross_revenue"].value == D("485100.00000")
    assert favorable["total_net_profit"].value == D("248850.00000")
    assert favorable["seasonal_budget_balance"].value == D("63750.00")
    comparison = run_scenarios(fixture(), controls())
    assert comparison["profit_range"] == {"minimum": D("-68250.00000"), "maximum": D("248850.00000"), "available": True}
    assert comparison["loss_scenario_count"] == 1
    assert comparison["scenarios"]["adverse"]["metrics"]["roi_percent"] < 0
    assert comparison["scenarios"]["adverse"]["adjustment_provenance"]["provenance_type"] == "synthetic_demo"


def test_base_is_original_input_object_and_scenarios_are_not_probabilities():
    original = fixture()
    base = evaluate_scenario(original, controls()[1])
    assert base.adjusted_input is original
    assert "probability" not in " ".join(base.limitations).lower()


@pytest.mark.parametrize("values", [
    (True, 0, 0), ("NaN", 0, 0), ("Infinity", 0, 0), (-101, 0, 0), (0, 101, 0),
])
def test_invalid_scenario_adjustments_rejected(values):
    with pytest.raises(EconomicValidationError):
        ScenarioAdjustment(ScenarioId.ADVERSE, *values, SYNTH)


def test_zero_yield_price_cost_adjustment_and_out_of_range_are_handled():
    zero = ScenarioAdjustment(ScenarioId.ADVERSE, -100, -100, -100, SYNTH)
    out = evaluate_scenario(fixture(), zero)
    assert out.available
    assert out.economic_result.metrics["total_production_cost"].value == 0
    too_precise = ScenarioAdjustment(ScenarioId.FAVORABLE, D("33.33333333333333333333333333333333333333"), 0, 0, SYNTH)
    assert not evaluate_scenario(fixture(expected_yield_per_acre=D("1e40")), too_precise).available


def test_missing_values_remain_missing_and_incomplete_ranges_are_unavailable():
    incomplete = fixture(expected_yield_per_acre=None, selling_price_pkr_per_yield_unit=None,
                         costs_per_acre=COSTS[:-1])
    output = run_scenarios(incomplete, controls())
    assert not output["coverage_complete"]
    assert output["profit_range"]["available"] is False
    assert output["scenarios"]["base"]["metrics"]["total_gross_revenue"] is None


def test_explicit_zero_denominator_does_not_create_missing_input_warning():
    zero_costs = tuple(ProductionCost(category, D("0"), SYNTH) for category in CostCategory)
    zero_cost_input = fixture(costs_per_acre=zero_costs)
    result = calculate_economics(zero_cost_input)
    warnings = economic_warnings(result, zero_cost_input)
    assert "ECONOMIC_INPUTS_INCOMPLETE" not in warnings


def test_duplicate_scenario_ids_rejected_and_partial_coverage_reported():
    items = list(controls())
    unavailable = evaluate_scenario(fixture(expected_yield_per_acre=D("1e40")),
        ScenarioAdjustment(ScenarioId.FAVORABLE, D("33.33333333333333333333333333333333333333"), 0, 0, SYNTH))
    output = compare_scenarios([evaluate_scenario(fixture(), items[1]), unavailable])
    assert not output["coverage_complete"]
    assert not output["profit_range"]["available"]
    with pytest.raises(EconomicValidationError):
        run_scenarios(fixture(), (items[1], items[1]))


def test_sensitivity_changes_one_factor_only_and_reports_deltas():
    output = run_sensitivity(fixture(), SensitivitySetting(D("10")))
    assert output["analysis_type"] == "one_factor_at_a_time"
    assert output["factors"]["yield"]["positive"]["profit_or_loss"] == D("141750.000")
    assert output["factors"]["selling_price"]["positive"]["profit_or_loss"] == D("141750.00000")
    assert output["factors"]["production_cost"]["positive"]["profit_or_loss"] == D("78750.00")
    assert output["factors"]["yield"]["positive"]["adjustment_pct"] == (D("10"), D("0"), D("0"))


def test_sensitivity_missing_values_stay_unavailable_and_budget_change_is_detected():
    output = run_sensitivity(fixture(seasonal_budget_pkr=D("280000")), SensitivitySetting(D("10")))
    assert output["factors"]["production_cost"]["positive"]["budget_feasibility_changed"] is True
    missing = run_sensitivity(fixture(expected_yield_per_acre=None), SensitivitySetting(D("10")))
    assert missing["factors"]["yield"]["positive"]["profit_or_loss"] is None


def test_farm_area_validation_and_comparable_crop_tie():
    validate_cultivated_area(D("1.5"), D("3.5"))
    with pytest.raises(ValueError): validate_cultivated_area(D("4"), D("3.5"))
    crop_a, crop_b = fixture(), fixture(crop_id="rice")
    result = compare_crop_inputs({"wheat": crop_a, "rice": crop_b})
    assert result["comparable"] and result["tied_crop_ids"] == ["rice", "wheat"]
    assert result["leader_crop_id"] is None
    leader = compare_crop_inputs({"wheat": crop_a,
        "rice": fixture(crop_id="rice", selling_price_pkr_per_yield_unit=D("3100"))}, controls())
    assert leader["leader_crop_id"] == "rice"
    assert all(item["coverage_complete"] for item in leader["scenario_coverage"].values())


def test_crop_comparison_abstains_for_incomplete_or_incompatible_inputs():
    incomplete = compare_crop_inputs({"wheat": fixture(), "rice": fixture(crop_id="rice", expected_yield_per_acre=None)})
    assert not incomplete["comparable"] and incomplete["leader_crop_id"] is None
    mismatch = compare_crop_inputs({"wheat": fixture(), "rice": fixture(crop_id="rice", acreage=D("2"))})
    assert not mismatch["comparable"]


def test_fingerprint_invalidation_excludes_language_and_export_allowlist():
    adjustments = controls()
    sensitivity = SensitivitySetting()
    first = dependency_fingerprint(inputs=fixture(), farm_id="private-id", farm_acreage=D("4"),
        scenarios=adjustments, sensitivity=sensitivity, rotation_identity="rotation-id")
    changed = dependency_fingerprint(inputs=fixture(selling_price_pkr_per_yield_unit=D("3100")),
        farm_id="private-id", farm_acreage=D("4"), scenarios=adjustments,
        sensitivity=sensitivity, rotation_identity="rotation-id")
    assert result_is_current(first, first) and not result_is_current(first, changed)
    switched_farm = dependency_fingerprint(inputs=fixture(), farm_id="another-farm", farm_acreage=D("4"),
        scenarios=adjustments, sensitivity=sensitivity, rotation_identity="rotation-id")
    assert not result_is_current(first, switched_farm)
    comparison_before = dependency_fingerprint(inputs=fixture(), farm_id="private-id", farm_acreage=D("4"),
        scenarios=adjustments, sensitivity=sensitivity, comparison_crops=("wheat", "rice"),
        comparison_inputs={"wheat": fixture(), "rice": fixture(crop_id="rice")})
    comparison_after = dependency_fingerprint(inputs=fixture(), farm_id="private-id", farm_acreage=D("4"),
        scenarios=adjustments, sensitivity=sensitivity, comparison_crops=("wheat", "rice"),
        comparison_inputs={"wheat": fixture(), "rice": fixture(crop_id="rice", selling_price_pkr_per_yield_unit=D("3100"))})
    assert not result_is_current(comparison_before, comparison_after)
    base = calculate_economics(fixture()).to_dict()
    public = public_economic_export({"schema_version": "ATTACKER_VERSION", "status": "valid", "base": base, "warnings": [],
        "private": {"farmer_name": "PRIVATE_MARKER", "coordinates": [1, 2], "fingerprint": first}}, current=True)
    serialized = str(public)
    assert "PRIVATE_MARKER" not in serialized and first not in serialized
    assert "farmer_name" not in serialized and "coordinates" not in serialized
    with pytest.raises(ValueError): public_economic_export({"status": "valid", "base": base}, current=False)


def test_public_export_rejects_nonfinite_numbers_and_private_nested_markers():
    base = calculate_economics(fixture()).to_dict()
    base["metrics"]["total_net_profit"]["value"] = "NaN"
    with pytest.raises(ValueError): public_economic_export({"status": "valid", "base": base}, current=True)


def test_public_export_filters_uncontrolled_warning_text_and_rejects_nonfinite_scenario_values():
    payload = valid_export_result(warnings=["BASE_SCENARIO_LOSS"], private={"nested": "PRIVATE_MARKER"})
    public = public_economic_export(payload, current=True)
    assert public["schema_version"] == 1
    assert "PRIVATE_MARKER" not in str(public)
    corrupted = valid_export_result()
    corrupted["base"]["metrics"]["total_net_profit"]["reason_code"] = "PRIVATE_MARKER"
    with pytest.raises(ValueError): public_economic_export(corrupted, current=True)
    bad_provenance = valid_export_result()
    bad_provenance["base"]["provenance"]["calculation_classification"] = ["PRIVATE_MARKER"]
    with pytest.raises(ValueError): public_economic_export(bad_provenance, current=True)
    with pytest.raises(ValueError):
        public_economic_export({**valid_export_result(), "scenarios": {"scenarios": {
            "base": {"available": True, "metrics": {"total_net_profit": "NaN"}}}}}, current=True)


def test_scenario_service_runtime_network_isolation(monkeypatch):
    attempted = []
    def blocked(*args, **kwargs):
        attempted.append(args)
        raise AssertionError("network operation attempted")
    monkeypatch.setattr(socket.socket, "connect", blocked)
    monkeypatch.setattr(socket.socket, "connect_ex", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    output = run_scenarios(fixture(), controls())
    sensitivity = run_sensitivity(fixture(expected_yield_per_acre=None), SensitivitySetting())
    base = calculate_base(fixture())
    comparison = compare_crop_inputs({"wheat": fixture(), "rice": fixture(crop_id="rice")})
    exported = public_economic_export({"base": base["base"].to_dict(), "status": "valid"}, current=True)
    assert output["scenarios"]["base"]["metrics"]["total_net_profit"] == D("105000.0")
    assert sensitivity["factors"]["yield"]["positive"]["profit_or_loss"] is None
    assert comparison["comparable"] and exported["crop_id"] == "wheat"
    assert attempted == []


@pytest.mark.parametrize("external_precision", [3, 9, 28])
def test_exact_funding_calculation_is_independent_of_external_decimal_context(external_precision):
    inputs = fixture(seasonal_budget_pkr=D("1"))
    with localcontext(Context(prec=external_precision, rounding=ROUND_DOWN, Emin=-2, Emax=2,
                             traps=[Inexact, Rounded], clamp=1)) as caller:
        before = caller.copy()
        result = run_scenarios(inputs, controls())
        assert result["additional_funding_required"] == {
            "adverse": D("288749"), "base": D("262499"), "favorable": D("236249")}
        assert caller.prec == before.prec and caller.rounding == before.rounding
        assert caller.Emin == before.Emin and caller.Emax == before.Emax and caller.clamp == before.clamp
        assert caller.traps == before.traps and caller.flags == before.flags


def test_complete_scenario_and_sensitivity_results_ignore_decimal_caller_context():
    ordinary = run_scenarios(fixture(), controls())
    ordinary_sensitivity = run_sensitivity(fixture(), SensitivitySetting(D("10")))
    for precision, rounding, emax, trap in ((3, ROUND_DOWN, 2, Inexact), (6, ROUND_UP, 4, Rounded)):
        with localcontext(Context(prec=precision, rounding=rounding, Emin=-4, Emax=emax,
                                 traps=[trap], clamp=1)):
            assert run_scenarios(fixture(), controls()) == ordinary
            assert run_sensitivity(fixture(), SensitivitySetting(D("10"))) == ordinary_sensitivity


def test_public_export_uses_fixed_schema_and_validates_nested_contract_values():
    good = valid_export_result()
    exported = public_economic_export(good, current=True)
    assert exported["schema_version"] == 1
    bad_unit = valid_export_result()
    bad_unit["base"]["metrics"]["total_net_profit"]["unit"] = "PRIVATE_MARKER"
    with pytest.raises(ValueError): public_economic_export(bad_unit, current=True)
    bad_availability = valid_export_result()
    bad_availability["base"]["metrics"]["total_net_profit"]["available"] = False
    with pytest.raises(ValueError): public_economic_export(bad_availability, current=True)
    bad_magnitude = valid_export_result()
    bad_magnitude["base"]["metrics"]["total_net_profit"]["value"] = "1e999999"
    with pytest.raises(ValueError): public_economic_export(bad_magnitude, current=True)
    bad_schema = valid_export_result(schema_version={"private": "PRIVATE_MARKER"})
    safe = public_economic_export(bad_schema, current=True)
    assert "PRIVATE_MARKER" not in str(safe)


@pytest.mark.parametrize("status", ["stale", "invalid", "superseded", None])
def test_export_rejects_nonvalid_structured_status_even_if_caller_says_current(status):
    payload = valid_export_result(status=status)
    with pytest.raises(ValueError): public_economic_export(payload, current=True)


def test_crop_comparison_rejects_key_identity_and_requires_two_comparable_crops():
    with pytest.raises(ValueError): compare_crop_inputs({"rice": fixture()})
    with pytest.raises(ValueError): compare_crop_inputs({"wheat": fixture(crop_id="rice")})
    one = compare_crop_inputs({"wheat": fixture()})
    assert not one["comparable"] and one["leader_crop_id"] is None


def test_crop_comparison_does_not_mix_synthetic_and_documented_provenance():
    documented = InputProvenance(ProvenanceType.DOCUMENTED_REFERENCE,
        source_reference="Example published reference", assumptions=("Documented input.",))
    documented_costs = tuple(ProductionCost(cost.category, cost.amount_pkr_per_acre, documented) for cost in COSTS)
    output = compare_crop_inputs({"wheat": fixture(), "rice": fixture(crop_id="rice",
        provenance=documented, costs_per_acre=documented_costs)})
    assert not output["comparable"] and output["leader_crop_id"] is None


@pytest.mark.parametrize("magnitude", [D("0"), D("-10"), D("-0.01")])
def test_sensitivity_magnitude_must_be_positive(magnitude):
    with pytest.raises(EconomicValidationError): SensitivitySetting(magnitude)


def test_sensitivity_labels_match_actual_negative_and_positive_directions():
    output = run_sensitivity(fixture(), SensitivitySetting(D("10")))
    assert output["factors"]["yield"]["negative"]["adjustment_pct"] == (D("-10"), D("0"), D("0"))
    assert output["factors"]["yield"]["positive"]["adjustment_pct"] == (D("10"), D("0"), D("0"))
    assert output["factors"]["yield"]["negative"]["profit_or_loss"] < output["factors"]["yield"]["positive"]["profit_or_loss"]
