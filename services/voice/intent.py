"""Deterministic agricultural intent & slot parser for Urdu, Punjabi (Shahmukhi), and English.

Handles:
- Eastern Arabic / Urdu-Persian digits (۰-۹, ٠-٩) normalized to ASCII digits.
- Pilot districts (Sheikhupura, Faisalabad, Bahawalpur).
- Catalog & context crops (wheat, chickpea, mustard, rice, maize, mung_bean, fallow, other, unknown).
- Seasons (rabi, kharif), irrigation access, soil textures.
- Land area with unit conversion (acres, kanal: 8 kanal = 1 acre).
- Monetary amounts in PKR (supports ہزار/thousand, لاکھ/lakh, کروڑ/crore).
- Optional soil pH.
- Explicit ambiguity detection: never silently accepts conflicting critical values.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import re
from typing import Literal

IntentName = Literal[
    "create_farm",
    "set_farm_field",
    "query_climate",
    "query_rotation",
    "query_economics",
    "query_evidence",
    "confirm",
    "cancel",
    "repeat",
    "unknown",
]

_DIGIT_MAP = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_KANALS_PER_ACRE = Decimal("8")

_DISTRICT_ALIASES: dict[str, tuple[str, ...]] = {
    "sheikhupura": (
        "sheikhupura", "شیخوپورہ", "شیخوپوره", "شیخو پورہ",
        "شے کو پولا", "شے کو پورہ", "شے خوکورہ", "شیکوپورہ", "شیکوپورا", "شیکو پولا", "شیخوپورا",
    ),
    "faisalabad": (
        "faisalabad", "فیصل آباد", "فیصل اباد", "فیصلآباد", "لائل پور",
        "فیصل ابا", "فیصل اب",
    ),
    "bahawalpur": (
        "bahawalpur", "بہاولپور", "بہاول پور", "باولپور", "باول پور",
    ),
}

_CROP_ALIASES: dict[str, tuple[str, ...]] = {
    "wheat": ("wheat", "گندم", "کنک"),
    "chickpea": ("chickpea", "gram", "چنا", "چنے", "چھولے", "چھولا"),
    "mustard": ("mustard", "سرسوں", "سرہوں", "رائی"),
    "rice": ("rice", "paddy", "چاول", "دھان", "جھونا"),
    "maize": ("maize", "corn", "مکئی", "مکی"),
    "mung_bean": ("mung", "mung bean", "mung_bean", "مونگ", "مونگی"),
    "fallow": ("fallow", "خالی زمین", "ویہلا", "کوئی نہیں", "کچھ نہیں"),
    "unknown": ("unknown", "پتا نہیں", "معلوم نہیں", "نئیں پتا"),
}

_SEASON_ALIASES: dict[str, tuple[str, ...]] = {
    "rabi": ("rabi", "ربیع", "سردی", "سردیاں", "سردیوں"),
    "kharif": ("kharif", "خریف", "گرمی", "گرمیاں", "گرمیوں", "مون سون"),
}

_IRRIGATION_ALIASES: dict[str, tuple[str, ...]] = {
    "reliable": ("reliable", "canal", "tubewell", "پکی آبپاشی", "باقاعدہ پانی", "نہر", "ٹیوب ویل", "پکا پانی"),
    "limited": ("limited", "تھوڑی آبپاشی", "محدود پانی", "محدود آبپاشی", "کبھی کبھی پانی", "تھوڑا پانی"),
    "rainfed": ("rainfed", "barani", "بارانی", "بارش پر", "مینہ تے"),
    "unknown": ("unknown", "پتا نہیں", "معلوم نہیں"),
}

_SOIL_ALIASES: dict[str, tuple[str, ...]] = {
    "sandy": ("sandy", "ریتلی", "ریتیلی", "ریت"),
    "loamy": ("loamy", "میرا مٹی", "مٹی میرا", "دوآبہ", "چنگی مٹی"),
    "clayey": ("clayey", "clay", "چکنی", "سخت مٹی"),
    "unknown": ("unknown", "پتا نہیں", "معلوم نہیں"),
}

_URDU_NUMBER_WORDS: dict[str, str] = {
    "صفر": "0", "ایک": "1", "اک": "1", "دو": "2", "تین": "3", "تِن": "3",
    "چار": "4", "پانچ": "5", "پنج": "5", "چھ": "6", "سات": "7", "ست": "7",
    "آٹھ": "8", "اٹھ": "8", "نو": "9", "دس": "10", "گیارہ": "11", "بارہ": "12",
    "پندرہ": "15", "سولہ": "16", "بیس": "20", "پچیس": "25", "تیس": "30", "پچاس": "50", "سو": "100",
}

_CONFIRM_WORDS = ("yes", "haan", "ji", "جی", "ہاں", "ہان", "ٹھیک", "صحیح", "تصدیق", "پکا", "محفوظ")
_CANCEL_WORDS = ("no", "nahi", "nahin", "نہیں", "نئیں", "ناں", "منسوخ", "رد", "صاف", "رہنے دو")
_REPEAT_WORDS = ("repeat", "again", "دوبارہ", "فیر", "پھر", "سمجھ نہیں")

_CLIMATE_WORDS = ("climate", "rain", "rainfall", "weather", "temperature", "forecast", "موسمیات", "موسمی", "بارش", "مینہ", "درجہ حرارت", "پیش گوئی")
_ROTATION_WORDS = ("rotation", "rotate", "next crop", "crop plan", "compare", "گردش", "ادلا بدلی", "واری", "اگلی فصل", "موازنہ")
_ECON_WORDS = ("economic", "economics", "profit", "cost", "loss", "budget", "pkr", "rupee", "معاشیات", "منافع", "لاگت", "خرچ", "نقصان", "بجٹ", "روپے")
_EVIDENCE_WORDS = ("evidence", "why", "abstain", "explain", "source", "شواہد", "ثبوت", "کیوں", "وضاحت", "سمجھاؤ", "سمجھائیں", "ماخذ")


def normalize_digits(text: str) -> str:
    """Convert Urdu/Persian/Arabic-Indic numerals and common Urdu number words to ASCII digits."""
    result = (text or "").translate(_DIGIT_MAP).replace("٬", "").replace(",", "")
    # Replace isolated Urdu number words only before unit/scale keywords to avoid mutating names.
    for word, digit in _URDU_NUMBER_WORDS.items():
        result = re.sub(
            rf"(?<!\S){re.escape(word)}(?=\s+(?:ایکڑ|کنال|ہزار|لاکھ|کروڑ|روپے|acre|acres|kanal|kanals|lakh|thousand|pkr))",
            digit,
            result,
            flags=re.IGNORECASE,
        )
    return result


def _match_aliases(normalized: str, alias_map: dict[str, tuple[str, ...]]) -> list[str]:
    lowered = normalized.lower()
    matched: list[str] = []
    for canonical, aliases in alias_map.items():
        if any(alias in lowered for alias in aliases):
            matched.append(canonical)
    return matched


def _extract_acreages(normalized: str) -> tuple[list[Decimal], list[str]]:
    """Extract acre and kanal mentions, converting kanal → acres (8 kanal = 1 acre)."""
    values: list[Decimal] = []
    warnings: list[str] = []
    lowered = normalized.lower()

    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:acres?|ایکڑ)", lowered):
        try:
            values.append(Decimal(match.group(1)))
        except InvalidOperation:
            warnings.append("invalid_acreage_number")

    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*(?:kanals?|کنال)", lowered):
        try:
            kanals = Decimal(match.group(1))
            values.append((kanals / _KANALS_PER_ACRE).quantize(Decimal("0.01")))
        except InvalidOperation:
            warnings.append("invalid_kanal_number")

    # Deduplicate numerically equivalent values
    unique: list[Decimal] = []
    for val in values:
        if all(abs(val - prev) > Decimal("0.001") for prev in unique):
            unique.append(val)
    return unique, warnings


def _extract_budget_pkr(normalized: str) -> list[int]:
    """Extract seasonal budget values in whole PKR, honoring ہزار/لاکھ/کروڑ multipliers."""
    lowered = normalized.lower()
    amounts: list[int] = []
    multipliers = (
        (r"(?:crores?|کروڑ)", 10_000_000),
        (r"(?:lakhs?|lacs?|لاکھ)", 100_000),
        (r"(?:thousands?|ہزار)", 1_000),
    )
    matched_spans: list[tuple[int, int]] = []

    for pat, mult in multipliers:
        for m in re.finditer(rf"(\d+(?:\.\d+)?)\s*{pat}", lowered):
            try:
                amounts.append(int((Decimal(m.group(1)) * mult).to_integral_value()))
                matched_spans.append(m.span())
            except InvalidOperation:
                pass

    # Standalone PKR / روپے numbers not already covered by a multiplier match
    for m in re.finditer(r"(?:pkr|rs\.?|روپے)?\s*(\d{3,9})\s*(?:pkr|rs\.?|روپے)?", lowered):
        start, end = m.span()
        if any(not (end <= s or start >= e) for s, e in matched_spans):
            continue
        # Require explicit currency cue or a budget cue nearby to avoid confusing years/phones.
        ctx = lowered[max(0, start - 15) : min(len(lowered), end + 15)]
        if any(cue in ctx for cue in ("pkr", "rs", "روپے", "budget", "بجٹ")):
            val = int(m.group(1))
            if val not in amounts:
                amounts.append(val)
    return list(dict.fromkeys(amounts))


def _extract_soil_ph(normalized: str) -> list[Decimal]:
    lowered = normalized.lower()
    found: list[Decimal] = []
    for m in re.finditer(r"(?:ph|پی ایچ)\s*(?:is|ہے|اے|:|=)?\s*(\d{1,2}(?:\.\d{1,2})?)", lowered):
        try:
            val = Decimal(m.group(1))
            if Decimal("0") <= val <= Decimal("14"):
                found.append(val)
        except InvalidOperation:
            pass
    return found


@dataclass(frozen=True)
class ParsedVoiceIntent:
    """Structured interpretation of a farmer utterance with explicit ambiguity flags."""

    intent: IntentName
    raw_text: str
    normalized_text: str
    slots: dict[str, object] = field(default_factory=dict)
    ambiguous_fields: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    needs_clarification: bool = False


def parse_voice_intent(text: str) -> ParsedVoiceIntent:
    """Deterministically parse agricultural intents and farm-profile entities."""
    normalized = normalize_digits((text or "").strip())
    lowered = normalized.lower()
    slots: dict[str, object] = {}
    ambiguous: list[str] = []
    warnings: list[str] = []

    if not normalized:
        return ParsedVoiceIntent(
            intent="unknown",
            raw_text=text or "",
            normalized_text="",
            needs_clarification=True,
            warnings=("empty_text",),
        )

    districts = _match_aliases(normalized, _DISTRICT_ALIASES)
    if len(districts) == 1:
        slots["district_id"] = districts[0]
    elif len(districts) > 1:
        ambiguous.append("district_id")
        slots["district_id_candidates"] = districts

    crops = _match_aliases(normalized, _CROP_ALIASES)
    # Exclude 'unknown' if a concrete crop is also mentioned alongside it.
    concrete_crops = [c for c in crops if c != "unknown"]
    crop_list = concrete_crops if concrete_crops else crops
    if len(crop_list) == 1:
        slots["previous_crop"] = crop_list[0]
    elif len(crop_list) > 1:
        ambiguous.append("previous_crop")
        slots["previous_crop_candidates"] = crop_list

    seasons = _match_aliases(normalized, _SEASON_ALIASES)
    if len(seasons) == 1:
        slots["next_season"] = seasons[0]
    elif len(seasons) > 1:
        ambiguous.append("next_season")
        slots["next_season_candidates"] = seasons

    irrigations = _match_aliases(normalized, _IRRIGATION_ALIASES)
    concrete_irr = [i for i in irrigations if i != "unknown"]
    irr_list = concrete_irr if concrete_irr else irrigations
    if len(irr_list) == 1:
        slots["irrigation_access"] = irr_list[0]
    elif len(irr_list) > 1:
        ambiguous.append("irrigation_access")

    soils = _match_aliases(normalized, _SOIL_ALIASES)
    # Handle standalone "میرا" when farmer answers the soil texture prompt directly (not "میرا ضلع ...").
    if not soils and normalized.strip() == "میرا":
        soils = ["loamy"]
    concrete_soil = [s for s in soils if s != "unknown"]
    soil_list = concrete_soil if concrete_soil else soils
    if len(soil_list) == 1:
        slots["soil_texture"] = soil_list[0]
    elif len(soil_list) > 1:
        ambiguous.append("soil_texture")

    acreages, area_warnings = _extract_acreages(normalized)
    warnings.extend(area_warnings)
    if len(acreages) == 1:
        slots["acreage"] = str(acreages[0])
    elif len(acreages) > 1:
        ambiguous.append("acreage")
        slots["acreage_candidates"] = [str(a) for a in acreages]

    budgets = _extract_budget_pkr(normalized)
    if len(budgets) == 1:
        slots["seasonal_budget_pkr"] = budgets[0]
    elif len(budgets) > 1:
        ambiguous.append("seasonal_budget_pkr")
        slots["seasonal_budget_pkr_candidates"] = budgets

    phs = _extract_soil_ph(normalized)
    if len(phs) == 1:
        slots["soil_ph"] = str(phs[0])
    elif len(phs) > 1:
        ambiguous.append("soil_ph")

    # Classify intent deterministically (check domain queries before short control words
    # so e.g. "رد" inside "گردش" is never misclassified as cancel).
    intent: IntentName = "unknown"
    tokens = set(lowered.split())
    if any(w in lowered for w in _CLIMATE_WORDS):
        intent = "query_climate"
    elif any(w in lowered for w in _ROTATION_WORDS):
        intent = "query_rotation"
    elif any(w in lowered for w in _ECON_WORDS) and "seasonal_budget_pkr" not in slots:
        intent = "query_economics"
    elif any(w in lowered for w in _EVIDENCE_WORDS):
        intent = "query_evidence"
    elif any(w in lowered for w in _REPEAT_WORDS) and not slots:
        intent = "repeat"
    elif (any(w in tokens for w in _CANCEL_WORDS) or any(w in lowered for w in ("رہنے دو", "رد کرو", "منسوخ"))) and not slots:
        intent = "cancel"
    elif any(w in lowered for w in _CONFIRM_WORDS) and not slots:
        intent = "confirm"
    elif slots:
        intent = "set_farm_field"

    needs_clarification = bool(ambiguous) or intent == "unknown"
    return ParsedVoiceIntent(
        intent=intent,
        raw_text=text,
        normalized_text=normalized,
        slots=slots,
        ambiguous_fields=tuple(ambiguous),
        warnings=tuple(warnings),
        needs_clarification=needs_clarification,
    )
