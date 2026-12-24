"""Farm profile value types and validation, independent of the UI."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import uuid
import math

import config

DISTRICT_BOUNDS = (27.4, 34.1, 69.8, 75.3)  # min lat, max lat, min lon, max lon
SEASONS = frozenset({"rabi", "kharif"})
IRRIGATION_OPTIONS = frozenset({"rainfed", "limited", "reliable", "unknown"})
SOIL_OPTIONS = frozenset({"sandy", "loamy", "clayey", "unknown"})
LOCATION_MODES = frozenset({"district_default", "custom_coordinates"})


class ProfileValidationError(ValueError):
    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        super().__init__("; ".join(errors.values()))


@dataclass(frozen=True)
class FarmProfileInput:
    farm_name: str
    district_id: str
    acreage: Decimal
    previous_crop: str
    next_season: str
    irrigation_access: str
    soil_texture: str
    seasonal_budget_pkr: int
    location_mode: str = "district_default"
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    previous_crop_other: str | None = None
    soil_ph: Decimal | None = None


@dataclass(frozen=True)
class FarmProfile(FarmProfileInput):
    id: str = ""
    created_at: str = ""
    updated_at: str = ""
    owner_id: str | None = None


def _decimal(value: object, field: str, errors: dict[str, str], *, optional: bool = False) -> Decimal | None:
    if optional and (value is None or str(value).strip() == ""):
        return None
    try:
        result = Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        errors[field] = "Enter a valid number."
        return None
    if not result.is_finite():
        errors[field] = "Value must be finite."
        return None
    return result


def validate_profile_input(draft: FarmProfileInput | dict[str, object]) -> FarmProfileInput:
    """Normalize and validate all persisted fields; raise field-keyed errors."""
    if isinstance(draft, dict):
        try:
            draft = FarmProfileInput(**draft)  # type: ignore[arg-type]
        except TypeError as exc:
            raise ProfileValidationError({"form": "Some required fields are missing."}) from exc
    errors: dict[str, str] = {}
    name = str(draft.farm_name or "").strip()
    if not name:
        errors["farm_name"] = "Farm name is required."
    elif len(name) > 80:
        errors["farm_name"] = "Farm name must be 80 characters or fewer."
    elif any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in name):
        errors["farm_name"] = "Farm name contains an unsupported control character."

    district_id = str(draft.district_id)
    if district_id not in config.PILOT_DISTRICTS:
        errors["district_id"] = "Choose one of the supported pilot districts."
    acreage = _decimal(draft.acreage, "acreage", errors)
    if acreage is not None and acreage <= 0:
        errors["acreage"] = "Acreage must be greater than zero."
    elif acreage is not None:
        try:
            if not math.isfinite(float(acreage)) or float(acreage) <= 0:
                errors["acreage"] = "Acreage is outside the supported numeric range."
        except (OverflowError, ValueError):
            errors["acreage"] = "Acreage is outside the supported numeric range."
    crop = str(draft.previous_crop)
    if crop not in config.CROP_OPTIONS:
        errors["previous_crop"] = "Choose a supported previous crop."
    other = str(draft.previous_crop_other or "").strip() or None
    if crop == "other" and not other:
        errors["previous_crop_other"] = "Describe the previous crop."
    elif other and len(other) > 100:
        errors["previous_crop_other"] = "Description must be 100 characters or fewer."
    elif crop != "other":
        other = None
    season = str(draft.next_season)
    if season not in SEASONS:
        errors["next_season"] = "Choose rabi or kharif."
    irrigation = str(draft.irrigation_access)
    if irrigation not in IRRIGATION_OPTIONS:
        errors["irrigation_access"] = "Choose a supported irrigation option."
    soil = str(draft.soil_texture)
    if soil not in SOIL_OPTIONS:
        errors["soil_texture"] = "Choose a supported soil texture."

    try:
        budget_decimal = Decimal(str(draft.seasonal_budget_pkr).strip())
        if not budget_decimal.is_finite() or budget_decimal < 0 or budget_decimal != budget_decimal.to_integral_value():
            raise InvalidOperation
        budget = int(budget_decimal)
        if budget > 9_223_372_036_854_775_807:
            raise InvalidOperation
    except (InvalidOperation, ValueError, TypeError, AttributeError):
        errors["seasonal_budget_pkr"] = "Enter a nonnegative whole amount in PKR."
        budget = 0

    ph = _decimal(draft.soil_ph, "soil_ph", errors, optional=True)
    if ph is not None and not (Decimal(0) <= ph <= Decimal(14)):
        errors["soil_ph"] = "Soil pH must be between 0 and 14."
    mode = str(draft.location_mode)
    if mode not in LOCATION_MODES:
        errors["location_mode"] = "Choose a supported location mode."
    latitude = _decimal(draft.latitude, "latitude", errors, optional=True)
    longitude = _decimal(draft.longitude, "longitude", errors, optional=True)
    if (latitude is None) != (longitude is None):
        errors["coordinates"] = "Enter both latitude and longitude, or leave both blank."
    if mode == "district_default" and (latitude is not None or longitude is not None):
        errors["coordinates"] = "District-level location does not store farm coordinates."
    if mode == "custom_coordinates" and latitude is None and longitude is None:
        errors["coordinates"] = "Enter both custom coordinates."
    if latitude is not None and not Decimal(-90) <= latitude <= Decimal(90):
        errors["latitude"] = "Latitude must be between -90 and 90."
    if longitude is not None and not Decimal(-180) <= longitude <= Decimal(180):
        errors["longitude"] = "Longitude must be between -180 and 180."
    if latitude is not None and longitude is not None:
        min_lat, max_lat, min_lon, max_lon = map(Decimal, map(str, DISTRICT_BOUNDS))
        if not (min_lat <= latitude <= max_lat and min_lon <= longitude <= max_lon):
            errors["coordinates"] = "Coordinates are outside the approximate Punjab envelope. Check the values."
    if errors:
        raise ProfileValidationError(errors)
    return FarmProfileInput(
        farm_name=name, district_id=district_id, acreage=acreage, previous_crop=crop,
        previous_crop_other=other, next_season=season, irrigation_access=irrigation,
        soil_texture=soil, soil_ph=ph, seasonal_budget_pkr=budget, location_mode=mode,
        latitude=latitude, longitude=longitude,
    )


def new_profile_identity() -> tuple[str, str]:
    now = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    return str(uuid.uuid4()), now
