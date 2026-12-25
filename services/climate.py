"""Reusable climate service contract for the app and future modules."""
from __future__ import annotations
from datetime import datetime, timezone, date
from hashlib import sha256
import json
import os
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import config
from models.climate import ClimateLocation, SeasonWindow, validate_coordinates
from storage.farm_repository import get_active_farm_context
from services.climate_provider import (NASA_ENDPOINT, PARAMETERS, PROCESSING_SCHEMA_VERSION, expected_dates,
                                       fetch_power, normalize_power, request_parameters)
from services.climate_cache import cache_key, load_cache, save_cache
from services.climate_analytics import (annual_summary, monthly_climatology, precipitation_variability,
                                        quality_report, seasonal_summary)
from services.weather_forecast import fetch_forecast


def district_locations(path: str | Path | None = None) -> dict[str, dict[str, Any]]:
    source = Path(path) if path else config.PROJECT_ROOT / "data/climate/district_locations.json"
    payload = json.loads(source.read_text(encoding="utf-8"))
    locations = {x["district_id"]: x for x in payload.get("locations", [])}
    for district_id in config.PILOT_DISTRICTS:
        row = locations.get(district_id)
        if not row or not row.get("coordinate_source") or not row.get("source_url") or not row.get("reference_location_name"):
            raise ValueError(f"Reference location provenance is incomplete for {district_id}.")
        validate_coordinates(row["latitude"], row["longitude"])
    return locations


def resolve_climate_location(district_id: str, *, use_active_farm: bool = False,
                             active_farm: Any = None, locations: dict[str, dict[str, Any]] | None = None,
                             owner_id: str | None = None) -> ClimateLocation:
    locations = locations or district_locations()
    if district_id not in locations:
        raise ValueError("Select one of the approved pilot districts.")
    farm = active_farm if active_farm is not None else (get_active_farm_context(owner_id=owner_id) if use_active_farm else None)
    ref = locations[district_id]
    if use_active_farm and farm is not None:
        if farm.district_id != district_id:
            raise ValueError("The selected district does not match the active farm district.")
        if farm.location_mode == "custom_coordinates" and farm.latitude is not None and farm.longitude is not None:
            lat, lon = validate_coordinates(farm.latitude, farm.longitude)
            return ClimateLocation(district_id, lat, lon, "custom_farm_coordinates", str(farm.farm_name),
                                   str(farm.id), str(farm.farm_name), membership_verified=False)
        return ClimateLocation(district_id, float(ref["latitude"]), float(ref["longitude"]),
                               "district_reference", str(ref["reference_location_name"]), str(farm.id), str(farm.farm_name))
    return ClimateLocation(district_id, float(ref["latitude"]), float(ref["longitude"]),
                           "district_reference", str(ref["reference_location_name"]))


def historical_key(location: ClimateLocation, start: str = "2006-01-01", end: str = "2025-12-31") -> str:
    return cache_key("NASA POWER", NASA_ENDPOINT, location.latitude, location.longitude, ",".join(PARAMETERS),
                     start, end, "LST", PROCESSING_SCHEMA_VERSION)


def location_consent_key(location: ClimateLocation) -> str:
    """Stable identity for the exact private coordinate selected by the user."""
    return sha256(f"{location.district_id}|{location.location_type}|{location.latitude:.10f}|{location.longitude:.10f}".encode()).hexdigest()


def authorize_external_request(location: ClimateLocation, *, consent: bool = False,
                               consent_location: str | None = None, offline: bool = False) -> bool:
    """Central guard. Offline reads never authorize or invoke a provider."""
    if offline:
        return False
    if location.location_type == "custom_farm_coordinates":
        if not consent or consent_location != location_consent_key(location):
            raise PermissionError("Explicit consent for the currently selected custom coordinates is required.")
    return True


def _record_provider_request(provider_name: str, request_audit: list[str] | None = None) -> None:
    """Record provider name only; deliberately never persist location or farm fields."""
    if request_audit is not None: request_audit.append(provider_name)
    audit_path = os.environ.get("KISAN_CLIMATE_REQUEST_AUDIT")
    if audit_path:
        Path(audit_path).parent.mkdir(parents=True,exist_ok=True)
        with open(audit_path,"a",encoding="utf-8") as stream:
            stream.write(json.dumps({"provider":provider_name,"timestamp":datetime.now(timezone.utc).isoformat()})+"\n")


def load_curated_snapshot(location: ClimateLocation, *, snapshot_root: str | Path | None = None,
                          start: str = "2006-01-01", end: str = "2025-12-31") -> dict[str, Any] | None:
    """Read only matching public district snapshots, checking bytes against manifest hashes."""
    if location.location_type != "district_reference":
        return None
    root = Path(snapshot_root) if snapshot_root else config.PROJECT_ROOT / "data/climate/snapshots"
    folder = root / location.district_id
    try:
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        raw_bytes = (folder / manifest["raw_response_file"]).read_bytes()
        normalized_bytes = (folder / manifest["normalized_file"]).read_bytes()
        import hashlib
        if hashlib.sha256(raw_bytes).hexdigest() != manifest["raw_sha256"] or hashlib.sha256(normalized_bytes).hexdigest() != manifest["normalized_sha256"]:
            raise ValueError("Curated snapshot checksum validation failed.")
        expected_params = request_parameters(location.latitude, location.longitude, start, end)
        if (manifest.get("provider") != "NASA POWER" or (manifest.get("time_standard") or manifest.get("provider_metadata",{}).get("time_standard")) != "LST" or
                manifest.get("request_parameters") != expected_params or
                abs(float(manifest["requested_coordinates"]["latitude"]) - location.latitude) > 1e-6 or
                abs(float(manifest["requested_coordinates"]["longitude"]) - location.longitude) > 1e-6 or
                manifest["temporal_coverage_requested"] != {"start": start, "end": end, "expected_days": len(expected_dates(start, end))}):
            return None
        records = json.loads(normalized_bytes)
        if not isinstance(records, list) or len(records) != len(expected_dates(start, end)):
            return None
        return {"records": records, "manifest": manifest, "cache_status": "verified_genuine_snapshot"}
    except (FileNotFoundError, OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
        return None


def get_historical_dataset(location: ClimateLocation, *, offline: bool = False, refresh: bool = False,
                           cache_dir: str | Path | None = None, start: str = "2006-01-01", end: str = "2025-12-31",
                           provider: Any = fetch_power, consent: bool = False,
                           consent_location: str | None = None, request_audit: list[str] | None = None) -> dict[str, Any]:
    cache_dir = Path(cache_dir) if cache_dir else Path(os.environ.get("KISAN_CLIMATE_CACHE_DIR",config.DATA_DIR / "cache/climate"))
    key = historical_key(location, start, end)
    if offline and not refresh:
        snapshot = load_curated_snapshot(location, start=start, end=end)
        if snapshot is not None:
            return snapshot
    if not refresh:
        try:
            records, manifest = load_cache(cache_dir, key)
            _validate_historical_identity(manifest, location, start, end)
            return {"records": records, "manifest": manifest, "cache_status": "cached_historical_data"}
        except FileNotFoundError:
            pass
        except (ValueError, OSError, json.JSONDecodeError):
            if offline:
                snapshot = load_curated_snapshot(location, start=start, end=end)
                if snapshot is not None:
                    snapshot["cache_status"] = "cache_invalid_snapshot_fallback"
                    return snapshot
                return {"records": [], "manifest": {}, "cache_status": "cache_invalid"}
    if offline:
        snapshot = load_curated_snapshot(location, start=start, end=end)
        if snapshot is not None:
            return snapshot
        return {"records": [], "manifest": {}, "cache_status": "data_unavailable_offline"}
    try:
        authorize_external_request(location, consent=consent, consent_location=consent_location)
        _record_provider_request("NASA POWER",request_audit)
        fetched = provider(location.latitude, location.longitude, start, end)
        records, validation = normalize_power(fetched["payload"], start, end)
        coverage = validation["quality"]
        valid = {key: coverage[key]["valid_days"] for key in ("T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR")}
        if not any(valid.values()):
            raise ValueError("NASA POWER response contains no usable required climate observations.")
        validation["completeness"] = "complete" if all(value == validation["expected_day_count"] for value in valid.values()) else "incomplete_valid"
        validation["parameter_valid_days"] = valid
        baselines: list[dict[str, Any]] = []
        try:
            old_records, old_manifest = load_cache(cache_dir, key)
            _validate_historical_identity(old_manifest, location, start, end)
            old_quality = quality_report(old_records, start, end)
            baselines.append({"records": old_records, "manifest": old_manifest,
                              "valid": {name: old_quality[name]["valid_days"] for name in valid},
                              "source": "cached"})
        except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError):
            pass
        # A validated curated district snapshot is an equally important baseline:
        # the runtime cache may be empty on first launch or after cache cleanup.
        snapshot = load_curated_snapshot(location, start=start, end=end)
        if snapshot is not None:
            snapshot_quality = quality_report(snapshot["records"], start, end)
            baselines.append({"records": snapshot["records"], "manifest": snapshot["manifest"],
                              "valid": {name: snapshot_quality[name]["valid_days"] for name in valid},
                              "source": "curated_snapshot"})
        if baselines:
            # Prefer the validated baseline with strongest worst-parameter coverage,
            # then total coverage. Cached data win exact ties to retain user provenance.
            best = max(baselines, key=lambda item: (
                min(item["valid"].values()), sum(item["valid"].values()), item["source"] == "cached"))
            if any(valid[name] < baseline["valid"][name] for baseline in baselines for name in valid):
                retained_manifest = dict(best["manifest"])
                retained_manifest.update({
                    "refresh_error_type": "DegradedRefreshRejected",
                    "refresh_error": "The refresh was less complete than a validated baseline; the more complete baseline was retained.",
                    "refresh_fallback_source": best["source"],
                })
                retained_status = ("refresh_degraded_snapshot_retained" if best["source"] == "curated_snapshot"
                                   else "refresh_degraded_cached_retained")
                return {"records": best["records"], "manifest": retained_manifest,
                        "cache_status": retained_status}
        manifest = {"dataset_id": f"nasa_power_daily_{location.district_id}_{key[:12]}", "provider": "NASA POWER",
                    "source_url": NASA_ENDPOINT, "request_parameters": fetched["request_parameters"],
                    "request_url": fetched["request_url"], "http_status": fetched["http_status"],
                    "retrieved_at": fetched["retrieved_at"], "requested_coordinates": [location.longitude, location.latitude],
                    "returned_coordinates": validation["returned_coordinates"], "date_start": start, "date_end": end,
                    "time_standard": "LST", "units": validation["units"], "validation_summary": validation,
                    "provenance_classification": "genuine_nasa_power_provider_response", "raw_payload_sha256": fetched["raw_sha256"],
                    "request_latency_seconds": fetched.get("latency_seconds"), "provider_metadata": validation["provider_header"],
                    "completeness": validation["completeness"], "parameter_valid_days": valid,
                    "received_provider_date_count": validation["received_date_count"],
                    "requested_coordinates": {"latitude":location.latitude,"longitude":location.longitude},
                    "request_parameters_identity": request_parameters(location.latitude,location.longitude,start,end)}
        save_cache(cache_dir, key, records, manifest, raw_payload=fetched["payload"])
        manifest.update({"request_latency_seconds": fetched.get("latency_seconds"), "raw_payload_sha256": fetched["raw_sha256"]})
        return {"records": records, "manifest": manifest, "cache_status": "freshly_retrieved"}
    except Exception as exc:
        if isinstance(exc, PermissionError):
            return {"records": [], "manifest": {"error_type":"PermissionError"}, "cache_status":"consent_required"}
        try:
            records, manifest = load_cache(cache_dir, key)
            _validate_historical_identity(manifest, location, start, end)
            if "Degraded refresh rejected" in str(exc):
                manifest["refresh_error_type"] = "DegradedRefreshRejected"
                manifest["refresh_error"] = str(exc)
                return {"records": records, "manifest": manifest, "cache_status": "refresh_degraded_cached_retained"}
            manifest["refresh_error_type"] = type(exc).__name__
            return {"records": records, "manifest": manifest, "cache_status": "refresh_failed_cached_retained"}
        except (FileNotFoundError, ValueError, OSError, json.JSONDecodeError):
            snapshot = load_curated_snapshot(location, start=start, end=end)
            if snapshot is not None:
                snapshot["cache_status"] = "provider_failed_snapshot_fallback"
                snapshot["manifest"]["fallback_error_type"] = type(exc).__name__
                return snapshot
            return {"records": [], "manifest": {"error_type": type(exc).__name__}, "cache_status": "data_unavailable"}


def get_quality_report(dataset: dict[str, Any]) -> dict[str, Any]:
    return quality_report(dataset.get("records", []), dataset.get("manifest", {}).get("date_start", "2006-01-01"),
                          dataset.get("manifest", {}).get("date_end", "2025-12-31"))


def get_annual_summary(dataset: dict[str, Any]) -> list[dict[str, Any]]:
    return annual_summary(dataset.get("records", []))


def get_monthly_climatology(dataset: dict[str, Any]) -> list[dict[str, Any]]:
    return monthly_climatology(dataset.get("records", []))


def get_seasonal_summary(dataset: dict[str, Any], window: SeasonWindow) -> dict[str, Any]:
    return seasonal_summary(dataset.get("records", []), window)


def get_forecast(location: ClimateLocation, *, cache_dir: str | Path | None = None, offline: bool = False,
                 refresh: bool = False, provider: Any = fetch_forecast, freshness_hours: int | None = None,
                 consent: bool = False, consent_location: str | None = None, request_audit: list[str] | None = None) -> dict[str, Any]:
    freshness_hours = config.CLIMATE_FORECAST_FRESHNESS_HOURS if freshness_hours is None else freshness_hours
    cache_dir = Path(cache_dir) if cache_dir else Path(os.environ.get("KISAN_CLIMATE_CACHE_DIR",config.DATA_DIR / "cache/climate"))
    key = cache_key("Open-Meteo", "forecast", location.latitude, location.longitude, "daily_v1", "today", "7d", "Asia/Karachi", 1)
    path = cache_dir / f"forecast_{key}.json"
    cached = None
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            digest = payload.pop("cache_integrity_sha256", None)
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
            if not digest or sha256(canonical).hexdigest() != digest:
                raise ValueError("Forecast cache checksum validation failed.")
            if not isinstance(payload.get("records"), list):
                raise ValueError("Forecast cache records are invalid.")
            if (payload.get("provider") != "Open-Meteo" or payload.get("timezone") != "Asia/Karachi" or
                abs(float(payload.get("latitude"))-location.latitude)>0.02 or
                abs(float(payload.get("longitude"))-location.longitude)>0.02 or len(payload["records"]) != 7):
                raise ValueError("Forecast cache identity does not match the requested location and horizon.")
            payload = assess_forecast_freshness(payload, freshness_hours=freshness_hours)
            cached = payload
            if not refresh or offline:
                return payload
        except (OSError, ValueError, KeyError, json.JSONDecodeError):
            pass
    if offline:
        if cached is not None:
            return cached
        return {"records": [], "cache_status": "forecast_unavailable_offline"}
    try:
        authorize_external_request(location, consent=consent, consent_location=consent_location)
        _record_provider_request("Open-Meteo",request_audit)
        payload = provider(location.latitude, location.longitude)
        payload["cache_status"] = "freshly_retrieved"
        path.parent.mkdir(parents=True, exist_ok=True)
        payload["cache_integrity_sha256"] = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
        from services.climate_cache import write_atomic
        write_atomic(path, json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())
        return payload
    except Exception as exc:
        if cached is not None:
            cached["cache_status"] = "refresh_failed_cached_stale"
            cached["refresh_error_type"] = type(exc).__name__
            return cached
        return {"records": [], "cache_status": "consent_required" if isinstance(exc,PermissionError) else "forecast_unavailable", "error_type": type(exc).__name__}


def assess_forecast_freshness(forecast: dict[str, Any], *, freshness_hours: float | None = None,
                              now: datetime | None = None) -> dict[str, Any]:
    """Pure, clock-injectable freshness/validity assessment; expired rows are never returned."""
    freshness_hours = config.CLIMATE_FORECAST_FRESHNESS_HOURS if freshness_hours is None else freshness_hours
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None: now = now.replace(tzinfo=timezone.utc)
    zone = forecast.get("timezone") or "Asia/Karachi"
    if zone != "Asia/Karachi":
        return {**forecast, "records": [], "freshness_status": "unavailable", "cache_status": "forecast_unavailable"}
    try: local_today = now.astimezone(ZoneInfo(zone)).date()
    except Exception: return {**forecast, "records": [], "freshness_status": "unavailable", "cache_status": "forecast_unavailable"}
    rows = forecast.get("records") or []
    try:
        retrieved = datetime.fromisoformat(str(forecast["retrieved_at"]).replace("Z", "+00:00"))
        if retrieved.tzinfo is None: retrieved = retrieved.replace(tzinfo=timezone.utc)
        dates = [date.fromisoformat(row["date"]) for row in rows]
    except (ValueError, KeyError, TypeError):
        return {**forecast, "records": [], "freshness_status": "unavailable", "cache_status": "forecast_unavailable"}
    validity=forecast.get("valid_dates")
    horizon_end=max(dates) if dates else None
    if validity is not None:
        try:
            bounds=[date.fromisoformat(value) for value in validity]
            if len(bounds)!=2 or bounds[0]>bounds[1] or (dates and (dates[0]<bounds[0] or dates[-1]>bounds[1])):
                raise ValueError("Forecast validity bounds do not match its records.")
            horizon_end=bounds[1]
        except (ValueError,TypeError):
            return {**forecast, "records": [], "freshness_status": "unavailable", "cache_status": "forecast_unavailable"}
    if horizon_end is not None and horizon_end < local_today:
        return {**forecast, "records": [], "freshness_status": "expired", "cache_status": "cached_expired"}
    if not dates:
        return {**forecast, "records": [], "freshness_status": "unavailable", "cache_status": "forecast_unavailable"}
    applicable = [row for row, day in zip(rows, dates) if day >= local_today]
    age = (now.astimezone(timezone.utc) - retrieved.astimezone(timezone.utc)).total_seconds() / 3600
    fresh = 0 <= age <= freshness_hours
    status = "fresh" if fresh else "stale"
    return {**forecast, "records": applicable, "freshness_status": status,
            "cache_status": "cached_fresh" if fresh else "cached_stale", "age_hours": max(0, age)}


def _validate_historical_identity(manifest: dict[str, Any], location: ClimateLocation, start: str, end: str) -> None:
    expected = request_parameters(location.latitude, location.longitude, start, end)
    params = manifest.get("request_parameters_identity") or manifest.get("request_parameters")
    coords = manifest.get("requested_coordinates")
    if isinstance(coords, list) and len(coords) == 2: coords = {"longitude":coords[0],"latitude":coords[1]}
    if not isinstance(coords, dict) or not params:
        raise ValueError("Historical cache identity metadata is missing.")
    if (manifest.get("provider") != "NASA POWER" or params != expected or
        abs(float(coords["latitude"])-location.latitude)>1e-6 or abs(float(coords["longitude"])-location.longitude)>1e-6 or
        manifest.get("date_start") != start or manifest.get("date_end") != end or
        (manifest.get("time_standard") or manifest.get("provider_metadata",{}).get("time_standard")) != "LST"):
        raise ValueError("Historical cache identity does not match the requested location and period.")
