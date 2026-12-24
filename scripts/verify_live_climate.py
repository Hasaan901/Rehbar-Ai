"""Validate genuine NASA snapshots and retrieve one live Open-Meteo forecast."""
from __future__ import annotations
import argparse
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from services.climate import load_curated_snapshot,resolve_climate_location
from services.weather_forecast import DAILY_VARIABLES,OPEN_METEO_ENDPOINT,parse_forecast
import requests

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--evidence-dir",type=Path)
    args=parser.parse_args()
    out=args.evidence_dir or Path(os.environ.get("KISAN_REVIEW_EVIDENCE_DIR",ROOT/"docs/evidence/M04/live"))
    out.mkdir(parents=True,exist_ok=True)
    locations={}; failures=[]
    for district_id in ("sheikhupura","faisalabad","bahawalpur"):
        location=resolve_climate_location(district_id)
        dataset=load_curated_snapshot(location)
        if not dataset:
            failures.append(f"{district_id}: missing/invalid genuine snapshot")
            continue
        manifest=dataset["manifest"]; quality=manifest["quality_summary"]["quality"]
        locations[district_id]={"dataset_id":manifest["dataset_id"],"http_status":manifest["http_status"],
          "retrieved_at":manifest["retrieved_at"],"request_url":manifest["source_url"],"request_parameters":manifest["request_parameters"],
          "requested_coordinates":manifest["requested_coordinates"],"returned_coordinates":manifest["returned_coordinates"],
          "provider_metadata":manifest["provider_metadata"],"parameter_metadata":manifest["provider_parameter_metadata"],
          "first_date":dataset["records"][0]["date"],"last_date":dataset["records"][-1]["date"],
          "daily_record_count":len(dataset["records"]),"complete_variable_days":quality["dates_with_all_required_variables_valid"],
          "raw_sha256":manifest["raw_sha256"],"normalized_sha256":manifest["normalized_sha256"],"verification":"PASS"}
        if manifest["http_status"]!=200 or len(dataset["records"])!=7305 or quality["dates_with_all_required_variables_valid"]!=7305:
            failures.append(f"{district_id}: snapshot failed actual status, expected date count or valid-day verification")
    forecast_result={"provider":"Open-Meteo","endpoint":OPEN_METEO_ENDPOINT,"verification":"NOT TESTED"}
    lat,lon=locations.get("sheikhupura",{}).get("requested_coordinates",{}).get("latitude"),locations.get("sheikhupura",{}).get("requested_coordinates",{}).get("longitude")
    if lat is not None:
        params={"latitude":lat,"longitude":lon,"daily":DAILY_VARIABLES,"timezone":"Asia/Karachi",
          "temperature_unit":"celsius","precipitation_unit":"mm","forecast_days":7}
        started=time.perf_counter()
        try:
            response=requests.get(OPEN_METEO_ENDPOINT,params=params,timeout=(8,30)); response.raise_for_status()
            raw=response.json(); retrieved=datetime.now(timezone.utc).isoformat(); parsed=parse_forecast(raw,retrieved)
            response_path=out/"open_meteo_response.json"; response_path.write_bytes(response.content)
            forecast_result={"provider":"Open-Meteo","http_status":response.status_code,"request_url":response.url,
              "request_parameters":params,"retrieved_at":retrieved,"provider_latency_seconds":response.elapsed.total_seconds(),
              "request_latency_seconds":round(time.perf_counter()-started,4),"timezone":parsed["timezone"],
              "valid_dates":parsed["valid_dates"],"units":parsed["units"],"record_count":len(parsed["records"]),
              "raw_response_file":response_path.name,"raw_response_sha256":sha256(response.content).hexdigest(),
              "first_record":parsed["records"][0],"verification":"PASS"}
        except Exception as exc:
            failures.append(f"Open-Meteo genuine request failed: {type(exc).__name__}")
            forecast_result["verification"]="FAIL"; forecast_result["error_type"]=type(exc).__name__
    else: failures.append("Open-Meteo check skipped because no district snapshot verified")
    report={"checked_at":datetime.now(timezone.utc).isoformat(),"nasa_power":{"endpoint":"https://power.larc.nasa.gov/api/temporal/daily/point",
      "period":{"start":"2006-01-01","end":"2025-12-31","expected_days":7305},"districts":locations,
      "verification":"PASS" if len(locations)==3 else "FAIL"},"open_meteo":forecast_result,
      "failures":failures,"status":"PASS" if not failures else "FAIL"}
    (out/"genuine_provider_verification.json").write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
    return 0 if not failures else 1
if __name__=="__main__":raise SystemExit(main())
