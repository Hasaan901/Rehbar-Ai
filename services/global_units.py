"""Global-ready region, currency, land-area, and harvest-unit helpers for Rehbar.

Keeps existing Punjab defaults (PKR, acres, maund) unchanged while making the
Season Planner and Calling Session ready for international deployments.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class CurrencySpec:
    code: str
    symbol: str
    label: str
    approx_per_usd: Decimal  # Indicative display helper only; never used as live FX


@dataclass(frozen=True)
class AreaUnitSpec:
    unit_id: str
    label: str
    acres_per_unit: Decimal


@dataclass(frozen=True)
class YieldUnitSpec:
    unit_id: str
    label: str
    kg_per_unit: Decimal


@dataclass(frozen=True)
class RegionPack:
    pack_id: str
    country: str
    label: str
    default_currency: str
    default_area_unit: str
    default_yield_unit: str
    default_languages: tuple[str, ...]
    data_status: str  # "verified_pilot" | "adapter_ready"


CURRENCIES: dict[str, CurrencySpec] = {
    "PKR": CurrencySpec("PKR", "PKR", "Pakistani Rupee (PKR)", Decimal("278")),
    "USD": CurrencySpec("USD", "$", "US Dollar (USD)", Decimal("1")),
    "EUR": CurrencySpec("EUR", "€", "Euro (EUR)", Decimal("0.92")),
    "INR": CurrencySpec("INR", "₹", "Indian Rupee (INR)", Decimal("84")),
    "BDT": CurrencySpec("BDT", "৳", "Bangladeshi Taka (BDT)", Decimal("119")),
    "KES": CurrencySpec("KES", "KSh", "Kenyan Shilling (KES)", Decimal("129")),
    "NGN": CurrencySpec("NGN", "₦", "Nigerian Naira (NGN)", Decimal("1550")),
}

AREA_UNITS: dict[str, AreaUnitSpec] = {
    "acres": AreaUnitSpec("acres", "Acres", Decimal("1")),
    "hectares": AreaUnitSpec("hectares", "Hectares", Decimal("2.47105")),
    "kanals": AreaUnitSpec("kanals", "Kanals (8 = 1 acre)", Decimal("0.125")),
    "bighas": AreaUnitSpec("bighas", "Bighas (approx. 0.4 acre)", Decimal("0.4")),
}

YIELD_UNITS: dict[str, YieldUnitSpec] = {
    "maund": YieldUnitSpec("maund", "Maund (~40 kg)", Decimal("40")),
    "kg": YieldUnitSpec("kg", "Kilogram (kg)", Decimal("1")),
    "ton": YieldUnitSpec("ton", "Metric Ton (1,000 kg)", Decimal("1000")),
    "bushel_wheat": YieldUnitSpec("bushel_wheat", "Bushel (wheat ~27.2 kg)", Decimal("27.2155")),
}

REGION_PACKS: dict[str, RegionPack] = {
    "pk_punjab": RegionPack(
        pack_id="pk_punjab",
        country="Pakistan",
        label="Punjab, Pakistan (Pilot — Sheikhupura, Faisalabad, Bahawalpur)",
        default_currency="PKR",
        default_area_unit="acres",
        default_yield_unit="maund",
        default_languages=("English", "اردو", "پنجابی"),
        data_status="verified_pilot",
    ),
    "in_north": RegionPack(
        pack_id="in_north",
        country="India",
        label="Northern India (Pack ready to connect local data)",
        default_currency="INR",
        default_area_unit="acres",
        default_yield_unit="kg",
        default_languages=("English",),
        data_status="adapter_ready",
    ),
    "ke_rift": RegionPack(
        pack_id="ke_rift",
        country="Kenya",
        label="East Africa / Kenya (Pack ready to connect local data)",
        default_currency="KES",
        default_area_unit="hectares",
        default_yield_unit="kg",
        default_languages=("English",),
        data_status="adapter_ready",
    ),
    "global_generic": RegionPack(
        pack_id="global_generic",
        country="Global",
        label="Global Custom Farm (Metric / USD)",
        default_currency="USD",
        default_area_unit="hectares",
        default_yield_unit="ton",
        default_languages=("English",),
        data_status="adapter_ready",
    ),
}


def area_to_acres(value: Decimal | float | int, unit_id: str) -> Decimal:
    """Convert any supported local land unit into canonical acres."""
    spec = AREA_UNITS.get(unit_id)
    if spec is None:
        raise ValueError(f"Unsupported area unit: {unit_id}")
    return (Decimal(str(value)) * spec.acres_per_unit).quantize(Decimal("0.0001"))


def acres_to_area(acres: Decimal | float | int, unit_id: str) -> Decimal:
    """Convert canonical acres into a display land unit."""
    spec = AREA_UNITS.get(unit_id)
    if spec is None:
        raise ValueError(f"Unsupported area unit: {unit_id}")
    return (Decimal(str(acres)) / spec.acres_per_unit).quantize(Decimal("0.01"))


def yield_to_kg(value: Decimal | float | int, unit_id: str) -> Decimal:
    """Convert a harvest quantity into kilograms."""
    spec = YIELD_UNITS.get(unit_id)
    if spec is None:
        raise ValueError(f"Unsupported yield unit: {unit_id}")
    return (Decimal(str(value)) * spec.kg_per_unit).quantize(Decimal("0.01"))


def format_money(amount: Decimal | float | int, currency_code: str = "PKR") -> str:
    """Format a monetary figure with the selected currency code."""
    spec = CURRENCIES.get(currency_code, CURRENCIES["PKR"])
    val = Decimal(str(amount)).quantize(Decimal("0.01"))
    text = f"{val:,.2f}".rstrip("0").rstrip(".")
    return f"{text} {spec.code}"


def convert_from_pkr(amount_pkr: Decimal | float | int, currency_code: str = "PKR") -> Decimal:
    """Indicative display conversion from PKR using bundled reference rates.

    Not a live foreign-exchange quote; used strictly for illustrative planning views.
    """
    code = currency_code.upper()
    if code == "PKR":
        return Decimal(str(amount_pkr)).quantize(Decimal("0.01"))
    pkr_per_usd = CURRENCIES["PKR"].approx_per_usd
    target_per_usd = CURRENCIES.get(code, CURRENCIES["PKR"]).approx_per_usd
    usd = Decimal(str(amount_pkr)) / pkr_per_usd
    return (usd * target_per_usd).quantize(Decimal("0.01"))
