"""Climate Intelligence page; provider requests occur only after explicit button actions."""
from __future__ import annotations
from datetime import datetime
import json
from pathlib import Path
import plotly.express as px
import streamlit as st

import config
from models.climate import SeasonWindow
from services.climate import (assess_forecast_freshness, district_locations, get_annual_summary, get_forecast,
                              get_historical_dataset, get_monthly_climatology,
                              get_quality_report, get_seasonal_summary, resolve_climate_location,
                              location_consent_key)
from storage.farm_repository import FarmRepository
from ui.translations import canonical_language, district_label, t

MONTH_KEYS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december")


def _data_dir() -> Path:
    return config.DATA_DIR


def _metric(label: str, value: str, help_text: str | None = None) -> None:
    st.metric(label, value, help=help_text)


def _ltr(value):
    return None if value is None else f"\u2066{value}\u2069"


def _weather_translation_key(code: int | None) -> str:
    if code in (0,): return "climate_clear"
    if code == 1: return "climate_mainly_clear"
    if code == 2: return "climate_partly_cloudy"
    if code == 3: return "climate_overcast"
    if code in (45,48): return "climate_fog"
    if code in (51,53,55,56,57): return "climate_drizzle"
    if code in (61,63,65,66,67,80,81,82): return "climate_rain_condition"
    if code in (71,73,75,77,85,86): return "climate_snow"
    if code in (95,96,99): return "climate_thunderstorm"
    return "climate_unknown_weather"


def _render_forecast(language: str, location, *, offline: bool, consent: bool, consent_key: str) -> None:
    st.subheader(t(language,"climate_forecast")); st.caption(t(language,"climate_forecast_note"))
    if offline and "climate_forecast" not in st.session_state:
        st.session_state.climate_forecast = get_forecast(location, offline=True)
        st.session_state.climate_forecast_location = (location.latitude, location.longitude)
    if st.button(t(language,"climate_forecast_refresh"), disabled=offline, key="climate_forecast_refresh_button"):
        result = get_forecast(location, refresh=True, consent=consent, consent_location=consent_key)
        st.session_state.climate_forecast = result
        st.session_state.climate_forecast_location = (location.latitude, location.longitude)
        if result.get("cache_status") == "consent_required": st.warning(t(language,"climate_custom_consent"))
    forecast = st.session_state.get("climate_forecast")
    matches = st.session_state.get("climate_forecast_location") == (location.latitude, location.longitude)
    if forecast and matches:
        forecast = assess_forecast_freshness(forecast)
        st.session_state.climate_forecast = forecast
    else:
        forecast = None
    if forecast and forecast.get("records"):
        freshness = forecast.get("freshness_status", "unavailable")
        if freshness == "stale": st.warning(t(language,"climate_forecast_stale"))
        elif freshness == "expired": st.warning(t(language,"climate_forecast_expired"))
        else: st.success(t(language,"climate_forecast_fresh"))
        st.caption(f"{forecast.get('provider')} · {forecast.get('timezone')} · {forecast.get('retrieved_at')}")
        forecast_rows = [{t(language,"climate_period"):_ltr(row["date"]), t(language,"climate_tmax"):_ltr(row.get("temperature_max_c")),
                          t(language,"climate_tmin"):_ltr(row.get("temperature_min_c")), t(language,"climate_rain"):_ltr(row.get("precipitation_mm")),
                          t(language,"climate_forecast_probability_label"):_ltr(row.get("precipitation_probability_max_pct")),
                          t(language,"climate_weather"):t(language,_weather_translation_key(row.get("weather_code")))}
                         for row in forecast["records"]]
        st.dataframe(forecast_rows, width="stretch", hide_index=True)
        st.caption(t(language,"climate_forecast_probability_help"))
    else:
        if forecast and forecast.get("error_type"):
            st.warning(t(language,"climate_provider_error"))
        st.info(t(language,"climate_forecast_unavailable"))


def render(language: str, *, owner_id: str | None = None) -> None:
    lang = canonical_language(language)
    rtl = "rtl" if lang in {"ur", "pa"} else "ltr"
    st.markdown(f'<div dir="{rtl}"><div class="eyebrow">{t(language,"climate_historical")}</div><h1>{t(language,"climate_title")}</h1><p>{t(language,"climate_desc")}</p></div>', unsafe_allow_html=True)
    try:
        repo = FarmRepository(owner_id=owner_id)
        farms = repo.list_profiles()
        active = repo.get_active_profile()
    except Exception:
        farms, active = [], None
    if active:
        st.info(t(language, "climate_farm_context").format(name=active.farm_name, district=district_label(active.district_id, language)))
    locations = district_locations()
    district_ids = tuple(config.PILOT_DISTRICTS)
    default_district = active.district_id if active and active.district_id in district_ids else district_ids[0]
    if "climate_district_id" not in st.session_state:
        st.session_state.climate_district_id = default_district
    st.selectbox(t(language, "climate_district"), district_ids, format_func=lambda value: district_label(value, language),
                 key="climate_district_id")
    district_id = st.session_state.climate_district_id
    use_farm = bool(active and active.district_id == district_id and
                    st.checkbox(t(language, "climate_active_farm"), value=st.session_state.get("climate_use_active_farm", True),
                                key="climate_use_active_farm"))
    try:
        location = resolve_climate_location(district_id, use_active_farm=use_farm, active_farm=active, locations=locations)
    except ValueError:
        location = resolve_climate_location(district_id, locations=locations)
        use_farm = False
    custom_available = bool(use_farm and active and active.location_mode == "custom_coordinates" and active.latitude is not None)
    if custom_available:
        st.radio(t(language, "climate_location_type"), ("reference", "custom"), index=0,
                 format_func=lambda v: t(language, "climate_custom" if v == "custom" else "climate_reference"),
                 key="climate_location_choice", horizontal=True)
        if st.session_state.climate_location_choice == "reference":
            location = resolve_climate_location(district_id, locations=locations)
        else:
            st.caption(t(language, "climate_external_privacy"))
            st.warning(t(language, "climate_location_limit"))
    else:
        st.caption(t(language, "climate_external_privacy"))
    st.caption(f"{t(language,'climate_location_type')}: {t(language,'climate_custom' if location.location_type == 'custom_farm_coordinates' else 'climate_reference')} · {location.display_name}")
    st.markdown(f'<p dir="{rtl}">{t(language,"climate_coordinate")}: <bdi dir="ltr">{location.latitude:.5f}, {location.longitude:.5f}</bdi></p>', unsafe_allow_html=True)
    st.caption(t(language, "climate_location_limit"))
    offline = st.toggle(t(language, "climate_offline"), key="climate_offline_mode", value=st.session_state.get("climate_offline_mode", False))
    consent_key = location_consent_key(location)
    previous_consent_key = st.session_state.get("climate_consent_location_key")
    if previous_consent_key and previous_consent_key != consent_key:
        st.session_state.pop(f"climate_custom_consent_{previous_consent_key[:12]}", None)
        st.session_state.pop(f"climate_custom_consent_{consent_key[:12]}", None)
    st.session_state.climate_consent_location_key = consent_key
    consent = False
    if custom_available and location.location_type == "custom_farm_coordinates":
        widget_key = f"climate_custom_consent_{consent_key[:12]}"
        if not offline:
            consent = st.checkbox(t(language, "climate_custom_consent"), key=widget_key)
    load_col, refresh_col = st.columns(2)
    with load_col:
        load_clicked = st.button(t(language, "climate_load"), type="primary", key="climate_load_button")
    with refresh_col:
        refresh_clicked = st.button(t(language, "climate_refresh"), disabled=offline,
                                    key="climate_refresh_button")
    if (load_clicked or refresh_clicked) and location.location_type == "custom_farm_coordinates" and not offline and not consent:
        st.warning(t(language, "climate_custom_consent"))
    elif load_clicked or refresh_clicked:
        with st.spinner(t(language, "climate_historical")):
            dataset = get_historical_dataset(location, offline=offline, refresh=refresh_clicked,
                                             consent=consent, consent_location=consent_key)
        st.session_state.climate_dataset = dataset
        st.session_state.climate_dataset_location = {"district_id": location.district_id, "latitude": location.latitude,
                                                    "longitude": location.longitude, "location_type": location.location_type,
                                                    "display_name": location.display_name}
        st.session_state.climate_loaded_season = st.session_state.get("climate_loaded_season", "rabi_reporting")
    _render_forecast(language, location, offline=offline, consent=consent, consent_key=consent_key)
    dataset = st.session_state.get("climate_dataset")
    loaded_location = st.session_state.get("climate_dataset_location")
    if dataset and loaded_location and (loaded_location["latitude"] != location.latitude or loaded_location["longitude"] != location.longitude):
        st.warning(t(language, "climate_not_loaded"))
        dataset = None
    if not dataset or not dataset.get("records"):
        if offline and location.location_type == "custom_farm_coordinates":
            st.info(t(language, "climate_no_custom_cache"))
        elif dataset and dataset.get("cache_status") == "cache_invalid":
            st.warning(t(language, "climate_invalid_cache"))
        elif dataset and dataset.get("manifest",{}).get("error_type"):
            st.error(t(language,"climate_provider_error"))
        else:
            st.info(t(language, "climate_not_loaded"))
        return
    status = dataset.get("cache_status", "cached_historical_data")
    manifest = dataset.get("manifest", {})
    status_key = {"freshly_retrieved":"climate_fresh", "cached_historical_data":"climate_cached",
                  "verified_genuine_snapshot":"climate_offline_status", "refresh_failed_cached_retained":"climate_refresh_failed",
                  "refresh_degraded_cached_retained":"climate_refresh_degraded",
                  "refresh_degraded_snapshot_retained":"climate_refresh_degraded_snapshot",
                  "provider_failed_snapshot_fallback":"climate_snapshot_fallback",
                  "cache_invalid_snapshot_fallback":"climate_invalid_cache", "cache_invalid":"climate_invalid_cache"}.get(status, "climate_unavailable")
    if status in {"refresh_degraded_cached_retained", "refresh_degraded_snapshot_retained"}:
        status_key = ("climate_refresh_degraded_snapshot" if status == "refresh_degraded_snapshot_retained"
                      else "climate_refresh_degraded")
        st.warning(t(language, status_key))
    elif manifest.get("completeness")=="incomplete_valid":
        st.warning(t(language,"climate_incomplete_dataset"))
    else:
        st.success(t(language, status_key))
    records = dataset["records"]
    annual = get_annual_summary(dataset)
    months = get_monthly_climatology(dataset)
    quality = get_quality_report(dataset)
    param = quality.get("T2M", {})
    precipitation = quality.get("PRECTOTCORR", {})
    valid_years = [row for row in annual if row["complete"]]
    mean_annual_rain = sum(row["precipitation_total_mm"] for row in valid_years) / len(valid_years) if valid_years else None
    temperatures = [float(row["temperature_mean_c"]) for row in records if row.get("temperature_mean_c") is not None]
    mean_temp = sum(temperatures) / len(temperatures) if param.get("valid_days") == param.get("expected_days") and temperatures else None
    st.subheader(t(language, "climate_historical"))
    c1,c2,c3,c4 = st.columns(4)
    required_counts = [quality.get(k,{}).get("valid_days",0) for k in ("T2M","T2M_MAX","T2M_MIN","PRECTOTCORR")]
    overall_coverage = min(required_counts) if required_counts else 0
    _metric(t(language,"climate_coverage"), f"{100*overall_coverage/max(1,param.get('expected_days',7305)):.1f}%",
            t(language,"climate_of").format(count=overall_coverage, expected=param.get("expected_days",7305)))
    _metric(t(language,"climate_years"), str(len(valid_years)), t(language,"climate_year_count").format(count=len(valid_years)))
    _metric(t(language,"climate_mean_rain"), f"{mean_annual_rain:.1f} mm" if mean_annual_rain is not None else "—")
    _metric(t(language,"climate_mean_temp"), f"{mean_temp:.1f} °C" if mean_temp is not None else "—")
    st.caption(f"{t(language,'climate_period')}: 2006–2025 · {t(language,'climate_source')} · {t(language,'climate_retrieved')}: {manifest.get('retrieved_at','—')}")
    st.caption(t(language,"climate_limitations"))
    complete_annual = [{"year": row["year"], "precipitation_mm": row["precipitation_total_mm"],
                        "temperature_c": row["temperature_mean_c_mean"]} for row in annual if row["complete"]]
    if complete_annual:
        annual_fig = px.bar(complete_annual, x="year", y="precipitation_mm", title=t(language,"climate_annual_precip"),
                            labels={"year": t(language,"climate_year_axis"), "precipitation_mm":"mm"}, color_discrete_sequence=["#2b7a4b"])
        annual_fig.update_layout(height=340, margin=dict(l=20,r=20,t=55,b=20))
        st.plotly_chart(annual_fig, width="stretch", key="climate_annual_precip_chart")
        temp_fig = px.line(complete_annual, x="year", y="temperature_c", markers=True, title=t(language,"climate_annual_temp"),
                           labels={"year":t(language,"climate_year_axis"), "temperature_c":"°C"}, color_discrete_sequence=["#bf7d3d"])
        temp_fig.update_layout(height=340, margin=dict(l=20,r=20,t=55,b=20))
        st.plotly_chart(temp_fig, width="stretch", key="climate_annual_temp_chart")
    month_labels = [t(language, "climate_" + MONTH_KEYS[row["month"]-1]) for row in months]
    monthly_rows = [{"month":month_labels[row["month"]-1], "precipitation_mm":row["average_complete_month_precipitation_mm"],
                     "temperature_c":row["mean_temperature_c"]} for row in months]
    monthly_fig = px.bar(monthly_rows, x="month", y="precipitation_mm", title=t(language,"climate_monthly_precip"),
                         labels={"month":t(language,"climate_monthly"), "precipitation_mm":"mm"}, color_discrete_sequence=["#4c9b6b"])
    monthly_fig.update_layout(height=330, margin=dict(l=20,r=20,t=55,b=20))
    st.plotly_chart(monthly_fig, width="stretch", key="climate_monthly_precip_chart")
    monthly_temp = px.line(monthly_rows, x="month", y="temperature_c", markers=True, title=t(language,"climate_monthly_temp"),
                           labels={"month":t(language,"climate_monthly"), "temperature_c":"°C"}, color_discrete_sequence=["#bf7d3d"])
    monthly_temp.update_layout(height=330, margin=dict(l=20,r=20,t=55,b=20))
    st.plotly_chart(monthly_temp, width="stretch", key="climate_monthly_temp_chart")
    seasons_config = json.loads((_data_dir() / "climate/reporting_windows.json").read_text(encoding="utf-8"))["windows"]
    season_options = {"rabi_reporting": t(language,"climate_rabi"), "kharif_reporting":t(language,"climate_kharif")}
    if st.session_state.get("climate_loaded_season") not in season_options:
        st.session_state.climate_loaded_season = "rabi_reporting"
    season_widget_key=f"climate_loaded_season_{lang}"
    if st.session_state.get("climate_season_widget_lang") != lang or season_widget_key not in st.session_state:
        st.session_state[season_widget_key]=st.session_state.climate_loaded_season
    st.session_state.climate_season_widget_lang = lang
    season_id = st.selectbox(t(language,"climate_season_select"), tuple(season_options), format_func=season_options.get,
                             key=season_widget_key)
    st.session_state.climate_loaded_season=season_id
    window_data = next(row for row in seasons_config if row["season_id"] == season_id)
    window = SeasonWindow(window_data["season_id"], window_data["start_month"], window_data["start_day"],
                          window_data["end_month"], window_data["end_day"], window_data["evidence_status"], window_data["applicability_notes"])
    seasonal = get_seasonal_summary(dataset, window)
    st.subheader(t(language,"climate_season")); st.caption(t(language,"climate_assumption"))
    if seasonal["seasons"]:
        st.metric(t(language,"climate_valid_seasons"), str(seasonal["valid_season_count"]))
        season_fig = px.box([{"season":x["label"], "precipitation_mm":x["precipitation_total_mm"]} for x in seasonal["seasons"]],
                            y="precipitation_mm", title=t(language,"climate_season_precip"), color_discrete_sequence=["#2b7a4b"])
        st.plotly_chart(season_fig, width="stretch", key="climate_season_boxplot")
    else:
        st.info(t(language,"climate_no_complete_seasons"))
    with st.expander(t(language,"climate_quality")):
        st.markdown(t(language,"climate_time_standard"))
        st.caption(f"{t(language,'climate_cache_status')}: {t(language,status_key)} · {t(language,'climate_retrieved')}: {manifest.get('retrieved_at','—')}")
        st.dataframe([{t(language,"climate_parameter"): key, t(language,"climate_expected_days"): val["expected_days"],
                       t(language,"climate_received_days"): val["received_date_count"], t(language,"climate_valid_days"): val["valid_days"],
                       t(language,"climate_missing"): val["missing_or_invalid_days"], t(language,"climate_coverage_pct"): val["coverage_pct"],
                       t(language,"climate_first_date"): val["first_available_date"], t(language,"climate_last_date"): val["last_available_date"]} for key,val in quality.items() if isinstance(val,dict)],
                     width="stretch", hide_index=True)
        incomplete_annual = [row for row in annual if not row["complete"]]
        st.caption(t(language,"climate_received_dates_note"))
        if incomplete_annual:
            st.dataframe([{t(language,"climate_year_axis"):row["year"],t(language,"climate_received_days"):row["received_days"],
                           t(language,"climate_expected_days"):row["expected_days"],t(language,"climate_observed_precipitation"):row["observed_precipitation_mm"],
                           t(language,"climate_complete_precipitation"):row["precipitation_total_mm"]} for row in incomplete_annual],width="stretch",hide_index=True)
        st.caption(t(language,"climate_month_counts"))
        st.dataframe([{t(language,"climate_monthly"):t(language,"climate_"+MONTH_KEYS[row["month"]-1]),
                       t(language,"climate_precip_month_years"):_ltr(row["complete_month_year_count"]),
                       t(language,"climate_temp_month_years"):_ltr(row["temperature_complete_month_year_count"])} for row in months],
                     width="stretch",hide_index=True)
        st.json({"dataset_id":manifest.get("dataset_id"), "request_parameters":manifest.get("request_parameters"),
                 "provider_metadata":manifest.get("provider_metadata"), "returned_coordinates":manifest.get("returned_coordinates"),
                 "raw_payload_sha256":manifest.get("raw_payload_sha256"), "cache_status":status,
                 "reference_source": locations[district_id].get("source_url"), "units":manifest.get("units")})
    st.caption(t(language,"climate_back"))
