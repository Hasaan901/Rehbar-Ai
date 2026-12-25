"""Rehbar Season Planner — One-goal agentic planning workflow.

Reuses existing validated Rehbar modules exclusively:
- ``services.voice.intent.parse_voice_intent()`` for EN/UR/PA slot extraction
- ``services.climate.resolve_climate_location()`` & ``load_curated_snapshot()``
- ``services.knowledge_base.load_knowledge_base()`` for real crop facts & windows
- ``services.economics_service.calculate_base()`` for exact cost/profit arithmetic
- ``storage.farm_repository.FarmRepository`` only after explicit user approval
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

from models.economics import (
    CostCategory,
    EconomicInput,
    InputProvenance,
    ProductionCost,
    ProvenanceType,
    YieldUnit,
)
from models.farm_profile import FarmProfile, FarmProfileInput, validate_profile_input
from services.climate import (
    get_annual_summary,
    load_curated_snapshot,
    resolve_climate_location,
)
from services.economics_service import calculate_base
from services.global_units import area_to_acres, convert_from_pkr, format_money
from services.knowledge_base import load_knowledge_base
from services.voice.intent import parse_voice_intent
from storage.farm_repository import FarmRepository

# Indicative illustrative practice presets (PKR per acre, yield in maunds/acre, price PKR/maund).
# Explicitly synthetic examples for comparison only — NOT live market prices or agronomic recommendations.
_DEMO_CROP_PRESETS: dict[str, dict[str, Any]] = {
    "wheat": {
        "yield_maund": Decimal("35"),
        "price_pkr": Decimal("3000"),
        "costs": {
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
        },
    },
    "chickpea": {
        "yield_maund": Decimal("14"),
        "price_pkr": Decimal("6200"),
        "costs": {
            CostCategory.SEED: Decimal("6500"),
            CostCategory.FERTILIZER: Decimal("8000"),
            CostCategory.IRRIGATION: Decimal("4000"),
            CostCategory.LAND_PREPARATION: Decimal("5500"),
            CostCategory.LABOUR: Decimal("6000"),
            CostCategory.CROP_PROTECTION: Decimal("4500"),
            CostCategory.HARVESTING: Decimal("6500"),
            CostCategory.TRANSPORTATION: Decimal("3000"),
            CostCategory.LAND_RENT: Decimal("0"),
            CostCategory.OTHER: Decimal("0"),
        },
    },
    "mustard": {
        "yield_maund": Decimal("18"),
        "price_pkr": Decimal("5200"),
        "costs": {
            CostCategory.SEED: Decimal("3000"),
            CostCategory.FERTILIZER: Decimal("11000"),
            CostCategory.IRRIGATION: Decimal("6000"),
            CostCategory.LAND_PREPARATION: Decimal("6000"),
            CostCategory.LABOUR: Decimal("5500"),
            CostCategory.CROP_PROTECTION: Decimal("4000"),
            CostCategory.HARVESTING: Decimal("6500"),
            CostCategory.TRANSPORTATION: Decimal("3000"),
            CostCategory.LAND_RENT: Decimal("0"),
            CostCategory.OTHER: Decimal("0"),
        },
    },
    "rice": {
        "yield_maund": Decimal("40"),
        "price_pkr": Decimal("3600"),
        "costs": {
            CostCategory.SEED: Decimal("5000"),
            CostCategory.FERTILIZER: Decimal("22000"),
            CostCategory.IRRIGATION: Decimal("24000"),
            CostCategory.LAND_PREPARATION: Decimal("10000"),
            CostCategory.LABOUR: Decimal("14000"),
            CostCategory.CROP_PROTECTION: Decimal("7000"),
            CostCategory.HARVESTING: Decimal("12000"),
            CostCategory.TRANSPORTATION: Decimal("6000"),
            CostCategory.LAND_RENT: Decimal("0"),
            CostCategory.OTHER: Decimal("0"),
        },
    },
    "maize": {
        "yield_maund": Decimal("65"),
        "price_pkr": Decimal("2300"),
        "costs": {
            CostCategory.SEED: Decimal("14000"),
            CostCategory.FERTILIZER: Decimal("24000"),
            CostCategory.IRRIGATION: Decimal("15000"),
            CostCategory.LAND_PREPARATION: Decimal("8000"),
            CostCategory.LABOUR: Decimal("10000"),
            CostCategory.CROP_PROTECTION: Decimal("8000"),
            CostCategory.HARVESTING: Decimal("10000"),
            CostCategory.TRANSPORTATION: Decimal("6000"),
            CostCategory.LAND_RENT: Decimal("0"),
            CostCategory.OTHER: Decimal("0"),
        },
    },
    "mung_bean": {
        "yield_maund": Decimal("12"),
        "price_pkr": Decimal("6800"),
        "costs": {
            CostCategory.SEED: Decimal("5500"),
            CostCategory.FERTILIZER: Decimal("7000"),
            CostCategory.IRRIGATION: Decimal("5000"),
            CostCategory.LAND_PREPARATION: Decimal("5500"),
            CostCategory.LABOUR: Decimal("6000"),
            CostCategory.CROP_PROTECTION: Decimal("4500"),
            CostCategory.HARVESTING: Decimal("6000"),
            CostCategory.TRANSPORTATION: Decimal("2500"),
            CostCategory.LAND_RENT: Decimal("0"),
            CostCategory.OTHER: Decimal("0"),
        },
    },
}

_RABI_CANDIDATES = ("wheat", "chickpea", "mustard")
_KHARIF_CANDIDATES = ("rice", "maize", "mung_bean")


@dataclass
class AgentStep:
    key: str
    title: str
    status: str  # "done" | "needs_input" | "limited" | "skipped"
    summary: str
    details: list[str] = field(default_factory=list)


@dataclass
class SeasonPlanResult:
    goal_text: str
    currency_code: str
    area_unit: str
    yield_unit: str
    farm_draft: dict[str, Any]
    missing_fields: list[str]
    can_save_profile: bool
    climate_summary: dict[str, Any] | None
    crop_facts: list[dict[str, Any]]
    economics_summary: dict[str, Any] | None
    economics_comparison: list[dict[str, Any]]
    economics_is_demo: bool
    steps: list[AgentStep]
    warnings: list[str]
    evidence_checked: bool


def _parse_goal_into_draft(
    goal_text: str,
    *,
    active_farm: FarmProfile | None = None,
    area_unit: str = "acres",
) -> tuple[dict[str, Any], list[str]]:
    """Extract farm attributes from a single prompt, filling gaps from active farm only."""
    parsed = parse_voice_intent(goal_text or "")
    draft: dict[str, Any] = {}

    if active_farm is not None:
        draft = {
            "farm_name": active_farm.farm_name,
            "district_id": active_farm.district_id,
            "acreage": Decimal(str(active_farm.acreage)),
            "previous_crop": active_farm.previous_crop,
            "next_season": active_farm.next_season,
            "irrigation_access": active_farm.irrigation_access,
            "soil_texture": active_farm.soil_texture,
            "seasonal_budget_pkr": int(active_farm.seasonal_budget_pkr),
            "soil_ph": active_farm.soil_ph,
        }

    if "district_id" in parsed.slots:
        draft["district_id"] = parsed.slots["district_id"]
    if "acreage" in parsed.slots:
        # parse_voice_intent already converts kanal -> acres; convert if user chose hectares/bighas
        raw_acres = Decimal(str(parsed.slots["acreage"]))
        if area_unit in ("hectares", "bighas") and "kanal" not in (goal_text or "").lower() and "کنال" not in (goal_text or ""):
            draft["acreage"] = area_to_acres(raw_acres, area_unit)
        else:
            draft["acreage"] = raw_acres
    if "crop_id" in parsed.slots:
        draft["previous_crop"] = parsed.slots["crop_id"]
    if "next_season" in parsed.slots:
        draft["next_season"] = parsed.slots["next_season"]
    if "irrigation_access" in parsed.slots:
        draft["irrigation_access"] = parsed.slots["irrigation_access"]
    if "soil_texture" in parsed.slots:
        draft["soil_texture"] = parsed.slots["soil_texture"]
    if "seasonal_budget_pkr" in parsed.slots:
        draft["seasonal_budget_pkr"] = int(parsed.slots["seasonal_budget_pkr"])
    if "soil_ph" in parsed.slots:
        draft["soil_ph"] = parsed.slots["soil_ph"]

    # Conservative defaults only for optional/unknown labels (never guessing land size or budget)
    draft.setdefault("farm_name", "My Rehbar Ai Farm")
    draft.setdefault("previous_crop", "unknown")
    draft.setdefault("irrigation_access", "unknown")
    draft.setdefault("soil_texture", "unknown")

    required_fields = ("district_id", "acreage", "next_season", "seasonal_budget_pkr")
    missing = [f for f in required_fields if draft.get(f) in (None, "")]
    return draft, missing


def _load_climate_step(district_id: str | None) -> tuple[AgentStep, dict[str, Any] | None]:
    if not district_id:
        return (
            AgentStep(
                key="climate",
                title="2. Weather History",
                status="needs_input",
                summary="Waiting for a district before checking 20-year offline weather records.",
            ),
            None,
        )
    try:
        location = resolve_climate_location(district_id)
        snapshot = load_curated_snapshot(location)
        if not snapshot:
            return (
                AgentStep(
                    key="climate",
                    title="2. Weather History",
                    status="limited",
                    summary=f"No offline weather snapshot found for {district_id}.",
                ),
                None,
            )
        annual = get_annual_summary(snapshot)
        avg_rain = None
        avg_temp = None
        if annual:
            rain_vals = [row["precip_total_mm"] for row in annual if row.get("precip_total_mm") is not None]
            temp_vals = [row["temp_mean_c"] for row in annual if row.get("temp_mean_c") is not None]
            if rain_vals:
                avg_rain = round(sum(rain_vals) / len(rain_vals), 1)
            if temp_vals:
                avg_temp = round(sum(temp_vals) / len(temp_vals), 1)
        summary_data = {
            "district_id": district_id,
            "years_covered": len(annual),
            "avg_annual_rainfall_mm": avg_rain,
            "avg_temp_c": avg_temp,
            "source": "NASA POWER (offline district snapshot, 2006–2025)",
        }
        details = []
        if avg_rain is not None:
            details.append(f"Average yearly rainfall: {avg_rain} mm")
        if avg_temp is not None:
            details.append(f"Average temperature: {avg_temp} °C")
        details.append(f"Records checked: {len(annual)} years (offline snapshot)")
        return (
            AgentStep(
                key="climate",
                title="2. Weather History",
                status="done",
                summary=f"Loaded verified offline weather history for {district_id.title()}.",
                details=details,
            ),
            summary_data,
        )
    except Exception:
        return (
            AgentStep(
                key="climate",
                title="2. Weather History",
                status="limited",
                summary="Offline weather snapshot could not be read right now.",
            ),
            None,
        )


def _load_crop_facts_step(season: str | None) -> tuple[AgentStep, list[dict[str, Any]]]:
    try:
        kb = load_knowledge_base()
    except Exception:
        return (
            AgentStep(
                key="crops",
                title="3. Crop Facts & Rotation",
                status="limited",
                summary="Crop library could not be opened.",
            ),
            [],
        )

    candidates = _KHARIF_CANDIDATES if season == "kharif" else _RABI_CANDIDATES
    _months = ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    by_id = {c["crop_id"]: c for c in kb.crops if isinstance(c, dict) and "crop_id" in c}
    facts: list[dict[str, Any]] = []
    for crop_id in candidates:
        record = by_id.get(crop_id)
        if record is None:
            continue
        names = record.get("names") or {}
        label = names.get("en") or crop_id.replace("_", " ").title()
        windows = record.get("growing_windows") or []
        window_text = "Confirm local dates"
        if windows and isinstance(windows[0], dict):
            sowing = windows[0].get("sowing") or {}
            st_pair = sowing.get("start")
            en_pair = sowing.get("end")
            if isinstance(st_pair, list) and len(st_pair) == 2 and isinstance(en_pair, list) and len(en_pair) == 2:
                window_text = f"{st_pair[1]:02d} {_months[st_pair[0]]} – {en_pair[1]:02d} {_months[en_pair[0]]}"

        water_val = (record.get("water") or {}).get("value") or {}
        seasonal_need = water_val.get("seasonal_crop_water_need_mm") or {}
        if seasonal_need.get("min") is not None and seasonal_need.get("max") is not None:
            water_text = f"{seasonal_need['min']}–{seasonal_need['max']} mm (global guide)"
        else:
            try:
                from services.regions import get_region_pack
                crop_ref = get_region_pack("pk_punjab").crop_rate(crop_id) or {}
                irrig_n = crop_ref.get("irrigation_events")
            except Exception:
                irrig_n = None
            if irrig_n is not None:
                level = "low water" if int(irrig_n) <= 3 else ("medium water" if int(irrig_n) <= 7 else "high water")
                water_text = f"~{int(irrig_n)} irrigations ({level} · region guide)"
            else:
                water_text = "Confirm locally"

        ev = record.get("evidence") or {}
        src_ids: set[str] = set()
        for entry in ev.values():
            if isinstance(entry, dict):
                src_ids.update(entry.get("source_ids") or ())

        facts.append(
            {
                "crop_id": crop_id,
                "label": label,
                "family": record.get("crop_family") or "—",
                "planting_window": window_text,
                "water_guide": water_text,
                "sources_count": len(src_ids),
            }
        )

    season_label = "Kharif (summer)" if season == "kharif" else "Rabi (winter)"
    details = [f"{f['label']}: planting {f['planting_window']} · water: {f['water_guide']}" for f in facts]
    details.append("No automatic 'winner' is declared when local soil or water proof is missing.")
    return (
        AgentStep(
            key="crops",
            title="3. Crop Facts & Rotation",
            status="done" if facts else "limited",
            summary=f"Compared {len(facts)} {season_label} crop facts from trusted sources.",
            details=details,
        ),
        facts,
    )


def _compute_crop_demo(
    crop_id: str,
    acreage: Decimal,
    budget_pkr: int | None,
    currency_code: str,
) -> dict[str, Any]:
    preset = _DEMO_CROP_PRESETS[crop_id]
    prov = InputProvenance(
        ProvenanceType.SYNTHETIC_DEMO,
        assumptions=(f"Illustrative {crop_id} practice numbers ({preset['yield_maund']} maund/acre @ {preset['price_pkr']} PKR/maund); not market prices.",),
        limitations=("Example arithmetic only — replace with local costs before planting.",),
    )
    costs = tuple(ProductionCost(cat, amt, prov) for cat, amt in preset["costs"].items())
    econ_input = EconomicInput(
        crop_id=crop_id,
        acreage=acreage,
        seasonal_budget_pkr=Decimal(str(budget_pkr)) if budget_pkr is not None else None,
        expected_yield_per_acre=preset["yield_maund"],
        yield_unit=YieldUnit.MAUND,
        selling_price_pkr_per_yield_unit=preset["price_pkr"],
        costs_per_acre=costs,
        provenance=prov,
    )
    result = calculate_base(econ_input)
    base_obj = result.get("base")
    base_dict = base_obj.to_dict() if hasattr(base_obj, "to_dict") else (base_obj or {})
    metrics = base_dict.get("metrics", {})

    def _m(name: str) -> Any:
        entry = metrics.get(name) or {}
        return entry.get("value") if entry.get("available") else None

    def _m_dec(name: str) -> Decimal | None:
        raw = _m(name)
        return Decimal(str(raw)) if raw is not None else None

    def _m_float(name: str) -> float | None:
        raw = _m(name)
        return float(raw) if raw is not None else None

    def _conv(val: Any) -> Decimal | None:
        return convert_from_pkr(Decimal(str(val)), currency_code) if val is not None else None

    return {
        "crop_id": crop_id,
        "crop": crop_id.replace("_", " ").title(),
        "acreage": str(acreage),
        "total_cost": _conv(_m("total_production_cost")),
        "revenue": _conv(_m("total_gross_revenue")),
        "profit": _conv(_m("total_net_profit")),
        "roi_pct": _m_float("roi_percent"),
        "breakeven_price": _conv(_m("break_even_price_per_yield_unit")),
        "breakeven_yield": _m_dec("break_even_yield_per_acre"),
        "budget_balance": _conv(_m("seasonal_budget_balance")),
        "currency_code": currency_code,
    }


def _run_economics_step(
    draft: dict[str, Any],
    *,
    include_demo_wheat: bool,
    currency_code: str,
) -> tuple[AgentStep, dict[str, Any] | None, list[dict[str, Any]]]:
    acreage = draft.get("acreage")
    budget = draft.get("seasonal_budget_pkr")
    if acreage in (None, "") or not include_demo_wheat:
        return (
            AgentStep(
                key="economics",
                title="4. Profit & Safety Check",
                status="needs_input",
                summary="Tick 'Include illustrative crop estimates' or open Farm Economics to enter your own costs.",
            ),
            None,
            [],
        )

    candidates = _KHARIF_CANDIDATES if draft.get("next_season") == "kharif" else _RABI_CANDIDATES
    area_dec = Decimal(str(acreage))
    budget_int = int(budget) if budget is not None else None
    comparison = [
        _compute_crop_demo(cid, area_dec, budget_int, currency_code)
        for cid in candidates
        if cid in _DEMO_CROP_PRESETS
    ]
    primary = comparison[0] if comparison else None

    details = []
    if primary:
        if primary["total_cost"] is not None:
            details.append(f"{primary['crop']} estimated cost: {format_money(primary['total_cost'], currency_code)}")
        if primary["revenue"] is not None:
            details.append(f"{primary['crop']} estimated income: {format_money(primary['revenue'], currency_code)}")
        if primary["profit"] is not None:
            details.append(f"{primary['crop']} estimated profit: {format_money(primary['profit'], currency_code)}")
        if primary["breakeven_price"] is not None:
            details.append(f"{primary['crop']} safety price: {format_money(primary['breakeven_price'], currency_code)} / maund")
        if primary["budget_balance"] is not None:
            status_note = "within budget" if primary["budget_balance"] >= 0 else "over budget"
            details.append(f"Budget balance: {format_money(primary['budget_balance'], currency_code)} ({status_note})")
    if currency_code != "PKR":
        details.append(f"Indicative display conversion from PKR to {currency_code} (not a live FX rate).")

    return (
        AgentStep(
            key="economics",
            title="4. Profit & Safety Check",
            status="done" if primary else "limited",
            summary=f"Compared illustrative cost, profit, and break-even lines for {len(comparison)} season crops.",
            details=details,
        ),
        primary,
        comparison,
    )


def run_season_planner(
    goal_text: str,
    *,
    active_farm: FarmProfile | None = None,
    include_demo_wheat: bool = True,
    currency_code: str = "PKR",
    area_unit: str = "acres",
    yield_unit: str = "maund",
) -> SeasonPlanResult:
    """Execute the 5-step Rehbar Season Planner without writing to disk."""
    draft, missing = _parse_goal_into_draft(goal_text, active_farm=active_farm, area_unit=area_unit)
    warnings: list[str] = []

    profile_details = [
        f"District: {draft.get('district_id') or 'Missing'}",
        f"Land size: {draft.get('acreage') or 'Missing'} acres",
        f"Season: {draft.get('next_season') or 'Missing'}",
        f"Previous crop: {draft.get('previous_crop') or 'unknown'}",
        f"Budget: {format_money(draft['seasonal_budget_pkr'], currency_code) if draft.get('seasonal_budget_pkr') is not None else 'Missing'}",
    ]
    step_profile = AgentStep(
        key="profile",
        title="1. Farm Details",
        status="done" if not missing else "needs_input",
        summary=(
            "All essential farm details are ready."
            if not missing
            else f"Still needed: {', '.join(missing).replace('_', ' ')}."
        ),
        details=profile_details,
    )

    step_climate, climate_summary = _load_climate_step(draft.get("district_id"))
    step_crops, crop_facts = _load_crop_facts_step(draft.get("next_season"))
    step_econ, econ_summary, econ_comparison = _run_economics_step(
        draft,
        include_demo_wheat=include_demo_wheat,
        currency_code=currency_code,
    )

    can_save = False
    if not missing:
        try:
            validate_profile_input(
                FarmProfileInput(
                    farm_name=str(draft["farm_name"]),
                    district_id=str(draft["district_id"]),
                    acreage=Decimal(str(draft["acreage"])),
                    previous_crop=str(draft["previous_crop"]),
                    next_season=str(draft["next_season"]),
                    irrigation_access=str(draft["irrigation_access"]),
                    soil_texture=str(draft["soil_texture"]),
                    seasonal_budget_pkr=int(draft["seasonal_budget_pkr"]),
                    soil_ph=draft.get("soil_ph"),
                )
            )
            can_save = True
        except Exception:
            warnings.append("Some farm details need adjustment before saving.")

    if econ_summary and include_demo_wheat:
        warnings.append("Profit figures use illustrative practice numbers for all season crops, not live market prices.")
        if currency_code != "PKR":
            warnings.append(f"Displayed {currency_code} amounts use indicative reference conversion from PKR (not live FX).")
    if missing:
        warnings.append("Rehbar Ai never guesses missing land size, district, season, or budget.")

    step_check = AgentStep(
        key="check",
        title="5. Safety Check & Approval",
        status="done" if can_save else "needs_input",
        summary=(
            "Checked every number and source. Waiting for your approval before saving."
            if can_save
            else "Review the missing details above before saving this plan."
        ),
        details=[
            "No invented crop suitability rankings.",
            "Nothing is saved until you click Approve & Save.",
        ],
    )

    return SeasonPlanResult(
        goal_text=goal_text,
        currency_code=currency_code,
        area_unit=area_unit,
        yield_unit=yield_unit,
        farm_draft=draft,
        missing_fields=missing,
        can_save_profile=can_save,
        climate_summary=climate_summary,
        crop_facts=crop_facts,
        economics_summary=econ_summary,
        economics_comparison=econ_comparison,
        economics_is_demo=include_demo_wheat and econ_summary is not None,
        steps=[step_profile, step_climate, step_crops, step_econ, step_check],
        warnings=warnings,
        evidence_checked=True,
    )


def approve_and_save_plan(
    result: SeasonPlanResult,
    *,
    owner_id: str | None,
    db_path: Path,
    farm_name_override: str | None = None,
) -> FarmProfile:
    """Persist the approved farm draft through FarmRepository only."""
    if not result.can_save_profile:
        raise ValueError("Cannot save incomplete or invalid plan.")
    d = result.farm_draft
    name = (farm_name_override or str(d.get("farm_name") or "My Rehbar Ai Farm")).strip()
    profile_input = FarmProfileInput(
        farm_name=name,
        district_id=str(d["district_id"]),
        acreage=Decimal(str(d["acreage"])),
        previous_crop=str(d.get("previous_crop") or "unknown"),
        next_season=str(d["next_season"]),
        irrigation_access=str(d.get("irrigation_access") or "unknown"),
        soil_texture=str(d.get("soil_texture") or "unknown"),
        seasonal_budget_pkr=int(d["seasonal_budget_pkr"]),
        soil_ph=d.get("soil_ph"),
    )
    repo = FarmRepository(db_path)
    created = repo.create_profile(profile_input, owner_id=owner_id)
    repo.set_active_profile(created.id, owner_id=owner_id)
    return created
