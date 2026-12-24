from decimal import Decimal

import pytest

from models.farm_profile import FarmProfileInput, ProfileValidationError, validate_profile_input


def draft(**changes):
    values = dict(farm_name="Demo Farm", district_id="sheikhupura", acreage="2.5",
                  previous_crop="unknown", next_season="rabi", irrigation_access="unknown",
                  soil_texture="unknown", seasonal_budget_pkr="0")
    values.update(changes)
    return values


def test_valid_unknown_and_zero_budget_profile_is_preserved():
    result = validate_profile_input(draft())
    assert result.acreage == Decimal("2.5")
    assert result.seasonal_budget_pkr == 0
    assert result.soil_texture == "unknown" and result.soil_ph is None


def test_unicode_name_fractional_acreage_and_optional_ph_are_valid():
    profile = validate_profile_input(draft(farm_name="میرا فارم", acreage="0.125", soil_ph="7.25"))
    assert profile.farm_name == "میرا فارم"
    assert profile.soil_ph == Decimal("7.25")


@pytest.mark.parametrize("changes,field", [
    ({"farm_name": "   "}, "farm_name"), ({"farm_name": "x" * 81}, "farm_name"),
    ({"farm_name": "bad\x00name"}, "farm_name"),
    ({"district_id": "unsupported"}, "district_id"), ({"acreage": "0"}, "acreage"),
    ({"acreage": "-1"}, "acreage"), ({"acreage": "NaN"}, "acreage"),
    ({"acreage": "Infinity"}, "acreage"), ({"seasonal_budget_pkr": "-1"}, "seasonal_budget_pkr"),
    ({"acreage": "1e9999"}, "acreage"),
    ({"seasonal_budget_pkr": "0.5"}, "seasonal_budget_pkr"), ({"seasonal_budget_pkr": "NaN"}, "seasonal_budget_pkr"),
    ({"seasonal_budget_pkr": "9223372036854775808"}, "seasonal_budget_pkr"),
    ({"next_season": "spring"}, "next_season"), ({"previous_crop": "barley"}, "previous_crop"),
    ({"previous_crop": "other"}, "previous_crop_other"), ({"irrigation_access": "daily"}, "irrigation_access"),
    ({"previous_crop": "other", "previous_crop_other": "x" * 101}, "previous_crop_other"),
    ({"soil_texture": "silt"}, "soil_texture"), ({"soil_ph": "-0.1"}, "soil_ph"), ({"soil_ph": "14.1"}, "soil_ph"),
    ({"soil_ph": "Infinity"}, "soil_ph"), ({"latitude": "31.5"}, "coordinates"),
    ({"location_mode": "custom_coordinates"}, "coordinates"),
    ({"location_mode": "custom_coordinates", "latitude": "99", "longitude": "73"}, "latitude"),
    ({"location_mode": "custom_coordinates", "latitude": "31", "longitude": "200"}, "longitude"),
    ({"location_mode": "custom_coordinates", "latitude": "NaN", "longitude": "73"}, "latitude"),
    ({"location_mode": "custom_coordinates", "latitude": "25", "longitude": "73"}, "coordinates"),
])
def test_invalid_values_rejected_with_field_error(changes, field):
    with pytest.raises(ProfileValidationError) as error:
        validate_profile_input(draft(**changes))
    assert field in error.value.errors


def test_custom_coordinate_pair_in_supported_envelope_is_valid():
    profile = validate_profile_input(draft(location_mode="custom_coordinates", latitude="31.7", longitude="73.9"))
    assert profile.latitude == Decimal("31.7")
    assert profile.longitude == Decimal("73.9")


def test_optional_p_h_and_coordinate_absence_remain_none():
    profile = validate_profile_input(draft())
    assert profile.soil_ph is None
    assert profile.latitude is None and profile.longitude is None


def test_other_description_is_trimmed_and_stale_description_cleared():
    assert validate_profile_input(draft(previous_crop="other", previous_crop_other="  barley  ")).previous_crop_other == "barley"
    assert validate_profile_input(draft(previous_crop="rice", previous_crop_other="stale")).previous_crop_other is None
