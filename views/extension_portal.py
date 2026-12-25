"""Agricultural Extension Worker Portal (Stage 5).

Allows authorized extension workers to:
- View assigned farmers & support requests
- Record field visits & track follow-ups
- Submit anonymized pest & disease outbreak reports
- Communicate with assigned farmers
- Export visit & activity reports (CSV)
"""
from __future__ import annotations

from html import escape
import io
import csv
import streamlit as st

import config
from services.extension_service import (
    list_extension_assignments,
    list_field_visits,
    list_support_messages,
    list_support_requests,
    record_field_visit,
    send_support_message,
    submit_pest_report,
    update_support_request_status,
)
from services.auth import get_session_user
from services.onboarding_service import get_onboarding_profile
from services.rbac import get_effective_role, get_user_role_assignment
from ui.translations import canonical_language


def render(language: str) -> None:
    worker = get_session_user(st.session_state)
    if worker is None or get_effective_role(worker) != "extension_worker":
        return
    worker_user_id, worker_name = worker.id, worker.display_name
    assignment = get_user_role_assignment(worker_user_id) or {}
    assigned_district = assignment.get("assigned_district")
    _ = canonical_language(language)
    st.markdown(
        f"""
        <div class="rh-page-banner">
          <div class="rh-banner-kicker">AGRICULTURAL EXTENSION WORKER PORTAL</div>
          <h2>Field Advisory Workspace — {escape(worker_name)}</h2>
          <p>Manage assigned farmers, record field visits, report outbreaks, track follow-ups, and export visit reports.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    assignments = list_extension_assignments(worker_user_id=worker_user_id)
    support_reqs = list_support_requests(assigned_worker_id=worker_user_id)
    if assigned_district and not support_reqs:
        support_reqs = [
            request for request in list_support_requests(district_id=assigned_district)
            if not request["assigned_worker_id"]
        ]
    visits = list_field_visits(worker_user_id=worker_user_id)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Assigned Farmers", len(assignments))
    k2.metric("Open Support Requests", sum(1 for r in support_reqs if r["status"] in {"open", "assigned", "in_progress"}))
    k3.metric("Field Visits Recorded", len(visits))
    k4.metric("Pending Follow-Ups", sum(1 for v in visits if v["follow_up_status"] == "pending"))

    t_assign, t_req, t_visit, t_pest, t_rep = st.tabs([
        "Assigned Farmers",
        "Support Requests",
        "Record Field Visit",
        "Report Pest / Disease",
        "Visit Reports & Export",
    ])

    with t_assign:
        if not assignments:
            st.info("No farmers have been assigned to you yet. Government Officers can assign farmers from the Govt Officer Portal.")
        else:
            for a in assignments:
                fp = get_onboarding_profile(a["farmer_owner_id"]) or {}
                with st.container(border=True):
                    st.markdown(
                        f"**{escape(fp.get('full_name') or 'Registered Farmer')}** — "
                        f"{config.PILOT_DISTRICTS.get(a['district_id'], a['district_id'])} "
                        f"{'· ' + a['tehsil'] if a.get('tehsil') else ''} | Status: `{a['status']}`"
                    )
                    st.caption(
                        f"Land: {fp.get('total_land_acres') or 'N/A'} ac · Soil: {fp.get('soil_type') or 'unknown'} · "
                        f"Water: {fp.get('water_source') or 'unknown'} · Crops: {', '.join(fp.get('current_crops') or []) or 'none'}"
                    )
                    msgs = list_support_messages(a["farmer_owner_id"])
                    if msgs:
                        for m in msgs[-4:]:
                            st.caption(f"**{escape(m['sender_name'])}** ({m['sender_role']}): {escape(m['body'])}")
                    with st.form(f"ew_msg_{a['id']}", clear_on_submit=True):
                        mtxt = st.text_input("Message farmer", key=f"ew_mtxt_{a['id']}")
                        if st.form_submit_button("Send Message"):
                            if mtxt.strip():
                                send_support_message(
                                    farmer_owner_id=a["farmer_owner_id"],
                                    sender_user_id=worker_user_id,
                                    sender_role="extension_worker",
                                    sender_name=worker_name,
                                    body=mtxt,
                                )
                                st.rerun()

    with t_req:
        if not support_reqs:
            st.info("No support requests in your queue.")
        for r in support_reqs:
            with st.container(border=True):
                st.markdown(f"**{escape(r['subject'])}** — {config.PILOT_DISTRICTS.get(r['district_id'], r['district_id'])} | `{r['status']}` | Priority: `{r['priority']}`")
                st.write(r["description"])
                c1, c2, c3 = st.columns([2, 2, 1])
                new_st = c1.selectbox("Update Status", ["open", "assigned", "in_progress", "resolved", "closed"], index=["open", "assigned", "in_progress", "resolved", "closed"].index(r["status"]), key=f"ew_rs_{r['id']}")
                note = c2.text_input("Resolution / Action Note", value=r.get("resolution_note") or "", key=f"ew_rn_{r['id']}")
                if c3.button("Update", key=f"ew_ru_{r['id']}", type="primary", use_container_width=True):
                    updated = update_support_request_status(
                        request_id=r["id"], status=new_st, resolution_note=note,
                        assigned_worker_id=worker_user_id, assigned_worker_name=worker_name,
                        only_if_unassigned_or_owned_by=worker_user_id,
                    )
                    if updated:
                        st.rerun()
                    st.warning("This request is no longer available in your queue.")

    with t_visit:
        with st.form("ew_visit_form", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            v_dist = c1.selectbox("District", list(config.PILOT_DISTRICTS.keys()), format_func=lambda d: config.PILOT_DISTRICTS[d])
            v_tehsil = c2.text_input("Tehsil (optional)")
            v_date = c3.text_input("Visit Date (YYYY-MM-DD)", placeholder="Leave blank for today")
            c4, c5, c6 = st.columns(3)
            v_crop = c4.text_input("Crop Observed", placeholder="e.g., wheat")
            v_stage = c5.text_input("Crop Stage", placeholder="e.g., flowering")
            v_fup = c6.selectbox("Follow-Up Status", ["pending", "in_progress", "completed", "none"])
            v_obs = st.text_area("Field Observations")
            v_rec = st.text_area("Recommendations Given")
            if st.form_submit_button("Save Field Visit", type="primary"):
                if v_obs.strip() and v_rec.strip():
                    record_field_visit(
                        worker_user_id=worker_user_id,
                        worker_name=worker_name,
                        farmer_owner_id=assignments[0]["farmer_owner_id"] if assignments else None,
                        district_id=v_dist,
                        tehsil=v_tehsil or None,
                        visit_date=v_date.strip() or None,
                        crop_observed=v_crop or None,
                        crop_stage=v_stage or None,
                        observations=v_obs,
                        recommendations=v_rec,
                        follow_up_status=v_fup,
                    )
                    st.success("Field visit recorded.")
                    st.rerun()
                else:
                    st.warning("Observations and recommendations are required.")

    with t_pest:
        with st.form("ew_pest_form", clear_on_submit=True):
            st.caption("Submitted reports are automatically PII-scrubbed and feed anonymized regional maps and farmer early warnings.")
            c1, c2, c3 = st.columns(3)
            p_dist = c1.selectbox("District", list(config.PILOT_DISTRICTS.keys()), format_func=lambda d: config.PILOT_DISTRICTS[d], key="ew_pd")
            p_crop = c2.selectbox("Crop", ["wheat", "rice", "cotton", "maize", "sugarcane", "chickpea", "mung_bean", "potato", "other"], key="ew_pc")
            p_sev = c3.selectbox("Severity", ["low", "medium", "high", "critical"], index=1, key="ew_ps")
            p_issue = st.text_input("Pest / Disease Name", placeholder="e.g., Yellow Rust / Aphids")
            p_desc = st.text_area("Symptom & Spread Summary")
            if st.form_submit_button("Submit Outbreak Report", type="primary"):
                if p_issue.strip() and p_desc.strip():
                    submit_pest_report(
                        reporter_user_id=worker_user_id,
                        reporter_role="extension_worker",
                        district_id=p_dist,
                        crop_id=p_crop,
                        issue_type=p_issue,
                        symptom_summary=p_desc,
                        severity=p_sev,
                    )
                    st.success("Outbreak report submitted (anonymized).")
                else:
                    st.warning("Please enter the issue name and summary.")

    with t_rep:
        if not visits:
            st.info("No visits recorded yet.")
        else:
            st.dataframe(visits, use_container_width=True, hide_index=True)
            buf = io.StringIO()
            writer = csv.DictWriter(buf, fieldnames=list(visits[0].keys()))
            writer.writeheader()
            writer.writerows(visits)
            st.download_button(
                "📥 Download Visit Report (CSV)",
                data=buf.getvalue().encode("utf-8"),
                file_name="rehbar_extension_visit_report.csv",
                mime="text/csv",
            )
