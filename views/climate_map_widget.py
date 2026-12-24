"""Interactive Punjab NASA POWER Climate-Shift Map with live warming slider.

Computes real descriptive baselines (annual rainfall, mean temperature, and
days >= 40°C) from the verified offline 2006–2025 NASA POWER district snapshots.
The warming slider (+0°C to +3°C) is an illustrative sensitivity shift applied
to the historical daily Tmax series — NOT a climate model forecast.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
from services.climate import get_historical_dataset, resolve_climate_location


@st.cache_data(show_spinner=False)
def _load_district_baselines() -> list[dict]:
    rows: list[dict] = []
    for district_id, display_name in config.PILOT_DISTRICTS.items():
        loc = resolve_climate_location(district_id)
        data = get_historical_dataset(loc, offline=True)
        records = data.get("records") or []
        if not records:
            continue
        temps = [r["temperature_mean_c"] for r in records if r.get("temperature_mean_c") is not None]
        tmaxs = [r["temperature_max_c"] for r in records if r.get("temperature_max_c") is not None]
        precips = [r["precipitation_mm"] for r in records if r.get("precipitation_mm") is not None]
        years = max(1.0, len({r["date"][:4] for r in records if r.get("date")}))
        rows.append(
            {
                "district_id": district_id,
                "district": display_name,
                "lat": float(loc.latitude),
                "lon": float(loc.longitude),
                "mean_temp_c": round(sum(temps) / len(temps), 1) if temps else 0.0,
                "annual_precip_mm": round(sum(precips) / years, 1) if precips else 0.0,
                "tmax_series": tmaxs,
                "years": years,
            }
        )
    return rows


def render_punjab_climate_map(language: str = "English") -> None:
    """Render the interactive Punjab district map and +0°C to +3°C heat-stress slider."""
    baselines = _load_district_baselines()
    if not baselines:
        return

    st.markdown("---")
    st.subheader("🗺️ Interactive Punjab NASA Climate-Shift Explorer (2006–2025)")
    st.caption(
        "Real offline NASA POWER daily observations across pilot districts. "
        "Drag the warming slider to inspect how extreme heat days (Tmax ≥ 40 °C) shift "
        "(illustrative sensitivity overlay on historical data — not a forecast)."
    )

    delta_c = st.slider(
        "🔥 Hypothetical warming shift (+°C above historical NASA baseline)",
        min_value=0.0,
        max_value=3.0,
        value=0.0,
        step=0.5,
        key="overview_warming_delta_c",
    )

    display_rows = []
    for row in baselines:
        tmaxs = row["tmax_series"]
        base_hot = sum(1 for t in tmaxs if t >= 40.0) / row["years"]
        proj_hot = sum(1 for t in tmaxs if (t + delta_c) >= 40.0) / row["years"]
        display_rows.append(
            {
                "District": row["district"],
                "lat": row["lat"],
                "lon": row["lon"],
                "Mean Temp (°C)": round(row["mean_temp_c"] + delta_c, 1),
                "Annual Rain (mm)": row["annual_precip_mm"],
                "Heat Days ≥40°C / yr": round(proj_hot, 1),
                "Added Heat Days": round(proj_hot - base_hot, 1),
                "Hover": (
                    f"<b>{row['district']}</b><br>"
                    f"Mean Temp: {row['mean_temp_c'] + delta_c:.1f} °C (+{delta_c:.1f}°C)<br>"
                    f"Annual Rain: {row['annual_precip_mm']:.0f} mm/yr<br>"
                    f"Extreme Heat Days (≥40°C): <b>{proj_hot:.1f}/yr</b> (+{proj_hot - base_hot:.1f})"
                ),
            }
        )
    df = pd.DataFrame(display_rows)

    fig = go.Figure(
        go.Scattermap(
            lat=df["lat"],
            lon=df["lon"],
            mode="markers+text",
            text=df["District"],
            textposition="top center",
            textfont=dict(size=13, color="#143E30"),
            hovertext=df["Hover"],
            hoverinfo="text",
            marker=dict(
                size=[max(22, min(58, h * 0.48)) for h in df["Heat Days ≥40°C / yr"]],
                color=df["Heat Days ≥40°C / yr"],
                colorscale=[[0.0, "#2E7D32"], [0.45, "#F9A825"], [1.0, "#C62828"]],
                cmin=15,
                cmax=115,
                colorbar=dict(title="≥40°C<br>days/yr", thickness=14),
                opacity=0.88,
            ),
        )
    )
    fig.update_layout(
        map=dict(
            style="open-street-map",
            center=dict(lat=30.7, lon=72.9),
            zoom=5.7,
        ),
        margin=dict(l=0, r=0, t=8, b=0),
        height=400,
    )
    st.plotly_chart(fig, use_container_width=True)

    cols = st.columns(len(display_rows))
    for col, item in zip(cols, display_rows):
        delta_label = f"+{item['Added Heat Days']:.1f} days/yr" if delta_c > 0 else "Baseline"
        col.metric(
            label=f"📍 {item['District']} (≥40°C)",
            value=f"{item['Heat Days ≥40°C / yr']:.1f} days/yr",
            delta=delta_label,
            delta_color="inverse" if delta_c > 0 else "off",
        )
