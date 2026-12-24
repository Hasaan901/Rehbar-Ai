"""Front-to-End Voice AI Co-Pilot Orchestrator (Addition 1).

Parses natural language farmer requests in English, Urdu, or Punjabi (e.g.,
"3.5 acres wheat in Sheikhupura batai 50/50" or "flood in Faisalabad") and
orchestrates Watchdog, Batai Settlement, Green Impact, Alert Engine, and
Govt Bridge behind explicit human oversight.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from services.batai import TenureSettlement, calculate_tenure_settlement
from services.regions import get_region_pack
from services.watchdog_agent import WatchdogReport, run_watchdog_check

_ACRE_RE = re.compile(r"(?<![-\d])(\d+(?:\.\d+)?)\s*(?:acres?|hectares?|ha|ایکڑ)\b", re.IGNORECASE)
_SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)
_HTML_TAG_RE = re.compile(r"<[^>]+>")
_CROP_ALIASES = {
    "wheat": "wheat", "gandum": "wheat", "گندم": "wheat", "کنک": "wheat",
    "rice": "rice", "chawal": "rice", "چاول": "rice", "دھان": "rice",
    "maize": "maize", "corn": "maize", "makki": "maize", "مکئی": "maize",
    "chickpea": "chickpea", "gram": "chickpea", "chana": "chickpea", "چنا": "chickpea",
    "mung": "mung_bean", "moong": "mung_bean", "mung_bean": "mung_bean", "مونگ": "mung_bean",
    "mustard": "mustard", "sarson": "mustard", "سرسوں": "mustard",
}
_DISTRICT_ALIASES = {
    "sheikhupura": "sheikhupura", "شیخوپورہ": "sheikhupura",
    "faisalabad": "faisalabad", "فیصل آباد": "faisalabad",
    "bahawalpur": "bahawalpur", "بہاولپور": "bahawalpur",
    "al ain": "al_ain", "al_ain": "al_ain", "العین": "al_ain",
    "liwa": "liwa", "لیوا": "liwa",
    "abu dhabi": "abu_dhabi", "abu_dhabi": "abu_dhabi", "ابوظہبی": "abu_dhabi",
}


@dataclass(frozen=True)
class ParsedFarmerIntent:
    intent: str  # "plan" | "weather" | "emergency"
    district_id: str
    crop_id: str
    acreage: float
    tenure_type: str  # "owner" | "lease" | "batai_50_50"
    crisis_type: str | None = None


def _has_keyword(text: str, keywords: tuple[str, ...]) -> bool:
    for kw in keywords:
        if kw.isascii():
            if re.search(rf"\b{re.escape(kw)}\b", text):
                return True
        elif kw in text:
            return True
    return False


def parse_farmer_utterance(text: str, region_id: str = "pk_punjab") -> ParsedFarmerIntent:
    pack = get_region_pack(region_id)
    # Strip script/style blocks and HTML tags so markup like <script>alert(1)</script> never steers intent.
    cleaned = _SCRIPT_STYLE_RE.sub(" ", (text or ""))
    lower = _HTML_TAG_RE.sub(" ", cleaned).strip().lower()

    # Intent classification (whole-word matching for ASCII prevents "wheat" -> "heat")
    if _has_keyword(lower, ("flood", "pest", "emergency", "canal breach", "locust", "سیلاب", "ہڑھ", "شکایت", "نقصان", "کیڑا")):
        intent = "emergency"
    elif _has_keyword(lower, ("weather", "rain", "heat", "heatwave", "forecast", "alert", "موسم", "بارش", "مینہ", "گرمی")):
        intent = "weather"
    else:
        intent = "plan"

    # Crisis subtype
    crisis_type = None
    if intent == "emergency":
        if _has_keyword(lower, ("flood", "canal", "سیلاب", "ہڑھ", "نہر")):
            crisis_type = "flood"
        elif _has_keyword(lower, ("pest", "locust", "کیڑا", "ٹڈی")):
            crisis_type = "pest_attack"
        elif _has_keyword(lower, ("heat", "heatwave", "گرمی")):
            crisis_type = "heatwave"
        else:
            crisis_type = "general_emergency"

    # District extraction
    district_id = pack.district_options()[0]
    for alias, target in _DISTRICT_ALIASES.items():
        if alias in lower and target in pack.districts:
            district_id = target
            break

    # Crop extraction
    crop_id = "wheat" if "wheat" in pack.crop_reference_rates else next(iter(pack.crop_reference_rates))
    for alias, target in _CROP_ALIASES.items():
        if alias in lower and target in pack.crop_reference_rates:
            crop_id = target
            break

    # Acreage extraction (default 3.5 acres for small-holder demo)
    acreage = 3.5
    m = _ACRE_RE.search(lower)
    if m:
        try:
            val = float(m.group(1))
            if 0.1 <= val <= 10000:
                acreage = val
        except ValueError:
            pass

    # Tenure extraction
    if any(w in lower for w in ("batai", "sharecropper", "muzara", "50/50", "50-50", "بٹائی", "وٹائی", "مزارعہ")):
        tenure_type = "batai_50_50"
    elif any(w in lower for w in ("lease", "theka", "ٹھیکہ", "کرایہ")):
        tenure_type = "lease"
    else:
        tenure_type = "owner"

    return ParsedFarmerIntent(
        intent=intent,
        district_id=district_id,
        crop_id=crop_id,
        acreage=acreage,
        tenure_type=tenure_type,
        crisis_type=crisis_type,
    )


def run_copilot_plan(
    *,
    region_id: str,
    district_id: str,
    crop_id: str,
    acreage: float,
    tenure_type: str = "owner",
    lease_rent: float = 0.0,
    quoted_urea_rate: float | None = None,
    quoted_dap_rate: float | None = None,
    offered_mandi_rate: float | None = None,
) -> tuple[WatchdogReport, TenureSettlement]:
    """Orchestrate Watchdog audit + Batai Settlement in one call."""
    pack = get_region_pack(region_id)
    report = run_watchdog_check(
        district_id=district_id,
        crop_id=crop_id,
        acreage=acreage,
        region_id=pack.id,
        quoted_urea_rate=quoted_urea_rate,
        quoted_dap_rate=quoted_dap_rate,
        offered_mandi_rate=offered_mandi_rate,
    )
    gross_rev = report.gross_revenue_at_reference or 0.0
    urea_cost = (quoted_urea_rate or report.govt_urea_rate or 0.0) * report.estimated_urea_bags_needed
    dap_cost = (quoted_dap_rate or report.govt_dap_rate or 0.0) * acreage
    other_ops = gross_rev * 0.22  # illustrative seed/diesel/labor baseline
    total_cost = round(urea_cost + dap_cost + other_ops, 2)

    settlement = calculate_tenure_settlement(
        tenure_type=tenure_type,
        gross_revenue=gross_rev,
        total_input_cost=total_cost,
        acreage=acreage,
        crop_id=crop_id,
        district_name=pack.district_name(district_id, "en"),
        currency=pack.currency,
        lease_rent=lease_rent,
    )
    return report, settlement
