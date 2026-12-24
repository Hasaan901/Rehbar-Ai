"""Synthetic provider payloads test parsing; genuine snapshots are separate evidence."""
from copy import deepcopy
from datetime import date

import pytest

from services.climate_provider import (ClimateProviderError, expected_dates, normalize_power,
                                       request_parameters)


@pytest.fixture
def synthetic_power_payload():
    return {"type":"Feature","geometry":{"type":"Point","coordinates":[73.0,31.0,200]},
            "properties":{"parameter":{"T2M":{"20240228":20,"20240229":21,"20240301":22},
               "T2M_MAX":{"20240228":25,"20240229":26,"20240301":27},
               "T2M_MIN":{"20240228":15,"20240229":16,"20240301":17},
               "PRECTOTCORR":{"20240228":0,"20240229":-999,"20240301":1.25}}},
            "parameters":{"T2M":{"units":"C"},"T2M_MAX":{"units":"C"},"T2M_MIN":{"units":"C"},"PRECTOTCORR":{"units":"mm/day"}},
            "header":{"fill_value":-999,"time_standard":"LST","start":"20240228","end":"20240301"},"messages":[]}


def test_request_parameters_are_explicit_and_date_index_has_7305_days():
    params=request_parameters(31.5,73.5)
    assert params == {"parameters":"T2M,T2M_MAX,T2M_MIN,PRECTOTCORR","community":"AG","latitude":"31.5","longitude":"73.5","start":"20060101","end":"20251231","format":"JSON","time-standard":"LST"}
    days=expected_dates("2006-01-01","2025-12-31")
    assert len(days)==7305 and date(2024,2,29) in days


def test_normalization_keeps_zero_and_flags_fill_without_imputation(synthetic_power_payload):
    records,report=normalize_power(synthetic_power_payload,"2024-02-28","2024-03-01")
    assert len(records)==3
    assert records[0]["precipitation_mm"]==0
    assert records[1]["precipitation_mm"] is None
    assert "precipitation_mm:missing_or_fill" in records[1]["quality_flags"]
    assert report["quality"]["PRECTOTCORR"]["valid_days"]==2
    assert report["time_standard"]=="LST"


def test_missing_date_in_parameter_arrays_becomes_missing_not_zero(synthetic_power_payload):
    del synthetic_power_payload["properties"]["parameter"]["T2M_MAX"]["20240229"]
    records,_=normalize_power(synthetic_power_payload,"2024-02-28","2024-03-01")
    assert records[1]["temperature_max_c"] is None
    assert records[1]["precipitation_mm"] is None


def test_bad_unit_rejected(synthetic_power_payload):
    synthetic_power_payload["parameters"]["T2M"]["units"]="K"
    with pytest.raises(ClimateProviderError):
        normalize_power(synthetic_power_payload,"2024-02-28","2024-03-01")


def test_negative_precip_and_temperature_relationship_flagged(synthetic_power_payload):
    synthetic_power_payload["properties"]["parameter"]["PRECTOTCORR"]["20240228"]=-2
    synthetic_power_payload["properties"]["parameter"]["T2M"]["20240229"]=30
    records,_=normalize_power(synthetic_power_payload,"2024-02-28","2024-03-01")
    assert records[0]["precipitation_mm"] is None
    assert "precipitation_mm:negative_invalid" in records[0]["quality_flags"]
    assert all(records[1][f] is None for f in ("temperature_mean_c","temperature_max_c","temperature_min_c"))


def test_invalid_coordinates_and_dates_rejected():
    with pytest.raises(ValueError): request_parameters(91,0)
    with pytest.raises(ValueError): expected_dates("2025-01-02","2025-01-01")


def test_provider_bounded_retry_then_success_and_permanent_error(monkeypatch):
    from services import climate_provider as provider
    monkeypatch.setattr(provider.time,"sleep",lambda _delay:None)
    class Reply:
        def __init__(self,status): self.status_code=status; self.headers={}; self.url="https://example.test"; self.content=b"{}"; self.elapsed=None
        def raise_for_status(self):
            if self.status_code>=400:
                import requests
                raise requests.HTTPError(response=self)
        def json(self): return {"properties":{}}
    class Session:
        def __init__(self,statuses): self.statuses=iter(statuses); self.calls=0
        def get(self,*_args,**_kwargs): self.calls+=1; return Reply(next(self.statuses))
    retry=Session([503,200])
    assert provider.fetch_power(31,73,session=retry,retries=2)["http_status"]==200
    assert retry.calls==2
    invalid=Session([400,200])
    with pytest.raises(ClimateProviderError): provider.fetch_power(31,73,session=invalid,retries=3)
    assert invalid.calls==1


def test_invalid_json_response_is_rejected():
    from services import climate_provider as provider
    class Reply:
        status_code=200; headers={}; url="https://example.test"; content=b"not json"; elapsed=None
        def raise_for_status(self): pass
        def json(self): raise ValueError("bad JSON")
    class Session:
        def get(self,*_args,**_kwargs): return Reply()
    with pytest.raises(ClimateProviderError): provider.fetch_power(31,73,session=Session(),retries=0)
