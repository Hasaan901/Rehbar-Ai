"""Synthetic Open-Meteo response validation."""
from datetime import date
import pytest
from services.weather_forecast import parse_forecast, WMO_CODES


@pytest.fixture
def synthetic_forecast():
    return {"latitude":31.5,"longitude":73.5,"timezone":"Asia/Karachi",
            "daily_units":{"time":"iso8601","temperature_2m_max":"°C","temperature_2m_min":"°C","precipitation_sum":"mm","precipitation_probability_max":"%","weather_code":"wmo code"},
            "daily":{"time":[f"2026-12-{d:02d}" for d in range(15,22)],"temperature_2m_max":[22]*7,"temperature_2m_min":[10]*7,
                     "precipitation_sum":[0,1,0,0,0,2,0],"precipitation_probability_max":[0,20,0,0,0,50,0],"weather_code":[0,61,0,0,0,999,0]}}


def test_valid_seven_day_forecast_and_unknown_wmo(synthetic_forecast):
    out=parse_forecast(synthetic_forecast,"2026-12-14T00:00:00+00:00", requested_start_date=date(2026,12,15))
    assert len(out["records"])==7
    assert out["records"][1]["weather_description"]==WMO_CODES[61]
    assert out["records"][5]["weather_description"]=="Unknown weather condition"


def test_forecast_array_length_and_unit_validation(synthetic_forecast):
    synthetic_forecast["daily"]["precipitation_sum"].pop()
    with pytest.raises(ValueError): parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))


def test_unsupported_optional_forecast_fields_are_represented_as_missing(synthetic_forecast):
    synthetic_forecast["daily"].pop("weather_code")
    synthetic_forecast["daily"].pop("precipitation_probability_max")
    parsed=parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))
    assert all(row["weather_code"] is None and row["precipitation_probability_max_pct"] is None for row in parsed["records"])


def test_forecast_requires_timezone_and_consecutive_dates(synthetic_forecast):
    synthetic_forecast["timezone"]="UTC"
    with pytest.raises(ValueError): parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))
    synthetic_forecast["timezone"]="Asia/Karachi"
    synthetic_forecast["daily"]["time"][1]="2026-12-18"
    with pytest.raises(ValueError): parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))
    synthetic_forecast["daily"]["precipitation_sum"].append(0)
    synthetic_forecast["daily_units"]["precipitation_sum"]="cm"
    with pytest.raises(ValueError): parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))


@pytest.mark.parametrize("field,values",[("temperature_2m_max",[5]*7),("precipitation_probability_max",[101]*7),("precipitation_sum",[-1]*7)])
def test_invalid_weather_values_rejected(synthetic_forecast,field,values):
    if field=="temperature_2m_max": synthetic_forecast["daily"]["temperature_2m_min"]=[10]*7
    synthetic_forecast["daily"][field]=values
    with pytest.raises(ValueError): parse_forecast(synthetic_forecast, requested_start_date=date(2026,12,15))
