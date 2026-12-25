"""Guided Farmer Onboarding — Conversational AI & Manual Form Modes.

Allows farmers to skip unknown questions (including soil), go back, edit previous
answers, save progress & resume later, review everything, and explicitly grant
permission before saving and activating the farm profile.
"""
from __future__ import annotations

from html import escape
import json
import streamlit as st
import streamlit.components.v1 as components

import config
from models.voice import resolve_voice_language
from services.onboarding_service import (
    ONBOARDING_STEPS,
    PUNJAB_TEHSILS,
    SOIL_TYPE_OPTIONS,
    add_field,
    complete_onboarding,
    delete_field,
    get_onboarding_profile,
    list_fields,
    parse_conversational_answer,
    save_onboarding_draft,
)
from services.voice.asr import get_default_asr_provider, transcribe_audio
from services.voice.audio import compute_audio_digest, validate_wav_audio
from ui.translations import canonical_language, is_rtl

_STEP_PROMPTS = {
    "personal": {
        "en": "Assalam-o-Alaikum! Let's start with your name, contact info (optional), and years of farming experience.",
        "ur": "السلام علیکم! آئیے آپ کا نام، رابطہ (اختیاری) اور کاشتکاری کے تجربے سے شروع کریں۔",
        "pa": "السلام علیکم! آؤ تہاڈا ناں، رابطہ (مرضی نال) تے کھیتی تجربے توں شروع کریے۔",
    },
    "location": {
        "en": "Which district, tehsil, and village is your farm in? GPS coordinates are optional and only saved with your permission.",
        "ur": "آپ کا کھیت کس ضلع، تحصیل اور گاؤں میں ہے؟ GPS صرف آپ کی اجازت سے محفوظ ہوگا۔",
        "pa": "تہاڈا کھیت کس ضلعے، تحصیل تے پنڈ وچ اے؟ GPS صرف تہاڈی اجازت نال محفوظ ہووے گا۔",
    },
    "land": {
        "en": "How many acres do you farm in total, and is the land owned, leased, or tenant/batai? You can also add individual fields below.",
        "ur": "آپ کل کتنے ایکڑ زمین کاشت کرتے ہیں اور ملکیت کی نوعیت کیا ہے؟",
        "pa": "تسیں کل کنے ایکڑ واہندے او تے زمین اپنی اے، ٹھیکے تے یا بٹائی تے؟",
    },
    "soil": {
        "en": "Tell me about your soil (type, pH, fertility, drainage). It is completely okay to skip or mark 'unknown' if you haven't tested your soil.",
        "ur": "اپنی مٹی کی قسم، پی ایچ اور زرخیزی بتائیں۔ اگر معلوم نہ ہو تو 'نامعلوم' منتخب کریں یا چھوڑ دیں۔",
        "pa": "اپنی مٹی دی قسم، پی ایچ تے طاقت دسو۔ پتہ ناں ہووے تے 'نامعلوم' چنو یا چھڈ دیو۔",
    },
    "water": {
        "en": "What is your main water source (canal, tubewell, rainfed), irrigation method, frequency, and any water shortages?",
        "ur": "آپ کے پانی کا بنیادی ذریعہ کیا ہے اور آبپاشی میں کوئی مشکل تو نہیں؟",
        "pa": "تہاڈے پانی دا وڈا ذریعہ کی اے تے آبپاشی وچ کوئی مسئلہ تے نئیں؟",
    },
    "crops": {
        "en": "Which crops are you currently growing, what did you grow previously, and what do you plan next?",
        "ur": "اس وقت کون سی فصلیں لگی ہیں، پچھلی فصل کون سی تھی اور آئندہ کیا منصوبہ ہے؟",
        "pa": "ہن کیہڑیاں فصلاں لگیاں نیں، پچھلی فصل کی سی تے اگلی واری کی پلان اے؟",
    },
    "resources": {
        "en": "What resources do you have available (seeds, fertilizers, tractor/machinery, labour, livestock)?",
        "ur": "آپ کے پاس کون سے وسائل دستیاب ہیں (بیج، کھاد، مشینری، مزدور، مویشی)؟",
        "pa": "تہاڈے کول کیہڑے وسائل نیں (بیج، کھاد، مشینری، کامے، ڈنگر)؟",
    },
    "financial": {
        "en": "What is your approximate seasonal farming budget (PKR), key input costs, and any financial limitations?",
        "ur": "آپ کا اندازاً موسمی بجٹ (روپے)، بڑے اخراجات اور مالی مشکلات کیا ہیں؟",
        "pa": "تہاڈا اندازاً موسمی بجٹ، وڈے خرچے تے مالی مسئلے کی نیں؟",
    },
    "challenges": {
        "en": "What are your biggest challenges (pests, water, soil, weather, market) and top goals for this season?",
        "ur": "آپ کے بڑے مسائل (کیڑے، پانی، مٹی، موسم، منڈی) اور اس سیزن کے اہداف کیا ہیں؟",
        "pa": "تہاڈے وڈے مسئلے (کیڑے، پانی، مٹی، موسم، منڈی) تے اس سیزن دے مقصد کی نیں؟",
    },
    "review": {
        "en": "Please review your farm profile carefully. You can go back to edit any section. Give permission below to save and unlock your personalized dashboard.",
        "ur": "برائے مہربانی اپنے فارم پروفائل کا جائزہ لیں۔ محفوظ کرنے اور ڈیش بورڈ کھولنے کے لیے نیچے اجازت دیں۔",
        "pa": "اپنے کھیت پروفائل دا جائزہ لو۔ محفوظ کرن تے ڈیش بورڈ کھولن لئی تھلے اجازت دیو۔",
    },
}


def _read_audio_bytes(audio_obj: object) -> bytes | None:
    if audio_obj is None:
        return None
    limit = config.VOICE_MAX_BYTES + 1
    if isinstance(audio_obj, (bytes, bytearray)):
        return bytes(audio_obj[:limit])
    if hasattr(audio_obj, "read"):
        if hasattr(audio_obj, "seek"):
            try:
                audio_obj.seek(0)
            except Exception:
                pass
        try:
            data = audio_obj.read(limit)
        except TypeError:
            data = audio_obj.read()
        return bytes(data[:limit]) if data is not None else None
    if hasattr(audio_obj, "getvalue"):
        data = audio_obj.getvalue()
        return bytes(data[:limit]) if data is not None else None
    return None


def _speak_button(text: str, lang_code: str, key: str) -> None:
    speech_lang = {"en": "en-US", "ur": "ur-PK", "pa": "pa-PK"}.get(lang_code, "en-US")
    safe_text = json.dumps(text).replace("</", "<\\/")
    safe_lang = json.dumps(speech_lang).replace("</", "<\\/")
    lbl = {"en": "Listen", "ur": "سنیں", "pa": "سنو"}.get(lang_code, "Listen")
    lbl_pause = {"en": "Pause", "ur": "وقفہ", "pa": "روکو"}.get(lang_code, "Pause")
    lbl_resume = {"en": "Resume", "ur": "جاری", "pa": "چالو"}.get(lang_code, "Resume")
    components.html(
        f"""
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-family:system-ui,sans-serif;">
          <button id="onb_sp_{key}" style="background:#143E30;color:#fff;border:0;border-radius:8px;padding:5px 12px;font-size:12px;cursor:pointer;">🔊 {lbl}</button>
          <button id="onb_pa_{key}" style="background:#EEF3EC;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:5px 10px;font-size:12px;cursor:pointer;">⏸ {lbl_pause}</button>
          <button id="onb_re_{key}" style="background:#EEF3EC;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:5px 10px;font-size:12px;cursor:pointer;">▶ {lbl_resume}</button>
          <button id="onb_st_{key}" style="background:#FCECEC;color:#9E2A2B;border:1px solid #EBC6C6;border-radius:8px;padding:5px 10px;font-size:12px;cursor:pointer;">⏹</button>
          <span id="onb_ms_{key}" style="font-size:11px;color:#5A6B61;"></span>
        </div>
        <script>
          const s = document.getElementById("onb_sp_{key}");
          const p = document.getElementById("onb_pa_{key}");
          const r = document.getElementById("onb_re_{key}");
          const t = document.getElementById("onb_st_{key}");
          const m = document.getElementById("onb_ms_{key}");
          const ok = 'speechSynthesis' in window;
          if (!ok && m) m.textContent = "Speech playback not supported in this browser.";
          if (s) s.onclick = () => {{
            if (!ok) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance({safe_text});
            u.lang = {safe_lang};
            u.rate = 0.96;
            u.onstart = () => {{ if (m) m.textContent = "Speaking..."; }};
            u.onend = () => {{ if (m) m.textContent = ""; }};
            window.speechSynthesis.speak(u);
          }};
          if (p) p.onclick = () => {{ if (ok) window.speechSynthesis.pause(); }};
          if (r) r.onclick = () => {{ if (ok) window.speechSynthesis.resume(); }};
          if (t) t.onclick = () => {{ if (ok) window.speechSynthesis.cancel(); if (m) m.textContent = ""; }};
        </script>
        """,
        height=42,
    )


def render(language: str, *, owner_id: str, on_complete_mode: str = "farmer_platform") -> None:
    lang = canonical_language(language)
    rtl = is_rtl(language)
    profile = get_onboarding_profile(owner_id) or {}

    if "onb_step" not in st.session_state:
        st.session_state["onb_step"] = int(profile.get("current_step", 0))
    if "onb_mode" not in st.session_state:
        st.session_state["onb_mode"] = profile.get("onboarding_mode", "conversational")

    step = max(0, min(len(ONBOARDING_STEPS) - 1, int(st.session_state["onb_step"])))
    step_key, step_en, step_ur, step_pa = ONBOARDING_STEPS[step]
    step_label = step_ur if lang == "ur" else (step_pa if lang == "pa" else step_en)
    pct = int(round(((step + 1) / len(ONBOARDING_STEPS)) * 100))

    # Animated Header & Progress
    pills_html = "".join(
        f'<span class="rh-step-pill {"active" if i == step else ("done" if i < step else "")}">'
        f'{i + 1}. {escape(s[2] if lang == "ur" else (s[3] if lang == "pa" else s[1]))}</span>'
        for i, s in enumerate(ONBOARDING_STEPS)
    )
    st.markdown(
        f"""
        <div class="rh-onb-shell" style="direction:{'rtl' if rtl else 'ltr'};">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
            <div>
              <div class="rh-banner-kicker" style="color:#4A614F;">
                {'FARMER ONBOARDING · STEP ' + str(step + 1) + ' OF ' + str(len(ONBOARDING_STEPS))}
              </div>
              <h2 style="margin:2px 0 0;color:#143E30;">{escape(step_label)}</h2>
            </div>
            <span class="rh-badge rh-badge-green">{pct}% complete</span>
          </div>
          <div class="rh-progress-track" role="progressbar" aria-label="{escape(step_label)}"
               aria-valuemin="0" aria-valuemax="100" aria-valuenow="{pct}">
            <div class="rh-progress-fill" style="width:{pct}%;"></div>
          </div>
          <div class="rh-step-pills">{pills_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Mode switcher: AI-Guided Conversation vs Manual Form
    mc1, mc2, mc3 = st.columns([1.2, 1.2, 1])
    if mc1.button(
        "💬 AI-Guided Conversation",
        key="onb_mode_conv",
        type="primary" if st.session_state["onb_mode"] == "conversational" else "secondary",
        use_container_width=True,
    ):
        st.session_state["onb_mode"] = "conversational"
        save_onboarding_draft(owner_id, profile, current_step=step, onboarding_mode="conversational")
        st.rerun()
    if mc2.button(
        "📝 Manual Form",
        key="onb_mode_manual",
        type="primary" if st.session_state["onb_mode"] == "manual" else "secondary",
        use_container_width=True,
    ):
        st.session_state["onb_mode"] = "manual"
        save_onboarding_draft(owner_id, profile, current_step=step, onboarding_mode="manual")
        st.rerun()
    if mc3.button("💾 Save & Continue Later", key="onb_save_later", use_container_width=True):
        save_onboarding_draft(owner_id, profile, current_step=step, onboarding_mode=st.session_state["onb_mode"])
        st.success("Progress saved! You can return anytime and resume from this step.")

    prompt_text = _STEP_PROMPTS[step_key][lang]
    st.markdown(f'<div class="rh-assistant-bubble-ai" style="direction:{"rtl" if rtl else "ltr"};">🌱 {escape(prompt_text)}</div>', unsafe_allow_html=True)
    _speak_button(prompt_text, lang, f"s{step}")

    # Conversational voice + text reply box (available in conversational mode before review)
    if st.session_state["onb_mode"] == "conversational" and step_key != "review":
        with st.container(border=True):
            # Real microphone capture wired to local Whisper ASR
            if getattr(config, "VOICE_ENABLED", True):
                v_lang = resolve_voice_language(lang)
                asr_ok = False
                asr_prov = None
                try:
                    asr_prov = get_default_asr_provider(v_lang)
                    asr_ok = bool(asr_prov.is_available(v_lang))
                except Exception:
                    asr_ok = False
                st.caption("🎙️ Speak your answer (auto-fills & advances when local speech model is ready)")
                dig_key = f"onb_mic_digest_{step_key}"
                att_key = f"onb_mic_attempt_{step_key}"
                att = int(st.session_state.get(att_key, 0))
                audio = st.audio_input(
                    "Record your answer",
                    key=f"onb_audio_input_{step_key}_{att}",
                    label_visibility="collapsed",
                )
                if not asr_ok:
                    st.caption("○ Local Whisper ASR model not installed on this server; please type your answer below or skip.")
                raw_audio = _read_audio_bytes(audio)
                if raw_audio:
                    digest = compute_audio_digest(raw_audio)
                    if digest != st.session_state.get(dig_key):
                        val_res = validate_wav_audio(raw_audio)
                        if not val_res.is_valid:
                            st.error(f"Audio could not be processed ({val_res.error_code or 'invalid_audio'}).")
                        elif not asr_ok or asr_prov is None:
                            st.warning("Local speech-to-text model is not installed. Please type your reply below.")
                            st.session_state[dig_key] = digest
                        else:
                            with st.spinner("Transcribing your answer..."):
                                tr = transcribe_audio(raw_audio, v_lang, provider=asr_prov)
                            st.session_state[dig_key] = digest
                            st.session_state[att_key] = att + 1
                            if tr.text and tr.text.strip():
                                parsed = parse_conversational_answer(step_key, tr.text.strip())
                                if not parsed.get("_skipped"):
                                    profile.update(parsed)
                                save_onboarding_draft(
                                    owner_id,
                                    profile,
                                    current_step=min(len(ONBOARDING_STEPS) - 1, step + 1),
                                    onboarding_mode="conversational",
                                )
                                st.session_state["onb_step"] = min(len(ONBOARDING_STEPS) - 1, step + 1)
                                st.rerun()
                            else:
                                st.warning("Could not hear clearly. Please try again or type below.")

            st.caption("Or type your answer naturally (or write 'skip' if you don't know). You can also open the form to edit individual details.")
            conv_reply = st.text_input(
                "Your answer",
                key=f"onb_conv_input_{step_key}",
                placeholder="e.g., 5 acres canal irrigated loamy soil" if step_key == "land" else "Type your reply or 'skip'",
            )
            c_sub, c_skip = st.columns([2, 1])
            if c_sub.button("Send & Next →", key=f"onb_conv_send_{step_key}", type="primary", use_container_width=True):
                parsed = parse_conversational_answer(step_key, conv_reply)
                if not parsed.get("_skipped"):
                    profile.update(parsed)
                save_onboarding_draft(owner_id, profile, current_step=min(len(ONBOARDING_STEPS) - 1, step + 1), onboarding_mode="conversational")
                st.session_state["onb_step"] = min(len(ONBOARDING_STEPS) - 1, step + 1)
                st.rerun()
            if c_skip.button("Skip this question", key=f"onb_conv_skip_{step_key}", use_container_width=True):
                save_onboarding_draft(owner_id, profile, current_step=min(len(ONBOARDING_STEPS) - 1, step + 1), onboarding_mode="conversational")
                st.session_state["onb_step"] = min(len(ONBOARDING_STEPS) - 1, step + 1)
                st.rerun()

    # Keep direct edits available alongside the guided answer.
    updates: dict = {}
    fields = (st.expander("Enter or edit details by form")
              if st.session_state["onb_mode"] == "conversational" and step_key != "review"
              else st.container(border=True))
    with fields:
        if step_key == "personal":
            c1, c2 = st.columns(2)
            updates["full_name"] = c1.text_input("Full Name", value=profile.get("full_name") or "", key="onb_full_name")
            updates["contact_info"] = c2.text_input("Phone / Contact (optional)", value=profile.get("contact_info") or "", key="onb_contact")
            c3, c4 = st.columns(2)
            lang_opts = ["en", "ur", "pa"]
            curr_lang = profile.get("preferred_language") or lang
            updates["preferred_language"] = c3.selectbox(
                "Preferred Language",
                lang_opts,
                index=lang_opts.index(curr_lang) if curr_lang in lang_opts else 0,
                format_func=lambda x: {"en": "English", "ur": "اردو (Urdu)", "pa": "پنجابی (Punjabi)"}[x],
                key="onb_pref_lang",
            )
            exp_opts = ["", "Less than 2 years", "2–5 years", "5–10 years", "10–20 years", "20+ years"]
            curr_exp = profile.get("experience_years") or ""
            updates["experience_years"] = c4.selectbox(
                "Farming Experience",
                exp_opts,
                index=exp_opts.index(curr_exp) if curr_exp in exp_opts else 0,
                key="onb_experience",
            )

        elif step_key == "location":
            dist_opts = list(config.PILOT_DISTRICTS.keys())
            cur_dist = profile.get("district_id") or dist_opts[0]
            c1, c2, c3 = st.columns(3)
            updates["district_id"] = c1.selectbox(
                "District",
                dist_opts,
                index=dist_opts.index(cur_dist) if cur_dist in dist_opts else 0,
                format_func=lambda d: config.PILOT_DISTRICTS[d],
                key="onb_district",
            )
            tehsil_opts = [""] + PUNJAB_TEHSILS.get(updates["district_id"], [])
            cur_tehsil = profile.get("tehsil") or ""
            updates["tehsil"] = c2.selectbox(
                "Tehsil",
                tehsil_opts,
                index=tehsil_opts.index(cur_tehsil) if cur_tehsil in tehsil_opts else 0,
                key="onb_tehsil",
            )
            updates["village"] = c3.text_input("Village / Chak", value=profile.get("village") or "", key="onb_village")
            updates["gps_consent"] = st.checkbox(
                "I give permission to store optional GPS coordinates for my farm (never exposed publicly on regional maps).",
                value=bool(profile.get("gps_consent", False)),
                key="onb_gps_consent",
            )
            if updates["gps_consent"]:
                g1, g2 = st.columns(2)
                lat_val = g1.text_input("Latitude (optional)", value="" if profile.get("latitude") is None else str(profile.get("latitude")), key="onb_lat")
                lon_val = g2.text_input("Longitude (optional)", value="" if profile.get("longitude") is None else str(profile.get("longitude")), key="onb_lon")
                try:
                    updates["latitude"] = float(lat_val) if lat_val.strip() else None
                    updates["longitude"] = float(lon_val) if lon_val.strip() else None
                except ValueError:
                    st.warning("Enter valid numeric latitude and longitude, or leave blank.")

        elif step_key == "land":
            c1, c2 = st.columns(2)
            cur_acres = profile.get("total_land_acres")
            updates["total_land_acres"] = c1.number_input(
                "Total Cultivated Land (acres)",
                min_value=0.1,
                max_value=5000.0,
                value=float(cur_acres) if cur_acres else 5.0,
                step=0.5,
                key="onb_acres",
            )
            own_opts = ["owner", "leaseholder", "tenant", "mixed"]
            cur_own = profile.get("land_ownership") or "owner"
            updates["land_ownership"] = c2.selectbox(
                "Land Ownership / Tenancy",
                own_opts,
                index=own_opts.index(cur_own) if cur_own in own_opts else 0,
                format_func=lambda x: {"owner": "Owner-Operated", "leaseholder": "Leaseholder (Theka)", "tenant": "Tenant (Batai)", "mixed": "Mixed"}[x],
                key="onb_ownership",
            )
            st.markdown("##### Individual Fields (Optional)")
            existing_fields = list_fields(owner_id)
            for f in existing_fields:
                fc1, fc2 = st.columns([4, 1])
                fc1.markdown(f"**{escape(f['field_name'])}** — {f['acreage']} acres · {f.get('current_crop') or 'Crop TBD'} · Soil: {f.get('soil_type') or 'unknown'}")
                if fc2.button("Remove", key=f"onb_del_field_{f['id']}"):
                    delete_field(owner_id, f["id"])
                    st.rerun()
            with st.expander("+ Add a field record", expanded=False):
                fa, fb, fc = st.columns(3)
                nf_name = fa.text_input("Field Name", placeholder="e.g., North Canal Plot", key="onb_nf_name")
                nf_acres = fb.number_input("Acres", min_value=0.1, value=1.0, step=0.5, key="onb_nf_acres")
                nf_crop = fc.text_input("Current Crop", placeholder="e.g., wheat", key="onb_nf_crop")
                if st.button("Add Field", key="onb_add_field_btn"):
                    if nf_name.strip():
                        add_field(owner_id, field_name=nf_name, acreage=nf_acres, current_crop=nf_crop or None, ownership_type=updates["land_ownership"])
                        st.success(f"Added field '{nf_name}'.")
                        st.rerun()
                    else:
                        st.warning("Enter a field name first.")

        elif step_key == "soil":
            st.info("Don't know your soil details? That's completely fine — leave any field as **Unknown** or blank.")
            c1, c2, c3 = st.columns(3)
            cur_soil = profile.get("soil_type") or "unknown"
            updates["soil_type"] = c1.selectbox(
                "Soil Type",
                list(SOIL_TYPE_OPTIONS),
                index=SOIL_TYPE_OPTIONS.index(cur_soil) if cur_soil in SOIL_TYPE_OPTIONS else 0,
                format_func=lambda x: x.title(),
                key="onb_soil_type",
            )
            fert_opts = ["unknown", "low", "moderate", "high"]
            cur_fert = profile.get("soil_fertility") or "unknown"
            updates["soil_fertility"] = c2.selectbox(
                "Soil Fertility",
                fert_opts,
                index=fert_opts.index(cur_fert) if cur_fert in fert_opts else 0,
                format_func=lambda x: x.title(),
                key="onb_soil_fert",
            )
            drain_opts = ["unknown", "poor", "moderate", "good"]
            cur_drain = profile.get("soil_drainage") or "unknown"
            updates["soil_drainage"] = c3.selectbox(
                "Drainage",
                drain_opts,
                index=drain_opts.index(cur_drain) if cur_drain in drain_opts else 0,
                format_func=lambda x: x.title(),
                key="onb_soil_drain",
            )
            ph_raw = st.text_input(
                "Soil pH (optional, leave blank if untested)",
                value="" if profile.get("soil_ph") is None else str(profile.get("soil_ph")),
                key="onb_soil_ph",
            )
            try:
                updates["soil_ph"] = float(ph_raw) if ph_raw.strip() else None
            except ValueError:
                updates["soil_ph"] = None
                st.warning("Enter a number between 0 and 14 for soil pH, or leave blank.")
            updates["soil_test_results"] = st.text_area(
                "Soil Test Results / Notes (optional)",
                value=profile.get("soil_test_results") or "",
                placeholder="Paste lab findings if available (N, P, K, organic matter, EC)",
                key="onb_soil_notes",
            )

        elif step_key == "water":
            c1, c2 = st.columns(2)
            src_opts = ["unknown", "canal", "tubewell", "canal_and_tubewell", "shared_tubewell", "rainfed"]
            cur_src = profile.get("water_source") or "unknown"
            updates["water_source"] = c1.selectbox(
                "Water Source",
                src_opts,
                index=src_opts.index(cur_src) if cur_src in src_opts else 0,
                format_func=lambda x: x.replace("_", " ").title(),
                key="onb_water_src",
            )
            av_opts = ["unknown", "reliable", "limited", "rainfed"]
            cur_av = profile.get("water_availability") or "unknown"
            updates["water_availability"] = c2.selectbox(
                "Water Availability",
                av_opts,
                index=av_opts.index(cur_av) if cur_av in av_opts else 0,
                format_func=lambda x: x.title(),
                key="onb_water_avail",
            )
            c3, c4 = st.columns(2)
            meth_opts = ["unknown", "flood_surface", "furrow", "raised_bed", "drip", "sprinkler"]
            cur_meth = profile.get("irrigation_method") or "unknown"
            updates["irrigation_method"] = c3.selectbox(
                "Irrigation Method",
                meth_opts,
                index=meth_opts.index(cur_meth) if cur_meth in meth_opts else 0,
                format_func=lambda x: x.replace("_", " ").title(),
                key="onb_irrig_method",
            )
            updates["irrigation_frequency"] = c4.text_input(
                "Irrigation Frequency",
                value=profile.get("irrigation_frequency") or "",
                placeholder="e.g., Every 12–15 days",
                key="onb_irrig_freq",
            )
            updates["water_problems"] = st.text_area(
                "Water-Related Problems (optional)",
                value=profile.get("water_problems") or "",
                placeholder="e.g., Brackish tubewell water, canal tail-end shortage, high diesel cost",
                key="onb_water_prob",
            )

        elif step_key == "crops":
            crop_choices = ["wheat", "rice", "cotton", "maize", "sugarcane", "chickpea", "mung_bean", "potato", "fodder"]
            updates["current_crops"] = st.multiselect(
                "Current Crops",
                crop_choices,
                default=[c for c in (profile.get("current_crops") or []) if c in crop_choices],
                key="onb_cur_crops",
            )
            updates["previous_crops"] = st.multiselect(
                "Previous Crops",
                crop_choices,
                default=[c for c in (profile.get("previous_crops") or []) if c in crop_choices],
                key="onb_prev_crops",
            )
            updates["planned_crops"] = st.multiselect(
                "Planned Next Crops",
                crop_choices,
                default=[c for c in (profile.get("planned_crops") or []) if c in crop_choices],
                key="onb_plan_crops",
            )
            c1, c2, c3 = st.columns(3)
            updates["sowing_date"] = c1.text_input("Sowing Date (optional)", value=profile.get("sowing_date") or "", placeholder="YYYY-MM-DD", key="onb_sow")
            updates["expected_harvest_date"] = c2.text_input("Expected Harvest Date (optional)", value=profile.get("expected_harvest_date") or "", placeholder="YYYY-MM-DD", key="onb_harv")
            stg_opts = ["", "pre_sowing", "germination", "vegetative", "flowering", "grain_filling", "maturity", "harvested"]
            cur_stg = profile.get("crop_stage") or ""
            updates["crop_stage"] = c3.selectbox(
                "Current Crop Stage",
                stg_opts,
                index=stg_opts.index(cur_stg) if cur_stg in stg_opts else 0,
                format_func=lambda x: x.replace("_", " ").title() if x else "Not specified",
                key="onb_stage",
            )

        elif step_key == "resources":
            res = dict(profile.get("resources") or {})
            c1, c2 = st.columns(2)
            res["seeds"] = c1.text_input("Seeds Available", value=str(res.get("seeds") or ""), placeholder="e.g., Certified wheat seed", key="onb_res_seeds")
            res["fertilizers"] = c2.text_input("Fertilizers on Hand", value=str(res.get("fertilizers") or ""), placeholder="e.g., 4 bags Urea, 2 DAP", key="onb_res_fert")
            c3, c4 = st.columns(2)
            res["machinery"] = c3.text_input("Machinery", value=str(res.get("machinery") or ""), placeholder="e.g., Own tractor / rented harvester", key="onb_res_mach")
            res["labour"] = c4.text_input("Labour", value=str(res.get("labour") or ""), placeholder="e.g., Family + seasonal workers", key="onb_res_lab")
            res["livestock"] = st.text_input("Livestock (if relevant)", value=str(res.get("livestock") or ""), placeholder="e.g., 3 buffaloes, 2 goats", key="onb_res_live")
            updates["resources"] = res

        elif step_key == "financial":
            c1, c2 = st.columns(2)
            cur_budget = profile.get("farming_budget_pkr")
            updates["farming_budget_pkr"] = int(
                c1.number_input(
                    "Seasonal Farming Budget (PKR)",
                    min_value=0,
                    max_value=100_000_000,
                    value=int(cur_budget) if cur_budget is not None else 150000,
                    step=10000,
                    key="onb_budget",
                )
            )
            ic = dict(profile.get("input_costs") or {})
            ic["notes"] = c2.text_input("Key Input Costs (PKR, optional)", value=str(ic.get("notes") or ""), placeholder="e.g., Seed 15k, Fertilizer 45k, Diesel 20k", key="onb_costs_note")
            updates["input_costs"] = ic
            updates["financial_limitations"] = st.text_input("Financial Limitations (optional)", value=profile.get("financial_limitations") or "", key="onb_fin_lim")
            updates["financial_support_needs"] = st.text_input("Support Requirements (optional)", value=profile.get("financial_support_needs") or "", placeholder="e.g., Kissan Card, subsidized seed/fertilizer", key="onb_fin_sup")

        elif step_key == "challenges":
            ch_choices = [
                "Pest & disease pressure",
                "Water shortages",
                "Soil fertility / salinity",
                "Heatwave / weather risks",
                "High input costs",
                "Market price difficulties",
                "Lack of storage / transport",
            ]
            updates["challenges"] = st.multiselect(
                "Main Challenges",
                ch_choices,
                default=[c for c in (profile.get("challenges") or []) if c in ch_choices],
                key="onb_challenges",
            )
            updates["goals_priorities"] = st.text_area(
                "Goals & Priorities for Next Season",
                value=profile.get("goals_priorities") or "",
                placeholder="e.g., Reduce diesel cost, improve wheat yield, manage salinity",
                key="onb_goals",
            )

        else:  # review
            st.markdown("#### Profile Summary — Please Review")
            r1, r2 = st.columns(2)
            with r1:
                st.write(f"**Name:** {profile.get('full_name') or 'Not provided'}")
                st.write(f"**Contact:** {profile.get('contact_info') or 'Not provided'}")
                st.write(f"**Location:** {profile.get('village') or '—'}, {profile.get('tehsil') or '—'}, {config.PILOT_DISTRICTS.get(profile.get('district_id') or '', 'Not set')}")
                st.write(f"**Total Land:** {profile.get('total_land_acres') or 'Not set'} acres ({profile.get('land_ownership') or 'owner'})")
                st.write(f"**Soil:** {profile.get('soil_type') or 'unknown'} | pH: {profile.get('soil_ph') if profile.get('soil_ph') is not None else 'unknown'} | Fertility: {profile.get('soil_fertility') or 'unknown'}")
            with r2:
                st.write(f"**Water:** {profile.get('water_source') or 'unknown'} ({profile.get('water_availability') or 'unknown'})")
                st.write(f"**Current Crops:** {', '.join(profile.get('current_crops') or []) or 'None listed'}")
                st.write(f"**Planned Crops:** {', '.join(profile.get('planned_crops') or []) or 'None listed'}")
                st.write(f"**Seasonal Budget:** PKR {int(profile.get('farming_budget_pkr') or 0):,}")
                st.write(f"**Challenges:** {', '.join(profile.get('challenges') or []) or 'None listed'}")
            st.divider()
            consent = st.checkbox(
                "I confirm this information is accurate to the best of my knowledge and give permission to save my farm profile to power my private dashboard.",
                value=bool(profile.get("consent_granted", False)),
                key="onb_final_consent",
            )
            if st.button("✅ Confirm & Open My Personalized Dashboard", key="onb_finish_btn", type="primary", use_container_width=True):
                if not consent:
                    st.error("Please tick the permission checkbox above before saving your profile.")
                else:
                    try:
                        complete_onboarding(owner_id, consent_granted=True)
                    except Exception as exc:
                        st.error(f"Could not complete onboarding: {exc}")
                    else:
                        st.session_state["_pending_app_mode"] = on_complete_mode
                        st.session_state["_pending_farmer_module"] = "farm_overview"
                        st.success("Your personalized Rehbar AI farm dashboard is ready!")
                        st.rerun()

    # Navigation controls
    nav1, nav2, nav3 = st.columns([1, 1, 1])
    if step > 0:
        if nav1.button("← Back", key=f"onb_back_{step}", use_container_width=True):
            profile.update(updates)
            save_onboarding_draft(owner_id, profile, current_step=step - 1, onboarding_mode=st.session_state["onb_mode"])
            st.session_state["onb_step"] = step - 1
            st.rerun()
    if step_key != "review":
        if nav2.button("Skip / Next →", key=f"onb_skip_{step}", use_container_width=True):
            save_onboarding_draft(owner_id, profile, current_step=step + 1, onboarding_mode=st.session_state["onb_mode"])
            st.session_state["onb_step"] = step + 1
            st.rerun()
        if nav3.button("Save & Continue →", key=f"onb_next_{step}", type="primary", use_container_width=True):
            profile.update(updates)
            save_onboarding_draft(owner_id, profile, current_step=step + 1, onboarding_mode=st.session_state["onb_mode"])
            st.session_state["onb_step"] = step + 1
            st.rerun()
