"""Picture-based live weather and forecast panel for the Farm Overview.

Values come from the Open-Meteo weather model for the district's coordinates.
They are estimates, not readings from sensors on the farm.
"""
from __future__ import annotations

from datetime import date

import plotly.graph_objects as go
import requests
import streamlit as st

URL = "https://api.open-meteo.com/v1/forecast"


@st.cache_data(ttl=900, show_spinner="Loading live weather...")
def _fetch(lat: float, lon: float) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "timezone": "Asia/Karachi",
        "forecast_days": 14,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code,soil_temperature_0cm,soil_moisture_3_to_9cm",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max,et0_fao_evapotranspiration,wind_speed_10m_max",
    }
    response = requests.get(URL, params=params, timeout=(8, 20))
    response.raise_for_status()
    return response.json()


def _sky(code) -> tuple[str, str]:
    if code is None:
        return "❔", "No data"
    if code == 0:
        return "☀️", "Clear"
    if code in (1, 2):
        return "⛅", "Partly cloudy"
    if code == 3:
        return "☁️", "Cloudy"
    if code in (45, 48):
        return "🌫️", "Fog"
    if code >= 95:
        return "⛈️", "Storm"
    if 71 <= code <= 77 or code in (85, 86):
        return "❄️", "Snow"
    return "🌧️", "Rain"


def _num(value, suffix: str = "", digits: int = 0) -> str:
    return "–" if value is None else f"{value:.{digits}f}{suffix}"


def _gauge(title: str, value, low: float, high: float, suffix: str, color: str) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        number={"suffix": suffix},
        title={"text": title, "font": {"size": 15}},
        gauge={"axis": {"range": [low, high]}, "bar": {"color": color}},
    ))
    fig.update_layout(height=210, margin=dict(l=25, r=25, t=50, b=10), paper_bgcolor="rgba(0,0,0,0)")
    return fig


def _tile(icon: str, title: str, status: str, detail: str, level: str) -> str:
    bg, fg = {"ok": ("#E3F2E1", "#1F5B35"), "watch": ("#FFF1CC", "#7A5200"), "danger": ("#FBE0DC", "#96271B")}[level]
    return (
        f'<div style="background:{bg};color:{fg};border-radius:18px;padding:16px;text-align:center;margin-bottom:8px">'
        f'<div style="font-size:44px">{icon}</div><div style="font-weight:700">{title}</div>'
        f'<div style="font-size:22px;font-weight:800">{status}</div><div style="font-size:13px">{detail}</div></div>'
    )


def _layout(fig: go.Figure, title: str) -> go.Figure:
    fig.update_layout(
        title=title, height=320, margin=dict(l=10, r=10, t=55, b=10), hovermode="x unified",
        legend=dict(orientation="h", y=-0.15), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def render(district_id: str, district_name: str, pack) -> None:
    info = pack.districts.get(district_id)
    if not info:
        st.info("Live weather is not set up for this district yet.")
        return

    head, button = st.columns([4, 1])
    head.subheader(f"🌦️ Live Weather & Forecast — {district_name}")
    if button.button("🔄 Refresh", key="live_weather_refresh", width="stretch"):
        _fetch.clear()

    try:
        data = _fetch(float(info["lat"]), float(info["lon"]))
        now, daily = data["current"], data["daily"]
        days = daily["time"]
    except (requests.RequestException, KeyError, ValueError):
        st.warning("Live weather could not be loaded. Check the internet connection and press Refresh.")
        return

    heat_limit = pack.thresholds.get("heatwave_c", 42.0)
    rain_limit = pack.thresholds.get("flood_rain_mm_24h", 65.0)
    dry_limit = pack.thresholds.get("drought_rain_mm_7d", 2.0)

    icon, label = _sky(now.get("weather_code"))
    st.markdown(
        f'<div style="background:linear-gradient(120deg,#0B2A1F,#1F6B45);color:#fff;border-radius:22px;padding:22px;'
        f'display:flex;flex-wrap:wrap;gap:24px;align-items:center;margin-bottom:12px">'
        f'<div style="font-size:72px">{icon}</div>'
        f'<div><div style="font-size:52px;font-weight:800">{_num(now.get("temperature_2m"), "°C")}</div>'
        f'<div>{label} now</div></div>'
        f'<div style="font-size:18px">💧 Humidity {_num(now.get("relative_humidity_2m"), "%")}<br>'
        f'💨 Wind {_num(now.get("wind_speed_10m"), " km/h")}<br>'
        f'🌱 Soil surface {_num(now.get("soil_temperature_0cm"), "°C")}</div></div>',
        unsafe_allow_html=True,
    )

    # Traffic-light risk pictures for the next 7 days.
    week_high = [v for v in daily["temperature_2m_max"][:7] if v is not None]
    week_rain = [v for v in daily["precipitation_sum"][:7] if v is not None]
    hottest = max(week_high) if week_high else None
    wettest = max(week_rain) if week_rain else None
    total = sum(week_rain) if week_rain else None
    c1, c2, c3 = st.columns(3)
    if hottest is not None:
        level = "danger" if hottest >= heat_limit else "watch" if hottest >= heat_limit - 4 else "ok"
        status = {"danger": "HEATWAVE", "watch": "GETTING HOT", "ok": "SAFE"}[level]
        c1.markdown(_tile("🌡️", "Heat", status, f"Highest {hottest:.0f}°C · limit {heat_limit:.0f}°C", level), unsafe_allow_html=True)
    if wettest is not None:
        level = "danger" if wettest >= rain_limit else "watch" if wettest >= rain_limit / 2 else "ok"
        status = {"danger": "FLOOD RISK", "watch": "HEAVY RAIN", "ok": "SAFE"}[level]
        c2.markdown(_tile("🌊", "Heavy rain", status, f"Wettest day {wettest:.0f} mm · limit {rain_limit:.0f} mm", level), unsafe_allow_html=True)
        level = "watch" if total < dry_limit else "ok"
        status = "DRY WEEK" if level == "watch" else "RAIN EXPECTED"
        c3.markdown(_tile("🚿", "Water", status, f"{total:.1f} mm rain in 7 days", level), unsafe_allow_html=True)

    # Gauges.
    gauges = (
        ("Temperature", now.get("temperature_2m"), 0, 50, "°C", "#B4481A"),
        ("Humidity", now.get("relative_humidity_2m"), 0, 100, "%", "#2563A8"),
        ("Soil moisture (3–9 cm)",
         None if now.get("soil_moisture_3_to_9cm") is None else now["soil_moisture_3_to_9cm"] * 100,
         0, 60, "%", "#1F6B45"),
    )
    for column, (title, value, low, high, suffix, color) in zip(st.columns(3), gauges):
        if value is not None:
            column.plotly_chart(_gauge(title, value, low, high, suffix, color), width="stretch")

    # Seven-day picture cards.
    st.markdown("#### 📅 Next 7 days")
    cards = ""
    for i, day in enumerate(days[:7]):
        day_icon, day_label = _sky(daily["weather_code"][i])
        name = "Today" if i == 0 else date.fromisoformat(day).strftime("%a %d")
        cards += (
            f'<div style="flex:1 1 90px;background:#fff;border:1px solid #E1E7DC;border-radius:16px;padding:12px;text-align:center">'
            f'<b>{name}</b><div style="font-size:38px">{day_icon}</div><div style="font-size:12px">{day_label}</div>'
            f'<div style="font-size:20px;font-weight:800;color:#B4481A">{_num(daily["temperature_2m_max"][i], "°")}</div>'
            f'<div style="color:#2563A8">{_num(daily["temperature_2m_min"][i], "°")}</div>'
            f'<div style="font-size:12px">💧 {_num(daily["precipitation_probability_max"][i], "%")}</div></div>'
        )
    st.markdown(f'<div style="display:flex;flex-wrap:wrap;gap:8px">{cards}</div>', unsafe_allow_html=True)

    # 14-day prediction charts.
    temp = go.Figure()
    temp.add_scatter(x=days, y=daily["temperature_2m_max"], name="Day high °C", mode="lines+markers", line=dict(color="#B4481A", width=3))
    temp.add_scatter(x=days, y=daily["temperature_2m_min"], name="Night low °C", mode="lines+markers", line=dict(color="#2563A8", width=3))
    highs = [v for v in daily["temperature_2m_max"] if v is not None]
    if highs and max(highs) >= heat_limit - 8:
        temp.add_hline(y=heat_limit, line_dash="dash", line_color="red", annotation_text="Heatwave limit")
    st.plotly_chart(_layout(temp, "🌡️ Temperature forecast, 14 days"), width="stretch")

    rain = go.Figure()
    rain.add_bar(x=days, y=daily["precipitation_sum"], name="Rain (mm)", marker_color="#2563A8")
    rain.add_scatter(x=days, y=daily["precipitation_probability_max"], name="Chance of rain (%)", yaxis="y2",
                     mode="lines+markers", line=dict(color="#F0B440", width=3))
    rain.update_layout(yaxis=dict(title="mm", rangemode="tozero"),
                       yaxis2=dict(title="%", overlaying="y", side="right", range=[0, 100], showgrid=False))
    st.plotly_chart(_layout(rain, "🌧️ Rain forecast, 14 days"), width="stretch")

    water = go.Figure()
    water.add_bar(x=days, y=daily["et0_fao_evapotranspiration"], name="Water lost to air (mm)", marker_color="#B4481A")
    water.add_bar(x=days, y=daily["precipitation_sum"], name="Water from rain (mm)", marker_color="#2563A8")
    water.update_layout(barmode="group")
    st.plotly_chart(_layout(water, "🚿 Water lost vs rain received"), width="stretch")

    st.caption(
        f"Source: Open-Meteo weather model, updated {now.get('time', '').replace('T', ' ')} (Pakistan time). "
        "These are estimates for the district, not sensor readings from your field. "
        "Forecasts further ahead are less certain. Check PMD / PDMA warnings before major decisions."
    )
