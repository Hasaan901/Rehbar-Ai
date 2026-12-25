"""One-click synthetic demo loader for instant live judging & voice Q&A demonstrations.

Uses the exact authoritative production engines (FarmRepository, NASA offline climate,
compare_farm_rotation, evaluate_economics) so Voice Assistant, AI Farm Assistant,
Planning Dashboard, and Farm Report PDF all work immediately with validated evidence.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, MutableMapping

from models.economic_scenarios import ScenarioAdjustment, ScenarioId, SensitivitySetting
from models.economics import (
    CostCategory,
    EconomicInput,
    InputProvenance,
    ProductionCost,
    ProvenanceType,
    YieldUnit,
)
from models.farm_profile import validate_profile_input
from services.economics_service import (
    calculate_base,
    compare_crop_inputs,
    dependency_fingerprint,
    run_scenarios,
    run_sensitivity,
)
from services.rotation_service import (
    compare_farm_rotation,
    get_validated_active_farm,
    load_offline_climate_context,
)
from storage.farm_repository import FarmRepository

DEMO_PAGE_IDS = ("overview", "climate", "rotation", "economics", "dashboard", "report")
DEMO_FARM_NAME = "Demo Farm — Sheikhupura"
_DEMO_COSTS = {
    CostCategory.SEED: Decimal("8000"),
    CostCategory.FERTILIZER: Decimal("20000"),
    CostCategory.IRRIGATION: Decimal("12000"),
    CostCategory.LAND_PREPARATION: Decimal("7000"),
    CostCategory.LABOUR: Decimal("8000"),
    CostCategory.CROP_PROTECTION: Decimal("5000"),
    CostCategory.HARVESTING: Decimal("10000"),
    CostCategory.TRANSPORTATION: Decimal("5000"),
    CostCategory.LAND_RENT: Decimal("0"),
    CostCategory.OTHER: Decimal("0"),
}


def load_full_demo_workspace(
    session_state: MutableMapping[str, Any],
    *,
    owner_id: str,
) -> dict[str, Any]:
    """Create/activate the 3.5-acre Sheikhupura demo farm and run M04+M05+M06."""
    repo = FarmRepository(owner_id=owner_id)
    existing = next((p for p in repo.list_profiles() if p.farm_name == DEMO_FARM_NAME), None)
    if existing is None:
        draft = validate_profile_input(
            {
                "farm_name": DEMO_FARM_NAME,
                "district_id": "sheikhupura",
                "acreage": "3.5",
                "previous_crop": "rice",
                "next_season": "rabi",
                "irrigation_access": "limited",
                "soil_texture": "loamy",
                "seasonal_budget_pkr": "300000",
                "location_mode": "district_default",
            }
        )
        profile = repo.create_profile(draft)
    else:
        profile = existing
    repo.set_active_profile(profile.id)

    snapshot = get_validated_active_farm(owner_id=owner_id)
    assert snapshot is not None
    climate = load_offline_climate_context(snapshot)
    rotation = compare_farm_rotation(
        snapshot,
        intended_crop_id="wheat",
        climate_context=climate,
        analysis_mode="evidence_first",
    )
    now_iso = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    session_state["rotation_result"] = rotation
    session_state["rotation_mode_choice_state"] = "evidence_first"
    session_state["rotation_generated_at"] = now_iso
    session_state["rotation_result_control_fingerprint"] = rotation["input_fingerprint"]

    prov = InputProvenance(
        ProvenanceType.USER_SUPPLIED,
        assumptions=("Illustrative hackathon demo values for wheat (3.5 acres, Sheikhupura).",),
        limitations=("Not observed market prices or agronomic guarantees.",),
    )
    costs = tuple(ProductionCost(cat, amt, prov) for cat, amt in _DEMO_COSTS.items())
    econ_input = EconomicInput(
        "wheat",
        Decimal("3.5"),
        Decimal("300000"),
        Decimal("35"),
        YieldUnit.MAUND,
        Decimal("3000"),
        costs,
        prov,
    )
    adj_prov = InputProvenance(
        ProvenanceType.SYNTHETIC_DEMO,
        assumptions=("Illustrative scenario percentages; not empirical risk estimates.",),
        limitations=("No scenario probabilities; not a forecast.",),
    )
    scenarios = (
        ScenarioAdjustment(ScenarioId.ADVERSE, -20.0, -25.0, 10.0, adj_prov),
        ScenarioAdjustment(ScenarioId.BASE, 0.0, 0.0, 0.0, adj_prov),
        ScenarioAdjustment(ScenarioId.FAVORABLE, 20.0, 10.0, -10.0, adj_prov),
    )
    sensitivity = SensitivitySetting(Decimal("10"))
    farm_ctx = {
        "profile_id": str(profile.id),
        "acreage": str(profile.acreage),
        "seasonal_budget_pkr": int(profile.seasonal_budget_pkr),
        "district_id": str(profile.district_id),
        "previous_crop": str(profile.previous_crop),
        "previous_crop_other": profile.previous_crop_other,
        "location_mode": str(profile.location_mode),
        "latitude": None if profile.latitude is None else str(profile.latitude),
        "longitude": None if profile.longitude is None else str(profile.longitude),
        "next_season": str(profile.next_season),
        "irrigation_access": str(profile.irrigation_access),
        "soil_texture": str(profile.soil_texture),
        "soil_ph": None if profile.soil_ph is None else str(profile.soil_ph),
        "updated_at": str(profile.updated_at),
        "area_source": "farm_profile",
        "budget_source": "farm_profile",
    }
    econ_fp = dependency_fingerprint(
        inputs=econ_input,
        farm_id=profile.id,
        farm_acreage=Decimal(str(profile.acreage)),
        scenarios=scenarios,
        sensitivity=sensitivity,
        rotation_identity=rotation["input_fingerprint"],
        comparison_crops=("wheat",),
        comparison_inputs={"wheat": econ_input},
        farm_context=farm_ctx,
    )
    scenario_result = run_scenarios(econ_input, scenarios)
    base = calculate_base(
        econ_input,
        farm_context={
            "farm_id": profile.id,
            "farm_acreage": str(profile.acreage),
            "district_id": profile.district_id,
            "seasonal_budget_pkr": str(profile.seasonal_budget_pkr),
            "cultivated_area_source": "farm_profile",
            "budget_source": "farm_profile",
        },
    )
    sensitivity_result = run_sensitivity(econ_input, sensitivity)
    crop_comparison = compare_crop_inputs({"wheat": econ_input}, scenarios)
    warnings = list(base["warnings"])
    scenario_records = scenario_result["scenarios"]
    adverse_profit = scenario_records.get("adverse", {}).get("metrics", {}).get("total_net_profit")
    if adverse_profit is not None and adverse_profit < 0:
        warnings.append("ADVERSE_SCENARIO_LOSS")
    econ_result = {
        "schema_version": 1,
        "engine_version": "1.0.0",
        "base": base["base"].to_dict(),
        "warnings": list(dict.fromkeys(warnings)),
        "scenarios": scenario_result,
        "sensitivity": sensitivity_result,
        "crop_comparison": crop_comparison,
        "assumptions": base["assumptions"],
        "limitations": base["limitations"],
        "status": "valid",
        "dependency_fingerprint": econ_fp,
        "farm_context": base["farm_context"],
    }
    session_state["economics_result"] = econ_result
    session_state["economics_generated_at"] = now_iso
    session_state["economics_fingerprint"] = econ_fp
    session_state["economics_stale"] = False
    # Seed the Farm Economics widget keys so visiting Farm Economics does not
    # clear or overwrite the loaded demo snapshot with empty defaults.
    session_state["economics_demo"] = False
    session_state["economics_crop"] = "wheat"
    session_state["economics_yield_user"] = 35.0
    session_state["economics_unit_user"] = "maund"
    session_state["economics_price_user"] = 3000.0
    session_state["economics_compare_crops"] = ["wheat"]
    session_state["economics_m05_candidates"] = []
    session_state["economics_apply_scenarios"] = True
    session_state["economics_assumptions"] = "Illustrative hackathon demo values for wheat (3.5 acres, Sheikhupura)."
    session_state["economics_limitations"] = "Not observed market prices or agronomic guarantees."
    for cat, amt in _DEMO_COSTS.items():
        session_state[f"economics_cost_{cat.value}_user"] = float(amt)
    session_state["assistant_economics_snapshot"] = {
        "farm_id": profile.id,
        "inputs": econ_input,
        "scenarios": scenarios,
        "sensitivity": sensitivity,
        "rotation_identity": rotation["input_fingerprint"],
        "comparison_crops": ("wheat",),
        "comparison_inputs": {"wheat": econ_input},
        "area_source": "farm_profile",
        "budget_source": "farm_profile",
        "fingerprint": econ_fp,
    }
    try:
        extension_seeded = seed_demo_extension_data(owner_id=owner_id)
    except Exception:
        extension_seeded = {"alerts": 0, "tickets": 0, "demands": 0}
    try:
        _seed_demo_onboarding_profile(owner_id=owner_id, linked_farm_profile_id=profile.id)
    except Exception:
        pass
    return {
        "farm_id": profile.id,
        "farm_name": profile.farm_name,
        "climate_available": bool(climate.get("available")),
        "rotation_status": rotation.get("ranking_status"),
        "economics_status": econ_result.get("status"),
        "extension_seeded": extension_seeded,
    }


def _seed_demo_onboarding_profile(*, owner_id: str, linked_farm_profile_id: str) -> None:
    """Populate farmer_onboarding_profiles for Judge Demo so dashboard shows 3.5 ac, not 0 ac."""
    from services.onboarding_service import (
        add_field,
        get_onboarding_profile,
        list_fields,
        save_onboarding_draft,
    )

    existing = get_onboarding_profile(owner_id)
    if existing and existing.get("total_land_acres"):
        return
    save_onboarding_draft(
        owner_id,
        {
            "full_name": "Judge Demo",
            "district_id": "sheikhupura",
            "tehsil": "Sheikhupura",
            "village": "Demo Chak (Synthetic)",
            "total_land_acres": 3.5,
            "land_ownership": "owner",
            "soil_type": "loamy",
            "water_source": "canal_and_tubewell",
            "water_availability": "limited",
            "irrigation_method": "flood_furrow",
            "previous_crops": ["rice"],
            "current_crops": ["wheat"],
            "planned_crops": ["wheat", "chickpea"],
            "farming_budget_pkr": 300000,
            "challenges": ["water_shortage", "heatwave"],
            "goals_priorities": "Compare wheat vs chickpea profit for 3.5 acres (synthetic demo data).",
            "linked_farm_profile_id": linked_farm_profile_id,
        },
        onboarding_status="in_progress",
    )
    if not list_fields(owner_id):
        add_field(
            owner_id,
            field_name="Main Canal Plot (Demo)",
            acreage=3.5,
            ownership_type="owner",
            soil_type="loamy",
            current_crop="wheat",
            previous_crop="rice",
            crop_stage="vegetative",
            boundary_note="Synthetic demo plot — Sheikhupura",
        )


def seed_demo_extension_data(
    *,
    owner_id: str,
    region_id: str = "pk_punjab",
    district_id: str = "sheikhupura",
) -> dict[str, int]:
    """Idempotently seed sample alert, demand, and scrubbed ticket for live demo views."""
    from services.alert_engine import list_owner_alerts, trigger_outbound_alert
    from services.govt_bridge import (
        list_anonymized_tickets,
        get_district_demand_summary,
        submit_crisis_ticket,
        submit_demand_signal,
    )

    seeded = {"alerts": 0, "tickets": 0, "demands": 0}
    if not list_owner_alerts(owner_id=owner_id, limit=1):
        created = trigger_outbound_alert(
            owner_id=owner_id,
            region_id=region_id,
            district_id=district_id,
            forecast_max_temp_c=44.0,
            forecast_rain_24h_mm=0.0,
        )
        if created:
            seeded["alerts"] = 1

    if not get_district_demand_summary(region_id=region_id):
        submit_demand_signal(
            owner_id=owner_id,
            region_id=region_id,
            district_id=district_id,
            crop_id="wheat",
            urea_bags_needed=7.0,
            dap_bags_needed=3.5,
            legume_interest=True,
            stress_flag="amber",
        )
        seeded["demands"] = 1

    if not list_anonymized_tickets(region_id=region_id):
        submit_crisis_ticket(
            owner_id=owner_id,
            region_id=region_id,
            district_id=district_id,
            crisis_type="heatwave",
            description=(
                "Demo report: High heat stress near canal fields affecting wheat grain filling. "
                "Call 0300-1234567 at 31.7167, 73.9850."
            ),
            severity="high",
            strip_names=("Judge Demo",),
            forecast_temp_c=44.0,
        )
        seeded["tickets"] = 1

    return seeded
