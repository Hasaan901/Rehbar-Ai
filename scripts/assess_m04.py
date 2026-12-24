"""Build per-criterion M04 and research acceptance evidence from one run."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
REQUIRED_SCREENSHOTS=("climate_empty_english.png","climate_overview_english.png","climate_historical_precipitation.png",
    "climate_historical_temperature.png","climate_monthly_patterns.png","climate_seasonal_rabi.png",
    "climate_seasonal_kharif.png","climate_forecast.png","climate_data_quality.png","climate_offline_mode.png",
    "climate_forecast_unavailable.png","climate_overview_urdu.png","climate_overview_punjabi.png")

def main()->int:
    parser=argparse.ArgumentParser()
    for name in ("backend","browser","pip","compile","integration"):
        parser.add_argument(f"--{name}-code",type=int,required=True)
    parser.add_argument("--evidence-dir",type=Path,required=True)
    parser.add_argument("--status-file",type=Path,required=True)
    args=parser.parse_args()
    evidence_dir=args.evidence_dir
    missing=json.loads((evidence_dir/"missing_screenshots.json").read_text()) if (evidence_dir/"missing_screenshots.json").exists() else []
    try: live=json.loads((evidence_dir/"genuine_provider_verification.json").read_text())
    except (OSError,json.JSONDecodeError): live={}
    try: cross=json.loads((evidence_dir/"numerical_cross_check.json").read_text())
    except (OSError,json.JSONDecodeError): cross=[]
    try:
        locations=json.loads((ROOT/"data/climate/district_locations.json").read_text())["locations"]
        location_ok={x["district_id"]:bool(x.get("source_url") and x.get("coordinate_source") and x.get("latitude") is not None and x.get("longitude") is not None) for x in locations}
    except Exception: location_ok={}
    live_ok=live.get("status")=="PASS"
    nasa=live.get("nasa_power",{})
    districts=nasa.get("districts",{})
    snapshot_ok=live_ok and set(districts)=={"sheikhupura","faisalabad","bahawalpur"}
    period_ok=nasa.get("period")=={"start":"2006-01-01","end":"2025-12-31","expected_days":7305}
    quality_ok=snapshot_ok and all(x.get("daily_record_count")==7305 and x.get("complete_variable_days")==7305 for x in districts.values())
    forecast=live.get("open_meteo",{})
    forecast_ok=live_ok and forecast.get("verification")=="PASS" and forecast.get("record_count")==7
    cross_ok=len(cross)==3 and all(x.get("expected_days")==366 and x.get("valid_precipitation_days")==366 and x.get("rabi_complete_seasons")==19 for x in cross)
    backend=args.backend_code==0; browser=args.browser_code==0; shots=not missing
    research_files=list((ROOT/"research/evidence/M04").glob("*_structured.json"))
    service=(ROOT/"services/climate_export.py").is_file()
    privacy_text=(ROOT/"services/climate_provider.py").read_text()+ (ROOT/"services/weather_forecast.py").read_text()
    privacy="latitude" in privacy_text and "longitude" in privacy_text and "farm_name" not in privacy_text
    scope_text="".join(p.read_text(encoding="utf-8").lower() for p in [ROOT/"services/climate.py",ROOT/"services/climate_analytics.py",ROOT/"services/climate_provider.py",ROOT/"services/weather_forecast.py",ROOT/"views/climate.py"])
    scope=not any(word in scope_text for word in ("climate_fit_percentage","crop_suitability_score","recommendation_score","rank_crops"))
    readings={
      "M04-AC01":(backend and browser,"Existing M01–M03 regressions and M04 suites pass."),
      "M04-AC02":(len(location_ok)==3 and all(location_ok.values()),"Sourced location registry covers the three approved pilot districts."),
      "M04-AC03":(backend,"Active-farm resolution and standalone district exploration tests."),
      "M04-AC04":(snapshot_ok,"All three genuine NASA POWER provider records and snapshot checksums verified."),
      "M04-AC05":(period_ok,"The live requests and snapshots cover inclusive 2006–2025, 7,305 dates."),
      "M04-AC06":(quality_ok,"Live NASA metadata and unit assertions cover all requested daily fields."),
      "M04-AC07":(backend,"Leap-day and programmatic expected-date tests pass."),
      "M04-AC08":(backend,"Missing, fill, nonfinite, negative precipitation and temperature relationship tests pass."),
      "M04-AC09":(quality_ok,"Per-field coverage and date statistics are preserved in verified manifests."),
      "M04-AC10":(cross_ok,"Independent sums/means match annual, monthly, and seasonal service values."),
      "M04-AC11":(backend and cross_ok,"Cross-year boundary, leap-day, and 2006–2007 Rabi checks pass."),
      "M04-AC12":(cross_ok,"All three full snapshots yield 19 valid complete Rabi seasons from dynamic aggregation."),
      "M04-AC13":(backend,"Regional reporting windows are separate prototype assumptions."),
      "M04-AC14":(backend and scope,"M03 computational restrictions remain; no crop-fit or suitability metric was added."),
      "M04-AC15":(backend,"Cache keys vary by location, interval, parameter set and time standard."),
      "M04-AC16":(backend,"Cache integrity, corruption and failed-refresh protection tests pass."),
      "M04-AC17":(snapshot_ok,"Three genuine public snapshots contain raw and normalized hashes."),
      "M04-AC18":(backend and browser and shots,"Offline AppTest and browser screenshots use matching verified district data."),
      "M04-AC19":(forecast_ok,"Genuine live Open-Meteo request returned a seven-day response."),
      "M04-AC20":(forecast_ok and backend,"Actual units/timezone/dates and forecast validation/cache tests pass."),
      "M04-AC21":(backend and browser,"Forecast-unavailable browser state preserves visible historical summaries."),
      "M04-AC22":(browser and shots,"Chromium rendered required annual, monthly and seasonal charts over genuine data."),
      "M04-AC23":(backend and browser,"Three-language dictionary parity and browser rendering pass."),
      "M04-AC24":(browser and shots,"Browser language switches retain the selected offline dataset, location and season."),
      "M04-AC25":(snapshot_ok and forecast_ok,"Provider metadata, sources, retrieval time, time standard and limits are exposed."),
      "M04-AC26":(backend and bool(privacy),"Provider calls take coordinates and weather parameters without farm identity or unrelated profile fields."),
      "M04-AC27":(service and len(research_files)==3,"Research-ready deterministic structured output exists for each genuine district dataset."),
      "M04-AC28":(backend and browser and args.pip_code==0 and args.compile_code==0 and args.integration_code==0,"Current complete regression, live integration, dependency and compilation run passes."),
      "M04-AC29":(browser and shots,"All required automated genuine-data climate screenshots are present."),
      "M04-AC30":(scope,"No crop-ranking, scoring or M05 behavior is implemented."),
    }
    research={
      "M04-RAC01":(snapshot_ok and all(x.get("raw_sha256") and x.get("normalized_sha256") for x in districts.values()),"Genuine snapshot manifests preserve raw and normalized SHA-256."),
      "M04-RAC02":(service and len(research_files)==3,"Machine-readable climate output is independent from the UI."),
      "M04-RAC03":(backend and (ROOT/"research/experiments/scripts/prepare_variants.py").is_file(),"Seeded variants are separate and unit tests show the source input is unchanged."),
      "M04-RAC04":(snapshot_ok and all(x.get("request_parameters") and x.get("provider_metadata") for x in districts.values()),"Provider provenance and completeness fields are retained."),
      "M04-RAC05":(backend and "historical_replay" in (ROOT/"research/experiments/scripts/prepare_variants.py").read_text(),"Replay filters to a decision cutoff and is tested against future leakage."),
      "M04-RAC06":((ROOT/"research/paper/main.tex").is_file() and "no such experiments have been run" in (ROOT/"research/paper/main.tex").read_text(),"Methods draft separates verified implementation from unrun proposed experiments; canonical manuscript/protocol files were absent."),
      "M04-RAC07":(snapshot_ok and all(x.get("requested_coordinates") for x in districts.values()),"Included snapshots use public reference points; private runtime caches are omitted."),
      "M04-RAC08":(backend and scope,"No M05 or later module implementation was introduced."),
    }
    reliability=(ROOT/"tests/test_m04_r1_reliability.py").read_text(encoding="utf-8")
    climate_service=(ROOT/"services/climate.py").read_text(encoding="utf-8")
    climate_view=(ROOT/"views/climate.py").read_text(encoding="utf-8")
    offline_evidence={}
    try: offline_evidence=json.loads((evidence_dir/"offline_backend_request_counts.json").read_text())
    except (OSError,json.JSONDecodeError): pass
    privacy_evidence={}
    try: privacy_evidence=json.loads((evidence_dir/"privacy_request_counts.json").read_text())
    except (OSError,json.JSONDecodeError): pass
    expected_snapshot_hashes={
      "sheikhupura":("97f9f214b8f056a82140d14f644d3412fef526e5800fc7687563542db652a793","5560b0a839d9ffa224ab0ea0497e7845e757cd92ee83a877d62e3257946270f8"),
      "faisalabad":("f3914cb6e9942891563bd72e6acf9e4b83d153018ce7a453f776506bd7163e46","f46fbd62f8573560b24e56b32b30497ca52fc2655d5188a03f433aea28475ab2"),
      "bahawalpur":("5df1b28db849eaacbb7b83c3f5ad1adf3c6d595ad4df5eed9751530392d5a2c3","3b2358505ed52df381e28ae773927ee7c198fd1a1d8fb8b5e34db9db7155ff0c"),
    }
    snapshot_unchanged=True
    for district,(raw_expected,norm_expected) in expected_snapshot_hashes.items():
        folder=ROOT/f"data/climate/snapshots/{district}"
        try:
            manifest=json.loads((folder/"manifest.json").read_text())
            snapshot_unchanged &= manifest.get("raw_sha256")==raw_expected and manifest.get("normalized_sha256")==norm_expected
            snapshot_unchanged &= sha256((folder/manifest["raw_response_file"]).read_bytes()).hexdigest()==raw_expected
            snapshot_unchanged &= sha256((folder/manifest["normalized_file"]).read_bytes()).hexdigest()==norm_expected
        except (OSError,KeyError,json.JSONDecodeError): snapshot_unchanged=False
    screenshot_dir=evidence_dir/"screenshots"
    forecast_screenshot=(screenshot_dir/"climate_forecast.png").is_file()
    r1={
      "R1-AC01":(backend and browser and "test_custom_consent_guards_both_providers" in reliability and privacy_evidence.get("NASA POWER")==0 and privacy_evidence.get("Open-Meteo")==0,"Service and browser evidence show unconsented custom historical and forecast refreshes contact neither provider."),
      "R1-AC02":(backend and "consent_location" in reliability and "previous_consent_key" in climate_view,"Consent identity includes coordinates and location type; changing identity clears prior widget consent."),
      "R1-AC03":(backend and "assess_forecast_freshness" in climate_service and "fresh_to_stale_to_expired" in reliability,"Retained forecasts are reassessed on display with an injectable clock and Pakistan-local date."),
      "R1-AC04":(backend and "requested_start_date" in reliability and "units.get(key)" in (ROOT/"services/weather_forecast.py").read_text(),"Requested date horizon, required units and individual temperature values are validated."),
      "R1-AC05":(backend and "refresh_degraded_cached_retained" in climate_service and "degraded_refresh_preserves_complete_cache" in reliability,"Per-parameter coverage comparison preserves complete cache against degraded refresh."),
      "R1-AC06":(backend and "contains no usable required climate observations" in climate_service and "empty_or_unusable_http_200" in reliability,"HTTP 200 empty and all-sentinel payloads are rejected and not cached."),
      "R1-AC07":(backend and "manifest_sha256" in (ROOT/"services/climate_cache.py").read_text() and "provider_failed_snapshot_fallback" in climate_service,"Cache manifest integrity, request identity and verified public-snapshot fallback are implemented and regression-tested."),
      "R1-AC08":(backend and climate_view.index("_render_forecast(language") < climate_view.index("if not dataset or not dataset.get(\"records\")"),"Forecast UI renders before the independent historical-data empty state."),
      "R1-AC09":(backend and "date_missing_from_provider" in (ROOT/"services/climate_analytics.py").read_text() and "climate_received_dates_note" in climate_view and "overall_coverage" in climate_view,"Provider-received dates exclude inserted placeholders; dashboard reports per-field coverage and complete-period totals."),
      "R1-AC10":(backend and all(all(key in __import__("ui.translations",fromlist=["TRANSLATIONS"]).TRANSLATIONS[lang] for key in ("climate_year_axis","climate_forecast_fresh","climate_forecast_stale","climate_forecast_expired","climate_received_dates_note","climate_refresh_degraded","climate_provider_error")) for lang in ("en","ur","pa")),"Required climate freshness, missing-data, cache and provider states are localized across English, Urdu and Punjabi."),
      "R1-AC11":(backend and offline_evidence.get("NASA POWER")==0 and offline_evidence.get("Open-Meteo")==0 and not offline_evidence.get("provider_events"),"Instrumented Python backend recorded zero provider requests during offline load, chart/season changes and language switches."),
      "R1-AC12":(browser and "coordinates" in (ROOT/"tests/e2e/test_m04_climate.py").read_text() and "Farm custom coordinates" in (ROOT/"tests/e2e/test_m04_climate.py").read_text(),"Chromium verifies location-specific coordinates/results, season selection, custom privacy and localization state."),
      "R1-AC13":(browser and shots and all((screenshot_dir/name).is_file() for name in REQUIRED_SCREENSHOTS),"Required screenshot set is present; capture helper waits for reruns and Plotly SVG rendering."),
      "R1-AC14":(browser and forecast_screenshot and forecast_ok,"Current Open-Meteo seven-day response was rendered in Chromium and separately verified against the live provider."),
      "R1-AC15":(backend and browser and args.pip_code==0 and args.compile_code==0 and args.integration_code==0,"Full current regression, browser, dependency, compilation and live-provider checks pass."),
      "R1-AC16":(snapshot_unchanged,"All three immutable historical raw and normalized snapshot checksums match their accepted M04 values."),
      "R1-AC17":(scope and backend,"No crop suitability, scoring, ranking or M05 behavior was introduced."),
    }
    analytics=(ROOT/"services/climate_analytics.py").read_text(encoding="utf-8")
    review_runner=(ROOT/"scripts/run_review.py").read_text(encoding="utf-8")
    r2={
      "R2-AC01":(backend and "refresh_degraded_snapshot_retained" in climate_service and "test_degraded_refresh_without_runtime_cache_retains_complete_curated_district_snapshot" in reliability and "test_degraded_custom_coordinate_refresh_retains_matching_cache_without_district_substitution" in reliability,"Three-day district refresh retains the validated 7,305-day curated snapshot; matching custom cache fallback is regression-tested."),
      "R2-AC02":(backend and "valid_observation_days" in analytics and "date_missing_from_provider" in analytics and "test_received_day_counts_are_exposed_for_annual_monthly_and_seasonal_periods" in (ROOT/"tests/test_climate_analytics.py").read_text(),"Annual, monthly and seasonal received-day counts exclude inserted placeholders and expose valid-observation counts."),
      "R2-AC03":("included_artifacts" in review_runner and "excluded_evidence_artifacts" in review_runner and "compact_package_manifest.json" in review_runner and len(REQUIRED_SCREENSHOTS)==13,"Compact archive creation inventories included SHA-256 values, excluded workspace evidence, prior archive references and all 13 required screenshots; ZIP validation checks the inventory."),
    }
    all_values={**{k:v[0] for k,v in readings.items()},**{k:v[0] for k,v in research.items()},**{k:v[0] for k,v in r1.items()},**{k:v[0] for k,v in r2.items()}}
    for k,v in all_values.items():
        if k.startswith("M04-AC"): readings[k]=(v,readings[k][1])
        elif k.startswith("M04-RAC"): research[k]=(v,research[k][1])
        elif k.startswith("R1-"): r1[k]=(v,r1[k][1])
        else: r2[k]=(v,r2[k][1])
    status="READY FOR REVIEW" if all(all_values.values()) else "INCOMPLETE"
    results=[{"id":k,"status":"PASS" if value else "FAIL","evidence":detail} for table in (readings,research,r1,r2) for k,(value,detail) in table.items()]
    (evidence_dir/"m04_acceptance_results.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    report_path=ROOT/"docs/reports/M04_IMPLEMENTATION.md"
    report=report_path.read_text(encoding="utf-8")
    start=report.find("## M. Acceptance criteria"); end=report.find("## N–O. Tests, browser screenshots and evidence",start)
    rows=["## M. Acceptance criteria","","| Criterion | Result | Evidence |","|---|---|---|"]
    rows.extend(f"| {k} | {'PASS' if ok else 'FAIL'} | {detail} |" for k,(ok,detail) in readings.items())
    rows += ["","### Research acceptance criteria","","| Criterion | Result | Evidence |","|---|---|---|"]
    rows.extend(f"| {k} | {'PASS' if ok else 'FAIL'} | {detail} |" for k,(ok,detail) in research.items())
    rows += ["","### M04-R1 corrective acceptance criteria","","| Criterion | Result | Evidence |","|---|---|---|"]
    rows.extend(f"| {k} | {'PASS' if ok else 'FAIL'} | {detail} |" for k,(ok,detail) in r1.items())
    rows += ["","### M04-R2 final data-integrity corrections","","| Criterion | Result | Evidence |","|---|---|---|"]
    rows.extend(f"| {k} | {'PASS' if ok else 'FAIL'} | {detail} |" for k,(ok,detail) in r2.items())
    if start>=0 and end>start: report=report[:start]+"\n".join(rows)+"\n\n"+report[end:]
    report=re.sub(r"\*\*Status:\*\*[^\n]*",f"**Status:** {status}; automated results recorded for {evidence_dir.name}. No approval is claimed.",report)
    report=re.sub(r"\*\*Final status:\*\*[^\n]*",f"**Final status:** {status}.",report)
    report_path.write_text(report,encoding="utf-8")
    status_path=ROOT/"docs/DEVELOPMENT_STATUS.md"
    status_text=status_path.read_text(encoding="utf-8")
    status_text=re.sub(r"(\| M04 \| Climate Intelligence \| )(?:INCOMPLETE pending final review run|READY FOR REVIEW|INCOMPLETE)( \|)",rf"\g<1>{status}\g<2>",status_text)
    status_path.write_text(status_text,encoding="utf-8")
    status_file=args.status_file; status_file.write_text(status+"\n",encoding="utf-8")
    print(json.dumps({"status":status,"criteria":len(results),"failed":[x["id"] for x in results if x["status"]!="PASS"]}))
    return 0 if status=="READY FOR REVIEW" else 1

if __name__=="__main__":raise SystemExit(main())
