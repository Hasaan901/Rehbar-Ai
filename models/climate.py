"""Shared climate value types; provider values keep their provenance explicit."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class ClimateLocation:
    district_id: str
    latitude: float
    longitude: float
    location_type: str
    display_name: str
    farm_id: str | None = None
    farm_name: str | None = None
    membership_verified: bool | None = None


@dataclass(frozen=True)
class SeasonWindow:
    season_id: str
    start_month: int
    start_day: int
    end_month: int
    end_day: int
    evidence_status: str
    applicability_notes: str


def validate_coordinates(latitude: Any, longitude: Any) -> tuple[float, float]:
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Latitude and longitude must be numeric.") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude or longitude is outside its valid range.")
    if not (lat == lat and lon == lon):
        raise ValueError("Latitude and longitude must be finite numbers.")
    return lat, lon


def valid_iso_date(value: str) -> date:
    return date.fromisoformat(value)
