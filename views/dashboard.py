"""Localized, read-only planning dashboard based on validated M07-A evidence."""
from __future__ import annotations

from collections.abc import Mapping
import streamlit as st

from services.planning_dashboard import build_planning_dashboard
from ui.translations import canonical_language, crop_label, district_label, is_rtl


_COPY = {
    "en": {
        "title": "Planning dashboard", "intro": "A current view of validated farm, climate, crop rotation and economic evidence. This page summarizes existing results; it does not calculate or recommend.",
        "farm": "Farm profile", "no_farm": "No active farm is selected. Create or select a farm in Farm Profile to begin.",
        "incomplete": "The full evidence set is not ready. Current results are hidden until their farm, climate, catalog, rotation and economic dependencies validate together.",
        "needs": "Review these prerequisites", "ready": "Current evidence validated", "summary": "Evidence coverage summary",
        "omitted": "Domains omitted from the bounded evidence summary", "no_omitted": "No evidence domains were omitted.",
        "acres": "Farm area (acres)", "budget": "Seasonal budget (PKR)", "previous": "Previous crop", "season": "Next season", "irrigation": "Irrigation access", "soil": "Soil texture", "ph": "Soil pH",
        "climate": "Climate evidence", "rotation": "Crop rotation comparison", "economics": "Economic analysis", "knowledge_base": "Agricultural knowledge",
        "coverage": "Historical coverage", "rain": "Historical precipitation mean (mm)", "temp": "Historical temperature mean (°C)", "forecast": "Forecast evidence", "forecast_window": "Forecast window", "unavailable": "Not available in current evidence",
        "ranking": "M05 comparison status", "candidates": "Candidate evidence", "scenario": "Scenario evidence", "base": "Base estimate", "sensitivity": "Sensitivity evidence", "comparison": "Crop comparison",
        "provenance": "Provenance", "sources": "Sources", "warnings": "Warnings", "limitations": "Limitations", "uncertainty": "Uncertainty", "origin": "Evidence type",
        "domain_farm_profile": "Farm profile", "domain_knowledge_base": "Agricultural knowledge", "domain_climate": "Climate", "domain_rotation": "Crop rotation", "domain_economics": "Economics",
        "origin_documented": "Documented", "origin_farmer_entered": "Farmer-entered", "origin_synthetic": "Synthetic example", "origin_forecast": "Forecast", "origin_derived": "Derived", "origin_unavailable": "Unavailable",
        "reason_no_active_farm": "Select a farm profile.", "reason_farm_changed": "Refresh the farm profile and regenerate dependent results.", "reason_climate_unavailable": "Load available historical climate evidence for the active farm.", "reason_current_rotation_required": "Run Crop Rotation for the active farm and current evidence.", "reason_stale_rotation": "Refresh Crop Rotation; its climate or knowledge dependencies changed.", "reason_current_farm_economics_required": "Complete Economics for the active farm.", "reason_stale_economics": "Refresh Economics; its farm or rotation dependencies changed.", "reason_catalog_evidence_unavailable": "Review the local agricultural knowledge catalog.", "reason_climate_provenance_missing": "Reload climate evidence with valid provenance.", "reason_evidence_unavailable_or_stale": "Review Farm Profile, Climate, Crop Rotation and Economics, then refresh stale results.",
        "need_farm_profile": "Farm Profile", "need_knowledge_base": "Agricultural knowledge", "need_climate": "Climate", "need_rotation": "Crop Rotation", "need_economics": "Economics",
        "ranking_unranked_evidence_first": "Evidence-first comparison; no numerical ranking", "ranking_ranking_unavailable": "Ranking unavailable", "ranking_no_clear_scenario_leader": "No clear scenario leader", "ranking_conditional_scenario_leader": "Conditional scenario leader under stated assumptions", "ranking_sensitive_scenario": "Scenario result is sensitive",
    },
    "ur": {
        "title": "منصوبہ بندی ڈیش بورڈ", "intro": "فارم، موسم، فصلوں کی گردش اور معاشی شواہد کا موجودہ تصدیق شدہ خلاصہ۔ یہ صفحہ موجودہ نتائج دکھاتا ہے؛ حساب یا سفارش نہیں کرتا۔",
        "farm": "فارم پروفائل", "no_farm": "کوئی فعال فارم منتخب نہیں۔ شروع کرنے کے لیے فارم پروفائل میں فارم بنائیں یا منتخب کریں۔",
        "incomplete": "مکمل شواہد ابھی تیار نہیں۔ نتائج تب تک نہیں دکھائے جائیں گے جب تک فارم، موسم، کیٹلاگ، گردش اور معاشی انحصار اکٹھے تصدیق نہ ہوں۔",
        "needs": "یہ ضروری مراحل دیکھیں", "ready": "موجودہ شواہد تصدیق شدہ", "summary": "شواہد کی دستیابی", "omitted": "حدبند خلاصے سے خارج شعبے", "no_omitted": "کوئی شعبہ خارج نہیں ہوا۔",
        "acres": "فارم کا رقبہ (ایکڑ)", "budget": "موسمی بجٹ (روپے)", "previous": "پچھلی فصل", "season": "اگلا موسم", "irrigation": "آبپاشی", "soil": "مٹی کی ساخت", "ph": "مٹی کا پی ایچ",
        "climate": "موسمی شواہد", "rotation": "فصلوں کی گردش کا موازنہ", "economics": "معاشی تجزیہ", "knowledge_base": "زرعی معلومات", "coverage": "تاریخی کوریج", "rain": "اوسط تاریخی بارش (ملی میٹر)", "temp": "اوسط تاریخی درجہ حرارت (°C)", "forecast": "پیش گوئی کے شواہد", "forecast_window": "پیش گوئی کی مدت", "unavailable": "موجودہ شواہد میں دستیاب نہیں",
        "ranking": "M05 موازنے کی حالت", "candidates": "متبادل فصلوں کے شواہد", "scenario": "منظرناموں کے شواہد", "base": "بنیادی تخمینہ", "sensitivity": "حساسیت کے شواہد", "comparison": "فصلوں کا موازنہ", "provenance": "ماخذ", "sources": "ذرائع", "warnings": "تنبیہات", "limitations": "حدود", "uncertainty": "غیر یقینی", "origin": "شواہد کی قسم",
        "domain_farm_profile": "فارم پروفائل", "domain_knowledge_base": "زرعی معلومات", "domain_climate": "موسم", "domain_rotation": "فصلوں کی گردش", "domain_economics": "معاشیات",
        "origin_documented": "دستاویزی", "origin_farmer_entered": "کسان کا درج کردہ", "origin_synthetic": "مصنوعی مثال", "origin_forecast": "پیش گوئی", "origin_derived": "اخذ کردہ", "origin_unavailable": "دستیاب نہیں",
        "reason_no_active_farm": "فارم پروفائل منتخب کریں۔", "reason_farm_changed": "فارم پروفائل تازہ کریں اور متعلقہ نتائج دوبارہ بنائیں۔", "reason_climate_unavailable": "فعال فارم کے لیے دستیاب تاریخی موسمی شواہد لوڈ کریں۔", "reason_current_rotation_required": "فعال فارم اور موجودہ شواہد کے لیے فصلوں کی گردش چلائیں۔", "reason_stale_rotation": "فصلوں کی گردش تازہ کریں؛ موسم یا زرعی معلومات بدل گئی ہیں۔", "reason_current_farm_economics_required": "فعال فارم کے لیے معاشی تجزیہ مکمل کریں۔", "reason_stale_economics": "معاشی تجزیہ تازہ کریں؛ فارم یا گردش کے انحصار بدل گئے ہیں۔", "reason_catalog_evidence_unavailable": "مقامی زرعی معلوماتی کیٹلاگ دیکھیں۔", "reason_climate_provenance_missing": "درست ماخذ کے ساتھ موسمی شواہد دوبارہ لوڈ کریں۔", "reason_evidence_unavailable_or_stale": "فارم، موسم، فصلوں کی گردش اور معاشیات دیکھ کر پرانے نتائج تازہ کریں۔",
        "need_farm_profile": "فارم پروفائل", "need_knowledge_base": "زرعی معلومات", "need_climate": "موسم", "need_rotation": "فصلوں کی گردش", "need_economics": "معاشیات",
        "ranking_unranked_evidence_first": "شواہد پر مبنی موازنہ؛ عددی درجہ بندی نہیں", "ranking_ranking_unavailable": "درجہ بندی دستیاب نہیں", "ranking_no_clear_scenario_leader": "منظرنامے کا واضح رہنما نہیں", "ranking_conditional_scenario_leader": "بیان کردہ مفروضوں کے تحت مشروط رہنما", "ranking_sensitive_scenario": "منظرنامے کا نتیجہ حساس ہے",
    },
    "pa": {
        "title": "منصوبہ بندی ڈیش بورڈ", "intro": "کھیت، موسم، فصل دی واری تے معاشی ثبوت دا تصدیق شدہ موجودہ نظارہ۔ ایہہ صفحہ موجودہ نتیجے دکھاندا اے؛ حساب یا سفارش نہیں کردا۔",
        "farm": "کھیت پروفائل", "no_farm": "کوئی فعال کھیت منتخب نہیں۔ شروع کرن لئی کھیت پروفائل وچ کھیت بناؤ یا چنو۔",
        "incomplete": "پورے ثبوت ہن تیار نہیں۔ نتیجے اوہدوں تک نہیں دکھائے جان گے جدوں تک کھیت، موسم، کیٹلاگ، واری تے معاشی انحصار اکٹھے تصدیق نہ ہوون۔",
        "needs": "ایہہ لازمی قدم ویکھو", "ready": "موجودہ ثبوت تصدیق شدہ", "summary": "ثبوت دی دستیابی", "omitted": "حدبند خلاصے وچوں چھڈے شعبے", "no_omitted": "کوئی شعبہ نہیں چھڈیا گیا۔",
        "acres": "کھیت دا رقبہ (ایکڑ)", "budget": "موسمی بجٹ (روپے)", "previous": "پچھلی فصل", "season": "اگلا موسم", "irrigation": "آبپاشی", "soil": "مٹی دی ساخت", "ph": "مٹی دا پی ایچ",
        "climate": "موسمی ثبوت", "rotation": "فصل دی واری دا موازنہ", "economics": "معاشی تجزیہ", "knowledge_base": "زرعی معلومات", "coverage": "تاریخی کوریج", "rain": "اوسط تاریخی بارش (ملی میٹر)", "temp": "اوسط تاریخی درجہ حرارت (°C)", "forecast": "پیش گوئی دے ثبوت", "forecast_window": "پیش گوئی دی مدت", "unavailable": "موجودہ ثبوت وچ دستیاب نہیں",
        "ranking": "M05 موازنے دی حالت", "candidates": "متبادل فصل دے ثبوت", "scenario": "منظرنامیاں دے ثبوت", "base": "بنیادی اندازہ", "sensitivity": "حساسیت دے ثبوت", "comparison": "فصل دا موازنہ", "provenance": "ماخذ", "sources": "ذریعے", "warnings": "تنبیہاں", "limitations": "حداں", "uncertainty": "غیر یقینی", "origin": "ثبوت دی قسم",
        "domain_farm_profile": "کھیت پروفائل", "domain_knowledge_base": "زرعی معلومات", "domain_climate": "موسم", "domain_rotation": "فصل دی واری", "domain_economics": "معاشیات",
        "origin_documented": "دستاویزی", "origin_farmer_entered": "کسان ولوں درج", "origin_synthetic": "مصنوعی مثال", "origin_forecast": "پیش گوئی", "origin_derived": "اخذ کیتا", "origin_unavailable": "دستیاب نہیں",
        "reason_no_active_farm": "کھیت پروفائل چنو۔", "reason_farm_changed": "کھیت پروفائل تازہ کرو تے متعلقہ نتیجے دوبارہ بناؤ۔", "reason_climate_unavailable": "فعال کھیت لئی دستیاب تاریخی موسمی ثبوت لوڈ کرو۔", "reason_current_rotation_required": "فعال کھیت تے موجودہ ثبوت لئی فصل دی واری چلاؤ۔", "reason_stale_rotation": "فصل دی واری تازہ کرو؛ موسم یا زرعی معلومات بدل گئیاں نیں۔", "reason_current_farm_economics_required": "فعال کھیت لئی معاشی تجزیہ مکمل کرو۔", "reason_stale_economics": "معاشی تجزیہ تازہ کرو؛ کھیت یا واری دے انحصار بدل گئے نیں۔", "reason_catalog_evidence_unavailable": "مقامی زرعی معلوماتی کیٹلاگ ویکھو۔", "reason_climate_provenance_missing": "درست ماخذ نال موسمی ثبوت فیر لوڈ کرو۔", "reason_evidence_unavailable_or_stale": "کھیت، موسم، فصل دی واری تے معاشیات ویکھ کے پرانے نتیجے تازہ کرو۔",
        "need_farm_profile": "کھیت پروفائل", "need_knowledge_base": "زرعی معلومات", "need_climate": "موسم", "need_rotation": "فصل دی واری", "need_economics": "معاشیات",
        "ranking_unranked_evidence_first": "ثبوت والا موازنہ؛ عددی درجہ بندی نہیں", "ranking_ranking_unavailable": "درجہ بندی دستیاب نہیں", "ranking_no_clear_scenario_leader": "منظرنامے دا واضح رہنما نہیں", "ranking_conditional_scenario_leader": "دسّے مفروضیاں تحت مشروط رہنما", "ranking_sensitive_scenario": "منظرنامے دا نتیجہ حساس اے",
    },
}

_DOMAIN_TITLES = {"farm_profile": "farm", "knowledge_base": "knowledge_base", "climate": "climate", "rotation": "rotation", "economics": "economics"}


def _text(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


def _show_list(title: str, values) -> None:
    if values:
        st.markdown(f"**{title}**")
        for value in values:
            st.write(f"• {value}")


def _render_domain(item: Mapping, language: str, copy: dict) -> None:
    domain = item.get("domain")
    if domain not in _DOMAIN_TITLES:
        return
    title_key = _DOMAIN_TITLES[domain]
    data = item.get("data") if isinstance(item.get("data"), Mapping) else {}
    st.subheader(copy[title_key])
    origin = item.get("origin", "unavailable")
    st.caption(f"{copy['origin']}: {copy.get('origin_' + str(origin), copy['unavailable'])}")

    if domain == "climate":
        cols = st.columns(3)
        cols[0].metric(copy["rain"], _text(data.get("historical_precipitation_mean_mm")))
        cols[1].metric(copy["temp"], _text(data.get("historical_temperature_mean_c")))
        coverage = data.get("historical_coverage_pct")
        cols[2].metric(copy["coverage"], _text(coverage) + ("%" if coverage is not None else ""))
        forecast = data.get("forecast")
        if isinstance(forecast, Mapping) and forecast:
            st.markdown(f"**{copy['forecast']}**")
            st.json(forecast, expanded=False)
            period = [data.get("forecast_period_start"), data.get("forecast_period_end")]
            if any(period):
                st.caption(f"{copy['forecast_window']}: {' – '.join(_text(v) for v in period if v)}")
    elif domain == "rotation":
        status = data.get("ranking_status")
        label = copy.get("ranking_" + str(status), copy["unavailable"])
        st.info(f"{copy['ranking']}: {label}")
        candidates = data.get("candidate_results")
        if isinstance(candidates, (list, tuple)) and candidates:
            rows = []
            for candidate in candidates:
                if not isinstance(candidate, Mapping):
                    continue
                crop = candidate.get("crop_id")
                rows.append({"Crop": crop_label(crop, language) if isinstance(crop, str) else _text(crop),
                             "Scope": _text(candidate.get("scope_status")),
                             "Scenario index": _text(candidate.get("scenario_index"))})
            if rows:
                st.markdown(f"**{copy['candidates']}**")
                st.dataframe(rows, hide_index=True, width="stretch")
        # Preserve M05's exact abstention and ordering state. No ranking is
        # inferred from candidate order or scenario values here.
        if status in {"conditional_scenario_leader", "sensitive_scenario"}:
            leader = data.get("scenario_leader")
            if leader:
                st.caption(f"{copy['ranking']}: {crop_label(str(leader), language)}")
    elif domain == "economics":
        base = data.get("base")
        metrics = base.get("metrics", {}) if isinstance(base, Mapping) else data.get("metrics", {})
        if isinstance(metrics, Mapping) and metrics:
            st.markdown(f"**{copy['base']}**")
            rows = []
            for metric, entry in metrics.items():
                if not isinstance(entry, Mapping):
                    continue
                rows.append({"Measure": str(metric).replace("_", " ").title(),
                             "Value": _text(entry.get("value")), "Unit": _text(entry.get("unit"))})
            if rows:
                st.dataframe(rows, hide_index=True, width="stretch")
        for key, label in (("scenarios", "scenario"), ("sensitivity", "sensitivity"),
                           ("crop_comparison", "comparison")):
            value = data.get(key)
            if isinstance(value, Mapping) and value:
                with st.expander(copy[label]):
                    st.json(value, expanded=False)
    elif domain == "knowledge_base":
        identity = data.get("identity")
        if isinstance(identity, Mapping):
            for key in ("crop_id", "crop_family", "mvp_supported_seasons"):
                if key in identity:
                    st.write(f"**{key.replace('_', ' ').title()}:** {_text(identity[key])}")

    provenance = item.get("provenance") if isinstance(item.get("provenance"), Mapping) else {}
    source_ids = item.get("source_ids") or provenance.get("source_ids") or ()
    source_line = ", ".join(str(v) for v in source_ids)
    module = provenance.get("module")
    st.caption(f"{copy['provenance']}: {module or '—'} · {copy['sources']}: {source_line or '—'}")
    for field in ("warnings", "limitations", "uncertainty"):
        _show_list(copy[field], item.get(field, ()))


def render(language: str, *, owner_id: str | None = None, demo: bool = False) -> None:
    lang = canonical_language(language)
    copy = _COPY[lang]
    if is_rtl(language):
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;} .stMetric [data-testid="stMetricValue"]{direction:ltr;}</style>', unsafe_allow_html=True)
    st.title(copy["title"])
    st.write(copy["intro"])
    snapshot = build_planning_dashboard(st.session_state, language=lang, owner_id=owner_id)
    farm = snapshot["farm"]
    if farm is None:
        st.info(copy["no_farm"])
        if not demo and st.button(copy["need_farm_profile"], key="dashboard_open_farm_profile"):
            st.session_state.pending_navigation_page = "farm_profile"
            st.session_state.page = "farm_profile"
            st.rerun()
        return

    district = district_label(farm["district_id"], language)
    st.subheader(copy["farm"])
    st.markdown(f"**{farm['name']}** · {district}")
    cols = st.columns(4)
    cols[0].metric(copy["acres"], farm["acreage"])
    cols[1].metric(copy["budget"], farm["seasonal_budget_pkr"])
    cols[2].metric(copy["previous"], crop_label(farm["previous_crop"], language))
    cols[3].metric(copy["season"], farm["next_season"])
    cols = st.columns(3)
    cols[0].write(f"**{copy['irrigation']}:** {farm['irrigation_access']}")
    cols[1].write(f"**{copy['soil']}:** {farm['soil_texture']}")
    cols[2].write(f"**{copy['ph']}:** {_text(farm['soil_ph'])}")

    if not snapshot["ready"]:
        reason = "reason_" + str(snapshot["reason"])
        st.warning(copy["incomplete"])
        st.info(copy.get(reason, copy["reason_evidence_unavailable_or_stale"]))
        st.markdown(f"**{copy['needs']}:** " + ", ".join(copy.get("need_" + key, key) for key in snapshot["needs"]))
        for module, label in (("farm_profile", "need_farm_profile"), ("climate", "need_climate"),
                              ("rotation", "need_rotation"), ("economics", "need_economics")):
            if demo and module == "farm_profile":
                continue
            if st.button(copy[label], key=f"dashboard_open_{module}"):
                st.session_state.pending_navigation_page = module
                st.session_state.page = module
                st.rerun()
        return

    st.success(copy["ready"])
    st.markdown(f"**{copy['summary']}:** {snapshot['summary']}")
    if snapshot["omitted"]:
        labels = [copy.get("domain_" + domain, domain) for domain in snapshot["omitted"]]
        st.warning(f"{copy['omitted']}: {', '.join(labels)}")
    else:
        st.caption(copy["no_omitted"])
    for item in snapshot["evidence"]:
        _render_domain(item, language, copy)


__all__ = ["render"]
