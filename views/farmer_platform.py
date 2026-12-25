"""Personalized 14-Module Farmer Dashboard (Stage 3).

Connects every module directly to the farmer's saved onboarding profile and
reuses existing authoritative Rehbar AI engines (rotation, season_planner,
climate, economics, report, farm_profile).
"""
from __future__ import annotations

from html import escape
import streamlit as st

import config
from services.demo_loader import DEMO_FARM_NAME
from services.rotation_service import get_validated_active_farm
from services.early_warnings import generate_location_warnings
from services.extension_service import (
    create_support_request,
    list_anonymized_pest_reports,
    list_extension_assignments,
    list_support_messages,
    list_support_requests,
    send_support_message,
    submit_pest_report,
)
from services.onboarding_service import (
    add_field,
    calculate_profile_completeness,
    delete_field,
    get_onboarding_profile,
    list_fields,
)
from services.regions import get_region_pack
from services.schemes_service import list_schemes_for_farmer, save_scheme_bookmark
from ui.translations import canonical_language
from views import central_assistant, climate, economics, farm_profile, report, rotation, season_planner, tour_guide

FARMER_MODULES = (
    ("farm_overview", "Farm Overview"),
    ("field_management", "Field Management"),
    ("soil_intelligence", "Soil Intelligence"),
    ("crop_planning", "Crop Planning"),
    ("crop_health", "Crop Health & Disease"),
    ("weather_climate", "Weather & Climate"),
    ("smart_irrigation", "Smart Irrigation"),
    ("fertilizer_mgmt", "Fertilizer Management"),
    ("financial_mgmt", "Financial Management"),
    ("market_intel", "Market Intelligence"),
    ("govt_schemes", "Government Schemes"),
    ("ai_advisor", "AI Agricultural Advisor"),
    ("extension_support", "Extension Worker Support"),
    ("reports_history", "Reports & History"),
)


def _banner(kicker: str, title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="rh-page-banner">
          <div class="rh-banner-kicker">{escape(kicker)}</div>
          <h2>{escape(title)}</h2>
          <p>{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render(language: str, *, owner_id: str, user_display_name: str = "Farmer") -> None:
    lang = canonical_language(language)
    profile = get_onboarding_profile(owner_id) or {}
    pct, missing = calculate_profile_completeness(profile)
    district_id = profile.get("district_id") or "sheikhupura"
    district_name = config.PILOT_DISTRICTS.get(district_id, district_id.title())
    pack = get_region_pack("pk_punjab")

    if "farmer_module" not in st.session_state:
        st.session_state["farmer_module"] = "farm_overview"
    pending_mod = st.session_state.pop("_pending_farmer_module", None)
    if pending_mod in dict(FARMER_MODULES):
        st.session_state["farmer_module"] = pending_mod
        st.session_state["farmer_module_select"] = pending_mod

    # Welcome Assistant modal popup on first entry (login / Judge Demo)
    if st.session_state.pop("show_welcome_popup", False) and not st.session_state.get("welcome_completed"):
        tour_guide.open_welcome_popup(
            language, owner_id=owner_id, user_display_name=profile.get("full_name") or user_display_name
        )

    # Top workspace toolbar: Module selector + Voice Assistant CTA + Profile Readiness
    module = st.session_state["farmer_module"]
    tb1, tb2, tb3 = st.columns([2.2, 1.1, 0.9], vertical_alignment="bottom")
    with tb1:
        sel = st.selectbox(
            "Farm tools",
            [m[0] for m in FARMER_MODULES],
            index=[m[0] for m in FARMER_MODULES].index(module) if module in [m[0] for m in FARMER_MODULES] else 0,
            format_func=lambda mid: dict(FARMER_MODULES)[mid],
            key="farmer_module_select",
        )
    with tb2:
        if st.button(
            "Open full advisor",
            key="fp_toolbar_voice_ai",
            type="primary" if module != "ai_advisor" else "secondary",
            use_container_width=True,
        ):
            st.session_state["_pending_farmer_module"] = "ai_advisor"
            st.rerun()
    with tb3:
        if st.button(f"Profile: {pct}% · Edit", key="fp_toolbar_edit_onb", use_container_width=True):
            st.session_state["_pending_app_mode"] = "onboarding"
            st.rerun()
    if sel != module:
        st.session_state["farmer_module"] = sel
        module = sel

    # Persistent compact AI Assistant drawer (available across all modules except full AI tab)
    if module != "ai_advisor":
        with st.expander("Quick question in this workspace", expanded=False):
            central_assistant.render(language, owner_id=owner_id, compact=True)

    # ------------------------------------------------------------------
    # 1. FARM OVERVIEW
    # ------------------------------------------------------------------
    if module == "farm_overview":
        _banner(
            f"PERSONALIZED FARM DASHBOARD · {district_name.upper()}",
            f"Welcome, {profile.get('full_name') or user_display_name}",
            f"{district_name}{' · ' + profile['tehsil'] if profile.get('tehsil') else ''} — Profile {pct}% complete.",
        )
        fields = list_fields(owner_id)
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Total Land", f"{profile.get('total_land_acres') or 0} ac")
        k2.metric("Registered Fields", len(fields))
        k3.metric("Seasonal Budget", f"PKR {int(profile.get('farming_budget_pkr') or 0):,}")
        k4.metric("Profile Readiness", f"{pct}%")

        if not profile.get("total_land_acres"):
            active_farm = get_validated_active_farm(owner_id=owner_id)
            if active_farm is not None and active_farm.farm_name == DEMO_FARM_NAME:
                st.caption(
                    f"Classic Tools has a {active_farm.acreage:g}-acre sample farm. "
                    "The totals above reflect your guided farmer profile."
                )

        if missing:
            st.info(f"You can strengthen personalized advice by completing: {', '.join(missing)}.")
        if st.button("✏️ Edit / Resume Guided Onboarding", key="fp_edit_onb"):
            st.session_state["_pending_app_mode"] = "onboarding"
            st.rerun()

        st.subheader("Active Alerts & Advisories")
        pests = list_anonymized_pest_reports(district_id=district_id)
        warnings = generate_location_warnings(owner_id=owner_id, district_id=district_id, profile=profile, recent_pest_reports=pests)
        for w in warnings:
            box = st.error if w["severity"] == "red" else (st.warning if w["severity"] == "amber" else st.info)
            box(f"**{w['title']}** ({w['issued_date']})\n\n{w['message']}\n\n*Source:* {w['source_label']} — *Limitation:* {w['limitations']}")

    # ------------------------------------------------------------------
    # 2. FIELD MANAGEMENT
    # ------------------------------------------------------------------
    elif module == "field_management":
        _banner("INDIVIDUAL FIELD RECORDS", "Field Management", f"Track individual plots, crops, soil, and tenancy for {district_name}.")
        fields = list_fields(owner_id)
        if not fields:
            st.info("No individual fields recorded yet. Add your first plot below.")
        else:
            for f in fields:
                with st.container(border=True):
                    c1, c2 = st.columns([5, 1])
                    c1.markdown(
                        f"**{escape(f['field_name'])}** — {f['acreage']} acres · Ownership: `{f['ownership_type']}` · "
                        f"Soil: `{f.get('soil_type') or 'unknown'}` · Crop: **{f.get('current_crop') or 'Not set'}** "
                        f"({f.get('crop_stage') or 'stage TBD'})"
                    )
                    if f.get("boundary_note"):
                        c1.caption(f"Boundary note: {f['boundary_note']}")
                    if c2.button("Delete", key=f"fm_del_{f['id']}"):
                        delete_field(owner_id, f["id"])
                        st.rerun()

        with st.form("fm_add_field_form", clear_on_submit=True):
            st.markdown("#### Add New Field")
            a, b, c = st.columns(3)
            fname = a.text_input("Field Name")
            facres = b.number_input("Acreage", min_value=0.1, value=1.0, step=0.5)
            fown = c.selectbox("Ownership", ["owner", "leaseholder", "tenant", "mixed"])
            d, e, g = st.columns(3)
            fcrop = d.text_input("Current Crop", placeholder="e.g., wheat")
            fsoil = e.selectbox("Soil Type", ["unknown", "loamy", "clayey", "sandy"])
            fstage = g.selectbox("Crop Stage", ["", "pre_sowing", "germination", "vegetative", "flowering", "grain_filling", "maturity"])
            fbnd = st.text_input("Boundary Description (optional — no exact public GPS exposed)")
            if st.form_submit_button("Save Field", type="primary"):
                if fname.strip():
                    add_field(owner_id, field_name=fname, acreage=facres, ownership_type=fown, current_crop=fcrop or None, soil_type=fsoil, crop_stage=fstage or None, boundary_note=fbnd or None)
                    st.success(f"Field '{fname}' saved.")
                    st.rerun()
                else:
                    st.warning("Field name is required.")

    # ------------------------------------------------------------------
    # 3. SOIL INTELLIGENCE
    # ------------------------------------------------------------------
    elif module == "soil_intelligence":
        _banner("SOIL HEALTH & TESTING", "Soil Intelligence", "Personalized guidance based on your saved soil profile without inventing missing lab results.")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Soil Type", str(profile.get("soil_type") or "unknown").title())
        c2.metric("Soil pH", f"{profile['soil_ph']}" if profile.get("soil_ph") is not None else "Unknown")
        c3.metric("Fertility", str(profile.get("soil_fertility") or "unknown").title())
        c4.metric("Drainage", str(profile.get("soil_drainage") or "unknown").title())
        if profile.get("soil_test_results"):
            st.success(f"**Recorded Soil Test Notes:** {profile['soil_test_results']}")
        else:
            st.info("No soil lab test results recorded yet. Submit a composite sample to your **District Soil & Water Testing Laboratory** for exact N/P/K, EC, and organic matter values.")
        if profile.get("soil_ph") is not None:
            ph = float(profile["soil_ph"])
            if ph > 8.2:
                st.warning("Recorded pH suggests alkaline conditions common in parts of Punjab. Consult an agronomist regarding gypsum or organic matter management.")
            elif ph < 6.0:
                st.warning("Recorded pH is acidic; verify with a lab test before making lime amendments.")
            else:
                st.success("Recorded pH is within the typical neutral-to-slightly-alkaline productive range for major Punjab crops.")

    # ------------------------------------------------------------------
    # 4. CROP PLANNING (reuses existing rotation & season_planner views)
    # ------------------------------------------------------------------
    elif module == "crop_planning":
        _banner("EVIDENCE-BASED ROTATION & PLANNING", "Crop Planning", "Uses Rehbar AI's deterministic rotation and seasonal planning engines.")
        tab1, tab2 = st.tabs(["AI Season Planner", "Crop Rotation Comparison"])
        with tab1:
            season_planner.render(language, owner_id=owner_id)
        with tab2:
            rotation.render(language, owner_id=owner_id)

    # ------------------------------------------------------------------
    # 5. CROP HEALTH & DISEASE DETECTION
    # ------------------------------------------------------------------
    elif module == "crop_health":
        _banner("PEST & DISEASE TRIAGE", "Crop Health & Disease Detection", "Structured symptom triage and anonymized outbreak reporting.")
        st.warning("Note: Automated leaf-photo AI computer-vision classification requires an external/local vision model not yet deployed in this build. Use structured symptom reporting below and confirm diagnosis with an Extension Worker.")
        with st.form("ch_pest_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            crop = c1.selectbox("Crop", ["wheat", "rice", "cotton", "maize", "sugarcane", "chickpea", "mung_bean", "potato", "other"])
            issue = c2.selectbox("Suspected Issue", ["Rust / Fungal Spots", "Aphids / Sucking Pests", "Stem Borer", "Wilting / Root Rot", "Nutrient Yellowing", "Unknown Symptoms"])
            sev = c3.selectbox("Severity", ["low", "medium", "high", "critical"])
            desc = st.text_area("Describe observed symptoms (PII automatically scrubbed)")
            if st.form_submit_button("Submit Anonymized Report", type="primary"):
                if desc.strip():
                    submit_pest_report(
                        reporter_user_id=owner_id,
                        reporter_role="farmer",
                        district_id=district_id,
                        tehsil=profile.get("tehsil"),
                        crop_id=crop,
                        issue_type=issue,
                        symptom_summary=desc,
                        severity=sev,
                    )
                    st.success("Report submitted (anonymized for regional alerts).")
                    st.rerun()
                else:
                    st.warning("Please describe the symptoms.")
        st.subheader(f"Recent Anonymized Reports in {district_name}")
        reps = list_anonymized_pest_reports(district_id=district_id)
        if not reps:
            st.info("No pest/disease reports recorded in your district yet.")
        else:
            st.dataframe(reps, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # 6. WEATHER & CLIMATE (reuses existing climate view)
    # ------------------------------------------------------------------
    elif module == "weather_climate":
        climate.render(language, owner_id=owner_id)

    # ------------------------------------------------------------------
    # 7. SMART IRRIGATION
    # ------------------------------------------------------------------
    elif module == "smart_irrigation":
        _banner("WATER EFFICIENCY PLANNING", "Smart Irrigation", f"Tailored to your water source ({profile.get('water_source') or 'unknown'}) and soil ({profile.get('soil_type') or 'unknown'}).")
        c1, c2, c3 = st.columns(3)
        c1.metric("Water Source", str(profile.get("water_source") or "unknown").replace("_", " ").title())
        c2.metric("Availability", str(profile.get("water_availability") or "unknown").title())
        c3.metric("Method", str(profile.get("irrigation_method") or "unknown").replace("_", " ").title())
        if profile.get("water_problems"):
            st.warning(f"Recorded water issue: {profile['water_problems']}")
        soil_t = str(profile.get("soil_type") or "unknown")
        tip = {
            "sandy": "Sandy soil drains quickly — lighter, more frequent irrigations help reduce deep percolation loss.",
            "clayey": "Clayey soil retains water longer — avoid standing water to prevent root hypoxia and salinity buildup.",
            "loamy": "Loamy soil offers balanced water retention — adjust intervals around flowering/grain-filling stages and heatwaves.",
        }.get(soil_t, "Update your soil type in onboarding/profile to receive soil-adjusted irrigation scheduling guidance.")
        st.success(f"**Soil-Aware Guidance:** {tip}")
        st.caption(f"Regional heatwave threshold: ≥ {pack.thresholds.get('heatwave_c', 42):.0f}°C. Shift pumping to dawn/dusk during peak heat to save diesel and reduce evaporation.")

    # ------------------------------------------------------------------
    # 8. FERTILIZER MANAGEMENT
    # ------------------------------------------------------------------
    elif module == "fertilizer_mgmt":
        _banner("BALANCED NUTRIENT GUIDANCE", "Fertilizer Management", "Reference cost estimates scaled to your saved acreage.")
        acres = float(profile.get("total_land_acres") or 1.0)
        urea_ref = pack.fertilizer_rate("urea") or {}
        dap_ref = pack.fertilizer_rate("dap") or {}
        u_price = float(urea_ref.get("price_per_bag") or 0)
        d_price = float(dap_ref.get("price_per_bag") or 0)
        c1, c2 = st.columns(2)
        u_bags = c1.number_input("Planned Urea bags / acre", min_value=0.0, max_value=10.0, value=2.0, step=0.5, key="fert_u_pa")
        d_bags = c2.number_input("Planned DAP bags / acre", min_value=0.0, max_value=10.0, value=1.0, step=0.5, key="fert_d_pa")
        total_cost = acres * (u_bags * u_price + d_bags * d_price)
        m1, m2, m3 = st.columns(3)
        m1.metric("Est. Total Urea Bags", f"{acres * u_bags:.1f}")
        m2.metric("Est. Total DAP Bags", f"{acres * d_bags:.1f}")
        m3.metric("Ref. Input Cost", f"PKR {total_cost:,.0f}")
        st.markdown(f'<div class="rh-source-note">{escape(pack.rate_provenance_note)} Always confirm exact dose against a lab soil test.</div>', unsafe_allow_html=True)

    # ------------------------------------------------------------------
    # 9. FINANCIAL MANAGEMENT (reuses existing economics view)
    # ------------------------------------------------------------------
    elif module == "financial_mgmt":
        economics.render(language, owner_id=owner_id)

    # ------------------------------------------------------------------
    # 10. MARKET INTELLIGENCE
    # ------------------------------------------------------------------
    elif module == "market_intel":
        _banner("REFERENCE BENCHMARKS", "Market Intelligence", "Indicative pilot reference prices with explicit provenance — not live mandi tickers.")
        st.info(pack.rate_provenance_note)
        rows = [
            {"Crop": str(v.get("name", k)), "Reference Price": v.get("price_per_unit"), "Unit": f"{pack.currency}/{pack.yield_unit}", "Provenance": pack.rate_provenance}
            for k, v in pack.crop_reference_rates.items()
        ]
        st.dataframe(rows, use_container_width=True, hide_index=True)

    # ------------------------------------------------------------------
    # 11. GOVERNMENT SCHEMES & SUPPORT
    # ------------------------------------------------------------------
    elif module == "govt_schemes":
        _banner("PUBLIC SUPPORT PROGRAMMES", "Government Schemes & Support", "Eligibility checks use your saved profile. Informational reference only — no false submission claims.")
        st.warning("Official government portal APIs are **not** connected in this deployment. Saving a scheme only tracks your personal preparation checklist locally.")
        schemes = list_schemes_for_farmer(owner_id, profile)
        for s in schemes:
            with st.container(border=True):
                st.markdown(f"### {escape(s['title'])}  <span class='rh-badge rh-badge-green'>{escape(s['match_level'])}</span>", unsafe_allow_html=True)
                st.write(s["summary"])
                st.caption(f"**Eligibility match:** {s['match_note']}")
                st.write("**Required Documents:** " + " · ".join(s["required_documents"]))
                st.caption(f"**How to apply:** {s['how_to_apply']}")
                st.caption(f"*Source:* {s['source_label']} | *Integration:* {s['integration_status']}")
                c1, c2 = st.columns([2, 1])
                opts = ["saved_for_review", "preparing_documents", "external_application_planned"]
                cur = s["local_status"] or opts[0]
                chosen = c1.selectbox("Local checklist status", opts, index=opts.index(cur), format_func=lambda x: x.replace("_", " ").title(), key=f"sch_st_{s['id']}")
                if c2.button("Save Checklist", key=f"sch_btn_{s['id']}", use_container_width=True):
                    save_scheme_bookmark(owner_id, s["id"], local_status=chosen)
                    st.success("Saved locally to your checklist.")

    # ------------------------------------------------------------------
    # 12. AI AGRICULTURAL ADVISOR
    # ------------------------------------------------------------------
    elif module == "ai_advisor":
        central_assistant.render(language, owner_id=owner_id, compact=False)

    # ------------------------------------------------------------------
    # 13. EXTENSION WORKER SUPPORT
    # ------------------------------------------------------------------
    elif module == "extension_support":
        _banner("ADVISORY & FIELD SUPPORT", "Extension Worker Support", "View assigned workers, track support requests, and message your extension team.")
        assigns = list_extension_assignments(farmer_owner_id=owner_id)
        if assigns:
            st.success(f"Assigned Extension Worker: **{assigns[0]['worker_name']}** ({assigns[0]['status']})")
        else:
            st.info("No extension worker assigned yet. Submit a support request below to enter the district queue.")

        with st.form("ext_sr_form", clear_on_submit=True):
            st.markdown("#### New Support Request")
            c1, c2 = st.columns(2)
            cat = c1.selectbox("Category", ["Pest / Disease", "Soil Health", "Irrigation / Water", "Fertilizer / Seed", "Financial / Scheme"])
            prio = c2.selectbox("Priority", ["low", "medium", "high", "urgent"], index=1)
            subj = st.text_input("Subject")
            desc = st.text_area("Describe what help you need")
            if st.form_submit_button("Submit Request", type="primary"):
                if subj.strip() and desc.strip():
                    create_support_request(owner_id=owner_id, district_id=district_id, tehsil=profile.get("tehsil"), category=cat, subject=subj, description=desc, priority=prio)
                    st.success("Support request submitted.")
                    st.rerun()
                else:
                    st.warning("Subject and description are required.")

        st.subheader("Your Support Requests")
        reqs = list_support_requests(owner_id=owner_id)
        if not reqs:
            st.caption("No support requests yet.")
        else:
            for r in reqs:
                st.markdown(f"- **{escape(r['subject'])}** (`{r['status']}`, {r['priority']}) — {escape(r['description'][:140])}")

        st.subheader("Messages with Extension Worker")
        msgs = list_support_messages(owner_id)
        for m in msgs:
            st.markdown(f"**{escape(m['sender_name'])}** ({m['sender_role']}): {escape(m['body'])}")
        with st.form("ext_msg_form", clear_on_submit=True):
            mbody = st.text_input("Send a message")
            if st.form_submit_button("Send"):
                if mbody.strip():
                    send_support_message(farmer_owner_id=owner_id, sender_user_id=owner_id, sender_role="farmer", sender_name=profile.get("full_name") or user_display_name, body=mbody)
                    st.rerun()

    # ------------------------------------------------------------------
    # 14. REPORTS & SEASONAL HISTORY
    # ------------------------------------------------------------------
    elif module == "reports_history":
        report.render(language, owner_id=owner_id)
        st.divider()
        farm_profile.render(language, owner_id=owner_id)
