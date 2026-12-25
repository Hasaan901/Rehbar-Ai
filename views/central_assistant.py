"""Central Multilingual AI Agricultural Assistant (Stage 4).

Supports:
- Text & browser voice input (Web Speech API, graceful fallback)
- Spoken responses with Listen / Pause / Resume / Stop & language controls (en/ur/pa)
- Evidence-grounded answers using farmer's saved onboarding profile, climate baselines,
  region reference rates, early warnings, and government scheme catalog
- Profile update proposals requiring EXPLICIT user confirmation before writing to SQLite
- Direct creation of support requests to extension workers
- Strict honesty: never fabricates weather, prices, or government schemes
"""
from __future__ import annotations

from html import escape
import json
import re
import streamlit as st
import streamlit.components.v1 as components

import config
from services.early_warnings import generate_location_warnings
from services.extension_service import create_support_request, list_anonymized_pest_reports
from services.onboarding_service import (
    calculate_profile_completeness,
    get_onboarding_profile,
    log_profile_update_audit,
    save_onboarding_draft,
)
from services.regions import get_region_pack
from services.schemes_service import list_schemes_for_farmer
from ui.translations import canonical_language


def render_speech_player(text: str, lang_code: str, widget_id: str) -> None:
    """Browser Web Speech API player with Listen, Pause, Resume, Stop & fallback note."""
    speech_lang = {"en": "en-US", "ur": "ur-PK", "pa": "pa-PK"}.get(lang_code, "en-US")
    safe_text = json.dumps(text).replace("</", "<\\/")
    safe_lang = json.dumps(speech_lang).replace("</", "<\\/")
    lbl_listen = {"en": "Listen to details", "ur": "تفصیل سنیں", "pa": "تفصیل سنو"}.get(lang_code, "Listen to details")
    lbl_pause = {"en": "Pause", "ur": "روکیں", "pa": "روکو"}.get(lang_code, "Pause")
    lbl_resume = {"en": "Resume", "ur": "جاری", "pa": "چالو"}.get(lang_code, "Resume")
    lbl_stop = {"en": "Stop", "ur": "بند", "pa": "بند"}.get(lang_code, "Stop")
    components.html(
        f"""
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-family:system-ui,sans-serif;font-size:12px;">
          <button id="play_{widget_id}" style="background:#143E30;color:#fff;border:0;border-radius:8px;padding:6px 12px;cursor:pointer;">🔊 {lbl_listen}</button>
          <button id="pause_{widget_id}" style="background:#F4F7F3;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:6px 10px;cursor:pointer;">⏸ {lbl_pause}</button>
          <button id="resume_{widget_id}" style="background:#F4F7F3;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:6px 10px;cursor:pointer;">▶ {lbl_resume}</button>
          <button id="stop_{widget_id}" style="background:#FCECEC;color:#9E2A2B;border:1px solid #EBC6C6;border-radius:8px;padding:6px 10px;cursor:pointer;">⏹ {lbl_stop}</button>
          <span id="status_{widget_id}" style="color:#5A6B61;font-size:11px;"></span>
        </div>
        <script>
          const stEl = document.getElementById("status_{widget_id}");
          const supported = 'speechSynthesis' in window;
          if (!supported && stEl) stEl.textContent = "Voice playback not supported in this browser; read the text above.";
          const playBtn = document.getElementById("play_{widget_id}");
          const pauseBtn = document.getElementById("pause_{widget_id}");
          const resumeBtn = document.getElementById("resume_{widget_id}");
          const stopBtn = document.getElementById("stop_{widget_id}");
          if (playBtn) playBtn.onclick = () => {{
            if (!supported) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance({safe_text});
            u.lang = {safe_lang};
            u.onstart = () => {{ if (stEl) stEl.textContent = "Speaking ({speech_lang})..."; }};
            u.onend = () => {{ if (stEl) stEl.textContent = ""; }};
            window.speechSynthesis.speak(u);
          }};
          if (pauseBtn) pauseBtn.onclick = () => {{ if (supported) window.speechSynthesis.pause(); }};
          if (resumeBtn) resumeBtn.onclick = () => {{ if (supported) window.speechSynthesis.resume(); }};
          if (stopBtn) stopBtn.onclick = () => {{
            if (supported) window.speechSynthesis.cancel();
            if (stEl) stEl.textContent = "";
          }};
        </script>
        """,
        height=44,
    )


def _generate_evidence_reply(
    query: str,
    owner_id: str,
    profile: dict | None,
    lang_code: str,
) -> tuple[str, str, dict | None]:
    """Return (reply_text, source_note, optional_pending_profile_update)."""
    q = str(query or "").strip()
    low = q.lower()
    pack = get_region_pack("pk_punjab")
    district_id = (profile or {}).get("district_id") or "sheikhupura"
    district_name = config.PILOT_DISTRICTS.get(district_id, district_id.title())
    crops = (profile or {}).get("current_crops") or []
    acres = (profile or {}).get("total_land_acres")
    soil = (profile or {}).get("soil_type") or "unknown"
    water = (profile or {}).get("water_source") or "unknown"
    water_av = (profile or {}).get("water_availability") or "unknown"
    budget = (profile or {}).get("farming_budget_pkr")

    # Detect explicit profile update intent (returns proposal ONLY — never auto-saves!)
    acres_match = re.search(r"(?:update|change|set|my land(?:\s+is|\s+to)?|have)\s+(?:my\s+land\s+(?:to|is)\s+)?(\d+(?:\.\d+)?)\s*acres?", low)
    if acres_match:
        new_acres = float(acres_match.group(1))
        return (
            f"I can update your farm's total land size to **{new_acres} acres**. "
            "Please review and click **Confirm Profile Update** below before I save this change.",
            "Pending user confirmation — no database change has been made yet.",
            {"total_land_acres": new_acres},
        )
    budget_match = re.search(r"(?:update|change|set)\s+budget\s+(?:to\s+)?(\d[\d,]*)", low.replace(" ", ""))
    if budget_match:
        new_budget = int(budget_match.group(1).replace(",", ""))
        return (
            f"I can update your seasonal farming budget to **PKR {new_budget:,}**. "
            "Please click **Confirm Profile Update** below to save.",
            "Pending user confirmation — no database change has been made yet.",
            {"farming_budget_pkr": new_budget},
        )

    # Soil questions
    if any(w in low for w in ("soil", "ph", "fertility", "salin", "مٹی", "زرخیز")):
        ph_txt = f"{profile['soil_ph']}" if profile and profile.get("soil_ph") is not None else "unknown"
        return (
            f"Based on your saved profile in **{district_name}**, your soil type is **{soil}** and recorded pH is **{ph_txt}**. "
            "Because exact soil NPK/EC lab values are not verified unless you upload test results, I recommend collecting a composite "
            "sample for your **District Soil & Water Testing Laboratory** before applying high fertilizer doses.",
            "Source: Farmer's saved profile + Soil Fertility Research Institute guidance. Uncertainty: No live lab test connected.",
            None,
        )

    # Water / irrigation questions
    if any(w in low for w in ("water", "irrigat", "canal", "tubewell", "diesel", "پانی", "نہر", "آبپاشی")):
        return (
            f"Your profile shows water source **{water.replace('_', ' ')}** with **{water_av}** availability "
            f"for **{', '.join(crops) if crops else 'your planned crops'}** in **{district_name}**. "
            f"Regional heatwave threshold is ≥ {pack.thresholds.get('heatwave_c', 42):.0f}°C; during hot spells, "
            "irrigate at dawn or dusk to reduce evaporation loss. Note: live canal warabandi schedules are not integrated.",
            "Source: Farmer profile + Rehbar AI Region Pack (pk_punjab). Limitation: No live canal rotation API.",
            None,
        )

    # Fertilizer / cost / market questions
    if any(w in low for w in ("fertil", "urea", "dap", "price", "market", "cost", "budget", "کھاد", "یوریا", "منڈی", "قیمت")):
        urea_ref = pack.fertilizer_rate("urea") or {}
        dap_ref = pack.fertilizer_rate("dap") or {}
        crop_key = crops[0] if crops and crops[0] in pack.crop_reference_rates else "wheat"
        crop_ref = pack.crop_rate(crop_key) or {}
        return (
            f"Reference pilot benchmarks for **{district_name}** ({pack.currency}): "
            f"Urea ~{urea_ref.get('price_per_bag', 'N/A')} PKR/bag, DAP ~{dap_ref.get('price_per_bag', 'N/A')} PKR/bag, "
            f"and {crop_key.title()} reference ~{crop_ref.get('price_per_unit', 'N/A')} PKR/{pack.yield_unit}. "
            f"Your saved seasonal budget is **PKR {int(budget or 0):,}**. Always verify current local mandi and dealer quotes before purchasing.",
            f"Source: {pack.rate_provenance_note} (NOT a live real-time mandi API feed).",
            None,
        )

    # Weather / warning questions
    if any(w in low for w in ("weather", "rain", "flood", "heat", "alert", "warning", "موسم", "بارش", "سیلاب", "گرمی")):
        pests = list_anonymized_pest_reports(district_id=district_id)
        warnings = generate_location_warnings(owner_id=owner_id, district_id=district_id, profile=profile, recent_pest_reports=pests)
        bullets = "\n".join(f"- **{w['title']}**: {w['message']}" for w in warnings[:3])
        return (
            f"Current location-aware advisories for **{district_name}**:\n{bullets}",
            "Source: Region thresholds, saved profile & anonymized local reports. Limitation: Open Weather & Climate module for live forecast fetch.",
            None,
        )

    # Government scheme questions
    if any(w in low for w in ("scheme", "subsidy", "kissan card", "loan", "government", "solar", "حکومت", "سبسڈی")):
        schemes = list_schemes_for_farmer(owner_id, profile)
        top = "\n".join(f"- **{s['title']}** ({s['match_level']})" for s in schemes[:4])
        return (
            f"Here are documented Punjab agricultural support programmes relevant to your profile:\n{top}\n\n"
            "Note: Rehbar AI does **not** have a live official submission integration — verify open application windows with your local Tehsil Agriculture Office.",
            "Source: Rehbar AI documented Punjab schemes reference catalog (informational only).",
            None,
        )

    # Pest & disease questions
    if any(w in low for w in ("pest", "disease", "insect", "yellow", "rust", "aphid", "کیڑے", "بیماری")):
        pests = list_anonymized_pest_reports(district_id=district_id)
        cnt = len(pests)
        return (
            f"There are currently **{cnt}** anonymized pest/disease report(s) recorded in **{district_name}**. "
            "For accurate diagnosis, describe affected plant parts (leaf, stem, root), stage, and moisture conditions, "
            "or submit a **Support Request** below so an Agricultural Extension Worker can inspect the field. "
            "Avoid spraying unverified chemicals before confirming the pest.",
            "Source: Anonymized local Rehbar AI reports. Limitation: Automated leaf-photo vision CV model is not connected in this deployment.",
            None,
        )

    # Default profile-aware helpful overview
    pct, missing = calculate_profile_completeness(profile)
    miss_txt = f" Missing sections: {', '.join(missing[:3])}." if missing else " Your profile is complete."
    return (
        f"Assalam-o-Alaikum! I have your **{district_name}** farm context loaded "
        f"({acres or 'unspecified'} acres, soil: {soil}, water: {water}, crops: {', '.join(crops) if crops else 'none recorded'}). "
        f"Your profile is **{pct}% complete**.{miss_txt}\n\n"
        "Ask me about **soil, irrigation, fertilizer costs, weather alerts, pests, market benchmarks, or government schemes**, "
        "or say *'update my land to 6 acres'* to propose a confirmed profile change.",
        "Source: Farmer's private saved profile in local SQLite.",
        None,
    )


def render(language: str, *, owner_id: str, compact: bool = False) -> None:
    lang = canonical_language(language)
    profile = get_onboarding_profile(owner_id)

    if not compact:
        st.markdown(
            """
            <div class="rh-page-banner">
              <div class="rh-banner-kicker">CENTRAL AI AGRICULTURAL ASSISTANT · EVIDENCE-GROUNDED</div>
              <h2>Rehbar AI Advisor</h2>
              <p>Ask questions in English, Urdu, or Punjabi. Speaks details aloud, respects uncertainty, and always asks permission before changing your farm profile.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    speech_lang_choice = st.radio(
        "Voice playback language",
        ("en", "ur", "pa"),
        index=("en", "ur", "pa").index(lang) if lang in ("en", "ur", "pa") else 0,
        format_func=lambda c: {"en": "English", "ur": "اردو", "pa": "پنجابی"}[c],
        horizontal=True,
        key=f"ca_voice_lang_{'c' if compact else 'f'}",
    )

    history_key = "ca_chat_history"
    if history_key not in st.session_state:
        st.session_state[history_key] = []

    pending_key = "ca_pending_profile_update"
    if st.session_state.get(pending_key):
        pending = st.session_state[pending_key]
        with st.container(border=True):
            st.warning(f"⚠️ **Confirm Profile Update:** Rehbar AI wants to update: `{pending}`")
            b1, b2 = st.columns(2)
            if b1.button("✅ Confirm & Save Update", key=f"ca_confirm_upd_{'c' if compact else 'f'}", type="primary", use_container_width=True):
                save_onboarding_draft(owner_id, pending, onboarding_status=(profile or {}).get("onboarding_status", "in_progress"))
                log_profile_update_audit(owner_id, source="ai_assistant_confirmed", changed_fields=pending, confirmed_by_user=True)
                st.session_state.pop(pending_key, None)
                st.success("Profile updated and audited with your permission.")
                st.rerun()
            if b2.button("Cancel", key=f"ca_cancel_upd_{'c' if compact else 'f'}", use_container_width=True):
                st.session_state.pop(pending_key, None)
                st.rerun()

    # Display recent messages
    for idx, msg in enumerate(st.session_state[history_key][-10:]):
        if msg["role"] == "user":
            st.markdown(f'<div class="rh-assistant-bubble-user">{escape(msg["text"])}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="rh-assistant-bubble-ai">{escape(msg["text"]).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
            if msg.get("source"):
                st.markdown(f'<div class="rh-source-note">{escape(msg["source"])}</div>', unsafe_allow_html=True)
            render_speech_player(msg["text"], speech_lang_choice, f"{'c' if compact else 'f'}_{idx}")

    # Quick question suggestions
    if not compact:
        st.caption("Quick prompts:")
        qp = st.columns(4)
        for col, txt in zip(
            qp,
            [
                "Check my soil advice",
                "Irrigation & water guidance",
                "Current weather alerts",
                "Relevant government schemes",
            ],
        ):
            if col.button(txt, key=f"ca_qp_{txt[:10]}", use_container_width=True):
                reply, src, upd = _generate_evidence_reply(txt, owner_id, profile, speech_lang_choice)
                st.session_state[history_key].append({"role": "user", "text": txt})
                st.session_state[history_key].append({"role": "assistant", "text": reply, "source": src})
                if upd:
                    st.session_state[pending_key] = upd
                st.rerun()

    # Text input
    with st.form(f"ca_form_{'c' if compact else 'f'}", clear_on_submit=True):
        user_q = st.text_input(
            "Ask your farm advisor",
            placeholder="Ask about crops, soil, irrigation, fertilizer, pests, weather, or schemes...",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Ask Rehbar AI", type="primary", use_container_width=True)
    if submitted and user_q.strip():
        reply, src, upd = _generate_evidence_reply(user_q, owner_id, profile, speech_lang_choice)
        st.session_state[history_key].append({"role": "user", "text": user_q.strip()})
        st.session_state[history_key].append({"role": "assistant", "text": reply, "source": src})
        if upd:
            st.session_state[pending_key] = upd
        st.rerun()

    # Quick action: Create Extension Worker Support Request right from assistant
    if not compact:
        with st.expander("Need field help? Create an Extension Worker Support Request"):
            sr_cat = st.selectbox("Category", ["Crop Health / Pest", "Soil Testing", "Irrigation / Water", "Fertilizer Advice", "Financial / Scheme Guidance"], key="ca_sr_cat")
            sr_subj = st.text_input("Short Subject", key="ca_sr_subj")
            sr_desc = st.text_area("Details", key="ca_sr_desc")
            if st.button("Submit Support Request", key="ca_sr_btn", type="primary"):
                if sr_subj.strip() and sr_desc.strip():
                    create_support_request(
                        owner_id=owner_id,
                        district_id=(profile or {}).get("district_id") or "sheikhupura",
                        tehsil=(profile or {}).get("tehsil"),
                        category=sr_cat,
                        subject=sr_subj,
                        description=sr_desc,
                    )
                    st.success("Support request created and routed to your district extension queue.")
                else:
                    st.warning("Please enter both a subject and details.")
