"""Open-Meteo seven-day forecast client and validation."""
from __future__ import annotations
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
import math
from typing import Any
import requests

from models.climate import validate_coordinates

OPEN_METEO_ENDPOINT = "https://api.open-meteo.com/v1/forecast"
DAILY_VARIABLES = "temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,weather_code"
WMO_CODES = {0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Depositing rime fog",
             51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle", 56: "Freezing drizzle", 57: "Dense freezing drizzle",
             61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain", 66: "Freezing rain", 67: "Heavy freezing rain",
             71: "Slight snow fall", 73: "Moderate snow fall", 75: "Heavy snow fall", 77: "Snow grains", 80: "Slight rain showers",
             81: "Moderate rain showers", 82: "Violent rain showers", 85: "Slight snow showers", 86: "Heavy snow showers",
             95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail"}


def parse_forecast(payload: dict[str, Any], retrieved_at: str | None = None, *,
                   requested_start_date: date | None = None) -> dict[str, Any]:
    daily = payload.get("daily") or {}
    units = payload.get("daily_units") or {}
    expected_units = {"time": "iso8601", "temperature_2m_max": "°C", "temperature_2m_min": "°C", "precipitation_sum": "mm",
                      "precipitation_probability_max": "%", "weather_code": "wmo code"}
    required = ("temperature_2m_max", "temperature_2m_min", "precipitation_sum")
    times = daily.get("time")
    if not isinstance(times, list) or len(times) != 7:
        raise ValueError("Forecast must contain seven dates.")
    if payload.get("timezone") != "Asia/Karachi":
        raise ValueError("Forecast timezone must be Asia/Karachi.")
    dates = [date.fromisoformat(value) for value in times]
    requested_start_date = requested_start_date or datetime.now(ZoneInfo("Asia/Karachi")).date()
    if dates[0] != requested_start_date:
        raise ValueError("Forecast dates must start on the requested Pakistan-local date.")
    if any((right-left).days != 1 for left,right in zip(dates,dates[1:])):
        raise ValueError("Forecast dates must be unique consecutive calendar days.")
    for key in required:
        vals = daily.get(key)
        if not isinstance(vals, list) or len(vals) != len(times):
            raise ValueError(f"Forecast array {key} is absent or has a mismatched length.")
    optional = ("precipitation_probability_max", "weather_code")
    for key in optional:
        vals = daily.get(key)
        if vals is None:
            daily[key] = [None] * len(times)
        elif not isinstance(vals, list) or len(vals) != len(times):
            daily[key] = [None] * len(times)
    for key, unit in expected_units.items():
        if units.get(key) != unit:
            raise ValueError(f"Unexpected Open-Meteo unit for {key}: {units.get(key)!r}.")
    out = []
    for i, day_string in enumerate(times):
        day = date.fromisoformat(day_string)
        tmax, tmin = daily["temperature_2m_max"][i], daily["temperature_2m_min"][i]
        precip = daily["precipitation_sum"][i]
        probability, code = (daily[k][i] for k in optional)
        def finite(value: Any) -> bool:
            return isinstance(value, (int, float)) and math.isfinite(float(value))
        if tmax is not None and not finite(tmax):
            raise ValueError("Forecast maximum temperature value is invalid.")
        if tmin is not None and not finite(tmin):
            raise ValueError("Forecast minimum temperature value is invalid.")
        if tmax is not None and tmin is not None and float(tmin) > float(tmax):
            raise ValueError("Forecast temperature values are invalid.")
        if precip is not None and (not finite(precip) or float(precip) < 0):
            raise ValueError("Forecast precipitation is invalid.")
        if probability is not None and (not finite(probability) or not 0 <= float(probability) <= 100):
            raise ValueError("Forecast precipitation probability is invalid.")
        if code is not None and (not isinstance(code, int) or code < 0):
            raise ValueError("Forecast weather code is invalid.")
        out.append({"date": day.isoformat(), "temperature_max_c": tmax, "temperature_min_c": tmin,
                    "precipitation_mm": precip, "precipitation_probability_max_pct": probability,
                    "weather_code": code, "weather_description": WMO_CODES.get(code, "Unknown weather condition")})
    if sorted(row["date"] for row in out) != [row["date"] for row in out]:
        raise ValueError("Forecast dates are not chronological.")
    return {"dataset_id": "open_meteo_forecast_" + (retrieved_at or datetime.now(timezone.utc).isoformat()).replace(":", "").replace("-", ""),
            "provider": "Open-Meteo", "source_url": OPEN_METEO_ENDPOINT, "retrieved_at": retrieved_at or datetime.now(timezone.utc).isoformat(),
            "valid_dates": [out[0]["date"], out[-1]["date"]], "timezone": payload.get("timezone"),
            "latitude": payload.get("latitude"), "longitude": payload.get("longitude"), "units": units, "records": out}


def fetch_forecast(latitude: float, longitude: float, *, session: Any = requests, timeout: tuple[float, float] = (8, 30)) -> dict[str, Any]:
    lat, lon = validate_coordinates(latitude, longitude)
    params = {"latitude": lat, "longitude": lon, "daily": DAILY_VARIABLES, "timezone": "Asia/Karachi",
              "temperature_unit": "celsius", "precipitation_unit": "mm", "forecast_days": 7}
    import time
    started=time.perf_counter()
    response = session.get(OPEN_METEO_ENDPOINT, params=params, timeout=timeout)
    response.raise_for_status()
    result=parse_forecast(response.json(), datetime.now(timezone.utc).isoformat(),
                          requested_start_date=datetime.now(ZoneInfo("Asia/Karachi")).date())
    result.update({"request_parameters":params,"request_url":response.url,"http_status":response.status_code,
                   "request_latency_seconds":round(time.perf_counter()-started,4),
                   "provider_latency_seconds":response.elapsed.total_seconds() if getattr(response,"elapsed",None) else None})
    return result
