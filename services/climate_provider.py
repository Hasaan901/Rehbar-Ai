"""NASA POWER daily API client, parser and normalization."""
from __future__ import annotations

from datetime import date, timedelta, datetime, timezone
from hashlib import sha256
import json
import math
import time
from email.utils import parsedate_to_datetime
from typing import Any
import requests

from models.climate import validate_coordinates

NASA_ENDPOINT = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETERS = ("T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR")
UNITS = {"T2M": "°C", "T2M_MAX": "°C", "T2M_MIN": "°C", "PRECTOTCORR": "mm/day"}
PROCESSING_SCHEMA_VERSION = 1


class ClimateProviderError(RuntimeError):
    pass


def expected_dates(start: str, end: str) -> list[date]:
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if last < first:
        raise ValueError("End date must be on or after start date.")
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def request_parameters(latitude: float, longitude: float, start: str = "2006-01-01", end: str = "2025-12-31") -> dict[str, str]:
    lat, lon = validate_coordinates(latitude, longitude)
    return {"parameters": ",".join(PARAMETERS), "community": "AG", "latitude": f"{lat:.10f}".rstrip("0").rstrip("."),
            "longitude": f"{lon:.10f}".rstrip("0").rstrip("."), "start": start.replace("-", ""),
            "end": end.replace("-", ""), "format": "JSON", "time-standard": "LST"}


def fetch_power(latitude: float, longitude: float, start: str = "2006-01-01", end: str = "2025-12-31", *,
                session: requests.Session | Any = requests, timeout: tuple[float, float] = (8, 60), retries: int = 2) -> dict[str, Any]:
    params = request_parameters(latitude, longitude, start, end)
    last_error = None
    for attempt in range(retries + 1):
        try:
            response = session.get(NASA_ENDPOINT, params=params, timeout=timeout)
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < retries:
                    retry_after = response.headers.get("Retry-After")
                    try:
                        delay = min(8.0, max(0.25, float(retry_after))) if retry_after else 0.5 * (2 ** attempt)
                    except ValueError:
                        try:
                            retry_at = parsedate_to_datetime(retry_after)
                            delay = min(8.0, max(0.25, (retry_at-datetime.now(timezone.utc)).total_seconds()))
                        except (TypeError, ValueError, OverflowError):
                            delay = 0.5 * (2 ** attempt)
                    time.sleep(delay)
                    continue
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict) or not isinstance(payload.get("properties"), dict):
                raise ClimateProviderError("NASA POWER returned an unexpected JSON structure.")
            return {"payload": payload, "request_parameters": params, "request_url": response.url,
                    "http_status": response.status_code, "latency_seconds": getattr(response, "elapsed", None).total_seconds() if getattr(response, "elapsed", None) else None,
                    "retrieved_at": datetime.now(timezone.utc).isoformat(), "raw_sha256": sha256(response.content).hexdigest()}
        except (requests.Timeout, requests.ConnectionError, requests.HTTPError) as exc:
            last_error = exc
            status = getattr(getattr(exc, "response", None), "status_code", None)
            if status is not None and status < 500 and status != 429:
                break
            if attempt < retries:
                time.sleep(0.5 * (2 ** attempt))
        except (ValueError, json.JSONDecodeError) as exc:
            raise ClimateProviderError("NASA POWER response was not valid JSON.") from exc
    raise ClimateProviderError(f"NASA POWER historical request failed: {type(last_error).__name__ if last_error else 'HTTP error'}") from last_error


def normalize_power(payload: dict[str, Any], start: str, end: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    properties = payload.get("properties") or {}
    metadata = payload.get("parameters") or {}
    header = payload.get("header") or {}
    fill_value = header.get("fill_value", -999)
    expected = expected_dates(start, end)
    parameter_data = properties.get("parameter") or {}
    for name, unit in (("T2M", "C"), ("T2M_MAX", "C"), ("T2M_MIN", "C"), ("PRECTOTCORR", "mm/day")):
        if name not in parameter_data:
            continue
        got = metadata.get(name, {}).get("units")
        if got != unit:
            raise ClimateProviderError(f"NASA POWER returned unexpected units for {name}: {got!r}.")
    raw_dates: set[str] = set()
    for values in parameter_data.values():
        if isinstance(values, dict):
            raw_dates.update(str(k) for k in values)
    records = []
    outside_dates, invalid_date_ids = [], []
    for date_key in sorted(raw_dates):
        try:
            day = datetime.strptime(date_key, "%Y%m%d").date()
        except ValueError:
            invalid_date_ids.append(date_key)
            continue
        if day < expected[0] or day > expected[-1]:
            outside_dates.append(date_key)
            continue
        values: dict[str, float | None] = {}
        flags: list[str] = []
        for provider_name, output_name in (("T2M", "temperature_mean_c"), ("T2M_MAX", "temperature_max_c"),
                                           ("T2M_MIN", "temperature_min_c"), ("PRECTOTCORR", "precipitation_mm")):
            raw = (parameter_data.get(provider_name) or {}).get(date_key)
            try:
                number = float(raw)
                if not math.isfinite(number) or number == float(fill_value) or number == -999:
                    values[output_name] = None
                    flags.append(f"{output_name}:missing_or_fill")
                elif output_name == "precipitation_mm" and number < 0:
                    values[output_name] = None
                    flags.append("precipitation_mm:negative_invalid")
                else:
                    values[output_name] = number
            except (TypeError, ValueError):
                values[output_name] = None
                flags.append(f"{output_name}:missing_or_non_numeric")
        mean_t, max_t, min_t = (values[n] for n in ("temperature_mean_c", "temperature_max_c", "temperature_min_c"))
        if all(x is not None for x in (mean_t, max_t, min_t)) and not (min_t - 0.2 <= mean_t <= max_t + 0.2 and min_t <= max_t + 0.2):
            flags.append("temperature_relationship_suspicious")
            for n in ("temperature_mean_c", "temperature_max_c", "temperature_min_c"):
                values[n] = None
        records.append({"date": day.isoformat(), **values, "quality_flags": flags})
    by_day = {r["date"]: r for r in records}
    normalized = []
    for day in expected:
        normalized.append(by_day.get(day.isoformat(), {"date": day.isoformat(), **{f: None for f in (
            "temperature_mean_c", "temperature_max_c", "temperature_min_c", "precipitation_mm")}, "quality_flags": ["date_missing_from_provider"]}))
    from services.climate_analytics import quality_report
    quality = quality_report(normalized, start, end)
    report = {"expected_day_count": len(expected), "received_date_count": len(records), "missing_dates": len(expected) - len(set(r["date"] for r in records)),
              "outside_requested_dates": outside_dates, "invalid_date_identifiers": invalid_date_ids,
              "quality": quality, "units": {name: metadata.get(name, {}).get("units") for name in PARAMETERS},
              "parameter_metadata": metadata, "fill_value": fill_value, "time_standard": header.get("time_standard"),
              "returned_coordinates": (payload.get("geometry") or {}).get("coordinates"),
              "provider_header": header, "provider_messages": payload.get("messages", [])}
    return normalized, report
