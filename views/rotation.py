"""Farmer-facing deterministic rotation comparison interface."""
from __future__ import annotations

from calendar import month_abbr
from datetime import datetime, timezone
from decimal import Decimal
import html
import json
import math
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

import config
from models.crop_identity import RECOMMENDATION_CROP_IDS
from models.farm_profile import ProfileValidationError
from models.rotation import FarmContextSnapshot
from services.knowledge_base import KnowledgeBaseError, load_knowledge_base
from services.rotation_service import (compare_farm_rotation, export_rotation_result,
                                      get_validated_active_farm, load_demo_scenario,
                                      load_offline_climate_context)
from ui.translations import canonical_language, t
from views.knowledge_library import render_knowledge_library

_FACTOR_ORDER = ("climate", "water", "soil", "profitability", "rotation")


def _language_key(language: str, key: str) -> str:
    return t(language, key)


def _crop_name(crop: dict[str, Any], language: str) -> str:
    return str(crop.get("names", {}).get(canonical_language(language), crop.get("names", {}).get("en", crop["crop_id"])))


def _crop_context(farm: FarmContextSnapshot, language: str, kb: Any) -> None:
    previous = farm.previous_crop_id
    previous_name = (farm.previous_crop_other if previous == "other" and farm.previous_crop_other else
                     t(language, f"crop_{previous}") if f"crop_{previous}" in __import__("ui.translations", fromlist=["TRANSLATIONS"]).TRANSLATIONS[canonical_language(language)] else previous)
    season_name = t(language, "season_Rabi" if farm.next_season == "rabi" else "season_Kharif")
    st.subheader(t(language, "rotation_farm_summary"))
    left, middle, right = st.columns(3)
    left.write(f"**{farm.farm_name}** · {config.PILOT_DISTRICTS.get(farm.district_id, farm.district_id)}")
    middle.write(f"{t(language, 'rotation_acreage')}: {farm.acreage}")
    right.write(f"{t(language, 'rotation_season')}: {season_name}")
    left, middle, right = st.columns(3)
    left.write(f"{t(language, 'rotation_previous_crop')}: {previous_name}")
    irrigation = t(language, f"rotation_irrigation_{farm.irrigation_access}")
    soil = t(language, f"rotation_soil_{farm.soil_texture}")
    middle.write(f"{t(language, 'rotation_irrigation')}: {irrigation}")
    right.write(f"{t(language, 'rotation_soil')}: {soil} · {t(language, 'rotation_ph')}: {farm.soil_ph or t(language, 'rotation_missing_pH')}")
    try:
        per_acre = Decimal(str(farm.seasonal_budget_pkr)) / Decimal(farm.acreage)
        st.caption(f"{t(language, 'rotation_budget')}: {farm.seasonal_budget_pkr:,} · {t(language, 'rotation_budget_per_acre')}: {per_acre:,.2f}")
    except (ArithmeticError, ValueError):
        st.caption(f"{t(language, 'rotation_budget')}: {farm.seasonal_budget_pkr:,}")


def _control_fingerprint(farm: FarmContextSnapshot, *, intended: str, mode: str, district_fallback: bool,
                         demo_enabled: bool, acknowledged: bool, assumptions: list[dict[str, Any]]) -> str:
    from engine.rotation import canonical_dependency_fingerprint, load_comparison_policy
    from services.knowledge_base import load_knowledge_base
    kb = load_knowledge_base()
    policy = load_comparison_policy()
    return canonical_dependency_fingerprint({"farm":farm.to_dict(),"active_farm_identity":farm.profile_id,
        "intended_crop_id":intended,"analysis_mode":mode,"district_fallback":district_fallback,
        "demo_enabled":demo_enabled,"acknowledged":acknowledged,"assumptions":assumptions,
        "knowledge":{"crops":kb.crops,"sources":kb.sources,"rotation":kb.rotation},"effective_policy":policy})


def _reason_text(language: str, reason: str) -> str:
    keys = {
        "NO_ACTIVE_FARM": "rotation_need_farm", "UNSUPPORTED_AGRONOMIC_COMPUTATION": "rotation_status_evidence",
        "CLIMATE_DATA_UNAVAILABLE": "rotation_climate_required", "CLIMATE_LOCATION_MISMATCH": "rotation_reason_climate_location",
        "CLIMATE_DATA_INSUFFICIENT": "rotation_reason_climate_insufficient",
        "CLIMATE_REPORTING_WINDOW_MISMATCH": "rotation_reason_climate_window",
        "CLIMATE_DATASET_INVALID": "rotation_reason_climate_identity",
        "UNSUPPORTED_SEASON": "rotation_reason_scope", "NO_CANDIDATES": "rotation_reason_scope",
        "STALE_COMPARISON": "rotation_result_stale",
        "BASELINE_OUTSIDE_MVP_SCOPE": "rotation_out_of_scope", "ASSUMPTION_NOT_ACKNOWLEDGED": "rotation_scenario_required",
        "ESSENTIAL_FACTOR_MISSING": "rotation_essential_missing", "NO_COMMON_COMPARABLE_FACTORS": "rotation_no_common",
        "INSUFFICIENT_WEIGHT_COVERAGE": "rotation_coverage_low", "INSUFFICIENT_CANDIDATES": "rotation_no_common",
    }
    return t(language, keys.get(reason, "rotation_status_unavailable"))


def _render_climate_context(language: str, context: dict[str, Any] | None) -> None:
    st.subheader(t(language, "rotation_climate_context"))
    if not context or not context.get("available"):
        st.info(t(language, "rotation_climate_missing"))
        return
    if context.get("location_substitution", {}).get("used"):
        st.warning(t(language, "rotation_district_limitation"))
    st.caption(f"{t(language, 'rotation_climate_dataset')}: {context.get('dataset_identity')} · {t(language, 'rotation_source')}: {context.get('data_source')}")
    st.caption(f"{t(language, 'rotation_climate_location')}: {context.get('selected_location')} · {t(language, 'rotation_location_type')}: {t(language, 'rotation_location_' + str(context.get('location_type')), t(language, 'rotation_provenance_unavailable'))}")
    st.caption(f"{t(language, 'rotation_climate_period')}: {context.get('period_start')}–{context.get('period_end')} · {t(language, 'rotation_retrieved')}: {context.get('retrieved_at') or '—'}")
    cols = st.columns(4)
    cols[0].metric(t(language, "rotation_historical_coverage"), f"{context.get('historical_coverage_pct', 0):.1f}%")
    cols[1].metric(t(language, "rotation_reporting_window"), t(language, "season_Rabi" if context.get("season_id", "").startswith("rabi") else "season_Kharif"))
    cols[2].metric(t(language, "rotation_complete_periods"), str(context.get("complete_period_count", 0)))
    rain = context.get("historical_precipitation_mean_mm")
    cols[3].metric(t(language, "rotation_historical_rain"), f"{rain:.1f}" if isinstance(rain, (int, float)) else "—")
    temp = context.get("historical_temperature_mean_c")
    st.caption(f"{t(language, 'rotation_historical_temp')}: {temp:.1f} °C" if isinstance(temp, (int, float)) else f"{t(language, 'rotation_historical_temp')}: —")
    st.caption(t(language, "rotation_reporting_limit"))
    st.caption(t(language, "rotation_climate_limit"))


def _scenario_controls(language: str, candidates: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]], bool, bool]:
    try:
        demo = load_demo_scenario()
    except ValueError as exc:
        st.error(t(language, "rotation_error"))
        st.caption(str(exc))
        return {}, [], False, False
    st.markdown(f"**{t(language, 'rotation_demo_title')}**")
    st.warning(t(language, "rotation_demo_notice"))
    language_id = canonical_language(language)
    enabled = bool(st.session_state.get("rotation_demo_enabled_state", False))
    enabled_key = f"rotation_demo_enabled_widget_{language_id}"
    if enabled_key not in st.session_state:
        st.session_state[enabled_key] = enabled
    enabled = st.checkbox(t(language, "rotation_demo_enable"), key=enabled_key)
    st.session_state.rotation_demo_enabled_state = enabled
    scores_by_key = {(item["crop_id"], item["factor_id"]): item for item in demo["assumptions"]}
    assumption_rows: list[dict[str, Any]] = []
    candidate_ids = [crop["crop_id"] for crop in candidates]
    if enabled:
        for crop_id in candidate_ids:
            crop = next(item for item in candidates if item["crop_id"] == crop_id)
            name = _crop_name(crop, language)
            with st.expander(name, expanded=False):
                cols = st.columns(2)
                for i, factor in enumerate(("climate", "water", "soil", "rotation")):
                    base = scores_by_key[(crop_id, factor)]
                    state_key = f"rotation_include_{crop_id}_{factor}_state"
                    key = f"rotation_include_{crop_id}_{factor}_{language_id}"
                    use_default = bool(st.session_state.get(state_key, True))
                    if key not in st.session_state:
                        st.session_state[key] = use_default
                    use = st.checkbox(t(language, "rotation_use_score"), key=key)
                    st.session_state[state_key] = use
                    score_state_key = f"rotation_score_{crop_id}_{factor}_state"
                    score_key = f"rotation_score_{crop_id}_{factor}_{language_id}"
                    score_default = int(st.session_state.get(score_state_key, base["score"]))
                    if score_key not in st.session_state:
                        st.session_state[score_key] = score_default
                    value = st.slider(f"{t(language, f'rotation_factor_{factor}')} · {t(language, 'rotation_score')}",
                                      min_value=0, max_value=100, key=score_key, disabled=not use)
                    st.session_state[score_state_key] = value
                    # Provenance describes the current value, not the widget's language.
                    # Restoring the original value restores its original provenance.
                    original_provenance = base.get("provenance_type", demo["provenance_type"])
                    edited = value != base["score"]
                    provenance = "user_supplied" if edited else original_provenance
                    cols[i % 2].caption(f"{t(language, 'rotation_assumption_provenance')} · {t(language, 'rotation_provenance_' + provenance)}")
                    if use:
                        assumption_rows.append({
                            **base, "score": value, "scenario_id": demo["scenario_id"],
                            "scenario_version": demo["scenario_version"], "provenance_type": provenance,
                            "rationale": ("User-edited hypothetical preference; not agricultural evidence."
                                          if edited else base.get("rationale", demo["rationale"])),
                            "limitations": base.get("limitations", demo["limitations"]),
                        })
        acknowledged_default = bool(st.session_state.get("rotation_acknowledged_state", False))
        ack_key = f"rotation_acknowledged_widget_{language_id}"
        if ack_key not in st.session_state:
            st.session_state[ack_key] = acknowledged_default
        acknowledged = st.checkbox(t(language, "rotation_ack"), key=ack_key)
        st.session_state.rotation_acknowledged_state = acknowledged
    else:
        acknowledged = False
        st.info(t(language, "rotation_scenario_required"))
    return demo, assumption_rows, enabled, acknowledged


def _render_candidate_evidence(language: str, crop: dict[str, Any], farm: FarmContextSnapshot,
                               candidate: dict[str, Any], kb: Any) -> None:
    """Show catalog observations, not an inference about this farm's suitability."""
    with st.expander(f"{t(language, 'rotation_source_facts')} — {_crop_name(crop, language)}"):
        st.caption(t(language, "rotation_descriptive_only"))
        scope = crop.get("geographical_scope", {})
        st.caption(t(language, "rotation_original_scope"))
        st.write(scope.get("district_note", ""))
        st.markdown(f"**{t(language, 'knowledge_windows')}**")
        windows = [w for w in crop.get("growing_windows", [])
                   if w.get("season") == farm.next_season and w.get("mvp_eligible")]
        if not windows:
            st.write(t(language, "knowledge_unavailable"))
        for window in windows:
            sowing = window.get("sowing")
            if sowing:
                start, end = sowing["start"], sowing["end"]
                dates = f"{start[1]:02d} {month_abbr[start[0]]} – {end[1]:02d} {month_abbr[end[0]]}"
                st.markdown(f"<bdi dir='ltr'>{html.escape(dates)}</bdi>", unsafe_allow_html=True)
            else:
                st.write(t(language, "knowledge_unavailable"))
            st.caption(t(language, "rotation_original_detail"))
            st.caption(window.get("variety_assumption", ""))
            st.caption(t(language, "knowledge_window_scope"))
        st.markdown(f"**{t(language, 'knowledge_water')}**")
        water = crop["water"]["value"]
        need = water.get("seasonal_crop_water_need_mm")
        if isinstance(need, dict):
            st.write(f"{need['min']}–{need['max']} {need['unit']} · {t(language, 'water_total_crop_need')}")
            st.caption(t(language, "water_transfer_limit"))
        else:
            st.write(t(language, "knowledge_unavailable"))
        st.caption(t(language, "rotation_next_water"))
        st.markdown(f"**{t(language, 'knowledge_soil')}**")
        soil = crop["soil"]["value"]
        preferences = [soil[key] for key in ("texture", "drainage", "restriction_type", "ph_range_type", "salinity_note") if soil.get(key)]
        if preferences:
            soil_key = {"maize": "rotation_soil_maize_detail", "mung_bean": "rotation_soil_mung_detail"}.get(crop["crop_id"])
            if soil_key and canonical_language(language) != "en":
                st.write(t(language, soil_key))
            st.caption(t(language, "rotation_original_detail"))
            for preference in preferences:
                st.write(preference)
            if soil.get("ph_range"):
                lo, hi = soil["ph_range"]
                st.write(f"pH {lo}–{hi}")
        else:
            st.write(t(language, "soil_unknown_note"))
        st.caption(t(language, "rotation_no_suitability"))
        st.markdown(f"**{t(language, 'rotation_pair_context')}**")
        rules = candidate.get("rotation_considerations", [])
        if rules:
            for rule in rules:
                st.write(rule.get("description", {}).get(canonical_language(language), rule.get("description", {}).get("en", "")))
                st.caption(t(language, "rotation_original_detail"))
                st.caption(rule.get("applicability_limitations", ""))
        else:
            st.write(t(language, "rotation_note"))
        source_ids = {sid for ev in crop["evidence"].values() for sid in ev.get("source_ids", [])}
        source_ids.update(sid for rule in rules for sid in rule.get("source_ids", []))
        source_ids.update(sid for window in windows for sid in window.get("source_ids", []))
        st.caption(t(language, "knowledge_source"))
        for sid in sorted(source_ids):
            source = kb.get_source(sid)
            st.markdown(f"[{html.escape(source['title'])}]({source['url']})")


def _render_evidence_next_actions(language: str, result: dict[str, Any]) -> None:
    farm = result["farm_context"]
    st.subheader(t(language, "rotation_next_steps"))
    keys = ["rotation_next_water", "rotation_next_variety"]
    if farm.get("soil_texture") == "unknown" or farm.get("soil_ph") is None:
        keys.append("rotation_next_soil")
    if not (result.get("climate_context") or {}).get("available") or any(
            reason.startswith("CLIMATE_") for reason in result.get("blocking_reason_codes", [])):
        keys.append("rotation_next_climate")
    keys.extend(("rotation_next_adviser", "rotation_next_economics"))
    for key in keys:
        st.write(t(language, key))


def _render_candidates(language: str, farm: FarmContextSnapshot, result: dict[str, Any], kb: Any) -> None:
    st.subheader(t(language, "rotation_candidates"))
    st.caption(t(language, "rotation_rabi_scope" if farm.next_season == "rabi" else "rotation_kharif_scope"))
    st.caption(t(language, "rotation_scope_only"))
    candidate_results = result.get("candidate_results", [])
    columns = st.columns(max(1, len(candidate_results)))
    for i, candidate in enumerate(candidate_results):
        crop = kb.get_crop(candidate["crop_id"])
        with columns[i % len(columns)]:
            with st.container(border=True):
                role_key = "rotation_baseline" if candidate.get("transition", {}).get("role") == "baseline" else "rotation_alternative"
                st.markdown(f"### {_crop_name(crop, language)}")
                st.caption(f"{t(language, role_key)} · {html.escape(candidate['crop_id'])}")
                st.caption(f"{t(language, 'rotation_family')}: {t(language, 'rotation_family_' + str(crop.get('crop_family')).lower(), '—')}")
                prev_id = farm.previous_crop_id
                previous_name = (farm.previous_crop_other if prev_id == "other" and farm.previous_crop_other else
                                 t(language, f"crop_{prev_id}") if f"crop_{prev_id}" in __import__("ui.translations", fromlist=["TRANSLATIONS"]).TRANSLATIONS[canonical_language(language)] else t(language, "rotation_previous_unknown"))
                st.write(f"{t(language, 'rotation_transition')}: {previous_name} → {_crop_name(crop, language)}")
                if result.get("analysis_mode") == "hypothetical_scenario" and candidate.get("scenario_index") is not None:
                    st.metric(t(language, "rotation_scenario_index"), f"{candidate['scenario_index']:.1f} / 100")
                else:
                    st.caption(t(language, "rotation_score_unavailable"))
                notes = crop.get("cultivation_notes", {}).get(canonical_language(language), crop.get("cultivation_notes", {}).get("en", ""))
                if notes:
                    st.write(notes)
                if candidate.get("rotation_considerations"):
                    for rule in candidate["rotation_considerations"]:
                        description = rule.get("description", {}).get(canonical_language(language), rule.get("description", {}).get("en", ""))
                        st.caption(description)
                        st.caption(t(language, "rotation_pair_context"))
                else:
                    st.caption(t(language, "rotation_no_pair_rule"))
                st.caption(t(language, "rotation_no_suitability"))


def _render_factor_table(language: str, result: dict[str, Any], kb: Any) -> None:
    st.subheader(t(language, "rotation_factors"))
    rows = []
    for factor in _FACTOR_ORDER:
        for candidate in result.get("candidate_results", []):
            assessment = candidate["factor_assessments"][factor]
            crop = kb.get_crop(candidate["crop_id"])
            name = _crop_name(crop, language)
            score = assessment.get("score")
            if score is None:
                display = t(language, "rotation_profit_unavailable") if factor == "profitability" else t(language, "rotation_score_unavailable")
            else:
                display = f"{score:g} / 100 · {t(language, 'rotation_provenance_' + str(assessment.get('provenance_type')), t(language, 'rotation_provenance_unavailable'))}"
            rows.append({t(language, "rotation_factor"): t(language, "rotation_factor_" + factor),
                         t(language, "rotation_candidates"): name,
                         t(language, "rotation_weight"): f"{assessment.get('original_weight', 0):g}",
                         t(language, "rotation_score"): display,
                         t(language, "rotation_source_facts"): ", ".join(assessment.get("source_ids", [])) or "—"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    if result.get("analysis_mode") == "hypothetical_scenario":
        st.caption(f"{t(language, 'rotation_comparable_factors')}: {', '.join(t(language, 'rotation_factor_' + factor) for factor in result.get('comparable_factor_ids', [])) or '—'}")
        st.caption(f"{t(language, 'rotation_evaluated_coverage')}: {result.get('evaluated_weight_coverage', 0):.0f}% · {t(language, 'rotation_sourced_coverage')}: {result.get('sourced_computational_coverage', 0):.0f}% · {t(language, 'rotation_hypothetical_coverage')}: {result.get('hypothetical_coverage', 0):.0f}%")


def _render_result(language: str, result: dict[str, Any], kb: Any) -> None:
    st.subheader(t(language, "rotation_status_unavailable") if result.get("ranking_status") in {"ranking_unavailable", "unranked_evidence_first"} else t(language, "rotation_status_scenario"))
    mode = result.get("analysis_mode")
    if mode == "evidence_first":
        st.info(t(language, "rotation_status_evidence"))
    elif result.get("ranking_status") == "no_clear_scenario_leader":
        st.warning(t(language, "rotation_status_no_leader"))
    elif result.get("ranking_status") == "sensitive_scenario":
        st.warning(t(language, "rotation_sensitivity_changed"))
    elif result.get("scenario_leader"):
        crop = kb.get_crop(result["scenario_leader"])
        st.info(f"{t(language, 'rotation_status_leader')}: {_crop_name(crop, language)}")
    else:
        st.warning(t(language, "rotation_status_unavailable"))
    if mode == "hypothetical_scenario":
        st.warning(t(language, "rotation_results_hypothetical"))
        scenario_rows = []
        for candidate in result.get("candidate_results", []):
            if candidate.get("scenario_index") is not None:
                crop = kb.get_crop(candidate["crop_id"])
                scenario_rows.append({"crop": _crop_name(crop, language), "index": candidate["scenario_index"]})
        if scenario_rows:
            fig = px.bar(scenario_rows, x="crop", y="index", range_y=[0, 100],
                         labels={"crop": t(language, "rotation_candidates"), "index": t(language, "rotation_scenario_index")},
                         title=t(language, "rotation_scenario_index"), color_discrete_sequence=["#9a6b38"])
            st.plotly_chart(fig, use_container_width=True)
    blocking = result.get("blocking_reason_codes", [])
    if blocking:
        with st.container(border=True):
            st.markdown(f"**{t(language, 'rotation_abstention')}**")
            for reason in blocking:
                st.write(_reason_text(language, reason))
    if result.get("warning_codes"):
        for warning in result["warning_codes"]:
            if warning == "BASELINE_OUTSIDE_MVP_SCOPE":
                st.warning(t(language, "rotation_out_of_scope"))
            elif warning == "PREVIOUS_CROP_UNRESOLVED":
                st.info(t(language, "rotation_unknown_previous_note"))
            elif warning == "ECONOMIC_ASSESSMENT_PENDING":
                st.caption(t(language, "rotation_profit_unavailable"))
            elif warning == "INCONSISTENT_FACTOR_PROVENANCE":
                st.warning(t(language, "rotation_reason_provenance"))
            elif warning.startswith("CLIMATE_"):
                st.warning(_reason_text(language, warning))
            elif warning == "UNKNOWN_IRRIGATION":
                st.info(t(language, "rotation_unknown_irrigation"))
            elif warning == "UNKNOWN_SOIL":
                st.info(t(language, "rotation_unknown_soil"))
            elif warning == "NO_CLEAR_SCENARIO_LEADER":
                policy = result.get("sensitivity_report") or {}
                margin = policy.get("near_tie_margin_index_points", 5)
                st.warning(t(language, "rotation_near_tie").format(points=margin))
    if result.get("candidate_results"):
        if result.get("baseline_status") == "not_decided":
            st.info(t(language, "rotation_not_decided_note"))
        _render_candidates(language, result["farm_context"] and FarmContextSnapshot(**result["farm_context"]), result, kb)
        _render_factor_table(language, result, kb)
        if mode == "evidence_first":
            farm = FarmContextSnapshot(**result["farm_context"])
            for candidate in result["candidate_results"]:
                _render_candidate_evidence(language, kb.get_crop(candidate["crop_id"]), farm, candidate, kb)
            _render_evidence_next_actions(language, result)
    sensitivity = result.get("sensitivity_report")
    if sensitivity:
        st.subheader(t(language, "rotation_sensitivity"))
        st.caption(t(language, "rotation_sensitivity_policy").format(points=sensitivity.get("perturbation_points", 0), count=sensitivity.get("evaluated_perturbation_count", 0)))
        if sensitivity.get("sensitive"):
            st.warning(t(language, "rotation_sensitivity_changed"))
        elif sensitivity.get("leader_stable_under_tested_perturbations") is True:
            st.info(t(language, "rotation_sensitivity_stable"))
    if result.get("comparison_id"):
        payload = export_rotation_result(result)
        st.download_button(t(language, "rotation_export"), json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False),
                           file_name="kisan_rotation_comparison.json", mime="application/json")
        st.caption(t(language, "rotation_export_note"))


def _invalidate_stored_comparison() -> None:
    """Retain the stale marker, never an accepted leader from old inputs."""
    stored = st.session_state.get("rotation_result")
    if stored:
        st.session_state.rotation_result = {
            **stored,
            "ranking_status": "ranking_unavailable",
            "scenario_leader": None,
            "blocking_reason_codes": sorted(set(stored.get("blocking_reason_codes", ())) | {"STALE_COMPARISON"}),
        }
        st.session_state.rotation_result_control_fingerprint = None
        st.session_state.pop("rotation_generated_at", None)


def render(language: str, *, owner_id: str | None = None) -> None:
    rtl = canonical_language(language) in {"ur", "pa"}
    if rtl:
        st.markdown("<style>[data-testid='stMain']{direction:rtl;text-align:right}[data-testid='stMain'] bdi,[data-testid='stMain'] code{direction:ltr;unicode-bidi:isolate}</style>", unsafe_allow_html=True)
    st.markdown(f"<div class='eyebrow'>{html.escape(t(language, 'nav_rotation'))} · M05</div>", unsafe_allow_html=True)
    st.title(t(language, "rotation_plan_title"))
    st.write(t(language, "rotation_plan_intro"))
    try:
        farm = get_validated_active_farm(owner_id=owner_id)
        kb = load_knowledge_base()
    except (ProfileValidationError, KnowledgeBaseError, OSError, ValueError):
        _invalidate_stored_comparison()
        st.error(t(language, "rotation_error"))
        render_knowledge_library(language)
        return
    if farm is None:
        _invalidate_stored_comparison()
        st.info(t(language, "rotation_no_active"))
        if st.button(t(language, "rotation_open_farm"), key="rotation_open_farm_button"):
            st.session_state.page = "farm_profile"
            st.session_state.navigation_page = "farm_profile"
            st.rerun()
        st.caption(t(language, "rotation_decision_support"))
        render_knowledge_library(language)
        return

    _crop_context(farm, language, kb)
    candidate_crops = kb.list_supported_crops(farm.next_season)
    all_crop_ids = [crop["crop_id"] for crop in kb.list_supported_crops()]
    options = ["not_decided", *all_crop_ids]
    domain_intended_key = "rotation_intended_crop_state"
    default_intended = st.session_state.get(domain_intended_key, "not_decided")
    if default_intended not in options:
        default_intended = "not_decided"
    intended_widget_key = f"rotation_intended_crop_widget_{canonical_language(language)}"
    if intended_widget_key not in st.session_state:
        st.session_state[intended_widget_key] = default_intended
    selected_intended = st.selectbox(t(language, "rotation_intended_crop"), options,
        key=intended_widget_key,
        format_func=lambda crop_id: t(language, "rotation_not_decided") if crop_id == "not_decided" else _crop_name(kb.get_crop(crop_id), language))
    st.session_state[domain_intended_key] = selected_intended
    mode_options = ("evidence_first", "hypothetical_scenario")
    mode_state_key = "rotation_mode_choice_state"
    if st.session_state.get(mode_state_key) not in mode_options:
        st.session_state[mode_state_key] = "evidence_first"
    mode_widget_key = f"rotation_mode_choice_widget_{canonical_language(language)}"
    if mode_widget_key not in st.session_state:
        st.session_state[mode_widget_key] = st.session_state[mode_state_key]
    mode = st.radio(t(language, "rotation_mode"), mode_options, horizontal=True,
                    key=mode_widget_key,
                    format_func=lambda option: t(language, "rotation_evidence_mode" if option == "evidence_first" else "rotation_scenario_mode"))
    st.session_state[mode_state_key] = mode
    st.caption(t(language, "rotation_evidence_default"))

    use_district_reference = False
    if farm.location_mode == "custom_coordinates":
        use_district_reference = st.checkbox(t(language, "rotation_use_district"), key="rotation_district_reference_opt_in", value=False)
        if use_district_reference:
            st.warning(t(language, "rotation_district_limitation"))

    demo, assumptions, demo_enabled, acknowledged = {}, [], False, False
    if mode == "hypothetical_scenario":
        demo, assumptions, demo_enabled, acknowledged = _scenario_controls(language, candidate_crops)

    old_result = st.session_state.get("rotation_result")
    current_control_fingerprint = None
    is_stale = False
    if old_result:
        try:
            current_climate = load_offline_climate_context(farm, use_district_reference=use_district_reference)
            current_dependencies = compare_farm_rotation(farm, intended_crop_id=selected_intended,
                analysis_mode=mode, climate_context=current_climate, scenario=demo if mode == "hypothetical_scenario" else None,
                scenario_assumptions=assumptions if mode == "hypothetical_scenario" else (),
                assumptions_acknowledged=acknowledged)
            current_control_fingerprint = current_dependencies.get("input_fingerprint")
            is_stale = ("STALE_COMPARISON" in old_result.get("blocking_reason_codes", ())
                        or current_control_fingerprint != old_result.get("input_fingerprint"))
        except (ProfileValidationError, KnowledgeBaseError, OSError, ValueError, TypeError, ArithmeticError):
            is_stale = True
    if is_stale:
        _invalidate_stored_comparison()
        st.warning(t(language, "rotation_result_stale"))
    baseline_result = compare_farm_rotation(farm, intended_crop_id=selected_intended,
        analysis_mode="evidence_first", climate_context=None)
    if st.button(t(language, "rotation_compare"), type="primary", key="rotation_compare_button"):
        try:
            climate_context = load_offline_climate_context(farm, use_district_reference=use_district_reference)
            scenario = demo if mode == "hypothetical_scenario" else None
            result = compare_farm_rotation(
                farm, intended_crop_id=selected_intended, analysis_mode=mode,
                climate_context=climate_context, scenario=scenario,
                scenario_assumptions=assumptions if mode == "hypothetical_scenario" else (),
                assumptions_acknowledged=acknowledged,
            )
            st.session_state.rotation_result = result
            st.session_state.rotation_generated_at = datetime.now(timezone.utc).isoformat()
            st.session_state.rotation_result_control_fingerprint = result.get("input_fingerprint")
            st.session_state.rotation_selected_candidate = st.session_state.get("rotation_selected_candidate", "")
            old_result = result
            old_control = current_control_fingerprint
            is_stale = False
        except (ProfileValidationError, KnowledgeBaseError, OSError, ValueError, TypeError, ArithmeticError) as exc:
            st.error(t(language, "rotation_error"))
            st.caption(str(exc))
            old_result = None

    result_to_show = old_result if old_result and not is_stale else baseline_result
    if result_to_show is baseline_result:
        st.info(t(language, "rotation_status_evidence"))
        _render_candidates(language, farm, baseline_result, kb)
        _render_factor_table(language, baseline_result, kb)
        st.info(t(language, "rotation_next_steps"))
        st.write(" · ".join(t(language, key) for key in ("rotation_next_soil", "rotation_next_water", "rotation_next_adviser", "rotation_next_economics")))
    else:
        _render_climate_context(language, result_to_show.get("climate_context"))
        if result_to_show.get("climate_context", {}).get("location_substitution", {}).get("used"):
            st.warning(t(language, "rotation_district_limitation"))
        _render_result(language, result_to_show, kb)
    render_knowledge_library(language)
    st.caption(t(language, "rotation_decision_support"))
