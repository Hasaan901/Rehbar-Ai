"""Multilingual, offline M06 economic analysis interface."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from datetime import datetime, timezone
from decimal import Decimal
import json
import hashlib

import streamlit as st

from engine.economic_scenarios import demo_adjustments, run_scenarios, run_sensitivity, input_fingerprint
from models.economic_scenarios import ScenarioAdjustment, ScenarioId, SensitivitySetting
from models.rotation import FarmContextSnapshot
from models.economics import (CostCategory, EconomicInput, InputProvenance, ProductionCost,
                              ProvenanceType, YieldUnit)
from services.economics_service import (calculate_base, compare_crop_inputs, dependency_fingerprint,
    economic_warnings, public_economic_export, result_is_current, validate_cultivated_area)
from storage.farm_repository import get_active_farm_context
from ui.economic_translations import et
from ui.voice_input import apply_pending_voice_fills, render_number_mic

CROPS = ("wheat", "chickpea", "mustard", "rice", "maize", "mung_bean")
COSTS = tuple(CostCategory)
DEMO_VALUES = {CostCategory.SEED: "8000", CostCategory.FERTILIZER: "20000", CostCategory.IRRIGATION: "12000",
    CostCategory.LAND_PREPARATION: "7000", CostCategory.LABOUR: "8000", CostCategory.CROP_PROTECTION: "5000",
    CostCategory.HARVESTING: "10000", CostCategory.TRANSPORTATION: "5000", CostCategory.LAND_RENT: "0", CostCategory.OTHER: "0"}


def _display(value, language="English"):
    if value is None: return et(language, "Unavailable")
    if isinstance(value, bool): return et(language, "Yes" if value else "No")
    try:
        numeric = value if isinstance(value, Decimal) else Decimal(str(value))
        if numeric.is_finite():
            return f"{numeric:,.2f}".rstrip("0").rstrip(".") if "." in f"{numeric:,.2f}" else f"{numeric:,.2f}"
    except (ValueError, TypeError, ArithmeticError):
        pass
    return str(value)


def _metric_row(language, label, metric):
    if isinstance(metric, dict):
        value, available, unit = metric.get("value"), metric.get("available"), metric.get("unit", "")
    else:
        value, available, unit = metric.value, metric.available, metric.unit
    status = et(language, value) if available and value in {"within_budget", "exact_budget", "over_budget"} else et(language, "Available" if available else "Unavailable")
    shown_value = et(language, value) if value in {"within_budget", "exact_budget", "over_budget"} else _display(value, language)
    return {et(language, "Metric"): label, et(language, "Value"): shown_value,
            et(language, "Unit"): unit, et(language, "Status"): status}


def _build_inputs(language, farm, demo):
    if demo:
        provenance_type = ProvenanceType.SYNTHETIC_DEMO
    else:
        selected_source = st.selectbox(et(language, "provenance"), ("user_supplied", "documented_reference"),
            format_func=lambda value: et(language, value), key="economics_provenance")
        provenance_type = ProvenanceType(selected_source)
    source_reference = st.text_input(et(language, "source_reference"), key="economics_source_reference") if provenance_type is ProvenanceType.DOCUMENTED_REFERENCE else None
    reference_date = st.date_input(et(language, "reference_date"), value=None, key="economics_reference_date") if provenance_type is ProvenanceType.DOCUMENTED_REFERENCE else None
    if provenance_type is ProvenanceType.DOCUMENTED_REFERENCE and not source_reference:
        st.info(et(language, "missing_source"))
        return None
    if demo:
        assumptions = ("Synthetic demonstration fixture; not real agricultural data.",)
        limitations = ("Illustrative only; not a market reference or forecast.",)
    else:
        assumptions_text = st.text_area(et(language, "assumptions_input"), key="economics_assumptions")
        limitations_text = st.text_area(et(language, "limitations_input"), key="economics_limitations")
        assumptions = tuple(line.strip() for line in assumptions_text.splitlines() if line.strip())
        limitations = tuple(line.strip() for line in limitations_text.splitlines() if line.strip())
    provenance = InputProvenance(provenance_type, reference_date=reference_date,
        source_reference=source_reference,
        assumptions=assumptions, limitations=limitations)
    crop = st.selectbox(et(language, "crop"), CROPS, key="economics_crop")
    farm_area = Decimal(str(farm.acreage)) if farm else None
    default_area = Decimal("3.5") if demo else farm_area
    farm_token = hashlib.sha256(f"{farm.id}:{farm.updated_at}".encode()).hexdigest()[:12] if farm and not demo else "none"
    area_override = False
    if farm and not demo:
        area_override = st.checkbox(et(language, "area_override"), key=f"economics_area_override_{farm_token}")
        st.caption(et(language, "area_from_farm"))
    area_key = ("economics_area_demo" if demo else f"economics_area_user_{farm_token}_{'override' if area_override else 'farm'}")
    apply_pending_voice_fills()
    area_disabled = bool(farm and not demo and not area_override)
    a_l, a_r = st.columns([9, 1])
    area = a_l.number_input(et(language, "area"), min_value=0.000001, value=float(default_area) if default_area is not None else None,
                          step=0.25, format="%.4f", key=area_key,
                          disabled=area_disabled)
    render_number_mic("econ_area", area_key, language, min_value=0.000001, disabled=area_disabled, help_text="Speak cultivated acreage", container=a_r)
    if area is None:
        st.info(et(language, "no_result"))
        return None
    if farm and not demo and area is not None:
        try: validate_cultivated_area(Decimal(str(area)), farm_area)
        except ValueError: st.error(et(language, "farm_limit")); area = None
    yield_key = f"economics_yield_{'demo' if demo else 'user'}"
    y_l, y_r = st.columns([9, 1])
    yield_value = y_l.number_input(et(language, "yield_input"), min_value=0.0,
        value=35.0 if demo else None, step=0.5, key=yield_key)
    render_number_mic("econ_yield", yield_key, language, help_text="Speak expected yield", container=y_r)
    unit_label = st.selectbox(et(language, "unit"), ("maund", "kg"), key=f"economics_unit_{'demo' if demo else 'user'}")
    price_key = f"economics_price_{'demo' if demo else 'user'}"
    p_l, p_r = st.columns([9, 1])
    price = p_l.number_input(et(language, "price"), min_value=0.0, value=3000.0 if demo else None,
        step=100.0, key=price_key)
    render_number_mic("econ_price", price_key, language, allow_budget_scale=True, help_text="Speak selling price in PKR", container=p_r)
    budget_default = 300000.0 if demo else (float(farm.seasonal_budget_pkr) if farm else None)
    budget_override = False
    if farm and not demo:
        budget_override = st.checkbox(et(language, "budget_override"), key=f"economics_budget_override_{farm_token}")
        st.caption(et(language, "budget_from_farm"))
    budget_key = ("economics_budget_demo" if demo else f"economics_budget_user_{farm_token}_{'override' if budget_override else 'farm'}")
    budget_disabled = bool(farm and not demo and not budget_override)
    b_l, b_r = st.columns([9, 1])
    budget = b_l.number_input(et(language, "budget"), min_value=0.0, value=budget_default,
        step=1000.0, key=budget_key,
        disabled=budget_disabled)
    render_number_mic("econ_budget", budget_key, language, allow_budget_scale=True, disabled=budget_disabled, help_text="Speak budget in PKR", container=b_r)
    st.subheader(et(language, "costs"))
    cost_values = {}
    columns = st.columns(2)
    for index, category in enumerate(COSTS):
        label = et(language, f"cost_{category.value}")
        default = float(DEMO_VALUES[category]) if demo else None
        cost_key = f"economics_cost_{category.value}_{'demo' if demo else 'user'}"
        with columns[index % 2]:
            c_l, c_r = st.columns([7, 1])
            cost_values[category] = c_l.number_input(label, min_value=0.0, value=default, step=500.0,
                key=cost_key)
            render_number_mic(f"econ_cost_{category.value}", cost_key, language, allow_budget_scale=True, help_text=f"Speak {label}", container=c_r)
    cost_entries = tuple(ProductionCost(category, Decimal(str(amount)), provenance)
                         for category, amount in cost_values.items() if amount is not None)
    economic_input = EconomicInput(crop, Decimal(str(area)),
        Decimal(str(budget)) if budget is not None else None,
        Decimal(str(yield_value)) if yield_value is not None else None,
        YieldUnit(unit_label), Decimal(str(price)) if price is not None else None, cost_entries, provenance)
    st.session_state["economics_area_source"] = "explicit_override" if area_override else "farm_profile" if farm and not demo else "user_supplied"
    st.session_state["economics_budget_source"] = "explicit_override" if budget_override else "farm_profile" if farm and not demo else "user_supplied"
    return economic_input


def render(language: str, *, owner_id: str | None = None) -> None:
    if language != "English":
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;}</style>', unsafe_allow_html=True)
    st.title(et(language, "title"))
    st.caption(et(language, "subtitle"))
    try:
        farm = get_active_farm_context(owner_id=owner_id)
    except Exception:
        farm = None
    if farm:
        st.info(f"{et(language, 'farm')}: {farm.farm_name} · {farm.district_id} · {farm.acreage} acres")
    demo_selected = st.checkbox(et(language, "demo"), key="economics_demo")
    demo_acknowledged = False
    if demo_selected:
        st.warning(et(language, "synthetic"))
        demo_acknowledged = st.checkbox(et(language, "ack"), key="economics_demo_ack")
        if not demo_acknowledged:
            st.info(et(language, "ack_required"))
    else:
        if not farm:
            st.info(et(language, "no_farm"))
    demo = demo_selected and demo_acknowledged
    try:
        inputs = _build_inputs(language, farm, demo)
    except Exception as exc:
        if st.session_state.get("economics_result") is not None:
            st.session_state.economics_result = None
            st.session_state.economics_stale = True
        st.error(f"{et(language, 'incomplete')} ({type(exc).__name__})")
        if st.session_state.get("economics_stale"): st.warning(et(language, "stale"))
        return
    if inputs is None:
        if st.session_state.get("economics_result") is not None:
            st.session_state.economics_result = None
            st.session_state.economics_stale = True
        if st.session_state.get("economics_stale"): st.warning(et(language, "stale"))
        return
    st.subheader(et(language, "scenarios"))
    apply_scenario_adjustments = st.checkbox(et(language, "scenario_ack"), key="economics_scenario_ack")
    scenario_settings = {}
    cols = st.columns(3)
    for col, sid, defaults in zip(cols, ScenarioId,
            ((-20, -25, 10), (0, 0, 0), (20, 10, -10))):
        with col:
            st.markdown(f"**{et(language, sid.value)}**")
            if sid is ScenarioId.BASE:
                scenario_settings[sid] = (0.0, 0.0, 0.0)
                for label in ("yield_adj", "price_adj", "cost_adj"):
                    st.number_input(f"{et(language, label)} · {sid.value}", value=0.0, disabled=True,
                        key=f"economics_{sid.value}_{label}")
                continue
            scenario_settings[sid] = tuple(st.number_input(f"{et(language, label)} · {sid.value}",
                min_value=-100.0, max_value=100.0, value=float(default), step=1.0,
                key=f"economics_{sid.value}_{label}") for label, default in zip(("yield_adj", "price_adj", "cost_adj"), defaults))
    sensitivity_pct = st.number_input(et(language, "sensitivity_pct"), min_value=0.01, max_value=100.0,
        value=10.0, step=1.0, key="economics_sensitivity_pct")
    rotation_result = st.session_state.get("rotation_result")
    rotation_candidates = []
    rotation_current = False
    if isinstance(rotation_result, dict) and farm:
        profile_snapshot = rotation_result.get("farm_context") or {}
        expected_profile = FarmContextSnapshot.from_profile(farm).to_dict()
        stale_codes = set(rotation_result.get("blocking_reason_codes", ()))
        rotation_current = ("STALE_COMPARISON" not in stale_codes
            and rotation_result.get("input_fingerprint")
            and rotation_result.get("input_fingerprint") == st.session_state.get("rotation_result_control_fingerprint")
            and all(profile_snapshot.get(key) == value for key, value in expected_profile.items()))
        if rotation_current:
            rotation_candidates = sorted({row.get("crop_id") for row in rotation_result.get("candidate_results", [])
                if isinstance(row, dict) and row.get("crop_id") in CROPS})
    if rotation_candidates:
        st.caption(et(language, "m05_candidates_note"))
    selected_m05 = st.multiselect(et(language, "m05_candidates"), rotation_candidates,
        key="economics_m05_candidates", disabled=not rotation_current)
    selected_crops = st.multiselect(et(language, "comparison"), CROPS, default=[inputs.crop_id],
        key="economics_compare_crops")
    selected_crops = list(dict.fromkeys([*selected_crops, *selected_m05]))
    comparison_inputs = {inputs.crop_id: inputs} if inputs.crop_id in selected_crops else {}
    for other_crop in selected_crops:
        if other_crop == inputs.crop_id:
            continue
        with st.expander(f"{et(language, 'Crop')}: {other_crop}"):
            other_yield = st.number_input(f"{other_crop} · {et(language, 'yield_input')}", min_value=0.0,
                value=None, key=f"economics_compare_{other_crop}_yield")
            other_price = st.number_input(f"{other_crop} · {et(language, 'price')}", min_value=0.0,
                value=None, key=f"economics_compare_{other_crop}_price")
            other_costs = []
            for category in COSTS:
                amount = st.number_input(f"{other_crop} · {et(language, f'cost_{category.value}')}",
                    min_value=0.0, value=None, key=f"economics_compare_{other_crop}_{category.value}")
                if amount is not None:
                    other_costs.append(ProductionCost(category, Decimal(str(amount)), inputs.provenance))
            comparison_inputs[other_crop] = replace(inputs, crop_id=other_crop,
                expected_yield_per_acre=Decimal(str(other_yield)) if other_yield is not None else None,
                selling_price_pkr_per_yield_unit=Decimal(str(other_price)) if other_price is not None else None,
                costs_per_acre=tuple(other_costs))
    default_adjustments = {ScenarioId.ADVERSE: (-20.0, -25.0, 10.0), ScenarioId.BASE: (0.0, 0.0, 0.0),
                           ScenarioId.FAVORABLE: (20.0, 10.0, -10.0)}
    scenario_is_demo = all(tuple(float(value) for value in scenario_settings[sid]) == default_adjustments[sid]
                           for sid in ScenarioId if sid in scenario_settings)
    adjustments_provenance = InputProvenance(ProvenanceType.SYNTHETIC_DEMO if scenario_is_demo else ProvenanceType.USER_SUPPLIED,
        assumptions=(("Illustrative scenario percentages; not empirical risk estimates.",) if scenario_is_demo else
                     ("User-entered scenario adjustments.",)),
        limitations=("No scenario probabilities; not a forecast.",))
    try:
        adjustments = tuple(ScenarioAdjustment(sid, *values, adjustments_provenance)
                            for sid, values in scenario_settings.items()
                            if sid is ScenarioId.BASE or apply_scenario_adjustments)
    except (ValueError, TypeError) as exc:
        st.session_state.economics_result = None
        st.session_state.economics_stale = True
        st.error(et(language, "incomplete"))
        st.warning(et(language, "stale"))
        return
    sensitivity = SensitivitySetting(Decimal(str(sensitivity_pct)))
    active_farm_id = farm.id if farm and not demo else None
    fingerprint = dependency_fingerprint(inputs=inputs, farm_id=active_farm_id,
        farm_acreage=Decimal(str(farm.acreage)) if farm and not demo else None, scenarios=adjustments,
        sensitivity=sensitivity,
        # Bind the economics result to M05's exact input dependency identity.
        # The comparison ID identifies a displayable comparison but is not the
        # M05 result fingerprint validated by the M07 evidence adapter.
        rotation_identity=st.session_state.get("rotation_result", {}).get("input_fingerprint")
        if isinstance(st.session_state.get("rotation_result"), dict) else None,
        comparison_crops=selected_crops, comparison_inputs=comparison_inputs,
        farm_context=({"profile_id": str(farm.id), "acreage": str(farm.acreage),
            "seasonal_budget_pkr": int(farm.seasonal_budget_pkr), "district_id": str(farm.district_id),
            "previous_crop": str(farm.previous_crop), "previous_crop_other": farm.previous_crop_other,
            "location_mode": str(farm.location_mode),
            "latitude": None if farm.latitude is None else str(farm.latitude),
            "longitude": None if farm.longitude is None else str(farm.longitude),
            "next_season": str(farm.next_season), "irrigation_access": str(farm.irrigation_access),
            "soil_texture": str(farm.soil_texture), "soil_ph": None if farm.soil_ph is None else str(farm.soil_ph),
            "updated_at": str(farm.updated_at), "area_source": st.session_state.get("economics_area_source"),
            "budget_source": st.session_state.get("economics_budget_source")} if farm and not demo else None))
    if farm and not demo:
        st.session_state["assistant_economics_snapshot"] = {
            "inputs": inputs, "farm_id": active_farm_id,
            "farm_acreage": Decimal(str(farm.acreage)), "scenarios": adjustments,
            "sensitivity": sensitivity, "rotation_identity": st.session_state.get("rotation_result", {}).get("input_fingerprint")
                if isinstance(st.session_state.get("rotation_result"), dict) else None,
            "comparison_crops": tuple(selected_crops), "comparison_inputs": dict(comparison_inputs),
            "area_source": st.session_state.get("economics_area_source"),
            "budget_source": st.session_state.get("economics_budget_source"),
            "fingerprint": fingerprint,
        }
    else:
        st.session_state.pop("assistant_economics_snapshot", None)
    stored = st.session_state.get("economics_result")
    stored_fp = st.session_state.get("economics_fingerprint")
    if stored is not None and not result_is_current(stored_fp, fingerprint):
        st.session_state.economics_result = None
        st.session_state.economics_stale = True
        st.session_state.pop("economics_generated_at", None)
        stored = None
    if st.button(et(language, "calculate"), type="primary", key="economics_calculate"):
        if demo_selected and not demo_acknowledged:
            st.error(et(language, "ack_required"))
        else:
            scenario_result = run_scenarios(inputs, adjustments)
            base = calculate_base(inputs, farm_context={"farm_id": active_farm_id,
                "farm_acreage": str(farm.acreage) if farm and not demo else None,
                "district_id": farm.district_id if farm and not demo else None,
                "seasonal_budget_pkr": str(farm.seasonal_budget_pkr) if farm and not demo else None,
                "cultivated_area_source": st.session_state.get("economics_area_source"),
                "budget_source": st.session_state.get("economics_budget_source")})
            sensitivity_result = run_sensitivity(inputs, sensitivity)
            crop_comparison = compare_crop_inputs(comparison_inputs, adjustments) if comparison_inputs else None
            warnings = list(base["warnings"])
            scenario_records = scenario_result["scenarios"]
            adverse_profit = scenario_records.get("adverse", {}).get("metrics", {}).get("total_net_profit")
            base_profit = scenario_records.get("base", {}).get("metrics", {}).get("total_net_profit")
            favorable_profit = scenario_records.get("favorable", {}).get("metrics", {}).get("total_net_profit")
            if adverse_profit is not None and adverse_profit < 0: warnings.append("ADVERSE_SCENARIO_LOSS")
            if len({value < 0 for value in (adverse_profit, base_profit, favorable_profit) if value is not None}) > 1:
                warnings.append("ECONOMIC_OUTCOME_SENSITIVE")
            if set(scenario_result["scenarios"]) != {item.value for item in ScenarioId}:
                warnings.append("SCENARIO_ADJUSTMENTS_NOT_ACKNOWLEDGED")
            elif not scenario_result["coverage_complete"]:
                warnings.append("SCENARIO_CALCULATIONS_UNAVAILABLE")
            st.session_state.economics_result = {"schema_version": 1, "engine_version": "1.0.0",
                "base": base["base"].to_dict(), "warnings": list(dict.fromkeys(warnings)), "scenarios": scenario_result,
                "sensitivity": sensitivity_result, "crop_comparison": crop_comparison,
                "assumptions": base["assumptions"], "limitations": base["limitations"],
                "status": "valid", "dependency_fingerprint": fingerprint,
                "farm_context": base["farm_context"]}
            st.session_state["economics_generated_at"] = datetime.now(timezone.utc).isoformat()
            st.session_state.economics_fingerprint = fingerprint
            st.session_state.economics_stale = False
            st.rerun()
    if st.session_state.get("economics_stale"):
        st.warning(et(language, "stale"))
    stored = st.session_state.get("economics_result")
    if not stored:
        st.info(et(language, "no_result"))
        return
    st.subheader(et(language, "summary"))
    metric_names = ("total_production_cost", "total_expected_production", "total_gross_revenue",
                    "total_net_profit", "roi_percent", "break_even_price_per_yield_unit",
                    "break_even_yield_per_acre", "seasonal_budget_balance", "budget_feasibility")
    base_metrics = stored["base"]["metrics"]
    st.table([_metric_row(language, et(language, key), base_metrics[key]) for key in metric_names])
    st.subheader(et(language, "provenance_details"))
    provenance = stored["base"].get("input_provenance", {})
    overall_provenance = provenance.get("economic_input", {})
    provenance_rows = [{et(language, "input_name"): et(language, "economic_input"),
        et(language, "source_type"): et(language, overall_provenance.get("provenance_type", "unknown")),
        et(language, "reference_date"): _display(overall_provenance.get("reference_date"), language),
        et(language, "source_reference"): _display(overall_provenance.get("source_reference"), language)}]
    for category, record in provenance.get("costs_per_acre", {}).items():
        provenance_rows.append({et(language, "input_name"): et(language, f"cost_{category}"),
            et(language, "source_type"): et(language, record.get("provenance_type", "unknown")),
            et(language, "reference_date"): _display(record.get("reference_date"), language),
            et(language, "source_reference"): _display(record.get("source_reference"), language)})
    classification = stored["base"].get("provenance", {}).get("calculation_classification", "unknown")
    st.caption(f"{et(language, 'classification')}: {et(language, classification)}")
    st.table(provenance_rows)
    st.warning(et(language, "warning"))
    for warning_code in stored.get("warnings", []):
        localized = et(language, f"warning_{warning_code}")
        if localized != f"warning_{warning_code}": st.warning(localized)
    st.subheader(et(language, "scenarios"))
    scenario_data = stored["scenarios"]
    scenario_rows = []
    for name, record in scenario_data["scenarios"].items():
        metrics = record["metrics"]
        funding = scenario_data["additional_funding_required"].get(name)
        scenario_rows.append({et(language, "Scenario"): et(language, name), et(language, "Available"): _display(record["available"], language),
            et(language, "total_cost_heading"): _display(metrics["total_production_cost"], language),
            et(language, "total_expected_production"): _display(metrics["total_expected_production"], language),
            et(language, "revenue_heading"): _display(metrics["total_gross_revenue"], language),
            et(language, "profit_heading"): _display(metrics["total_net_profit"], language),
            et(language, "additional_funding_heading"): _display(funding, language),
            et(language, "roi_percent"): _display(metrics["roi_percent"], language),
            et(language, "break_even_price_per_yield_unit"): _display(metrics["break_even_price_per_yield_unit"], language),
            et(language, "break_even_yield_per_acre"): _display(metrics["break_even_yield_per_acre"], language),
            et(language, "seasonal_budget_balance"): _display(metrics["seasonal_budget_balance"], language),
            et(language, "Budget"): et(language, metrics["budget_feasibility"]) if metrics["budget_feasibility"] else et(language, "Unavailable")})
    st.table(scenario_rows)
    st.subheader(et(language, "scenario_differences"))
    st.table([{et(language, "Scenario"): et(language, name),
        et(language, "cost_delta_heading"): _display(scenario_data["cost_difference_from_base"].get(name), language),
        et(language, "revenue_delta_heading"): _display(scenario_data["revenue_difference_from_base"].get(name), language),
        et(language, "profit_delta_heading"): _display(scenario_data["profit_difference_from_base"].get(name), language)}
        for name in scenario_data["scenarios"]])
    if scenario_data["profit_range"]["available"]:
        st.metric(et(language, "profit_range_label"),
                  f"PKR {_display(scenario_data['profit_range']['minimum'], language)} – {_display(scenario_data['profit_range']['maximum'], language)}")
        st.bar_chart({et(language, name): float(record["metrics"]["total_net_profit"])
            for name, record in scenario_data["scenarios"].items()
            if record["metrics"]["total_net_profit"] is not None})
    else:
        st.info(et(language, "scenario_coverage"))
    st.caption(f"{et(language, 'loss')}: {scenario_data['loss_scenario_count']}")
    st.caption(f"{et(language, 'over_budget_count')}: {scenario_data['over_budget_scenario_count']}")
    st.subheader(et(language, "sensitivity")); st.caption(et(language, "sensitivity_label"))
    sens_rows = []
    for factor, sides in stored["sensitivity"]["factors"].items():
        for direction, value in sides.items():
            sens_rows.append({et(language, "Factor"): et(language, factor), et(language, "Change"): et(language, direction),
                et(language, "profit_heading"): _display(value["profit_or_loss"], language),
                et(language, "profit_delta_heading"): _display(value["profit_change_from_base"], language),
                et(language, "Budget status changed"): _display(value["budget_feasibility_changed"], language)})
    st.table(sens_rows)
    if stored.get("crop_comparison"):
        st.subheader(et(language, "comparison"))
        crop_metric_names = ("total_production_cost", "total_gross_revenue", "total_net_profit", "roi_percent",
            "break_even_price_per_yield_unit", "budget_feasibility")
        crop_rows = []
        for crop, result in stored["crop_comparison"]["results"].items():
            coverage = stored["crop_comparison"].get("scenario_coverage", {}).get(crop, {})
            coverage_text = (et(language, "complete") if coverage.get("coverage_complete") else et(language, "incomplete_coverage"))
            crop_rows.append({et(language, "Crop"): crop, **{
                et(language, "total_cost_heading") if key == "total_production_cost" else
                et(language, "revenue_heading") if key == "total_gross_revenue" else
                et(language, "profit_heading") if key == "total_net_profit" else et(language, key):
                et(language, result.metrics[key].value) if key == "budget_feasibility" and result.metrics[key].value else
                _display(result.metrics[key].value, language) for key in crop_metric_names},
                et(language, "source_type"): et(language, result.provenance.get("calculation_classification", "unknown")),
                et(language, "scenario_coverage_label"): coverage_text})
        st.table(crop_rows)
        if stored["crop_comparison"]["leader_crop_id"]:
            st.info(f"{et(language, 'Conditional economic leader')}: {stored['crop_comparison']['leader_crop_id']}")
        elif stored["crop_comparison"].get("tied_crop_ids"):
            st.info(et(language, "conditional_tie"))
        elif not stored["crop_comparison"].get("comparable"):
            st.info(et(language, "comparison_insufficient"))
    st.subheader(et(language, "assumptions_heading"))
    for item in stored["assumptions"]: st.write(f"• {item}")
    if stored["base"].get("provenance", {}).get("provenance_type") == "synthetic_demo":
        st.write(f"• {et(language, 'synthetic_fixture_note')}")
    st.subheader(et(language, "limitations"))
    for item in stored["limitations"]:
        displayed = et(language, "synthetic_limit_note") if item == "Illustrative only; not a market reference or forecast." else item
        st.write(f"• {displayed}")
    st.caption(et(language, "scenario_assumptions_note"))
    if st.button(et(language, "export"), key="economics_prepare_export"):
        public = public_economic_export(stored, current=True)
        payload = json.dumps(public, ensure_ascii=False, indent=2, allow_nan=False)
        st.download_button(et(language, "download"), payload, "rehbar_ai_economic_summary.json",
                           "application/json", key="economics_download")
