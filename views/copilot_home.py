"""Voice-First AI Co-Pilot Home Screen (Default Landing Experience).

Replaces the 9-tab menu as the default farmer landing experience while keeping
all M01-M11 modules accessible via the Advanced / Officer 9-Tab Mode toggle.
"""
from __future__ import annotations

import json
import streamlit as st
import streamlit.components.v1 as components

from services.alert_engine import list_owner_alerts, respond_to_alert, trigger_outbound_alert
from services.copilot_orchestrator import parse_farmer_utterance, run_copilot_plan
from services.govt_bridge import list_relief_dispatches, submit_crisis_ticket, submit_demand_signal
from services.regions import get_region_pack
from ui.translations import canonical_language, is_rtl


def _speak_controls(text: str, lang_code: str, widget_key: str) -> None:
    """Zero-cost browser Web Speech API Speak / Stop buttons."""
    speech_lang = {"en": "en-US", "ur": "ur-PK", "pa": "pa-PK"}.get(lang_code, "en-US")
    safe_text = json.dumps(text).replace("</", "<\\/")
    safe_lang = json.dumps(speech_lang).replace("</", "<\\/")
    btn_speak = {"en": "Speak Aloud", "ur": "سنیں", "pa": "سنو"}.get(lang_code, "Speak Aloud")
    btn_stop = {"en": "Stop", "ur": "روکیں", "pa": "روکو"}.get(lang_code, "Stop")
    components.html(
        f"""
        <div style="display:flex;gap:8px;align-items:center;font-family:system-ui,sans-serif;">
          <button id="spk_{widget_key}" style="background:#1b4332;color:#fff;border:none;border-radius:8px;padding:7px 14px;cursor:pointer;font-size:13px;">🔊 {btn_speak}</button>
          <button id="stp_{widget_key}" style="background:#edf2ef;color:#1b4332;border:1px solid #b7c9be;border-radius:8px;padding:7px 12px;cursor:pointer;font-size:13px;">⏹ {btn_stop}</button>
        </div>
        <script>
          const s = document.getElementById("spk_{widget_key}");
          const t = document.getElementById("stp_{widget_key}");
          if (s) s.onclick = () => {{
            if (!('speechSynthesis' in window)) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance({safe_text});
            u.lang = {safe_lang};
            window.speechSynthesis.speak(u);
          }};
          if (t) t.onclick = () => {{
            if ('speechSynthesis' in window) window.speechSynthesis.cancel();
          }};
        </script>
        """,
        height=44,
    )


def render(language: str, owner_id: str, region_id: str, strip_names: tuple[str, ...] = ()) -> None:
    lang = canonical_language(language)
    pack = get_region_pack(region_id)
    rtl = is_rtl(language)

    greeting = {
        "en": f"Assalam-o-Alaikum! Welcome to Rehbar Ai ({pack.label}). Tap a big button below or speak your farm plan.",
        "ur": f"السلام علیکم! رہبر ({pack.localized_label('ur')}) میں خوش آمدید۔ نیچے دیا گیا بٹن دبائیں یا اپنا کھیت منصوبہ بولیں۔",
        "pa": f"السلام علیکم! رہبر ({pack.localized_label('pa')}) وچ جی آیاں نوں۔ تھلے وڈا بٹن دباؤ یا اپنا پلان بولو۔",
    }[lang]

    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,#1b4332 0%,#2d6a4f 100%);color:#fff;
                    padding:20px 24px;border-radius:14px;margin-bottom:14px;direction:{'rtl' if rtl else 'ltr'};">
          <div style="font-size:13px;opacity:0.9;">🎙️ Rehbar Ai Voice-First Agentic Co-Pilot &bull; {pack.localized_label(lang)} ({pack.currency})</div>
          <h2 style="margin:6px 0 4px 0;color:#fff;font-size:24px;">{greeting}</h2>
          <div style="font-size:12px;opacity:0.85;">{pack.rate_provenance_note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    _speak_controls(greeting, lang, "hero_greeting")

    # Show incoming Govt -> Farmer relief dispatches scoped to the active district (if selected)
    selected_district = st.session_state.get("cp_district") or st.session_state.get("em_dist")
    if selected_district not in pack.districts:
        selected_district = pack.district_options()[0]
    dispatches = list_relief_dispatches(region_id=pack.id, district_id=selected_district)
    if dispatches:
        latest = dispatches[0]
        msg = latest["message_ur"] if lang == "ur" else (latest["message_pa"] if lang == "pa" else latest["message_en"])
        st.success(f"🏛️ **Govt / Co-op Update ({pack.district_name(selected_district, lang)}):** {msg}")

    # 3 Big Visual / Audio-Guided Action Buttons
    if "copilot_action" not in st.session_state:
        st.session_state.copilot_action = "plan"

    c1, c2, c3 = st.columns(3)
    with c1:
        lbl1 = {"en": "🌾 1. Plan My Crop & Money", "ur": "🌾 1. فصل اور حساب", "pa": "🌾 1. فصل تے حساب"}[lang]
        if st.button(lbl1, use_container_width=True, type="primary" if st.session_state.copilot_action == "plan" else "secondary"):
            st.session_state.copilot_action = "plan"
            st.rerun()
    with c2:
        lbl2 = {"en": "🌦️ 2. Weather & Flood Alert", "ur": "🌦️ 2. موسم اور سیلاب", "pa": "🌦️ 2. موسم تے ہڑھ"}[lang]
        if st.button(lbl2, use_container_width=True, type="primary" if st.session_state.copilot_action == "weather" else "secondary"):
            st.session_state.copilot_action = "weather"
            st.rerun()
    with c3:
        lbl3 = {"en": "🚨 3. Report Emergency to Govt", "ur": "🚨 3. ہنگامی شکایت / نقصان", "pa": "🚨 3. ہنگامی شکایت / نقصان"}[lang]
        if st.button(lbl3, use_container_width=True, type="primary" if st.session_state.copilot_action == "emergency" else "secondary"):
            st.session_state.copilot_action = "emergency"
            st.rerun()

    st.divider()
    action = st.session_state.copilot_action

    # ------------------------------------------------------------------
    # ACTION 1: PLAN MY CROP & CLIMATE (Deterministic Engine + Legume Savings)
    # ------------------------------------------------------------------
    if action == "plan":
        st.subheader({"en": "Plan My Crop, Climate & Water", "ur": "فصل، موسم اور پانی کا منصوبہ", "pa": "فصل، موسم تے پانی دا پلان"}[lang])
        quick_text = st.text_input(
            {"en": "Speak or type your plan (example: '3.5 acres wheat in Sheikhupura')",
             "ur": "بولیں یا لکھیں (مثال: 3.5 acres wheat in Sheikhupura)",
             "pa": "بولو یا لکھو (مثال: 3.5 acres wheat in Sheikhupura)"}[lang],
            value="3.5 acres wheat in Sheikhupura" if pack.id == "pk_punjab" else "2.0 hectare chickpea in Al Ain",
            key="copilot_utterance",
        )
        parsed = parse_farmer_utterance(quick_text, region_id=pack.id)

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            district_id = st.selectbox(
                "District / Oasis",
                pack.district_options(),
                index=pack.district_options().index(parsed.district_id),
                format_func=lambda d: pack.district_name(d, lang),
                key="cp_district",
            )
        with col_b:
            crops = list(pack.crop_reference_rates.keys())
            crop_id = st.selectbox(
                "Crop",
                crops,
                index=crops.index(parsed.crop_id) if parsed.crop_id in crops else 0,
                format_func=lambda c: str(pack.crop_reference_rates[c].get("name", c)),
                key="cp_crop",
            )
        with col_c:
            acreage = st.number_input(f"Area ({pack.area_unit})", min_value=0.1, value=float(parsed.acreage), step=0.5, key="cp_acres")

        report, settlement = run_copilot_plan(
            region_id=pack.id,
            district_id=district_id,
            crop_id=crop_id,
            acreage=acreage,
            tenure_type="owner",
        )

        # Deterministic climate, input & break-even metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Est. Gross Revenue", f"{settlement.gross_revenue:,.0f} {pack.currency}")
        m2.metric("Est. Net Profit", f"{settlement.farmer_net_income:,.0f} {pack.currency}")
        m3.metric("Heatwave Threshold", f"≥ {pack.thresholds.get('heatwave_c', 42):.0f}°C")
        m4.metric("Flood Rain Threshold", f"≥ {pack.thresholds.get('flood_rain_mm_24h', 65):.0f} mm")

        # Climate & agronomic risk cards
        for alert in report.alerts:
            if alert.severity == "red":
                st.error(f"🔴 **{alert.title}** — {alert.message}")
            elif alert.severity == "amber":
                st.warning(f"🟠 **{alert.title}** — {alert.message}")
            elif alert.severity == "green":
                st.success(f"🟢 **{alert.title}** — {alert.message}")
            else:
                st.info(f"ℹ️ **{alert.title}** — {alert.message}")

        _speak_controls(report.spoken_summary[lang], lang, "watchdog_summary")

        # Greener Environment / Soil Nitrogen Impact
        if report.green_impact:
            gi = report.green_impact
            st.markdown(
                f"""
                <div style="background:#edf7f0;border-left:5px solid #2d6a4f;padding:12px 16px;border-radius:8px;margin:10px 0;">
                  <strong>🌱 Greener Soil &amp; Water Savings:</strong>
                  Legume rotation option: <b>{gi.recommended_legume.replace('_', ' ').title()}</b> &bull;
                  Est. urea reduction: <b>~{gi.estimated_fertilizer_reduction_pct:.0f}% ({gi.estimated_urea_saved_bags:g} bags)</b> &bull;
                  Diesel saved: <b>{gi.estimated_diesel_saved_liters:g} L</b> &bull;
                  Irrigation events saved: <b>{gi.estimated_irrigation_events_saved}</b><br/>
                  <span style="font-size:12px;color:#3e594c;">{gi.provenance_note}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Complete All-in-One Final Recommendation & Next Steps
        crop_label = str(pack.crop_reference_rates[crop_id].get("name", crop_id))
        dist_label = pack.district_name(district_id, lang)
        heat_c = pack.thresholds.get("heatwave_c", 42)
        flood_mm = pack.thresholds.get("flood_rain_mm_24h", 65)
        legume_name = report.green_impact.recommended_legume.replace("_", " ").title() if report.green_impact else "Legume"
        urea_saved = f"{report.green_impact.estimated_urea_saved_bags:g}" if report.green_impact else "0"
        diesel_saved = f"{report.green_impact.estimated_diesel_saved_liters:g}" if report.green_impact else "0"
        irrig_saved = report.green_impact.estimated_irrigation_events_saved if report.green_impact else 0

        rec_title = {
            "en": "Complete Recommendation & Next Steps (All-in-One Advice)",
            "ur": "مکمل سفارش اور اگلے اقدامات (ایک ہی جگہ تمام رہنمائی)",
            "pa": "مکمل مشورہ تے اگلے قدم (اکو تھاں ساری رہنمائی)",
        }[lang]
        rec_items = {
            "en": [
                f"Crop & Soil: Plan {acreage:g} {pack.area_unit} of {crop_label} in {dist_label}. Rotate with {legume_name} next cycle to cut urea by ~{urea_saved} bags.",
                f"Money & Safety: Estimated gross revenue is {settlement.gross_revenue:,.0f} {pack.currency} and net profit is {settlement.farmer_net_income:,.0f} {pack.currency}. Always compare dealer/mandi quotes against official reference rates before paying.",
                f"Weather & Water: Watch for heatwave ≥ {heat_c:.0f}°C or heavy rain ≥ {flood_mm:.0f} mm/24h. Saving {irrig_saved} irrigation event(s) and ~{diesel_saved} L diesel helps protect both soil and cash.",
                f"Support & Backup: If weather danger hits, open Tab 2 (Weather Alert) and press 2 to send a privacy-scrubbed request to {pack.localized_agency(lang)} — no personal phone, CNIC, or GPS is ever shared.",
            ],
            "ur": [
                f"فصل اور مٹی: {dist_label} میں {acreage:g} {pack.area_unit} پر {crop_label} کا منصوبہ رکھیں۔ اگلی باری {legume_name} لگانے سے تقریباً {urea_saved} بوری یوریا کی بچت ہو سکتی ہے۔",
                f"بجٹ اور حفاظت: متوقع کل آمدن {settlement.gross_revenue:,.0f} {pack.currency} اور خالص منافع {settlement.farmer_net_income:,.0f} {pack.currency} ہے۔ خریداری یا فروخت سے پہلے سرکاری حوالہ نرخ ضرور ملائیں۔",
                f"موسم اور پانی: {heat_c:.0f}°C سے زیادہ گرمی یا {flood_mm:.0f} ملی میٹر بارش پر نظر رکھیں۔ تقریباً {diesel_saved} لیٹر ڈیزل اور {irrig_saved} آبپاشی کی بچت ممکن ہے۔",
                f"مدد اور ایمرجنسی: خطرے کی صورت میں ٹیب 2 کھولیں اور بٹن 2 دبائیں تاکہ {pack.localized_agency(lang)} کو پرائیویسی محفوظ شکایت بھیجی جا سکے۔",
            ],
            "pa": [
                f"فصل تے مٹی: {dist_label} وچ {acreage:g} {pack.area_unit} تے {crop_label} دا پلان رکھو۔ اگلی واری {legume_name} لان نال تقریباً {urea_saved} بوری یوریا دی بچت ہو سکدی اے۔",
                f"بجٹ تے بچاؤ: متوقع آمدن {settlement.gross_revenue:,.0f} {pack.currency} تے خالص منافع {settlement.farmer_net_income:,.0f} {pack.currency} اے۔ لین دین توں پہلے سرکاری حوالہ ریٹ ضرور ملاؤ۔",
                f"موسم تے پانی: {heat_c:.0f}°C توں ودھ گرمی یا {flood_mm:.0f} ملی میٹر مینہ تے نظر رکھو۔ تقریباً {diesel_saved} لیٹر ڈیزل تے {irrig_saved} پانی دی بچت ممکن اے۔",
                f"مدد تے ایمرجنسی: خطرے ویلے ٹیب 2 کھولو تے بٹن 2 دباؤ تاکہ {pack.localized_agency(lang)} نوں پرائیویسی محفوظ شکایت گھلی جا سکے۔",
            ],
        }[lang]
        rec_note = {
            "en": "Based on verified climate & reference data in Rehbar Ai. Confirm local field conditions before major spending.",
            "ur": "یہ مشورہ مستند موسمی اور حوالہ ڈیٹا پر مبنی ہے۔ بڑے اخراجات سے پہلے مقامی کھیت کی حالت ضرور چیک کریں۔",
            "pa": "ایہہ مشورہ پکے موسمی تے حوالہ ڈیٹا تے مبنی اے۔ وڈے خرچے توں پہلے اپنے کھیت دی حالت ضرور ویکھو۔",
        }[lang]

        items_html = "".join(f"<li style='margin-bottom:6px;'>{line}</li>" for line in rec_items)
        st.markdown(
            f"""
            <div style="background:#f4f8f5;border:1px solid #b7c9be;border-left:5px solid #163A2E;
                        padding:14px 18px;border-radius:10px;margin:12px 0;direction:{'rtl' if rtl else 'ltr'};">
              <div style="font-size:15px;font-weight:700;color:#163A2E;margin-bottom:8px;">📋 {rec_title}</div>
              <ul style="margin:0;padding-{'right' if rtl else 'left'}:18px;color:#1D2A23;font-size:13.5px;line-height:1.55;">
                {items_html}
              </ul>
              <div style="font-size:11.5px;color:#5B6B62;margin-top:8px;">{rec_note}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        _speak_controls(" ".join(rec_items), lang, "final_recommendation")

        # Human Oversight Gate: Confirm before locking / sharing anonymized demand
        st.markdown("##### Human Oversight Gate — Confirm Plan & Optional Anonymized Demand")
        opt_in_share = st.checkbox(
            "Opt in to share anonymized urea/legume demand with district Govt / Co-op hub (NO name or GPS sent)",
            value=False,
            key="cp_opt_in_demand",
        )
        if st.button("✅ Confirm & Lock Plan", type="primary", use_container_width=True, key="cp_confirm_btn"):
            if opt_in_share:
                submit_demand_signal(
                    owner_id=owner_id,
                    region_id=pack.id,
                    district_id=district_id,
                    crop_id=crop_id,
                    urea_bags_needed=report.estimated_urea_bags_needed,
                    dap_bags_needed=acreage,
                    legume_interest=crop_id in {"chickpea", "mung_bean"},
                    stress_flag=report.overall_status,
                )
                st.success("Plan locked and anonymized demand signal sent to your district hub (zero PII shared).")
            else:
                st.success("Plan locked locally on your device. No data shared externally.")

    # ------------------------------------------------------------------
    # ACTION 2: WEATHER & FLOOD ALERT (Proactive Outbound Voice Call Sim)
    # ------------------------------------------------------------------
    elif action == "weather":
        st.subheader({"en": "Proactive Flood & Heatwave Voice-Call Engine", "ur": "سیلاب اور شدید گرمی کے خودکار کال الرٹ", "pa": "ہڑھ تے سخت گرمی دے خودکار کال الرٹ"}[lang])
        st.caption(
            f"Thresholds for {pack.label}: Heatwave ≥ **{pack.thresholds.get('heatwave_c', 42):.0f}°C** | "
            f"Flood Rain ≥ **{pack.thresholds.get('flood_rain_mm_24h', 65):.0f} mm / 24h**"
        )
        s1, s2, s3 = st.columns(3)
        w_district = s1.selectbox(
            "District",
            pack.district_options(),
            format_func=lambda d: pack.district_name(d, lang),
            key="wa_district",
        )
        sim_temp = s2.number_input("Test Peak Temp (°C)", min_value=0.0, max_value=60.0, value=float(pack.thresholds.get("heatwave_c", 42.0) + 2.0), key="wa_temp")
        sim_rain = s3.number_input("Test 24h Rain (mm)", min_value=0.0, max_value=300.0, value=0.0, key="wa_rain")

        if st.button("📞 Simulate Outbound Voice Call Alert", type="primary", key="wa_sim_btn"):
            created = trigger_outbound_alert(
                owner_id=owner_id,
                region_id=pack.id,
                district_id=w_district,
                forecast_max_temp_c=sim_temp,
                forecast_rain_24h_mm=sim_rain,
            )
            if created:
                st.warning("Outbound voice call queued (simulated — no telecom charges).")
                st.rerun()
            else:
                st.success("Weather below danger thresholds — no outbound alert needed.")

        alerts = list_owner_alerts(owner_id=owner_id, limit=10)
        if not alerts:
            st.info("No outbound alerts yet. Click 'Simulate Outbound Voice Call Alert' above to test the workflow.")
        for al in alerts:
            msg = al["message_ur"] if lang == "ur" else (al["message_pa"] if lang == "pa" else al["message_en"])
            badge = "🔴" if al["severity"] == "red" else "🟠"
            with st.container(border=True):
                st.markdown(f"{badge} **{al['alert_type'].replace('_', ' ').title()}** — `{al['status'].upper()}` ({al['created_at']})")
                st.write(msg)
                _speak_controls(msg, lang, f"al_{al['id'][:8]}")
                if al["status"] == "pending":
                    b1, b2 = st.columns(2)
                    if b1.button("1️⃣ Press 1 — Acknowledge Alert", key=f"ack_{al['id']}", use_container_width=True):
                        respond_to_alert(alert_id=al["id"], owner_id=owner_id, action="acknowledge")
                        st.rerun()
                    if b2.button("2️⃣ Press 2 — Escalate to Govt Emergency", key=f"esc_{al['id']}", use_container_width=True):
                        respond_to_alert(alert_id=al["id"], owner_id=owner_id, action="escalate")
                        submit_crisis_ticket(
                            owner_id=owner_id,
                            region_id=al["region_id"],
                            district_id=al["district_id"],
                            crisis_type="flood" if "flood" in al["alert_type"] else "heatwave",
                            description=f"Farmer escalated outbound {al['alert_type']} (value={al['metric_value']}).",
                            severity="high",
                            strip_names=strip_names,
                            forecast_temp_c=al["metric_value"] if "heat" in al["alert_type"] else None,
                            forecast_rain_mm=al["metric_value"] if "flood" in al["alert_type"] else None,
                        )
                        st.success("Emergency escalated to Govt / Co-op Command View (privacy-scrubbed).")
                        st.rerun()

    # ------------------------------------------------------------------
    # ACTION 3: REPORT EMERGENCY TO GOVT (Privacy-Scrubbed Two-Way Bridge)
    # ------------------------------------------------------------------
    else:
        st.subheader({"en": "Report Emergency to Govt (Privacy-Scrubbed)", "ur": "حکومت کو ہنگامی شکایت بھیجیں (پرائیویسی محفوظ)", "pa": "سرکار نوں ہنگامی شکایت گھلو (پرائیویسی محفوظ)"}[lang])
        st.caption(f"Routing to **{pack.localized_agency(lang)}**. Emails, phone numbers, CNIC IDs, and exact GPS coordinates are automatically stripped.")
        e1, e2, e3 = st.columns(3)
        e_district = e1.selectbox("District", pack.district_options(), format_func=lambda d: pack.district_name(d, lang), key="em_dist")
        e_type = e2.selectbox("Emergency Type", ["flood", "canal_breach", "pest_attack", "heatwave", "fertilizer_shortage"], key="em_type")
        e_sev = e3.selectbox("Severity", ["high", "medium", "low"], key="em_sev")
        e_desc = st.text_area(
            "Describe the emergency (do not worry — PII will be scrubbed automatically)",
            placeholder="Example: Water rising near fields, wheat crop at risk. Call 0300-1234567 at 31.7167, 73.9850",
            key="em_desc",
        )
        if st.button("🚨 Send Privacy-Scrubbed Emergency Ticket", type="primary", key="em_submit"):
            ticket = submit_crisis_ticket(
                owner_id=owner_id,
                region_id=pack.id,
                district_id=e_district,
                crisis_type=e_type,
                description=e_desc or f"{e_type} reported in {e_district}.",
                severity=e_sev,
                strip_names=strip_names,
            )
            st.success(f"Ticket `{ticket['id'][:8]}` sent to **{pack.emergency_agency}**.")
            st.info(f"Scrubbed text stored: `{ticket['summary_scrubbed']}`")
