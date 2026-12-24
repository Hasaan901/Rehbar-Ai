"""Rehbar Calling Session — Live voice-first calling interface with spoken replies."""
from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

import config
from services.call_agent import CallSessionState, end_call, start_call, submit_call_turn
from services.voice.audio import validate_wav_audio
from ui.translations import canonical_language

_QUICK_SUGGESTIONS: dict[str, list[str]] = {
    "farm_name": ["Green Demo Farm", "Mera Khet"],
    "district_id": ["Sheikhupura", "Faisalabad", "Bahawalpur"],
    "acreage": ["3.5 acres", "28 kanals", "5 acres"],
    "previous_crop": ["rice", "wheat", "unknown"],
    "next_season": ["rabi", "kharif"],
    "irrigation_access": ["limited", "reliable", "rainfed"],
    "soil_texture": ["loamy", "sandy", "unknown"],
    "seasonal_budget_pkr": ["3 lakh", "300000", "5 lakh"],
    "soil_ph": ["skip", "6.8"],
}

_COPY = {
    "en": {
        "title": "Rehbar Ai Calling Session",
        "subtitle": "Built for farmers who prefer speaking instead of reading or writing. Start a guided call — Rehbar Ai listens one simple question at a time, speaks replies aloud, and builds your complete plan.",
        "call_lang": "Call language",
        "start_btn": "Start call",
        "end_btn": "End call",
        "send_btn": "Speak / Send answer",
        "speak_btn": "Speak Rehbar Ai's latest reply out loud",
        "stop_speak": "Stop",
        "input_label": "Caller response (type what the farmer says, or record below)",
        "mic_label": "Optional live voice recording (kept in memory only)",
        "quick_label": "Quick sample replies for this step",
        "phone_note": "Ready for phone helpline integration: this same call flow can connect directly to a toll-free mobile number so even basic keypad phones can call Rehbar Ai without internet.",
        "idle_msg": "Press **Start call** to begin a guided session in English, Urdu, or Punjabi.",
        "live_badge": "LIVE CALL IN PROGRESS",
        "ended_badge": "CALL ENDED",
        "summary_heading": "Generated Call Summary Plan",
        "rehbar_label": "Rehbar Ai",
        "farmer_label": "Farmer",
    },
    "ur": {
        "title": "رہبر کالنگ سیشن",
        "subtitle": "ان کسانوں کے لیے جو پڑھنے یا لکھنے کے بجائے بول کر بات کرنا پسند کرتے ہیں۔ کال شروع کریں — رہبر ایک ایک سادہ سوال پوچھ کر پورا منصوبہ تیار کرے گا۔",
        "call_lang": "کال کی زبان",
        "start_btn": "کال شروع کریں",
        "end_btn": "کال ختم کریں",
        "send_btn": "جواب بھیجیں",
        "speak_btn": "رہبر کا آخری جواب آواز میں سنیں",
        "stop_speak": "روکیں",
        "input_label": "کسان کا جواب",
        "mic_label": "اختیاری آواز ریکارڈ کریں (صرف میموری میں جانچی جاتی ہے)",
        "quick_label": "اس سوال کے فوری نمونہ جوابات",
        "phone_note": "ہیلپ لائن کے لیے تیار: یہی کال فلو آگے چل کر عام کی پیڈ موبائل فون پر ٹول فری نمبر سے بھی جوڑا جا سکتا ہے۔",
        "idle_msg": "رہنمائی والی کال شروع کرنے کے لیے **کال شروع کریں** دبائیں۔",
        "live_badge": "کال جاری ہے",
        "ended_badge": "کال ختم ہو گئی",
        "summary_heading": "کال کا تیار شدہ منصوبہ",
        "rehbar_label": "رہبر",
        "farmer_label": "کسان",
    },
    "pa": {
        "title": "رہبر کالنگ سیشن",
        "subtitle": "اوہناں کساناں لئی جہڑے پڑھن لکھن دی بجائے بول کے گل کرنا پسند کردے نیں۔ کال شروع کرو — رہبر اک اک سادا سوال پچھ کے پورا منصوبہ بنائے گا۔",
        "call_lang": "کال دی زبان",
        "start_btn": "کال شروع کرو",
        "end_btn": "کال بند کرو",
        "send_btn": "جواب بھیجو",
        "speak_btn": "رہبر دا آخری جواب آواز وچ سنو",
        "stop_speak": "روکو",
        "input_label": "کسان دا جواب",
        "mic_label": "اختیاری آواز ریکارڈ کرو",
        "quick_label": "ایس سوال دے فوری جواب",
        "phone_note": "ہیلپ لائن لئی تیار: ایہو کال سسٹم اگے چل کے سادے کی پیڈ فون دے ٹول فری نمبر نال وی جڑ سکدا اے۔",
        "idle_msg": "کال شروع کرن لئی **کال شروع کرو** دباؤ۔",
        "live_badge": "کال چل رہی اے",
        "ended_badge": "کال ختم ہو گئی",
        "summary_heading": "کال دا تیار شدہ منصوبہ",
        "rehbar_label": "رہبر",
        "farmer_label": "کسان",
    },
}


def _render_browser_tts(text: str, lang_code: str, speak_label: str, stop_label: str) -> None:
    """Zero-cost browser speech playback using built-in Web Speech API."""
    locale = {"ur": "ur-PK", "pa": "pa-PK", "en": "en-US"}.get(lang_code, "en-US")
    safe_text = json.dumps(text)
    safe_label = json.dumps(f"🔊 {speak_label}")
    safe_stop = json.dumps(f"⏹ {stop_label}")
    html = f"""
    <div style="display:flex;gap:8px;align-items:center;font-family:sans-serif;padding:2px 0;">
      <button id="rehbar-speak" style="background:#163D2B;color:#fff;border:none;border-radius:8px;padding:8px 14px;font-size:13px;font-weight:600;cursor:pointer;"></button>
      <button id="rehbar-stop" style="background:#EEF2EE;color:#1F2923;border:1px solid #CFDAD2;border-radius:8px;padding:8px 12px;font-size:13px;cursor:pointer;"></button>
      <span id="rehbar-tts-status" style="font-size:12px;color:#5B675F;"></span>
    </div>
    <script>
      const speakBtn = document.getElementById("rehbar-speak");
      const stopBtn = document.getElementById("rehbar-stop");
      const status = document.getElementById("rehbar-tts-status");
      speakBtn.textContent = {safe_label};
      stopBtn.textContent = {safe_stop};
      speakBtn.onclick = () => {{
        if (!("speechSynthesis" in window)) {{
          status.textContent = "Browser speech is unavailable on this device.";
          return;
        }}
        window.speechSynthesis.cancel();
        const msg = new SpeechSynthesisUtterance({safe_text});
        msg.lang = "{locale}";
        msg.rate = 0.92;
        msg.onstart = () => status.textContent = "Speaking...";
        msg.onend = () => status.textContent = "";
        msg.onerror = () => status.textContent = "Voice unavailable for this language on this browser.";
        window.speechSynthesis.speak(msg);
      }};
      stopBtn.onclick = () => {{
        if ("speechSynthesis" in window) window.speechSynthesis.cancel();
        status.textContent = "";
      }};
    </script>
    """
    components.html(html, height=48)


def render(language: str, *, owner_id: str | None = None) -> None:
    lang = canonical_language(language)
    if lang not in ("en", "ur", "pa"):
        lang = "en"
    c = _COPY[lang]
    if lang in ("ur", "pa"):
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;}</style>', unsafe_allow_html=True)

    st.title(f"📞 {c['title']}")
    st.caption(c["subtitle"])

    state_key = f"rehbar_call_state_{owner_id or 'anon'}"
    session: CallSessionState | None = st.session_state.get(state_key)

    col_a, col_b, col_c = st.columns([2, 2, 4])
    call_lang = col_a.selectbox(
        c["call_lang"],
        ("ur", "pa", "en"),
        index=("ur", "pa", "en").index(lang),
        format_func=lambda v: {"ur": "اردو (Urdu)", "pa": "پنجابی (Shahmukhi)", "en": "English"}[v],
        key="rehbar_call_lang",
        disabled=bool(session and session.active),
    )
    if col_b.button(f"📞 {c['start_btn']}", type="primary", use_container_width=True, key="rehbar_call_start_btn"):
        session = start_call(call_lang)
        st.session_state[state_key] = session
        st.rerun()
    if session and session.active:
        if col_c.button(f"📴 {c['end_btn']}", key="rehbar_call_end_btn"):
            st.session_state[state_key] = end_call(session)
            st.rerun()

    st.info(f"🌍 {c['phone_note']}")

    if session is None:
        st.markdown(c["idle_msg"])
        return

    if session.active:
        st.success(f"🟢 {c['live_badge']}")
    else:
        st.warning(f"⚪ {c['ended_badge']}")

    # Spoken playback for Rehbar's latest reply (uses built-in browser speech, zero cost)
    latest_rehbar = next((t.text for t in reversed(session.transcript) if t.speaker == "rehbar"), "")
    if latest_rehbar:
        _render_browser_tts(latest_rehbar, session.language, c["speak_btn"], c["stop_speak"])

    # Live call transcript
    with st.container(border=True):
        for turn in session.transcript:
            icon = f"🌿 **{c['rehbar_label']}**" if turn.speaker == "rehbar" else f"🧑‍🌾 **{c['farmer_label']}**"
            st.markdown(f"{icon}: {turn.text}")

    if session.active and session.dialogue is not None:
        if session.dialogue.status == "awaiting_confirmation":
            suggestions = ["yes", "no"] if session.language == "en" else ["جی ہاں", "نہیں"]
        else:
            suggestions = _QUICK_SUGGESTIONS.get(session.dialogue.current_field or "", [])
        if suggestions:
            st.caption(c["quick_label"])
            qcols = st.columns(len(suggestions))
            for idx, opt in enumerate(suggestions):
                if qcols[idx].button(opt, key=f"call_quick_{idx}_{len(session.transcript)}", use_container_width=True):
                    st.session_state[state_key] = submit_call_turn(
                        session,
                        opt,
                        owner_id=owner_id,
                        db_path=config.DATABASE_PATH,
                    )
                    st.rerun()

        with st.form("rehbar_call_turn_form", clear_on_submit=True):
            reply_text = st.text_input(c["input_label"], key="rehbar_call_reply_input")
            submitted = st.form_submit_button(c["send_btn"], type="primary")
            if submitted and reply_text.strip():
                st.session_state[state_key] = submit_call_turn(
                    session,
                    reply_text,
                    owner_id=owner_id,
                    db_path=config.DATABASE_PATH,
                )
                st.rerun()

        if hasattr(st, "audio_input"):
            audio_val = st.audio_input(c["mic_label"], key="rehbar_call_audio_input")
            if audio_val is not None:
                raw = audio_val.getvalue()
                check = validate_wav_audio(raw)
                if check.is_valid:
                    dur = f"{check.metadata.duration_seconds:.1f}s" if check.metadata else "ready"
                    st.success(f"Voice clip received safely in memory ({dur}). Ready for local speech-to-text once voice weights are installed.")
                else:
                    st.warning(f"Audio check: {check.error_code or 'invalid_audio'}")

    if session.last_plan is not None:
        st.divider()
        st.subheader(f"📋 {c['summary_heading']}")
        for step in session.last_plan.steps:
            st.markdown(f"**{step.title}** — {step.summary}")
