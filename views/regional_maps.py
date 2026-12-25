"""Regional Agricultural Intelligence Maps (Stage 6).

Provides interactive district-level Plotly maps with 7 selectable layers:
- Crop distribution
- Rainfall and weather
- Heat risks
- Water stress
- Pest and disease reports
- Farmer support requests
- Extension worker activity

PRIVACY GUARANTEE: Exact farmer GPS coordinates and personal identifiers are
NEVER exposed on regional maps. All markers represent anonymized district centroids.
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
from services.climate import get_historical_dataset, resolve_climate_location
from services.extension_service import (
    get_regional_registration_aggregates,
    list_anonymized_pest_reports,
    list_field_visits,
    list_support_requests,
)

MAP_LAYERS = (
    ("crop_distribution", "Crop Distribution (Registered Farmers)"),
    ("rainfall_weather", "Rainfall & Weather Baseline"),
    ("heat_risks", "Heat Risks (≥40°C days/yr)"),
    ("water_stress", "Water Stress Reports"),
    ("pest_reports", "Pest & Disease Reports"),
    ("support_requests", "Farmer Support Requests"),
    ("extension_activity", "Extension Worker Activity"),
)


@st.cache_data(show_spinner=False)
def _district_coords_and_climate() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for did, dname in config.PILOT_DISTRICTS.items():
        loc = resolve_climate_location(did)
        data = get_historical_dataset(loc, offline=True)
        recs = data.get("records") or []
        years = max(1.0, len({r["date"][:4] for r in recs if r.get("date")}))
        precips = [r["precipitation_mm"] for r in recs if r.get("precipitation_mm") is not None]
        tmaxs = [r["temperature_max_c"] for r in recs if r.get("temperature_max_c") is not None]
        out[did] = {
            "district": dname,
            "lat": float(loc.latitude),
            "lon": float(loc.longitude),
            "annual_rain_mm": round(sum(precips) / years, 1) if precips else 0.0,
            "heat_days_40c": round(sum(1 for t in tmaxs if t >= 40.0) / years, 1) if tmaxs else 0.0,
        }
    return out


def render_regional_intelligence_map(
    *,
    district_filter: str | None = None,
    tehsil_filter: str | None = None,
    crop_filter: str | None = None,
    key_prefix: str = "rmap",
) -> None:
    st.markdown("### 🗺️ Regional Agricultural Intelligence Map (Anonymized)")
    st.caption(
        "All layers are aggregated strictly to district centroids. "
        "Exact farmer GPS coordinates, names, phone numbers, and CNICs are never exposed."
    )

    layer = st.selectbox(
        "Select Map Layer",
        [l[0] for l in MAP_LAYERS],
        format_func=lambda k: dict(MAP_LAYERS)[k],
        key=f"{key_prefix}_layer",
    )

    base = _district_coords_and_climate()
    reg = get_regional_registration_aggregates(district_id=district_filter, tehsil=tehsil_filter, crop_id=crop_filter)
    reg_by_dist = {row["district_id"]: row for row in reg["by_district"]}
    pests = list_anonymized_pest_reports(district_id=district_filter, tehsil=tehsil_filter, crop_id=crop_filter)
    reqs = list_support_requests(district_id=district_filter)
    visits = list_field_visits(district_id=district_filter)

    rows = []
    districts = [district_filter] if district_filter in base else list(base.keys())
    for did in districts:
        info = base[did]
        d_reg = reg_by_dist.get(did, {})
        if layer == "crop_distribution":
            val = float(d_reg.get("registered_acres", 0.0))
            label = f"{val:.1f} registered ac ({d_reg.get('registered_farmers', 0)} farmers)"
            color_scale = [[0.0, "#C8DAC0"], [1.0, "#143E30"]]
            unit = "Registered ac"
        elif layer == "rainfall_weather":
            val = float(info["annual_rain_mm"])
            label = f"{val:.0f} mm/yr (NASA POWER 2006–2025)"
            color_scale = [[0.0, "#E7D8B1"], [1.0, "#1F6F8B"]]
            unit = "mm/yr"
        elif layer == "heat_risks":
            val = float(info["heat_days_40c"])
            label = f"{val:.1f} days/yr ≥40°C (NASA POWER 2006–2025)"
            color_scale = [[0.0, "#2E7D32"], [0.5, "#F9A825"], [1.0, "#C62828"]]
            unit = "Days ≥40°C/yr"
        elif layer == "water_stress":
            val = float(d_reg.get("water_stress_reports", 0))
            label = f"{int(val)} limited/rainfed farmer report(s)"
            color_scale = [[0.0, "#E8F0E3"], [1.0, "#B85C00"]]
            unit = "Reports"
        elif layer == "pest_reports":
            val = float(sum(1 for p in pests if p["district_id"] == did))
            label = f"{int(val)} anonymized pest/disease report(s)"
            color_scale = [[0.0, "#E8F0E3"], [1.0, "#9E2A2B"]]
            unit = "Reports"
        elif layer == "support_requests":
            val = float(sum(1 for r in reqs if r["district_id"] == did))
            label = f"{int(val)} farmer support request(s)"
            color_scale = [[0.0, "#E8F0E3"], [1.0, "#6E5A44"]]
            unit = "Requests"
        else:  # extension_activity
            val = float(sum(1 for v in visits if v["district_id"] == did))
            label = f"{int(val)} recorded field visit(s)"
            color_scale = [[0.0, "#E8F0E3"], [1.0, "#1B5E20"]]
            unit = "Visits"

        rows.append({
            "District": info["district"],
            "lat": info["lat"],
            "lon": info["lon"],
            "Value": val,
            "Hover": f"<b>{info['district']}</b><br>{dict(MAP_LAYERS)[layer]}: <b>{label}</b><br><i>District centroid only — no farmer GPS</i>",
        })

    df = pd.DataFrame(rows)
    if df.empty:
        st.info("No data matching the selected filters.")
        return

    max_val = max(float(df["Value"].max()), 1.0)
    sizes = [22 + (float(v) / max_val) * 36 for v in df["Value"]]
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
                size=sizes,
                color=df["Value"],
                colorscale=color_scale,
                colorbar=dict(title=unit, thickness=14),
                opacity=0.88,
            ),
        )
    )
    fig.update_layout(
        map=dict(style="open-street-map", center=dict(lat=30.7, lon=72.9), zoom=5.7),
        margin=dict(l=0, r=0, t=8, b=0),
        height=420,
    )
    st.plotly_chart(fig, use_container_width=True)
    st.dataframe(df[["District", "Value"]].rename(columns={"Value": unit}), use_container_width=True, hide_index=True)
