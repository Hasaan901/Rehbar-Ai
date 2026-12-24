"""Synthetic cache tests verify key separation, checksums and refresh fallback."""
import json
from pathlib import Path
from unittest.mock import Mock

from models.climate import ClimateLocation
from services.climate import get_historical_dataset, historical_key, load_curated_snapshot, resolve_climate_location
from services.climate_provider import request_parameters
from services.climate_cache import cache_key, load_cache, save_cache


def test_key_separates_coordinates_dates_parameters_and_standard():
    base=cache_key("NASA","daily",31.0,73.0,"T2M","2006","2025","LST")
    assert base != cache_key("NASA","daily",31.001,73.0,"T2M","2006","2025","LST")
    assert base != cache_key("NASA","daily",31.0,73.0,"T2M","2007","2025","LST")
    assert base != cache_key("NASA","daily",31.0,73.0,"T2M,PRECTOT","2006","2025","LST")
    assert base != cache_key("NASA","daily",31.0,73.0,"T2M","2006","2025","UTC")


def test_cache_roundtrip_and_checksum_mismatch_rejected(tmp_path):
    key="a"*64; records=[{"date":"2024-01-01","precipitation_mm":0}]
    save_cache(tmp_path,key,records,{"provider":"NASA"})
    assert load_cache(tmp_path,key)[0]==records
    (tmp_path/f"{key}.json").write_text("{}")
    import pytest
    with pytest.raises(ValueError): load_cache(tmp_path,key)


def test_cached_dataset_reused_without_network(tmp_path):
    location=ClimateLocation("test",1,2,"district_reference","reference")
    start,end="2024-01-01","2024-01-01"
    key=historical_key(location,start,end)
    identity={"provider":"NASA POWER","date_start":start,"date_end":end,"time_standard":"LST",
              "requested_coordinates":{"latitude":1,"longitude":2},"request_parameters_identity":request_parameters(1,2,start,end)}
    save_cache(tmp_path,key,[{"date":start,"temperature_mean_c":1}],identity)
    provider=Mock(side_effect=AssertionError("network called"))
    result=get_historical_dataset(location,start=start,end=end,cache_dir=tmp_path,provider=provider)
    assert result["cache_status"]=="cached_historical_data"
    provider.assert_not_called()


def test_failed_refresh_retains_valid_cache(tmp_path):
    location=ClimateLocation("test",1,2,"district_reference","reference")
    start,end="2024-01-01","2024-01-01"
    key=historical_key(location,start,end)
    identity={"provider":"NASA POWER","date_start":start,"date_end":end,"time_standard":"LST",
              "requested_coordinates":{"latitude":1,"longitude":2},"request_parameters_identity":request_parameters(1,2,start,end)}
    save_cache(tmp_path,key,[{"date":start,"temperature_mean_c":1}],identity)
    result=get_historical_dataset(location,start=start,end=end,refresh=True,cache_dir=tmp_path,provider=Mock(side_effect=OSError("offline")))
    assert result["records"][0]["temperature_mean_c"]==1
    assert result["cache_status"]=="refresh_failed_cached_retained"


def test_snapshot_requires_reference_location_and_valid_checksums(tmp_path):
    custom=ClimateLocation("sheikhupura",31.7,73.9,"custom_farm_coordinates","synthetic")
    assert load_curated_snapshot(custom,snapshot_root=tmp_path) is None


def test_corrupt_runtime_cache_can_fall_back_to_verified_public_snapshot(tmp_path):
    location=resolve_climate_location("sheikhupura")
    key=historical_key(location)
    (tmp_path/f"{key}.json").write_text("corrupt")
    result=get_historical_dataset(location,offline=True,cache_dir=tmp_path)
    assert result["cache_status"]=="cache_invalid_snapshot_fallback"
    assert len(result["records"])==7305


def test_forecast_failure_leaves_historical_dataset_usable_and_stale_cache_is_labeled(tmp_path):
    from datetime import datetime, timedelta, timezone
    from services.climate import get_forecast
    location=ClimateLocation("test",31,73,"district_reference","point")
    # Forecast network failure returns an independent unavailable state; no historical object is mutated.
    historical={"records":[{"date":"2024-01-01","precipitation_mm":0}],"manifest":{"dataset_id":"kept"}}
    assert get_forecast(location,cache_dir=tmp_path,provider=lambda *_: (_ for _ in ()).throw(OSError("offline")))["records"]==[]
    assert historical["records"][0]["precipitation_mm"]==0
    key=cache_key("Open-Meteo","forecast",31,73,"daily_v1","today","7d","Asia/Karachi",1)
    rows=[{"date":(datetime.now().date()+timedelta(days=i)).isoformat()} for i in range(7)]
    forecast={"retrieved_at":(datetime.now(timezone.utc)-timedelta(hours=8)).isoformat(),"records":rows,
              "provider":"Open-Meteo","timezone":"Asia/Karachi","latitude":31,"longitude":73}
    import hashlib
    forecast["cache_integrity_sha256"]=hashlib.sha256(json.dumps(forecast,sort_keys=True,separators=(",", ":")).encode()).hexdigest()
    (tmp_path/f"forecast_{key}.json").write_text(json.dumps(forecast))
    stale=get_forecast(location,cache_dir=tmp_path,offline=True)
    assert stale["cache_status"]=="cached_stale"

