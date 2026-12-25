"""Government Officer Portal — Regional Agricultural Intelligence (Stage 5 & 6).

Displays ONLY privacy-scrubbed crisis tickets, anonymized demand aggregates,
registered farmer summaries (clearly distinguished from full regional estimates),
pest/disease reports, extension worker assignments, regional intelligence maps,
early-warning broadcasts, and downloadable CSV reports.
"""
from __future__ import annotations

import csv
import io
import pandas as pd
import plotly.express as px
import streamlit as st

import config
from services.early_warnings import persist_warning_notification
from services.extension_service import (
    create_extension_assignment,
    get_regional_registration_aggregates,
    list_anonymized_pest_reports,
    list_extension_assignments,
    list_field_visits,
    list_support_requests,
)
from services.govt_bridge import (
    approve_relief_dispatch,
    get_district_demand_summary,
    list_anonymized_tickets,
    list_relief_dispatches,
)
from services.auth import get_session_user
from services.rbac import get_effective_role, list_users_by_role
from services.regions import get_region_pack
from services.schemes_service import SCHEME_CATALOG
from ui.translations import canonical_language
from views.regional_maps import render_regional_intelligence_map


def render(language: str, region_id: str) -> None:
    officer = get_session_user(st.session_state)
    if officer is None or get_effective_role(officer) != "government_officer":
        return
    officer_name = officer.display_name
    lang = canonical_language(language)
    pack = get_region_pack(region_id)

    st.markdown(
        f"""
        <div class="rh-page-banner">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
            <div class="rh-banner-kicker">GOVERNMENT OFFICER PORTAL &bull; ANONYMIZED REGIONAL INTELLIGENCE</div>
            <span class="rh-badge rh-badge-green">ZERO PII EXPOSED &bull; NO EXACT GPS</span>
          </div>
          <h2>🏛️ {pack.localized_agency(lang)} — {pack.localized_label(lang)}</h2>
          <p>Filters apply across registered Rehbar AI farmer records, anonymized reports, and extension operations. Incomplete platform registration counts are never presented as official full-region statistics.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Global Filters inside an aligned toolbar card
    with st.container(border=True):
        f1, f2, f3, f4 = st.columns(4, gap="small")
        dist_choices = ["all"] + list(config.PILOT_DISTRICTS.keys())
        f_dist = f1.selectbox("District", dist_choices, format_func=lambda d: "All Districts" if d == "all" else config.PILOT_DISTRICTS[d], key="gp_f_dist")
        f_tehsil = f2.text_input("Tehsil (optional)", placeholder="e.g., Muridke", key="gp_f_tehsil").strip() or None
        crop_choices = ["all", "wheat", "rice", "cotton", "maize", "sugarcane", "chickpea", "mung_bean", "potato"]
        f_crop = f3.selectbox("Crop", crop_choices, format_func=lambda c: "All Crops" if c == "all" else c.replace("_", " ").title(), key="gp_f_crop")
        f_season = f4.selectbox("Season Scope", ["All Seasons", "Rabi", "Kharif"], key="gp_f_season")

    dist_arg = None if f_dist == "all" else f_dist
    crop_arg = None if f_crop == "all" else f_crop

    reg = get_regional_registration_aggregates(district_id=dist_arg, tehsil=f_tehsil, crop_id=crop_arg)
    tickets = list_anonymized_tickets(region_id=pack.id)
    demand = get_district_demand_summary(region_id=pack.id)
    dispatches = list_relief_dispatches(region_id=pack.id)
    pests = list_anonymized_pest_reports(district_id=dist_arg, tehsil=f_tehsil, crop_id=crop_arg)
    support_reqs = list_support_requests(district_id=dist_arg)
    visits = list_field_visits(district_id=dist_arg)
    assignments = list_extension_assignments(district_id=dist_arg)

    st.info(f"**Data Scope Notice ({f_season}):** {reg['data_scope_note']}")

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Registered Farmers", reg["total_registered_farmers"])
    k2.metric("Registered Land (ac)", f"{reg['total_registered_acres']:,.1f}")
    k3.metric("Water Stress Reports", reg["water_shortage_farmers"])
    k4.metric("Pest / Disease Reports", len(pests))
    k5.metric("Open Support Requests", sum(1 for r in support_reqs if r["status"] in {"open", "assigned", "in_progress"}))

    tab_overview, tab_maps, tab_relief, tab_ext, tab_schemes, tab_export = st.tabs([
        "Regional Stats",
        "Intelligence Maps",
        "Crisis & Relief",
        "Extension Workers",
        "Schemes & Broadcasts",
        "Reports Export",
    ])

    with tab_overview:
        c1, c2 = st.columns(2)
        with c1:
            st.subheader("Registered Crop Distribution")
            if reg["crop_distribution"]:
                df_c = pd.DataFrame([{"Crop": k.title(), "Registered Farms": v} for k, v in reg["crop_distribution"].items()])
                fig_c = px.bar(df_c, x="Crop", y="Registered Farms", color_discrete_sequence=["#143E30"])
                fig_c.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig_c, use_container_width=True)
            else:
                st.caption("No completed farmer registrations match the current filters.")
        with c2:
            st.subheader("Soil & Water Profile (Registered)")
            if reg["soil_distribution"]:
                df_s = pd.DataFrame([{"Soil Type": k.title(), "Count": v} for k, v in reg["soil_distribution"].items()])
                fig_s = px.pie(df_s, names="Soil Type", values="Count", color_discrete_sequence=["#143E30", "#4A7C59", "#B88A44", "#C8DAC0"])
                fig_s.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
                st.plotly_chart(fig_s, use_container_width=True)
            else:
                st.caption("No soil profile records available yet.")

        st.subheader("Registered Farmers & Acreage by District")
        if reg["by_district"]:
            st.dataframe(reg["by_district"], use_container_width=True, hide_index=True)
        else:
            st.info("No registered district aggregates yet.")

        st.subheader("Anonymized Pest & Disease Reports")
        if pests:
            st.dataframe(pests, use_container_width=True, hide_index=True)
        else:
            st.caption("No pest or disease reports for current filters.")

    with tab_maps:
        render_regional_intelligence_map(district_filter=dist_arg, tehsil_filter=f_tehsil, crop_filter=crop_arg, key_prefix="gp_map")

    with tab_relief:
        st.subheader("1. Anonymized District Input & Legume Demand Signals")
        if not demand:
            st.info("No opt-in district demand signals yet.")
        else:
            st.dataframe(demand, use_container_width=True, hide_index=True)

        st.subheader("2. Clustered Crisis Tickets (Privacy-Scrubbed)")
        if not tickets:
            st.info("No crisis tickets reported for this region yet.")
        for ticket in tickets:
            status_icon = "🟢" if ticket["status"] == "approved_relief" else ("🔴" if ticket["severity"] == "high" else "🟠")
            with st.container(border=True):
                st.markdown(
                    f"{status_icon} **{ticket['crisis_type'].replace('_', ' ').title()}** — "
                    f"{ticket['markaz_bucket']} | Status: `{ticket['status']}` | "
                    f"Weather check: `{ticket['weather_plausibility']}`"
                )
                st.write(ticket["summary_scrubbed"])
                if ticket["status"] == "open":
                    c1, c2, c3 = st.columns([2, 2, 1])
                    relief_type = c1.selectbox(
                        "Relief Action",
                        ["Subsidized Urea Quota", "Canal Water Emergency Alert", "Climate-Resilient Legume Seed Pack", "PDMA Flood Relief Team"],
                        key=f"rel_{ticket['id']}",
                    )
                    note = c2.text_input("Officer Note", value="Priority dispatch authorized.", key=f"note_{ticket['id']}")
                    if c3.button("✅ Approve", key=f"app_{ticket['id']}", type="primary", use_container_width=True):
                        approve_relief_dispatch(
                            region_id=pack.id,
                            district_id=ticket["district_id"],
                            relief_type=relief_type,
                            approved_by=officer_name,
                            ticket_id=ticket["id"],
                            officer_note=note,
                        )
                        st.success("Relief approved and dispatched!")
                        st.rerun()
                elif ticket.get("officer_note"):
                    st.caption(f"Officer note: {ticket['officer_note']}")

        st.subheader("3. Relief Distribution Log")
        if dispatches:
            st.dataframe(
                [{"district": d["district_id"], "relief_type": d["relief_type"], "approved_by": d["approved_by"], "created_at": d["created_at"]} for d in dispatches],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.caption("No relief dispatches yet.")

    with tab_ext:
        st.subheader("Extension Worker Activity & Assignments")
        workers = list_users_by_role("extension_worker")
        c1, c2 = st.columns(2)
        c1.metric("Active Extension Workers", len(workers))
        c2.metric("Recorded Field Visits", len(visits))
        if assignments:
            st.dataframe(assignments, use_container_width=True, hide_index=True)
        if visits:
            st.dataframe(visits, use_container_width=True, hide_index=True)
        with st.form("gp_assign_ext", clear_on_submit=True):
            st.markdown("#### Assign Extension Worker to District / Farmer Support")
            workers_by_id = {worker["id"]: worker for worker in workers}
            ea, ec = st.columns(2)
            worker_id = ea.selectbox(
                "Extension worker", tuple(workers_by_id),
                format_func=lambda worker_id: workers_by_id[worker_id]["display_name"],
                placeholder="No approved extension workers", disabled=not workers,
            )
            w_dist = ec.selectbox("District", list(config.PILOT_DISTRICTS.keys()), format_func=lambda d: config.PILOT_DISTRICTS[d])
            f_oid = st.text_input("Farmer Account ID (optional reference)", value="district_pool")
            if st.form_submit_button("Create Assignment", type="primary", disabled=not workers):
                if worker_id in workers_by_id:
                    create_extension_assignment(
                        worker_user_id=worker_id,
                        worker_name=workers_by_id[worker_id]["display_name"],
                        farmer_owner_id=f_oid.strip() or "district_pool",
                        district_id=w_dist,
                        assigned_by=officer_name,
                    )
                    st.success("Assignment saved.")
                    st.rerun()

    with tab_schemes:
        st.subheader("Documented Government Schemes Catalog")
        st.dataframe(
            [{"Scheme": s["title"], "Category": s["category"], "Integration": s["integration_status"]} for s in SCHEME_CATALOG],
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Broadcast Early Warning / Advisory (In-App + SMS-Ready Queue)")
        with st.form("gp_ew_form", clear_on_submit=True):
            b1, b2 = st.columns(2)
            ew_dist = b1.selectbox("Target District", pack.district_options(), format_func=lambda d: pack.district_name(d, lang))
            ew_sev = b2.selectbox("Severity", ["info", "amber", "red"])
            ew_title = st.text_input("Warning Title", placeholder="e.g., Heatwave Advisory — Shift Irrigation to Dawn/Dusk")
            ew_msg = st.text_area("Message")
            if st.form_submit_button("📢 Publish Warning", type="primary"):
                if ew_title.strip() and ew_msg.strip():
                    persist_warning_notification(
                        owner_id=None,
                        district_id=ew_dist,
                        warning_type="official_advisory",
                        severity=ew_sev,
                        title=ew_title,
                        message=ew_msg,
                        source_label=f"Issued by {officer_name} ({pack.emergency_agency})",
                        limitations="In-app notification only; SMS telecom gateway is not configured in this deployment.",
                    )
                    st.success("Early warning queued for farmers in the selected district (SMS payload prepared locally).")

    with tab_export:
        st.subheader("Export Regional Agricultural Report (CSV)")
        rows = reg["by_district"] or [{"district_id": "none", "district": "No registrations", "registered_farmers": 0, "registered_acres": 0, "water_stress_reports": 0}]
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
        st.download_button(
            "📥 Download Regional Registration Summary (CSV)",
            data=buf.getvalue().encode("utf-8"),
            file_name="rehbar_regional_agricultural_report.csv",
            mime="text/csv",
        )
