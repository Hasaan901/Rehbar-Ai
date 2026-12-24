"""Two-Way Government / Co-op Command Portal (Upgrade C / Addition 4).

Displays ONLY privacy-scrubbed crisis tickets and anonymized district demand
aggregates. Officers can approve relief, fertilizer quotas, canal water alerts,
or legume seed distributions — sending immediate confirmations back to farmers.
"""
from __future__ import annotations

import streamlit as st

from services.govt_bridge import (
    approve_relief_dispatch,
    get_district_demand_summary,
    list_anonymized_tickets,
    list_relief_dispatches,
)
from services.regions import get_region_pack
from ui.translations import canonical_language


def render(language: str, officer_name: str, region_id: str) -> None:
    lang = canonical_language(language)
    pack = get_region_pack(region_id)

    st.markdown(
        f"""
        <div style="background:#102a20;color:#fff;padding:18px 22px;border-radius:12px;margin-bottom:14px;">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
            <div style="font-size:12px;color:#9bd1b5;">TWO-WAY INSTITUTIONAL COMMAND VIEW &bull; ZERO PII EXPOSED</div>
            <div style="font-size:11px;font-weight:600;color:#102a20;background:#d9f2e4;padding:2px 8px;border-radius:999px;">DEMO ROLE PREVIEW &bull; PRODUCTION RBAC</div>
          </div>
          <h2 style="margin:4px 0 2px 0;color:#fff;">🏛️ {pack.localized_agency(lang)} — {pack.localized_label(lang)}</h2>
          <div style="font-size:12px;opacity:0.85;">Aggregated Markaz-level stress signals &amp; crisis dispatch. Personal names, phones, CNICs, and exact GPS coordinates are excluded. Role switching is unlocked here strictly for live demonstration; production restricts this portal to verified officer accounts.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tickets = list_anonymized_tickets(region_id=pack.id)
    demand = get_district_demand_summary(region_id=pack.id)
    dispatches = list_relief_dispatches(region_id=pack.id)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Open Crisis Tickets", sum(1 for t in tickets if t["status"] == "open"))
    k2.metric("Total Urea Demand (bags)", f"{sum(float(d['total_urea_bags'] or 0) for d in demand):,.1f}")
    k3.metric("Legume Seed Requests", sum(int(d["legume_requests"] or 0) for d in demand))
    k4.metric("Relief Dispatches Approved", len(dispatches))

    st.subheader("1. Anonymized District Input & Legume Demand Signals")
    if not demand:
        st.info("No opt-in district demand signals yet. Farmers can opt in from the Voice Co-Pilot Home Screen.")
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
                    st.success("Relief approved and pushed back to affected farmers' home screens!")
                    st.rerun()
            elif ticket.get("officer_note"):
                st.caption(f"Officer note: {ticket['officer_note']}")

    st.subheader("3. Quick Broadcast Relief / Subsidy Notice")
    b1, b2, b3 = st.columns([2, 2, 1])
    b_dist = b1.selectbox("Target District", pack.district_options(), format_func=lambda d: pack.district_name(d, lang), key="bc_dist")
    b_type = b2.selectbox("Notice Type", ["Legume Seed Subsidy (Chickpea/Mung)", "Subsidized Urea Quota", "Canal Rotation Advisory"], key="bc_type")
    if b3.button("📢 Dispatch", key="bc_btn", use_container_width=True):
        approve_relief_dispatch(
            region_id=pack.id,
            district_id=b_dist,
            relief_type=b_type,
            approved_by=officer_name,
            officer_note="Proactive district advisory broadcast.",
        )
        st.success(f"Broadcast sent to farmers in {pack.district_name(b_dist, lang)}.")
        st.rerun()

    if dispatches:
        st.subheader("4. Recent Relief Dispatches")
        st.dataframe(
            [
                {
                    "district": d["district_id"],
                    "relief_type": d["relief_type"],
                    "approved_by": d["approved_by"],
                    "created_at": d["created_at"],
                }
                for d in dispatches
            ],
            use_container_width=True,
            hide_index=True,
        )
