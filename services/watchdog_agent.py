"""Input & Mandi Watchdog Agent (Upgrade A).

Replaces manual price/rate guessing with auto-injected regional reference rates
(Punjab Govt fertilizer rates + AMIS mandi crop rates, or UAE pilot benchmarks),
cross-checks climate risk (M04), flags predatory overcharging / underpayment,
quantifies soil-nitrogen & diesel/water sustainability savings, and ALWAYS gates
final plan commitment behind explicit human oversight.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from services.regions import RegionPack, get_region_pack


@dataclass(frozen=True)
class WatchdogAlert:
    code: str
    severity: str  # "red" | "amber" | "green" | "info"
    title: str
    message: str
    delta_amount: float | None = None
    delta_pct: float | None = None


@dataclass(frozen=True)
class GreenImpactEstimate:
    crop_id: str
    is_nitrogen_fixer: bool
    recommended_legume: str
    estimated_urea_saved_bags: float
    estimated_fertilizer_reduction_pct: float
    estimated_diesel_saved_liters: float
    estimated_irrigation_events_saved: int
    provenance_note: str


@dataclass(frozen=True)
class WatchdogReport:
    region_id: str
    district_id: str
    crop_id: str
    acreage: float
    currency: str
    yield_unit: str
    provenance: str
    provenance_note: str
    govt_urea_rate: float | None
    govt_dap_rate: float | None
    mandi_crop_rate: float | None
    quoted_urea_rate: float | None
    quoted_dap_rate: float | None
    offered_mandi_rate: float | None
    estimated_urea_bags_needed: float
    estimated_overcharge_total: float
    estimated_underpay_total: float
    gross_revenue_at_reference: float | None
    climate_max_temp_c: float | None
    climate_rain_24h_mm: float | None
    alerts: list[WatchdogAlert] = field(default_factory=list)
    green_impact: GreenImpactEstimate | None = None
    requires_human_confirmation: bool = True
    spoken_summary: dict[str, str] = field(default_factory=dict)

    @property
    def overall_status(self) -> str:
        severities = {a.severity for a in self.alerts}
        if "red" in severities:
            return "red"
        if "amber" in severities:
            return "amber"
        return "green"


def _compute_green_impact(pack: RegionPack, crop_id: str, acreage: float) -> GreenImpactEstimate:
    crop = pack.crop_rate(crop_id) or {}
    is_legume = bool(crop.get("nitrogen_fixer", False))
    urea_per_acre = float(crop.get("fertilizer_bags_urea_per_acre", 2.0))
    diesel_per_acre = float(crop.get("diesel_liters_per_acre", 30.0))
    irrigations = int(crop.get("irrigation_events", 5))
    if is_legume:
        return GreenImpactEstimate(
            crop_id=crop_id,
            is_nitrogen_fixer=True,
            recommended_legume=crop_id,
            estimated_urea_saved_bags=round(max(0.0, 1.5 * acreage), 2),
            estimated_fertilizer_reduction_pct=20.0,
            estimated_diesel_saved_liters=round(max(0.0, 14.0 * acreage), 1),
            estimated_irrigation_events_saved=max(1, irrigations),
            provenance_note="Illustrative agronomic estimate for nitrogen-fixing legume rotation (~20% lower urea need).",
        )
    # Compare against Chickpea/Mung Bean legume rotation option
    legume_id = "chickpea" if "chickpea" in pack.crop_reference_rates else (
        "mung_bean" if "mung_bean" in pack.crop_reference_rates else crop_id
    )
    legume = pack.crop_rate(legume_id) or {}
    legume_urea = float(legume.get("fertilizer_bags_urea_per_acre", 0.5))
    legume_diesel = float(legume.get("diesel_liters_per_acre", 16.0))
    legume_irr = int(legume.get("irrigation_events", 2))
    urea_saved = round(max(0.0, (urea_per_acre - legume_urea) * acreage * 0.25), 2)
    diesel_saved = round(max(0.0, (diesel_per_acre - legume_diesel) * acreage * 0.30), 1)
    irr_saved = max(0, irrigations - legume_irr)
    return GreenImpactEstimate(
        crop_id=crop_id,
        is_nitrogen_fixer=False,
        recommended_legume=legume_id,
        estimated_urea_saved_bags=urea_saved,
        estimated_fertilizer_reduction_pct=20.0 if legume_id != crop_id else 0.0,
        estimated_diesel_saved_liters=diesel_saved,
        estimated_irrigation_events_saved=irr_saved,
        provenance_note=(
            f"Illustrative rotation estimate: alternating with {legume_id.replace('_', ' ').title()} "
            "can cut chemical urea dependency by ~20% and reduce diesel/groundwater pumping."
        ),
    )


def _fetch_optional_climate_snapshot(pack: RegionPack, district_id: str) -> tuple[float | None, float | None]:
    """Read local cached M04 climate summary if available; never blocks or fails offline."""
    if pack.id != "pk_punjab":
        return None, None
    try:
        from services.climate import load_climate_view
        view = load_climate_view(district_id)
        if view and getattr(view, "forecast_days", None):
            max_t = max((float(d.temp_max_c) for d in view.forecast_days if d.temp_max_c is not None), default=None)
            max_rain = max((float(d.precipitation_mm) for d in view.forecast_days if d.precipitation_mm is not None), default=None)
            return max_t, max_rain
    except Exception:
        return None, None
    return None, None


def run_watchdog_check(
    *,
    district_id: str,
    crop_id: str,
    acreage: float,
    region_id: str = "pk_punjab",
    quoted_urea_rate: float | None = None,
    quoted_dap_rate: float | None = None,
    offered_mandi_rate: float | None = None,
    climate_max_temp_c: float | None = None,
    climate_rain_24h_mm: float | None = None,
) -> WatchdogReport:
    """Run autonomous Watchdog audit and return human-gated WatchdogReport."""
    if acreage <= 0:
        raise ValueError("Acreage must be greater than zero.")
    pack = get_region_pack(region_id)
    urea_info = pack.fertilizer_rate("urea_50kg") or {}
    dap_info = pack.fertilizer_rate("dap_50kg") or {}
    crop_info = pack.crop_rate(crop_id) or {}

    govt_urea = float(urea_info["govt_rate"]) if "govt_rate" in urea_info else None
    govt_dap = float(dap_info["govt_rate"]) if "govt_rate" in dap_info else None
    mandi_rate = float(crop_info["mandi_rate"]) if "mandi_rate" in crop_info else None
    urea_bags_needed = round(float(crop_info.get("fertilizer_bags_urea_per_acre", 2.0)) * acreage, 2)
    typical_yield = float(crop_info.get("typical_yield_maund_per_acre", 0.0))

    if climate_max_temp_c is None and climate_rain_24h_mm is None:
        climate_max_temp_c, climate_rain_24h_mm = _fetch_optional_climate_snapshot(pack, district_id)

    alerts: list[WatchdogAlert] = []
    overcharge_total = 0.0
    underpay_total = 0.0

    # 1) Auto-check Urea dealer rate vs Govt reference
    if govt_urea is not None and quoted_urea_rate is not None and quoted_urea_rate > 0:
        diff = round(quoted_urea_rate - govt_urea, 2)
        pct = round((diff / govt_urea) * 100.0, 1)
        if diff > 0 and pct >= pack.overcharge_alert_pct:
            overcharge_total += round(diff * urea_bags_needed, 2)
            alerts.append(WatchdogAlert(
                code="UREA_OVERCHARGE",
                severity="red",
                title="Predatory Urea Rate Flagged",
                message=(
                    f"Dealer Urea rate is {diff:,.0f} {pack.currency}/bag ({pct:+.1f}%) above "
                    f"official reference ({govt_urea:,.0f} {pack.currency}/bag)."
                ),
                delta_amount=diff,
                delta_pct=pct,
            ))
        elif diff > 0:
            overcharge_total += round(diff * urea_bags_needed, 2)
            alerts.append(WatchdogAlert(
                code="UREA_SLIGHT_MARKUP",
                severity="amber",
                title="Slight Urea Markup",
                message=f"Dealer Urea rate is {diff:,.0f} {pack.currency}/bag above reference.",
                delta_amount=diff,
                delta_pct=pct,
            ))
        else:
            alerts.append(WatchdogAlert(
                code="UREA_FAIR",
                severity="green",
                title="Urea Rate Fair",
                message=f"Quoted Urea rate ({quoted_urea_rate:,.0f} {pack.currency}) is at/below govt reference.",
                delta_amount=diff,
                delta_pct=pct,
            ))
    elif govt_urea is not None:
        alerts.append(WatchdogAlert(
            code="UREA_REF_INJECTED",
            severity="info",
            title="Govt Urea Reference Auto-Loaded",
            message=f"Auto-applied {govt_urea:,.0f} {pack.currency}/bag reference rate ({urea_info.get('source', 'official')}).",
        ))

    # 2) Auto-check DAP dealer rate vs Govt reference
    if govt_dap is not None and quoted_dap_rate is not None and quoted_dap_rate > 0:
        diff = round(quoted_dap_rate - govt_dap, 2)
        pct = round((diff / govt_dap) * 100.0, 1)
        if diff > 0 and pct >= pack.overcharge_alert_pct:
            overcharge_total += round(diff * acreage, 2)
            alerts.append(WatchdogAlert(
                code="DAP_OVERCHARGE",
                severity="red",
                title="Predatory DAP Rate Flagged",
                message=(
                    f"Dealer DAP rate is {diff:,.0f} {pack.currency}/bag ({pct:+.1f}%) above "
                    f"official reference ({govt_dap:,.0f} {pack.currency}/bag)."
                ),
                delta_amount=diff,
                delta_pct=pct,
            ))
        elif diff > 0:
            overcharge_total += round(diff * acreage, 2)
            alerts.append(WatchdogAlert(
                code="DAP_SLIGHT_MARKUP",
                severity="amber",
                title="Slight DAP Markup",
                message=f"Dealer DAP rate is {diff:,.0f} {pack.currency}/bag ({pct:+.1f}%) above reference.",
                delta_amount=diff,
                delta_pct=pct,
            ))
        else:
            alerts.append(WatchdogAlert(
                code="DAP_FAIR",
                severity="green",
                title="DAP Rate Fair",
                message=f"Quoted DAP rate ({quoted_dap_rate:,.0f} {pack.currency}) is at/below govt reference.",
                delta_amount=diff,
                delta_pct=pct,
            ))

    # 3) Auto-check Arthi / buyer crop offer vs AMIS mandi reference
    if mandi_rate is not None and offered_mandi_rate is not None and offered_mandi_rate > 0:
        diff = round(offered_mandi_rate - mandi_rate, 2)
        pct = round((diff / mandi_rate) * 100.0, 1)
        if diff < 0 and abs(pct) >= pack.underpay_alert_pct:
            loss_per_acre = abs(diff) * typical_yield
            underpay_total += round(loss_per_acre * acreage, 2)
            alerts.append(WatchdogAlert(
                code="MANDI_UNDERPAY",
                severity="red",
                title="Middleman (Arthi) Underpayment Alert",
                message=(
                    f"Offered rate is {abs(diff):,.0f} {pack.currency}/{pack.yield_unit} ({pct:.1f}%) below "
                    f"mandi reference ({mandi_rate:,.0f} {pack.currency}/{pack.yield_unit})."
                ),
                delta_amount=diff,
                delta_pct=pct,
            ))
        elif diff < 0:
            loss_per_acre = abs(diff) * typical_yield
            underpay_total += round(loss_per_acre * acreage, 2)
            alerts.append(WatchdogAlert(
                code="MANDI_SLIGHT_UNDERPAY",
                severity="amber",
                title="Slight Mandi Underpayment",
                message=(
                    f"Offered rate is {abs(diff):,.0f} {pack.currency}/{pack.yield_unit} ({pct:.1f}%) below reference."
                ),
                delta_amount=diff,
                delta_pct=pct,
            ))
        else:
            alerts.append(WatchdogAlert(
                code="MANDI_FAIR",
                severity="green",
                title="Crop Selling Offer Fair",
                message=f"Buyer offer ({offered_mandi_rate:,.0f} {pack.currency}) meets/beats mandi reference.",
                delta_amount=diff,
                delta_pct=pct,
            ))
    elif mandi_rate is not None:
        alerts.append(WatchdogAlert(
            code="MANDI_REF_INJECTED",
            severity="info",
            title="Mandi Crop Reference Auto-Loaded",
            message=f"Auto-applied {mandi_rate:,.0f} {pack.currency}/{pack.yield_unit} ({crop_info.get('source', 'reference')}).",
        ))

    # 4) Cross-check climate thresholds (heatwave / flood)
    heat_limit = pack.thresholds.get("heatwave_c", 42.0)
    flood_limit = pack.thresholds.get("flood_rain_mm_24h", 65.0)
    if climate_max_temp_c is not None and climate_max_temp_c >= heat_limit:
        alerts.append(WatchdogAlert(
            code="HEATWAVE_RISK",
            severity="red",
            title="Heatwave Risk Detected",
            message=f"Peak temperature {climate_max_temp_c:.1f}°C crosses {pack.label} limit ({heat_limit:.0f}°C).",
        ))
    if climate_rain_24h_mm is not None and climate_rain_24h_mm >= flood_limit:
        alerts.append(WatchdogAlert(
            code="FLOOD_RISK",
            severity="red",
            title="Heavy Rain / Flood Risk Detected",
            message=f"24h rain {climate_rain_24h_mm:.1f} mm crosses flood threshold ({flood_limit:.0f} mm).",
        ))
    if climate_max_temp_c is None and climate_rain_24h_mm is None:
        alerts.append(WatchdogAlert(
            code="CLIMATE_OFFLINE_ABSTENTION",
            severity="info",
            title="Live Weather Forecast Unavailable (Abstaining)",
            message="No live forecast loaded; check Weather & Flood Alert before finalizing irrigation.",
        ))

    gross_rev = round(typical_yield * mandi_rate * acreage, 2) if (mandi_rate and typical_yield) else None
    green_impact = _compute_green_impact(pack, crop_id, acreage)

    district_en = pack.district_name(district_id, "en")
    district_ur = pack.district_name(district_id, "ur")
    red_count = sum(1 for a in alerts if a.severity == "red")
    if red_count > 0:
        en_msg = (
            f"Warning for {acreage:g} acres of {crop_id} in {district_en}: "
            f"{red_count} high-risk alert(s) found. Please review and confirm before locking your plan."
        )
        ur_msg = (
            f"خبردار! {district_ur} میں {acreage:g} ایکڑ {crop_id} کے لیے {red_count} اہم الرٹ ملے ہیں۔ "
            "براہِ کرم منصوبہ لاک کرنے سے پہلے تصدیق یا تبدیلی کریں۔"
        )
        pa_msg = (
            f"خبردار! {district_ur} وچ {acreage:g} ایکڑ {crop_id} لئی {red_count} وڈے الرٹ ملے نیں۔ "
            "منصوبہ پکا کرن توں پہلاں جانچ تے تصدیق کرو۔"
        )
    else:
        en_msg = (
            f"All clear for {acreage:g} acres of {crop_id} in {district_en}. "
            f"Reference rates auto-loaded in {pack.currency}. Please confirm to lock your plan."
        )
        ur_msg = (
            f"{district_ur} میں {acreage:g} ایکڑ {crop_id} کے سرکاری نرخ شامل کر لیے گئے ہیں۔ "
            "براہِ کرم اپنا منصوبہ منظور کریں۔"
        )
        pa_msg = (
            f"{district_ur} وچ {acreage:g} ایکڑ {crop_id} دے سرکاری ریٹ شامل کر لئے گئے نیں۔ "
            "اپنا منصوبہ منظور کرو۔"
        )

    return WatchdogReport(
        region_id=pack.id,
        district_id=district_id,
        crop_id=crop_id,
        acreage=acreage,
        currency=pack.currency,
        yield_unit=pack.yield_unit,
        provenance=pack.rate_provenance,
        provenance_note=pack.rate_provenance_note,
        govt_urea_rate=govt_urea,
        govt_dap_rate=govt_dap,
        mandi_crop_rate=mandi_rate,
        quoted_urea_rate=quoted_urea_rate,
        quoted_dap_rate=quoted_dap_rate,
        offered_mandi_rate=offered_mandi_rate,
        estimated_urea_bags_needed=urea_bags_needed,
        estimated_overcharge_total=round(overcharge_total, 2),
        estimated_underpay_total=round(underpay_total, 2),
        gross_revenue_at_reference=gross_rev,
        climate_max_temp_c=climate_max_temp_c,
        climate_rain_24h_mm=climate_rain_24h_mm,
        alerts=alerts,
        green_impact=green_impact,
        requires_human_confirmation=True,
        spoken_summary={"en": en_msg, "ur": ur_msg, "pa": pa_msg},
    )
