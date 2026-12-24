"""Config-driven regional pack loader (Pakistan — Punjab <-> UAE Pilot)."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

import yaml

import config

REGIONS_YAML_PATH = config.DATA_DIR / "regions.yaml"


@dataclass(frozen=True)
class RegionPack:
    id: str
    label: str
    label_ur: str
    label_pa: str
    country_code: str
    currency: str
    currency_symbol: str
    area_unit: str
    yield_unit: str
    yield_unit_kg: float
    fx_from_pkr: float
    default_languages: tuple[str, ...]
    emergency_agency: str
    emergency_agency_ur: str
    emergency_agency_pa: str
    rate_provenance: str
    rate_provenance_note: str
    thresholds: dict[str, float]
    overcharge_alert_pct: float
    underpay_alert_pct: float
    districts: dict[str, dict[str, Any]]
    fertilizer_reference_rates: dict[str, dict[str, Any]]
    crop_reference_rates: dict[str, dict[str, Any]]

    def localized_label(self, lang_code: str) -> str:
        if lang_code == "ur":
            return self.label_ur
        if lang_code == "pa":
            return self.label_pa
        return self.label

    def localized_agency(self, lang_code: str) -> str:
        if lang_code == "ur":
            return self.emergency_agency_ur
        if lang_code == "pa":
            return self.emergency_agency_pa
        return self.emergency_agency

    def district_options(self) -> list[str]:
        return list(self.districts.keys())

    def district_name(self, district_id: str, lang_code: str = "en") -> str:
        info = self.districts.get(district_id)
        if not info:
            return district_id.replace("_", " ").title()
        if lang_code == "ur":
            return str(info.get("name_ur") or info.get("name") or district_id)
        if lang_code == "pa":
            return str(info.get("name_pa") or info.get("name") or district_id)
        return str(info.get("name") or district_id)

    def crop_rate(self, crop_id: str) -> dict[str, Any] | None:
        rate = self.crop_reference_rates.get(crop_id)
        return dict(rate) if rate else None

    def fertilizer_rate(self, product_id: str) -> dict[str, Any] | None:
        rate = self.fertilizer_reference_rates.get(product_id)
        return dict(rate) if rate else None


def _build_pack(region_id: str, raw: Mapping[str, Any]) -> RegionPack:
    return RegionPack(
        id=region_id,
        label=str(raw["label"]),
        label_ur=str(raw.get("label_ur", raw["label"])),
        label_pa=str(raw.get("label_pa", raw["label"])),
        country_code=str(raw["country_code"]),
        currency=str(raw["currency"]),
        currency_symbol=str(raw.get("currency_symbol", raw["currency"])),
        area_unit=str(raw.get("area_unit", "acre")),
        yield_unit=str(raw.get("yield_unit", "maund")),
        yield_unit_kg=float(raw.get("yield_unit_kg", 40)),
        fx_from_pkr=float(raw.get("fx_from_pkr", 1.0)),
        default_languages=tuple(str(x) for x in raw.get("default_languages", ["en"])),
        emergency_agency=str(raw.get("emergency_agency", "Agriculture Dept")),
        emergency_agency_ur=str(raw.get("emergency_agency_ur", raw.get("emergency_agency", ""))),
        emergency_agency_pa=str(raw.get("emergency_agency_pa", raw.get("emergency_agency", ""))),
        rate_provenance=str(raw.get("rate_provenance", "indicative_pilot_benchmark")),
        rate_provenance_note=str(raw.get("rate_provenance_note", "")),
        thresholds={str(k): float(v) for k, v in raw.get("thresholds", {}).items()},
        overcharge_alert_pct=float(raw.get("overcharge_alert_pct", 8.0)),
        underpay_alert_pct=float(raw.get("underpay_alert_pct", 8.0)),
        districts={str(k): dict(v) for k, v in raw.get("districts", {}).items()},
        fertilizer_reference_rates={str(k): dict(v) for k, v in raw.get("fertilizer_reference_rates", {}).items()},
        crop_reference_rates={str(k): dict(v) for k, v in raw.get("crop_reference_rates", {}).items()},
    )


@lru_cache(maxsize=4)
def _load_raw_yaml(path_str: str) -> dict[str, Any]:
    path = Path(path_str)
    if not path.is_file():
        raise FileNotFoundError(f"Regional pack configuration not found: {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "regions" not in data or not isinstance(data["regions"], dict):
        raise ValueError(f"Invalid regional pack YAML format: {path}")
    return data


def list_region_ids(path: Path | None = None) -> tuple[str, ...]:
    raw = _load_raw_yaml(str((path or REGIONS_YAML_PATH).resolve()))
    return tuple(str(k) for k in raw["regions"].keys())


def get_default_region_id(path: Path | None = None) -> str:
    raw = _load_raw_yaml(str((path or REGIONS_YAML_PATH).resolve()))
    default_id = str(raw.get("default_region", "pk_punjab"))
    return default_id if default_id in raw["regions"] else next(iter(raw["regions"]))


def get_region_pack(region_id: str | None = None, path: Path | None = None) -> RegionPack:
    raw = _load_raw_yaml(str((path or REGIONS_YAML_PATH).resolve()))
    regions = raw["regions"]
    chosen = region_id if region_id in regions else get_default_region_id(path)
    return _build_pack(str(chosen), regions[chosen])


def clear_region_cache() -> None:
    _load_raw_yaml.cache_clear()
