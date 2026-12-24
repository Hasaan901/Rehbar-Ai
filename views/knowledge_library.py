"""Compact read-only crop catalog; exposes facts and limitations without ranking."""
from calendar import month_abbr
from html import escape
import streamlit as st

from services.knowledge_base import KnowledgeBaseError, load_knowledge_base
from ui.translations import canonical_language, t


def render_knowledge_library(language: str) -> None:
    if language in {"ur", "pa"}:
        st.markdown('''<style>
        [data-testid="stMain"] [data-testid="stExpander"],
        [data-testid="stMain"] [data-testid="stExpander"] summary,
        [data-testid="stMain"] [data-testid="stExpander"] p,
        [data-testid="stMain"] [data-testid="stExpander"] h1,
        [data-testid="stMain"] [data-testid="stExpander"] h2,
        [data-testid="stMain"] [data-testid="stExpander"] h3,
        [data-testid="stMain"] [data-testid="stExpander"] [data-testid="stMarkdownContainer"],
        [data-testid="stMain"] [data-testid="stExpander"] [data-testid="stVerticalBlock"],
        [data-testid="stMain"] [data-testid="stExpander"] [data-testid="stCaptionContainer"] {
          direction:rtl;text-align:right;font-family:"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif;
          letter-spacing:normal;line-height:1.9;
        }
        [data-testid="stMain"] [data-testid="stExpander"] code,
        [data-testid="stMain"] [data-testid="stExpander"] a {direction:ltr;unicode-bidi:isolate;}
        </style>''', unsafe_allow_html=True)
    with st.expander(t(language, "knowledge_library"), expanded=False):
        st.caption(t(language, "knowledge_intro"))
        try:
            kb = load_knowledge_base()
        except KnowledgeBaseError:
            st.error(t(language, "knowledge_unavailable"))
            return
        lang = canonical_language(language)
        for crop in kb.list_supported_crops():
            name = crop["names"].get(lang) or crop["names"]["en"]
            season_names = ", ".join(t(language, f"season_{season.capitalize()}") for season in crop["mvp_supported_seasons"])
            with st.container(border=True):
                st.markdown(f"### {escape(name)} · <code>{escape(crop['crop_id'])}</code>", unsafe_allow_html=True)
                st.caption(f"{t(language,'knowledge_season')}: {season_names}")
                if crop.get("crop_scope"):
                    st.caption(crop["crop_scope"])
                note = crop["cultivation_notes"].get(lang, crop["cultivation_notes"]["en"])
                st.write(note)
                windows = crop["growing_windows"]
                if windows:
                    st.markdown(f"**{t(language,'knowledge_windows')}:**")
                    for window in windows:
                        sowing = window.get("sowing")
                        if sowing:
                            fmt = lambda md: f"{md[1]:02d} {month_abbr[md[0]]}"
                            season_key = "season_spring" if window["season"] == "spring" else "season_" + window["season"].capitalize()
                            dates = f"{fmt(sowing['start'])} – {fmt(sowing['end'])}"
                            text_direction = "rtl" if lang in {"ur", "pa"} else "ltr"
                            text_alignment = "right" if lang in {"ur", "pa"} else "left"
                            st.markdown(f"<div dir='{text_direction}' style='text-align:{text_alignment}'>{escape(t(language, season_key))} · <bdi dir='ltr'>{escape(dates)}</bdi></div>", unsafe_allow_html=True)
                            source_years = [str(kb.get_source(source_id).get("publication_date")) for source_id in window.get("source_ids", []) if kb.get_source(source_id).get("publication_date")]
                            region = window.get("regional_zone")
                            limitation = " · ".join(part for part in (region, ", ".join(source_years)) if part)
                            if limitation or window.get("variety_assumption"):
                                st.caption(" ".join(part for part in (t(language, "knowledge_window_scope"), limitation) if part))
                        else:
                            st.write(t(language, "knowledge_unavailable"))
                else:
                    st.write(f"**{t(language,'knowledge_windows')}:** {t(language,'knowledge_unavailable')}")
                temperature = crop["temperature"]["value"]
                if isinstance(temperature, dict) and "germination_optimum_c" in temperature:
                    temp_text = t(language, "temperature_maize").format(
                        germ_min=temperature["germination_optimum_c"][0], germ_max=temperature["germination_optimum_c"][1],
                        day_min=temperature["development_daytime_optimum_c"][0], day_max=temperature["development_daytime_optimum_c"][1],
                        night_min=temperature["development_nighttime_optimum_c"][0], night_max=temperature["development_nighttime_optimum_c"][1],
                        above=temperature["yield_reduction_note_above_c"])
                    st.write(f"**{t(language,'knowledge_temperature')}:** {temp_text}")
                elif isinstance(temperature, dict) and temperature.get("whole_period_suitable_range_c"):
                    low, high = temperature["whole_period_suitable_range_c"]
                    st.markdown(f"**{t(language,'knowledge_temperature')}:** <bdi dir='ltr'>{low}–{high} °C</bdi>", unsafe_allow_html=True)
                    st.caption(temperature.get("metric_detail", temperature.get("metric", "")))
                else:
                    st.write(f"**{t(language,'knowledge_temperature')}:** {t(language,'knowledge_unavailable')}")
                water = crop["water"]["value"]
                soil = crop["soil"]["value"]
                water_value = water.get("seasonal_crop_water_need_mm")
                if isinstance(water_value, dict):
                    water_label = f"{water_value['min']}–{water_value['max']} {water_value['unit']}"
                    st.markdown(f"**{t(language,'knowledge_water')}:** <bdi dir='ltr'>{escape(water_label)}</bdi> · {t(language,'water_total_crop_need')}", unsafe_allow_html=True)
                    st.caption(t(language, "water_transfer_limit"))
                else:
                    st.write(f"**{t(language,'knowledge_water')}:** {t(language,'knowledge_unavailable')}")
                local_et = water.get("measured_central_punjab_et_mm")
                if isinstance(local_et, dict) and "value" in local_et:
                    st.markdown(f"**{t(language,'knowledge_et')}:** <bdi dir='ltr'>{local_et['value']} mm/season</bdi>", unsafe_allow_html=True)
                    st.caption(local_et.get("experimental_scope", ""))
                elif isinstance(local_et, dict) and "local_variety" in local_et:
                    st.markdown(f"**{t(language,'knowledge_et')}:** <bdi dir='ltr'>{local_et['local_variety']['value']} local / {local_et['hybrid_2015_17']['value']} hybrid mm/season</bdi>", unsafe_allow_html=True)
                    st.caption(local_et.get("experimental_scope", ""))
                soil_display = soil.get("texture") or soil.get("drainage") or t(language, "knowledge_unavailable")
                st.write(f"**{t(language,'knowledge_soil')}:** {soil_display}")
                if soil.get("ph_range"):
                    lo, hi = soil["ph_range"]
                    st.markdown(f"pH: <bdi dir='ltr'>{lo}–{hi}</bdi>", unsafe_allow_html=True)
                st.caption(t(language, "knowledge_not_ranking"))
                source_ids = sorted({source_id for evidence in crop["evidence"].values() for source_id in evidence.get("source_ids", [])})
                if source_ids:
                    st.caption(f"{t(language,'knowledge_source')}:")
                    for source_id in source_ids:
                        source = kb.get_source(source_id)
                        st.markdown(f"[{escape(source['title'])}]({source['url']})")
                statuses = sorted({ev["status"] for ev in crop["evidence"].values()})
                st.caption(f"{t(language,'knowledge_evidence')}: " + ", ".join(t(language, "evidence_" + item) for item in statuses))
