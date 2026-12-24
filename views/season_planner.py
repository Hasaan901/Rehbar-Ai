"""Rehbar Season Planner — Simple, one-goal agentic planning page."""
from __future__ import annotations

import streamlit as st

import config
from services.global_units import AREA_UNITS, CURRENCIES, REGION_PACKS, YIELD_UNITS, format_money
from services.season_planner import approve_and_save_plan, run_season_planner
from storage.farm_repository import get_active_farm_context
from ui.translations import canonical_language

_COPY = {
    "en": {
        "title": "Rehbar Ai Season Planner",
        "subtitle": "Share one simple goal — Rehbar Ai checks weather, crops, and profit step by step, and waits for your approval before saving.",
        "goal_label": "What are you planning for next season?",
        "goal_placeholder": "Example: I have 3.5 acres in Sheikhupura, last crop rice, winter season, budget 3 lakh rupees.",
        "run_btn": "Build my plan",
        "demo_econ": "Include illustrative cost & profit comparison for all season crops (practice numbers)",
        "starters": "Quick starter examples",
        "steps_heading": "What Rehbar Ai checked for you",
        "crops_heading": "Simple crop planting comparison",
        "econ_heading": "Multi-crop profit & safety comparison (illustrative)",
        "approve_heading": "Approve & save to your workspace",
        "approve_name": "Farm name to save",
        "approve_btn": "Approve & save farm plan",
        "saved_ok": "Saved and set as your active farm! You can now open Climate, Economics, or Farm Report.",
        "region_heading": "Global region, currency & units",
        "region_pack": "Region pack",
        "currency": "Currency",
        "area_unit": "Land unit",
        "yield_unit": "Harvest unit",
        "cost_lbl": "Estimated Cost",
        "income_lbl": "Estimated Income",
        "profit_lbl": "Estimated Profit",
        "safety_lbl": "Safety Price / maund",
        "col_crop": "Crop",
        "col_family": "Crop Family",
        "col_window": "Usual Planting Time",
        "col_water": "Water Guide",
        "col_sources": "Official Sources",
        "col_roi": "ROI %",
    },
    "ur": {
        "title": "رہبر سیزن پلانر",
        "subtitle": "صرف ایک سادہ بات لکھیں — رہبر موسم، فصلوں کے حقائق اور منافع کا حساب خود ترتیب دے گا، اور محفوظ کرنے سے پہلے آپ کی اجازت لے گا۔",
        "goal_label": "آپ اگلے موسم کے لیے کیا منصوبہ بنا رہے ہیں؟",
        "goal_placeholder": "مثال: شیخوپورہ میں 3.5 ایکڑ زمین ہے، پچھلی فصل چاول، ربیع کا موسم، بجٹ 3 لاکھ روپے۔",
        "run_btn": "میرا منصوبہ بنائیں",
        "demo_econ": "اس موسم کی تمام فصلوں کے مثالی اخراجات اور منافع کا موازنہ شامل کریں (نمونہ اعداد)",
        "starters": "فوری مثالیں",
        "steps_heading": "رہبر نے آپ کے لیے کیا جانچا",
        "crops_heading": "فصلوں کی بوائی کا سادہ موازنہ",
        "econ_heading": "منافع اور حفاظتی قیمت کا موازنہ (مثالی)",
        "approve_heading": "منظور کریں اور محفوظ کریں",
        "approve_name": "محفوظ کرنے کے لیے فارم کا نام",
        "approve_btn": "منظور کریں اور محفوظ کریں",
        "saved_ok": "منصوبہ محفوظ ہو گیا اور فعال فارم بن گیا ہے!",
        "region_heading": "عالمی علاقہ، کرنسی اور اکائیاں",
        "region_pack": "علاقائی پیک",
        "currency": "کرنسی",
        "area_unit": "زمین کی اکائی",
        "yield_unit": "پیداوار کی اکائی",
        "cost_lbl": "متوقع کل خرچ",
        "income_lbl": "متوقع آمدن",
        "profit_lbl": "متوقع منافع",
        "safety_lbl": "حفاظتی قیمت فی من",
        "col_crop": "فصل",
        "col_family": "فصل کا خاندان",
        "col_window": "بوائی کا وقت",
        "col_water": "پانی کا اندازہ",
        "col_sources": "مستند ذرائع",
        "col_roi": "منافع شرح %",
    },
    "pa": {
        "title": "رہبر سیزن پلانر",
        "subtitle": "صرف اک سادی گل لکھو — رہبر موسم، فصلاں دے ثبوت تے منافع خود چیک کرے گا، تے محفوظ کرن توں پہلے تہاڈی ہاں لوے گا۔",
        "goal_label": "تسیں اگلے موسم لئی کیہ منصوبہ بنا رہے او؟",
        "goal_placeholder": "مثال: شیخوپورہ وچ 3.5 ایکڑ زمین اے، پچھلی فصل چاول، ربیع دا موسم، بجٹ 3 لکھ روپے۔",
        "run_btn": "میرا منصوبہ بناؤ",
        "demo_econ": "ایس موسم دیاں ساریاں فصلاں دے مثالی خرچ تے منافع دا موازنہ شامل کرو",
        "starters": "فوری مثالاں",
        "steps_heading": "رہبر نے تہاڈے لئی کیہ ویکھیا",
        "crops_heading": "فصلاں دی بیجائی دا سادہ موازنہ",
        "econ_heading": "منافع تے حفاظتی قیمت دا موازنہ (مثالی)",
        "approve_heading": "منظور کرو تے محفوظ کرو",
        "approve_name": "کھیت دا ناں",
        "approve_btn": "منظور کرو تے محفوظ کرو",
        "saved_ok": "منصوبہ محفوظ ہو گیا اے تے ہن فعال کھیت اے!",
        "region_heading": "عالمی علاقہ، کرنسی تے اکائیاں",
        "region_pack": "علاقائی پیک",
        "currency": "کرنسی",
        "area_unit": "زمین دی اکائی",
        "yield_unit": "پیداوار دی اکائی",
        "cost_lbl": "متوقع کل خرچ",
        "income_lbl": "متوقع آمدن",
        "profit_lbl": "متوقع منافع",
        "safety_lbl": "حفاظتی قیمت فی من",
        "col_crop": "فصل",
        "col_family": "فصل دا خاندان",
        "col_window": "بیجائی دا ویلا",
        "col_water": "پانی دا اندازہ",
        "col_sources": "مستند ذرائع",
        "col_roi": "منافع شرح %",
    },
}

_STATUS_BADGE = {
    "done": "✅",
    "needs_input": "📝",
    "limited": "ℹ️",
    "skipped": "⏭️",
}

_STARTERS = (
    "I have 3.5 acres in Sheikhupura, last crop rice, rabi season, limited water, loamy soil, budget 300000",
    "I have 28 kanals in Faisalabad, rabi season, budget 4 lakh",
    "I have 5 acres in Bahawalpur, kharif season, budget 500000",
)


def render(language: str, *, owner_id: str | None = None) -> None:
    lang = canonical_language(language)
    c = _COPY.get(lang, _COPY["en"])
    if lang in ("ur", "pa"):
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;}</style>', unsafe_allow_html=True)

    st.title(f"🧭 {c['title']}")
    st.caption(c["subtitle"])

    try:
        active_farm = get_active_farm_context(owner_id=owner_id)
    except Exception:
        active_farm = None

    with st.expander(f"🌍 {c['region_heading']}", expanded=False):
        rcol1, rcol2, rcol3, rcol4 = st.columns(4)
        pack_id = rcol1.selectbox(
            c["region_pack"],
            list(REGION_PACKS.keys()),
            format_func=lambda k: REGION_PACKS[k].country + (" (Pilot)" if REGION_PACKS[k].data_status == "verified_pilot" else " (Ready)"),
            key="planner_region_pack",
        )
        pack = REGION_PACKS[pack_id]
        currency_code = rcol2.selectbox(
            c["currency"],
            list(CURRENCIES.keys()),
            index=list(CURRENCIES.keys()).index(pack.default_currency),
            format_func=lambda k: CURRENCIES[k].label,
            key="planner_currency",
        )
        area_unit = rcol3.selectbox(
            c["area_unit"],
            list(AREA_UNITS.keys()),
            index=list(AREA_UNITS.keys()).index(pack.default_area_unit),
            format_func=lambda k: AREA_UNITS[k].label,
            key="planner_area_unit",
        )
        yield_unit = rcol4.selectbox(
            c["yield_unit"],
            list(YIELD_UNITS.keys()),
            index=list(YIELD_UNITS.keys()).index(pack.default_yield_unit),
            format_func=lambda k: YIELD_UNITS[k].label,
            key="planner_yield_unit",
        )
        if pack.data_status != "verified_pilot":
            st.info(f"{pack.label} — local units and indicative currency conversion are active. Verified district crop & weather records will connect here in the regional rollout.")

    st.caption(c["starters"])
    scols = st.columns(3)
    for idx, text in enumerate(_STARTERS):
        short = text.split(",")[0] + " · " + text.split(",")[1].strip()
        if scols[idx].button(short, key=f"planner_starter_{idx}", use_container_width=True):
            st.session_state["planner_goal_input"] = text

    goal_text = st.text_area(
        c["goal_label"],
        value=st.session_state.get("planner_goal_input", _STARTERS[0]),
        height=92,
        placeholder=c["goal_placeholder"],
        key="planner_goal_input",
    )
    include_demo = st.checkbox(c["demo_econ"], value=True, key="planner_include_demo")

    if st.button(c["run_btn"], type="primary", key="planner_run_btn"):
        plan = run_season_planner(
            goal_text,
            active_farm=active_farm,
            include_demo_wheat=include_demo,
            currency_code=currency_code,
            area_unit=area_unit,
            yield_unit=yield_unit,
        )
        st.session_state["rehbar_last_plan"] = plan

    plan = st.session_state.get("rehbar_last_plan")
    if plan is None:
        return

    for warn in plan.warnings:
        st.warning(warn)

    st.subheader(c["steps_heading"])
    for step in plan.steps:
        badge = _STATUS_BADGE.get(step.status, "•")
        with st.container(border=True):
            st.markdown(f"**{badge} {step.title}** — {step.summary}")
            for line in step.details:
                st.caption(f"• {line}")

    if plan.crop_facts:
        st.subheader(c["crops_heading"])
        st.dataframe(
            [
                {
                    c["col_crop"]: f["label"],
                    c["col_family"]: f["family"],
                    c["col_window"]: f["planting_window"],
                    c["col_water"]: f["water_guide"],
                    c["col_sources"]: f["sources_count"],
                }
                for f in plan.crop_facts
            ],
            use_container_width=True,
            hide_index=True,
        )

    if plan.economics_summary:
        e = plan.economics_summary
        cur = e["currency_code"]
        st.subheader(c["econ_heading"])
        k1, k2, k3, k4 = st.columns(4)
        k1.metric(f"{e['crop']} — {c['cost_lbl']}", format_money(e["total_cost"], cur) if e["total_cost"] is not None else "—")
        k2.metric(c["income_lbl"], format_money(e["revenue"], cur) if e["revenue"] is not None else "—")
        k3.metric(c["profit_lbl"], format_money(e["profit"], cur) if e["profit"] is not None else "—")
        k4.metric(c["safety_lbl"], format_money(e["breakeven_price"], cur) if e["breakeven_price"] is not None else "—")

    if plan.economics_comparison:
        cur = plan.currency_code
        st.dataframe(
            [
                {
                    c["col_crop"]: row["crop"],
                    c["cost_lbl"]: format_money(row["total_cost"], cur) if row["total_cost"] is not None else "—",
                    c["income_lbl"]: format_money(row["revenue"], cur) if row["revenue"] is not None else "—",
                    c["profit_lbl"]: format_money(row["profit"], cur) if row["profit"] is not None else "—",
                    c["col_roi"]: f"{row['roi_pct']:.1f}%" if row["roi_pct"] is not None else "—",
                    c["safety_lbl"]: format_money(row["breakeven_price"], cur) if row["breakeven_price"] is not None else "—",
                }
                for row in plan.economics_comparison
            ],
            use_container_width=True,
            hide_index=True,
        )

    if plan.can_save_profile:
        st.subheader(c["approve_heading"])
        default_name = str(plan.farm_draft.get("farm_name") or "My Rehbar Ai Farm")
        farm_name = st.text_input(c["approve_name"], value=default_name, key="planner_save_name")
        if st.button(c["approve_btn"], key="planner_approve_save_btn"):
            try:
                saved = approve_and_save_plan(
                    plan,
                    owner_id=owner_id,
                    db_path=config.DATABASE_PATH,
                    farm_name_override=farm_name,
                )
                st.success(f"{c['saved_ok']} ({saved.farm_name} · {saved.district_id} · {saved.acreage} acres)")
            except Exception as exc:
                st.error(f"Could not save right now: {exc}")
