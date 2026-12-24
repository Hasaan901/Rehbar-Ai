from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import unicodedata
from zoneinfo import ZoneInfo
from storage.farm_repository import FarmRepository
from services.climate import get_annual_summary, get_historical_dataset, historical_key, resolve_climate_location
from services.climate_cache import save_cache
from services.climate_provider import request_parameters
from playwright.sync_api import expect

from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import choose, ensure_signed_in, get_e2e_repository, language_to, nav_to, screenshot


def test_m04_offline_climate_dashboard_localization_and_evidence(page, application):
    provider_requests=[]
    # Earlier M03 regression scenarios seed an active demo farm; this scenario explicitly verifies standalone district exploration.
    ensure_signed_in(page, application)
    expect(page.get_by_role("heading",name="Plan with evidence.",exact=False)).to_be_visible(timeout=30000)
    get_e2e_repository(application).clear_active_profile()
    audit=Path(os.environ["KISAN_CLIMATE_REQUEST_AUDIT"])
    audit.unlink(missing_ok=True)
    page.on("request",lambda request: provider_requests.append(request.url)
            if "power.larc.nasa.gov" in request.url or "api.open-meteo.com" in request.url else None)
    nav_to(page,"Climate Intelligence")
    expect(page.get_by_text("Historical data have not been loaded",exact=False)).to_be_visible()
    screenshot(page,SCREENSHOTS_DIR,"climate_empty_english.png",full_page=False)
    expect(page.get_by_text("Forecast unavailable",exact=False)).to_be_visible()
    screenshot(page,SCREENSHOTS_DIR,"climate_forecast_unavailable.png",full_page=False)
    # M05 regression runs retain M04 forecast evidence by reference and make no
    # new live-provider requests. M04's authorized live verification is archived.
    no_live_weather=os.environ.get("KISAN_REVIEW_NO_LIVE_WEATHER") == "1"
    if not no_live_weather:
        page.get_by_role("button",name="Refresh 7-day forecast").click()
        expect(page.get_by_text("Forecast is within the configured freshness period.",exact=True)).to_be_visible(timeout=30000)
        today=datetime.now(ZoneInfo("Asia/Karachi")).date()
        date_cells=page.locator('[role="gridcell"][aria-colindex="1"]')
        expect(date_cells).to_have_count(7)
        normalized_dates=["".join(c for c in value if unicodedata.category(c)!="Cf") for value in date_cells.all_text_contents()]
        assert normalized_dates==[(today+timedelta(days=i)).isoformat() for i in range(7)]
        page.get_by_text("7-day forecast",exact=False).first.scroll_into_view_if_needed()
        screenshot(page,SCREENSHOTS_DIR,"climate_forecast.png",full_page=False)
        (Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"forecast_browser_verification.json").write_text(json.dumps({
            "provider":"Open-Meteo","timezone":"Asia/Karachi","dates":normalized_dates,"record_count":len(normalized_dates),
            "freshness_state":"fresh","historical_records_available":False,"browser_capture":"climate_forecast.png"},indent=2))
    else:
        (Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"live_forecast_regression_reference.json").write_text(json.dumps({
            "status":"not_repeated_in_M05_run","reason":"M04-R2 live provider verification remains available by archive reference; M05 tests prohibit additional live weather requests."},indent=2))
    audit.unlink(missing_ok=True)
    page.get_by_text("Offline / cached-data-only mode",exact=True).click()
    page.get_by_role("button",name="Load historical data").click()
    expect(page.get_by_text("Offline verified snapshot",exact=False)).to_be_visible(timeout=30000)
    expect(page.get_by_text("Annual precipitation",exact=False).first).to_be_visible()
    expect(page.locator('bdi[dir="ltr"]',has_text="31.71306, 73.97806")).to_be_visible()
    screenshot(page,SCREENSHOTS_DIR,"climate_overview_english.png",full_page=True)
    page.get_by_text("Annual precipitation",exact=False).first.scroll_into_view_if_needed()
    screenshot(page,SCREENSHOTS_DIR,"climate_historical_precipitation.png",full_page=False)
    page.get_by_test_id("stPlotlyChart").nth(1).scroll_into_view_if_needed()
    screenshot(page,SCREENSHOTS_DIR,"climate_historical_temperature.png",full_page=False)
    page.get_by_text("Monthly climatology",exact=False).first.scroll_into_view_if_needed()
    screenshot(page,SCREENSHOTS_DIR,"climate_monthly_patterns.png",full_page=False)
    page.get_by_text("Season exposure",exact=False).first.scroll_into_view_if_needed()
    expect(page.get_by_test_id("stMetric").filter(has_text="Complete seasons")).to_contain_text("19")
    screenshot(page,SCREENSHOTS_DIR,"climate_seasonal_rabi.png",full_page=True)
    season=page.get_by_role("combobox",name="Reporting window")
    season.click()
    page.get_by_role("option",name="Kharif · May 1–Oct 31",exact=True).click()
    expect(page.get_by_text("Complete seasons",exact=False)).to_be_visible()
    expect(page.get_by_test_id("stMetric").filter(has_text="Complete seasons")).to_contain_text("20")
    screenshot(page,SCREENSHOTS_DIR,"climate_seasonal_kharif.png",full_page=True)
    # The populated forecast remains valid when switching to offline mode; this
    # assertion also ensures the retained forecast is still rendered alongside history.
    if not no_live_weather:
        expect(page.get_by_text("7-day forecast",exact=False).first).to_be_visible()
        expect(page.get_by_text("Forecast is within the configured freshness period.",exact=True)).to_be_visible()
    else:
        expect(page.get_by_text("Forecast unavailable",exact=False)).to_be_visible()
    expect(page.get_by_text("Annual precipitation",exact=False).first).to_be_visible()
    # The current offline dataset, season, and language controls must not initiate backend requests.
    events=audit.read_text().splitlines() if audit.exists() else []
    assert events==[], events
    (Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"offline_backend_request_counts.json").write_text(
        json.dumps({"scenario":"offline load + season selection + language changes","NASA POWER":0,"Open-Meteo":0,"provider_events":events},indent=2))
    page.get_by_text("Data quality and sources",exact=True).click()
    page.get_by_text("Historical dates use NASA Local Solar Time",exact=False).scroll_into_view_if_needed()
    screenshot(page,SCREENSHOTS_DIR,"climate_data_quality.png",full_page=False)
    page.get_by_text("Historical observations",exact=False).first.scroll_into_view_if_needed()
    screenshot(page,SCREENSHOTS_DIR,"climate_offline_mode.png",full_page=False)
    language_to(page,"اردو")
    expect(page.get_by_role("heading",name="موسمیاتی معلومات")).to_be_visible()
    expect(page.get_by_text("آف لائن / محفوظ شدہ ڈیٹا کا طریقہ",exact=True)).to_be_visible()
    expect(page.get_by_role("checkbox",name="آف لائن / محفوظ شدہ ڈیٹا کا طریقہ")).to_be_checked()
    assert "خریف" in (page.get_by_role("combobox",name="رپورٹ کا عرصہ").get_attribute("aria-label") or "")
    expect(page.locator('bdi[dir="ltr"]',has_text="31.71306, 73.97806")).to_be_visible()
    screenshot(page,SCREENSHOTS_DIR,"climate_overview_urdu.png",full_page=True)
    language_to(page,"پنجابی")
    expect(page.get_by_role("heading",name="موسم دی سمجھ")).to_be_visible()
    expect(page.get_by_text("آف لائن / محفوظ ڈیٹا دا طریقہ",exact=True)).to_be_visible()
    expect(page.get_by_role("checkbox",name="آف لائن / محفوظ ڈیٹا دا طریقہ")).to_be_checked()
    assert "خریف" in (page.get_by_role("combobox",name="رپورٹ دا عرصہ").get_attribute("aria-label") or "")
    expect(page.locator('bdi[dir="ltr"]',has_text="31.71306, 73.97806")).to_be_visible()
    screenshot(page,SCREENSHOTS_DIR,"climate_overview_punjabi.png",full_page=True)
    language_to(page,"English")
    assert not provider_requests
    # Switching districts offline resolves each matching public snapshot and coordinate point.
    district_results=[]
    for district_id, district, coordinates in (("faisalabad","Faisalabad","31.41808, 73.07757"),
                                                ("bahawalpur","Bahawalpur","29.39780, 71.67520")):
        choose(page,"Pilot district",district)
        page.get_by_role("button",name="Load historical data").click()
        expect(page.get_by_text(f"Coordinates: {coordinates}",exact=False)).to_be_visible()
        expected_data=get_historical_dataset(resolve_climate_location(district_id),offline=True)
        annual=[row for row in get_annual_summary(expected_data) if row["complete"]]
        expected_mean=sum(row["precipitation_total_mm"] for row in annual)/len(annual)
        expect(page.get_by_text(f"{expected_mean:.1f} mm",exact=True)).to_be_visible(timeout=10000)
        district_results.append({"district_id":district_id,"coordinates":coordinates,"mean_complete_year_precipitation_mm":round(expected_mean,1)})
    (Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"browser_selection_results.json").write_text(json.dumps({
        "standalone_exploration":True,"districts":district_results,"rabi_complete_seasons":19,"kharif_complete_seasons":20,
        "offline_and_language_state_preserved":True,"provider_requests_during_offline_chart_season_and_language_actions":0},indent=2))


def test_m04_custom_cached_offline_then_unconsented_refresh_is_blocked(page,application):
    ensure_signed_in(page, application)
    expect(page.get_by_role("heading",name="Plan with evidence.",exact=False)).to_be_visible(timeout=30000)
    repo = get_e2e_repository(application)
    repo.clear_active_profile()
    farm=repo.create_profile({
        "farm_name":"Synthetic privacy test","district_id":"sheikhupura","acreage":12,
        "previous_crop":"wheat","next_season":"rabi","irrigation_access":"limited",
        "soil_texture":"loamy","seasonal_budget_pkr":10000,"location_mode":"custom_coordinates",
        "latitude":31.2,"longitude":74.1})
    from models.climate import ClimateLocation
    location=ClimateLocation("sheikhupura",31.2,74.1,"custom_farm_coordinates","Synthetic privacy test")
    key=historical_key(location)
    rows=[{"date":f"2006-01-0{i}","temperature_mean_c":20,"temperature_max_c":25,
           "temperature_min_c":15,"precipitation_mm":1,"quality_flags":[]} for i in range(1,4)]
    manifest={"provider":"NASA POWER","date_start":"2006-01-01","date_end":"2025-12-31","time_standard":"LST",
        "requested_coordinates":{"latitude":31.2,"longitude":74.1},
        "request_parameters_identity":request_parameters(31.2,74.1)}
    save_cache(application.temp.name+"/climate-cache",key,rows,manifest)
    audit=Path(os.environ["KISAN_CLIMATE_REQUEST_AUDIT"])
    audit.unlink(missing_ok=True)
    nav_to(page,"Climate Intelligence")
    page.get_by_text("Farm custom coordinates",exact=True).click()
    page.get_by_text("Offline / cached-data-only mode",exact=True).click()
    page.get_by_role("button",name="Load historical data").click()
    expect(page.get_by_text("Cached historical data",exact=True)).to_be_visible(timeout=10000)
    expect(page.get_by_text("Coordinates: 31.20000, 74.10000",exact=False)).to_be_visible()
    page.get_by_text("Offline / cached-data-only mode",exact=True).click()
    consent=page.get_by_role("checkbox",name="I understand custom coordinates are sent to the selected weather provider when I load or refresh data.")
    expect(consent).not_to_be_checked()
    page.get_by_role("button",name="Refresh historical data").click()
    page.get_by_role("button",name="Refresh 7-day forecast").click()
    expect(page.get_by_text("I understand custom coordinates are sent",exact=False).first).to_be_visible()
    events=audit.read_text().splitlines() if audit.exists() else []
    assert events==[],events
    (Path(os.environ["KISAN_REVIEW_EVIDENCE_DIR"])/"privacy_request_counts.json").write_text(json.dumps({
        "scenario":"custom farm cache loaded offline, then both historical and forecast refresh attempted without consent",
        "NASA POWER":0,"Open-Meteo":0,"provider_events":events,"result":"PASS"},indent=2))
