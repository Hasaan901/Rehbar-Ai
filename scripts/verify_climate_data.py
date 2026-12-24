"""Independent arithmetic and performance checks over genuine district snapshots."""
from __future__ import annotations
from datetime import date, timedelta
import argparse
import json
from pathlib import Path
import resource
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from services.climate_analytics import annual_summary,monthly_climatology,season_dates,seasonal_summary
from services.climate_export import research_output
from services.climate import load_curated_snapshot,resolve_climate_location
from services.climate_provider import normalize_power
from models.climate import SeasonWindow


def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--evidence-dir",type=Path)
    args=parser.parse_args()
    evidence=ROOT/"docs/evidence/M04"; research=ROOT/"research/evidence/M04"
    evidence.mkdir(parents=True,exist_ok=True); research.mkdir(parents=True,exist_ok=True)
    current=args.evidence_dir
    if current: current.mkdir(parents=True,exist_ok=True)
    all_results=[]; perf=[]
    for district in ("sheikhupura","faisalabad","bahawalpur"):
        loc=resolve_climate_location(district)
        t=time.perf_counter(); dataset=load_curated_snapshot(loc); load_s=round(time.perf_counter()-t,4)
        assert dataset
        records=dataset["records"]; manifest=dataset["manifest"]
        # Re-parse the genuine raw provider payload and time normalization.
        raw=json.loads((ROOT/"data/climate/snapshots"/district/manifest["raw_response_file"]).read_text())
        t=time.perf_counter(); normalized,quality=normalize_power(raw,"2006-01-01","2025-12-31"); norm_s=round(time.perf_counter()-t,4)
        t=time.perf_counter(); annual=annual_summary(records); monthly=monthly_climatology(records); rabi=seasonal_summary(records,SeasonWindow("rabi",11,1,4,30,"prototype_assumption","descriptive")); kharif=seasonal_summary(records,SeasonWindow("kharif",5,1,10,31,"prototype_assumption","descriptive")); analysis_s=round(time.perf_counter()-t,4)
        # Independent handwritten sums/counts over normalized source rows.
        by_date={r["date"]:r for r in records}
        year=2024; ydays=[date(year,1,1)+timedelta(i) for i in range((date(year+1,1,1)-date(year,1,1)).days)]
        yvalues=[by_date[d.isoformat()] for d in ydays]
        y_precip=sum(float(row["precipitation_mm"]) for row in yvalues if row["precipitation_mm"] is not None)
        valid_rain=sum(row["precipitation_mm"] is not None for row in yvalues)
        valid_t=[float(row["temperature_mean_c"]) for row in yvalues if row["temperature_mean_c"] is not None]
        y_mean=sum(valid_t)/len(valid_t) if valid_t else None
        month_dates=[d for d in ydays if d.month==1]
        jan_rain=sum(float(by_date[d.isoformat()]["precipitation_mm"]) for d in month_dates if by_date[d.isoformat()]["precipitation_mm"] is not None)
        rabi_dates=season_dates(2006,SeasonWindow("rabi",11,1,4,30,"prototype_assumption","descriptive"))
        rabi_rows=[by_date[d.isoformat()] for d in rabi_dates]
        rabi_rain=sum(float(row["precipitation_mm"]) for row in rabi_rows if row["precipitation_mm"] is not None)
        ann=next(row for row in annual if row["year"]==2024)
        month_jan=next(row for row in monthly if row["month"]==1)
        season=next(row for row in rabi["seasons"] if row["season_start_year"]==2006)
        assert abs(ann["observed_precipitation_mm"]-y_precip)<1e-7
        assert abs(ann["temperature_mean_c_mean"]-y_mean)<0.00005
        jan_year_totals=[]
        for yy in range(2006,2026):
            month_days=[date(yy,1,1)+timedelta(i) for i in range(31)]
            vals=[by_date[d.isoformat()]["precipitation_mm"] for d in month_days]
            if all(v is not None for v in vals): jan_year_totals.append(sum(vals))
        jan_avg=sum(jan_year_totals)/len(jan_year_totals)
        assert abs(month_jan["average_complete_month_precipitation_mm"]-jan_avg)<0.00005
        assert abs(season["precipitation_total_mm"]-rabi_rain)<1e-7
        assert valid_rain==366 and season["expected_days"]==181
        out=research_output(dataset)
        out_path=research/ f"{manifest['dataset_id']}_structured.json"
        out_path.write_text(json.dumps(out,indent=2,allow_nan=False),encoding="utf-8")
        all_results.append({"district_id":district,"dataset_id":manifest["dataset_id"],"year":2024,
          "expected_days":len(ydays),"valid_precipitation_days":valid_rain,"independent_annual_precipitation_mm":y_precip,
          "service_annual_precipitation_mm":ann["observed_precipitation_mm"],"independent_mean_daily_temperature_c":y_mean,
          "service_mean_daily_temperature_c":ann["temperature_mean_c_mean"],"january_2024_precipitation_mm":jan_rain,
          "january_climatology_complete_month_year_count":month_jan["complete_month_year_count"],"january_climatology_average_complete_month_precipitation_mm":jan_avg,
          "rabi_2006_2007_expected_days":len(rabi_dates),"rabi_2006_2007_valid_days":len(rabi_rows),"rabi_2006_2007_precipitation_mm":rabi_rain,
          "rabi_complete_seasons":rabi["valid_season_count"],"kharif_complete_seasons":kharif["valid_season_count"]})
        perf.append({"district_id":district,"snapshot_load_seconds":load_s,"normalization_seconds":norm_s,"analytics_seconds":analysis_s,
                     "snapshot_bytes":sum(p.stat().st_size for p in (ROOT/"data/climate/snapshots"/district).iterdir() if p.is_file()),
                     "process_max_rss_platform_units":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    for directory in (evidence,research,current):
        if directory:
            (directory/"numerical_cross_check.json").write_text(json.dumps(all_results,indent=2),encoding="utf-8")
            (directory/"performance_measurements.json").write_text(json.dumps(perf,indent=2),encoding="utf-8")
    print(json.dumps({"districts":len(all_results),"checks":"PASS","performance":perf},indent=2))

if __name__=="__main__": main()
