"""M04-R1 privacy, freshness, degraded-refresh and request-isolation checks."""
from datetime import date, datetime, timedelta, timezone
from copy import deepcopy
import json

import pytest

from models.climate import ClimateLocation
from services.climate import (assess_forecast_freshness, get_forecast, get_historical_dataset,
                              historical_key, location_consent_key)
from services.climate_cache import save_cache
from services.climate_provider import request_parameters
from services.weather_forecast import parse_forecast


def custom_location(lat=31.1, lon=73.1):
    return ClimateLocation("sheikhupura",lat,lon,"custom_farm_coordinates","synthetic")


def complete_power(start="2024-01-01", *, missing=()):
    dates=[(date.fromisoformat(start)+timedelta(i)).strftime("%Y%m%d") for i in range(3)]
    params={name:{} for name in ("T2M","T2M_MAX","T2M_MIN","PRECTOTCORR")}
    for name, value in (("T2M",20),("T2M_MAX",25),("T2M_MIN",15),("PRECTOTCORR",1)):
        for key in dates:
            if key not in missing: params[name][key]=value
    return {"properties":{"parameter":params},"parameters":{"T2M":{"units":"C"},"T2M_MAX":{"units":"C"},"T2M_MIN":{"units":"C"},"PRECTOTCORR":{"units":"mm/day"}},
            "header":{"fill_value":-999,"time_standard":"LST"},"geometry":{"coordinates":[73.1,31.1,100]}}


def fetched(payload):
    return {"payload":payload,"request_parameters":request_parameters(31.1,73.1,"2024-01-01","2024-01-03"),
            "request_url":"https://fixture.invalid","http_status":200,"retrieved_at":"2026-12-15T00:00:00+00:00","raw_sha256":"abc"}


def test_custom_consent_guards_both_providers_and_is_location_scoped(tmp_path):
    loc=custom_location(); audit=[]; provider=lambda *_: pytest.fail("provider must not be called")
    no_consent=get_historical_dataset(loc,start="2024-01-01",end="2024-01-03",cache_dir=tmp_path,
                                     provider=provider,request_audit=audit)
    assert no_consent["cache_status"]=="consent_required" and audit==[]
    no_forecast=get_forecast(loc,cache_dir=tmp_path,provider=provider,request_audit=audit)
    assert no_forecast["cache_status"]=="consent_required" and audit==[]
    stale=location_consent_key(custom_location(lat=31.2))
    assert get_forecast(loc,cache_dir=tmp_path,provider=provider,consent=True,consent_location=stale)["cache_status"]=="consent_required"


def test_offline_custom_cache_access_and_forecast_do_not_call_providers(tmp_path):
    loc=custom_location(); start,end="2024-01-01","2024-01-03"; key=historical_key(loc,start,end)
    manifest={"provider":"NASA POWER","date_start":start,"date_end":end,"time_standard":"LST",
              "requested_coordinates":{"latitude":loc.latitude,"longitude":loc.longitude},
              "request_parameters_identity":request_parameters(loc.latitude,loc.longitude,start,end)}
    records=[{"date":(date.fromisoformat(start)+timedelta(i)).isoformat(),"temperature_mean_c":20} for i in range(3)]
    save_cache(tmp_path,key,records,manifest)
    audit=[]; fail=lambda *_: pytest.fail("offline must not call provider")
    assert get_historical_dataset(loc,offline=True,start=start,end=end,cache_dir=tmp_path,provider=fail,request_audit=audit)["cache_status"]=="cached_historical_data"
    assert get_forecast(loc,offline=True,cache_dir=tmp_path,provider=fail,request_audit=audit)["records"]==[]
    assert audit==[]


@pytest.mark.parametrize("payload", [
    {"properties":{"parameter":{}},"parameters":{},"header":{}},
    {"properties":{"parameter":{"T2M":{"20240101":-999},"T2M_MAX":{"20240101":-999},"T2M_MIN":{"20240101":-999},"PRECTOTCORR":{"20240101":-999}}},
     "parameters":{"T2M":{"units":"C"},"T2M_MAX":{"units":"C"},"T2M_MIN":{"units":"C"},"PRECTOTCORR":{"units":"mm/day"}},"header":{"fill_value":-999}},
])
def test_empty_or_unusable_http_200_data_is_rejected(payload,tmp_path):
    out=get_historical_dataset(custom_location(),start="2024-01-01",end="2024-01-03",cache_dir=tmp_path,
                               provider=lambda *_:fetched(payload),consent=True,
                               consent_location=location_consent_key(custom_location()))
    assert out["records"]==[]
    assert not list(tmp_path.glob("*.json"))


def test_degraded_refresh_preserves_complete_cache_and_valid_refresh_replaces_it(tmp_path):
    loc=custom_location(); start,end="2024-01-01","2024-01-03"; key=historical_key(loc,start,end)
    old=complete_power(); old_records=[{"date":(date.fromisoformat(start)+timedelta(i)).isoformat(),
      "temperature_mean_c":20,"temperature_max_c":25,"temperature_min_c":15,"precipitation_mm":1,"quality_flags":[]} for i in range(3)]
    identity={"provider":"NASA POWER","date_start":start,"date_end":end,"time_standard":"LST",
              "requested_coordinates":{"latitude":loc.latitude,"longitude":loc.longitude},
              "request_parameters_identity":request_parameters(loc.latitude,loc.longitude,start,end)}
    save_cache(tmp_path,key,old_records,identity)
    auth={"consent":True,"consent_location":location_consent_key(loc)}
    degraded=get_historical_dataset(loc,start=start,end=end,refresh=True,cache_dir=tmp_path,
                                    provider=lambda *_:fetched(complete_power(missing=("20240102",))),**auth)
    assert degraded["cache_status"]=="refresh_degraded_cached_retained"
    assert degraded["records"]==old_records
    refreshed=get_historical_dataset(loc,start=start,end=end,refresh=True,cache_dir=tmp_path,
                                     provider=lambda *_:fetched(old),**auth)
    assert refreshed["cache_status"]=="freshly_retrieved"
    assert refreshed["manifest"]["completeness"]=="complete"


def test_degraded_refresh_without_runtime_cache_retains_complete_curated_district_snapshot(tmp_path):
    from services.climate import resolve_climate_location

    loc = resolve_climate_location("sheikhupura")
    assert not list(tmp_path.iterdir())

    def three_day_response(latitude, longitude, start, end):
        payload = complete_power(start=start)
        payload["geometry"]["coordinates"] = [longitude, latitude, 100]
        return {"payload": payload, "request_parameters": request_parameters(latitude, longitude, start, end),
                "request_url": "https://fixture.invalid", "http_status": 200,
                "retrieved_at": "2026-12-15T00:00:00+00:00", "raw_sha256": "d" * 64}

    result = get_historical_dataset(loc, refresh=True, cache_dir=tmp_path, provider=three_day_response)
    assert result["cache_status"] == "refresh_degraded_snapshot_retained"
    assert result["manifest"]["refresh_error_type"] == "DegradedRefreshRejected"
    assert result["manifest"]["refresh_fallback_source"] == "curated_snapshot"
    assert len(result["records"]) == 7305
    assert not list(tmp_path.glob("*.json"))


def test_degraded_custom_coordinate_refresh_retains_matching_cache_without_district_substitution(tmp_path):
    loc = custom_location()
    start, end = "2024-01-01", "2024-01-03"
    key = historical_key(loc, start, end)
    original = [{"date": (date.fromisoformat(start) + timedelta(i)).isoformat(), "temperature_mean_c": 20,
                 "temperature_max_c": 25, "temperature_min_c": 15, "precipitation_mm": 1,
                 "quality_flags": []} for i in range(3)]
    identity = {"provider": "NASA POWER", "date_start": start, "date_end": end, "time_standard": "LST",
                "requested_coordinates": {"latitude": loc.latitude, "longitude": loc.longitude},
                "request_parameters_identity": request_parameters(loc.latitude, loc.longitude, start, end)}
    save_cache(tmp_path, key, original, identity)
    auth = {"consent": True, "consent_location": location_consent_key(loc)}
    result = get_historical_dataset(loc, start=start, end=end, refresh=True, cache_dir=tmp_path,
                                   provider=lambda *_: fetched(complete_power(missing=("20240102",))), **auth)
    assert result["cache_status"] == "refresh_degraded_cached_retained"
    assert result["records"] == original
    assert result["manifest"]["refresh_fallback_source"] == "cached"


def test_custom_coordinate_without_cache_is_never_replaced_by_district_snapshot(tmp_path):
    loc = custom_location()
    result = get_historical_dataset(loc, start="2024-01-01", end="2024-01-03", refresh=True,
                                   cache_dir=tmp_path, provider=lambda *_: fetched(complete_power()),
                                   consent=True, consent_location=location_consent_key(loc))
    assert result["cache_status"] == "freshly_retrieved"
    assert len(result["records"]) == 3
    assert result["manifest"]["requested_coordinates"] == {"latitude": loc.latitude, "longitude": loc.longitude}


def test_mismatched_cache_identity_is_rejected_and_curated_snapshot_is_fallback(tmp_path):
    from services.climate import resolve_climate_location
    loc=resolve_climate_location("sheikhupura"); key=historical_key(loc)
    identity={"provider":"NASA POWER","date_start":"2006-01-01","date_end":"2025-12-31","time_standard":"LST",
        "requested_coordinates":{"latitude":loc.latitude+0.1,"longitude":loc.longitude},
        "request_parameters_identity":request_parameters(loc.latitude,loc.longitude)}
    save_cache(tmp_path,key,[{"date":"2006-01-01","temperature_mean_c":1}],identity)
    result=get_historical_dataset(loc,refresh=True,cache_dir=tmp_path,provider=lambda *_: (_ for _ in ()).throw(OSError("offline")))
    assert result["cache_status"]=="provider_failed_snapshot_fallback"
    assert len(result["records"])==7305


def test_corrupted_embedded_cache_manifest_is_rejected(tmp_path):
    from services.climate_cache import load_cache
    key="c"*64
    save_cache(tmp_path,key,[{"date":"2024-01-01"}],{"provider":"NASA POWER"})
    path=tmp_path/f"{key}.json"; bundle=json.loads(path.read_text()); bundle["manifest"]["provider"]="spoofed"
    path.write_text(json.dumps(bundle))
    with pytest.raises(ValueError,match="manifest integrity"):
        load_cache(tmp_path,key)


def forecast_record(now, retrieved, dates):
    return {"retrieved_at":retrieved,"timezone":"Asia/Karachi","records":[{"date":d} for d in dates]}


def test_forecast_fresh_to_stale_to_expired_and_pakistan_midnight_boundary():
    start=date(2026,12,15); rows=[(start+timedelta(i)).isoformat() for i in range(7)]
    forecast=forecast_record(None,"2026-12-15T10:00:00+00:00",rows)
    fresh=assess_forecast_freshness(forecast,now=datetime(2026,12,15,11,tzinfo=timezone.utc),freshness_hours=3)
    assert fresh["freshness_status"]=="fresh"
    stale=assess_forecast_freshness(forecast,now=datetime(2026,12,15,14,tzinfo=timezone.utc),freshness_hours=3)
    assert stale["freshness_status"]=="stale"
    boundary=assess_forecast_freshness(forecast,now=datetime(2026,12,15,19,30,tzinfo=timezone.utc),freshness_hours=3)
    assert boundary["records"][0]["date"]=="2026-12-16"
    expired=assess_forecast_freshness(forecast,now=datetime(2026,12,22,12,tzinfo=timezone.utc),freshness_hours=3)
    assert expired["freshness_status"]=="expired" and expired["records"]==[]


@pytest.fixture
def synthetic_forecast():
    return {"latitude":31.5,"longitude":73.5,"timezone":"Asia/Karachi",
            "daily_units":{"time":"iso8601","temperature_2m_max":"°C","temperature_2m_min":"°C","precipitation_sum":"mm","precipitation_probability_max":"%","weather_code":"wmo code"},
            "daily":{"time":[f"2026-12-{d:02d}" for d in range(15,22)],"temperature_2m_max":[22]*7,"temperature_2m_min":[10]*7,
                     "precipitation_sum":[0]*7,"precipitation_probability_max":[0]*7,"weather_code":[0]*7}}


def test_forecast_units_horizon_and_individual_temperature_values_are_strict(synthetic_forecast):
    base=deepcopy(synthetic_forecast)
    del base["daily_units"]["temperature_2m_max"]
    with pytest.raises(ValueError): parse_forecast(base,requested_start_date=date(2026,12,15))
    base=deepcopy(synthetic_forecast); base["daily"]["temperature_2m_max"][0]=float("nan")
    with pytest.raises(ValueError): parse_forecast(base,requested_start_date=date(2026,12,15))
    base=deepcopy(synthetic_forecast)
    with pytest.raises(ValueError): parse_forecast(base,requested_start_date=date(2026,12,16))

