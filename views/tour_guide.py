"""Welcome Assistant (Step 1) — shown right after farmer signup.

Greets the farmer in English, Urdu, or Punjabi, speaks the message aloud using
free edge-tts (with honest browser/text fallback), and asks "What would you
like to do?" with large one-tap options plus optional voice/text routing.
"""
from __future__ import annotations

from html import escape
import streamlit as st

from services.voice.audio import compute_audio_digest
from services.voice.cloud_speech import (
    speech_backend_status,
    stt_privacy_notice,
    synthesize_speech_edge,
    transcribe_audio_cloud_or_local,
)
from ui.translations import canonical_language, is_rtl

_COPY = {
    "en": {
        "kicker": "Welcome to Rehbar Ai",
        "title": "Assalam-o-Alaikum!",
        "question": "What would you like to do?",
        "sub": "Choose your language below, listen to the greeting, and tap one big button to begin.",
        "lang_label": "Choose your language",
        "opt_details": "Fill Farm Details",
        "opt_details_sub": "Tell us your land, crops, water & budget (by voice or form).",
        "opt_dashboard": "Open My Dashboard",
        "opt_dashboard_sub": "Go straight to your farm summary, weather & alerts.",
        "opt_ask": "Ask a Question",
        "opt_ask_sub": "Talk to the Rehbar AI Voice Advisor in your language.",
        "voice_or_type": "Or speak / type what you want to do",
        "type_placeholder": "e.g. 'farm details', 'dashboard', or 'ask a question'",
        "go_btn": "Go",
        "skip_btn": "Skip for now → Dashboard",
    },
    "ur": {
        "kicker": "رہبر اے آئی میں خوش آمدید",
        "title": "السلام علیکم!",
        "question": "آپ کیا کرنا چاہتے ہیں؟",
        "sub": "اپنی زبان منتخب کریں، خوش آمدید پیغام سنیں اور شروع کرنے کے لیے ایک بٹن دبائیں۔",
        "lang_label": "اپنی زبان منتخب کریں",
        "opt_details": "کھیت کی تفصیل لکھیں",
        "opt_details_sub": "زمین، فصلیں، پانی اور بجٹ آواز یا فارم سے بتائیں۔",
        "opt_dashboard": "میرا ڈیش بورڈ کھولیں",
        "opt_dashboard_sub": "موسم، انتباہات اور کھیت کا خلاصہ دیکھیں۔",
        "opt_ask": "سوال پوچھیں",
        "opt_ask_sub": "اپنی زبان میں رہبر وائس مشیر سے بات کریں۔",
        "voice_or_type": "یا بول کر یا لکھ کر بتائیں",
        "type_placeholder": "مثال: تفصیل، ڈیش بورڈ یا سوال",
        "go_btn": "آگے بڑھیں",
        "skip_btn": "ابھی چھوڑیں ← ڈیش بورڈ",
    },
    "pa": {
        "kicker": "رہبر اے آئی وچ جی آیاں نوں",
        "title": "السلام علیکم!",
        "question": "تسیں کی کرنا چاہندے او؟",
        "sub": "اپنی زبان چنو، پیغام سنو تے شروع کرن لئی اک بٹن دباؤ۔",
        "lang_label": "اپنی زبان چنو",
        "opt_details": "کھیت دی تفصیل دیو",
        "opt_details_sub": "زمین، فصلاں، پانی تے بجٹ آواز یا فارم نال دسو۔",
        "opt_dashboard": "میرا ڈیش بورڈ کھولو",
        "opt_dashboard_sub": "موسم، خبرداریاں تے کھیت دا حال ویکھو۔",
        "opt_ask": "سوال پچھو",
        "opt_ask_sub": "اپنی زبان وچ رہبر وائس مشیر نال گل کرو۔",
        "voice_or_type": "یا بول کے یا لکھ کے دسو",
        "type_placeholder": "مثال: تفصیل، ڈیش بورڈ یا سوال",
        "go_btn": "اگے چلو",
        "skip_btn": "ہن چھڈ دیو ← ڈیش بورڈ",
    },
}


def route_from_welcome_text(text: str) -> str | None:
    """Map simple spoken/typed welcome intent to target route."""
    low = (text or "").strip().lower()
    if not low:
        return None
    if any(w in low for w in ("detail", "profile", "onboard", "farm", "setup", "تفصیل", "کھیت", "زمین")):
        return "onboarding"
    if any(w in low for w in ("ask", "question", "advisor", "voice", "help", "سوال", "مشیر", "مدد")):
        return "ai_advisor"
    if any(w in low for w in ("dash", "home", "skip", "summary", "ڈیش", "ہوم", "چھوڑ")):
        return "farmer_platform"
    return None


def _go(target: str) -> None:
    if target == "onboarding":
        st.session_state["_pending_app_mode"] = "onboarding"
    elif target == "ai_advisor":
        st.session_state["_pending_app_mode"] = "farmer_platform"
        st.session_state["_pending_farmer_module"] = "ai_advisor"
    else:
        st.session_state["_pending_app_mode"] = "farmer_platform"
        st.session_state["_pending_farmer_module"] = "farm_overview"
    st.session_state["welcome_completed"] = True
    st.rerun()


def render(language: str, *, user_display_name: str = "") -> None:
    lang_code = canonical_language(language)
    rtl = is_rtl(language)
    c = _COPY.get(lang_code, _COPY["en"])
    direction = "rtl" if rtl else "ltr"
    name_part = f" {escape(user_display_name)}" if user_display_name else ""

    st.markdown(
        f"""
        <div class="rh-page-banner" style="direction:{direction};text-align:{'right' if rtl else 'left'};padding:1.8rem 2rem;">
          <div class="rh-banner-kicker">{escape(c['kicker'])}</div>
          <h2 style="font-size:2rem!important;margin:0.25rem 0 0.35rem!important;">{escape(c['title'])}{name_part}</h2>
          <p style="font-size:1.18rem!important;font-weight:600;margin:0 0 0.35rem;">{escape(c['question'])}</p>
          <p style="font-size:0.95rem!important;opacity:0.9;margin:0;">{escape(c['sub'])}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Language selector right inside the Welcome Assistant
    st.caption(c["lang_label"])
    l1, l2, l3 = st.columns(3, gap="small")
    for col, opt in zip((l1, l2, l3), ("English", "اردو", "پنجابی")):
        if col.button(
            opt,
            key=f"tg_lang_{opt}",
            type="primary" if st.session_state.get("language") == opt else "secondary",
            use_container_width=True,
        ):
            st.session_state["pending_language"] = opt
            st.rerun()

    # Spoken greeting via free edge-tts (in-memory MP3, cached)
    spoken_greeting = f"{c['title']} {user_display_name}. {c['question']}" if user_display_name else f"{c['title']} {c['question']}"
    tts_res = synthesize_speech_edge(spoken_greeting, lang_code)
    if tts_res.status == "ok" and tts_res.audio_bytes:
        st.audio(tts_res.audio_bytes, format=tts_res.mime_type, autoplay=True)
        if tts_res.warning:
            st.caption(f"ℹ️ {tts_res.warning}")
    elif tts_res.error_message:
        st.caption(f"ℹ️ {tts_res.error_message}")

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)

    # Three big, clear primary action cards
    a1, a2, a3 = st.columns(3, gap="medium")
    with a1:
        with st.container(border=True):
            st.markdown(f"### 📝 {escape(c['opt_details'])}")
            st.write(c["opt_details_sub"])
            if st.button(c["opt_details"], key="tg_go_details", type="primary", use_container_width=True):
                _go("onboarding")
    with a2:
        with st.container(border=True):
            st.markdown(f"### 🎙️ {escape(c['opt_ask'])}")
            st.write(c["opt_ask_sub"])
            if st.button(c["opt_ask"], key="tg_go_ask", use_container_width=True):
                _go("ai_advisor")
    with a3:
        with st.container(border=True):
            st.markdown(f"### 🏡 {escape(c['opt_dashboard'])}")
            st.write(c["opt_dashboard_sub"])
            if st.button(c["opt_dashboard"], key="tg_go_dashboard", use_container_width=True):
                _go("farmer_platform")

    # Optional voice or text input to express intent
    with st.container(border=True):
        st.caption(f"🎙️ {c['voice_or_type']}")
        status_info = speech_backend_status(lang_code)
        if status_info["sends_audio_externally"]:
            st.caption(stt_privacy_notice(lang_code))
        attempt = int(st.session_state.get("tg_mic_attempt", 0))
        audio = st.audio_input(
            c["voice_or_type"],
            key=f"tg_audio_input_{attempt}",
            label_visibility="collapsed",
        )
        if audio is not None:
            raw = audio.getvalue() if hasattr(audio, "getvalue") else audio.read()
            digest = compute_audio_digest(raw)
            if digest != st.session_state.get("tg_mic_digest"):
                st.session_state["tg_mic_digest"] = digest
                st.session_state["tg_mic_attempt"] = attempt + 1
                with st.spinner("Listening..."):
                    stt = transcribe_audio_cloud_or_local(raw, lang_code)
                if stt.status == "ok":
                    st.info(f"Heard: **{stt.text}**")
                    target = route_from_welcome_text(stt.text)
                    if target:
                        _go(target)
                elif stt.error_message:
                    st.warning(stt.error_message)

        with st.form("tg_text_form", clear_on_submit=True):
            tc1, tc2 = st.columns([4, 1], vertical_alignment="bottom")
            typed = tc1.text_input(
                c["voice_or_type"],
                placeholder=c["type_placeholder"],
                label_visibility="collapsed",
            )
            if tc2.form_submit_button(c["go_btn"], use_container_width=True):
                target = route_from_welcome_text(typed)
                if target:
                    _go(target)
                else:
                    st.info(c["question"])

    if st.button(c["skip_btn"], key="tg_skip_btn", use_container_width=False):
        _go("farmer_platform")


@st.dialog("Rehbar AI Assistant", width="large")
def open_welcome_popup(language: str, *, user_display_name: str = "") -> None:
    """Modal popup welcome assistant triggered on first dashboard entry."""
    lang_code = canonical_language(language)
    rtl = is_rtl(language)
    c = _COPY.get(lang_code, _COPY["en"])
    direction = "rtl" if rtl else "ltr"
    name_part = f" {escape(user_display_name)}" if user_display_name else ""

    st.markdown(
        f'<div style="direction:{direction};text-align:{"right" if rtl else "left"};">'
        f'<div class="rh-banner-kicker">{escape(c["kicker"])}</div>'
        f'<h2 style="margin:0.15rem 0 0.3rem;color:#143E30;">{escape(c["title"])}{name_part}</h2>'
        f'<p style="font-size:1.08rem;font-weight:600;color:#1B2821;margin:0 0 0.3rem;">{escape(c["question"])}</p>'
        f'<p style="font-size:0.88rem;color:#5A6B61;margin:0 0 0.7rem;">{escape(c["sub"])}</p>'
        f'</div>',
        unsafe_allow_html=True,
    )

    l1, l2, l3 = st.columns(3, gap="small")
    for col, opt in zip((l1, l2, l3), ("English", "اردو", "پنجابی")):
        if col.button(
            opt,
            key=f"tg_pop_lang_{opt}",
            type="primary" if st.session_state.get("language") == opt else "secondary",
            use_container_width=True,
        ):
            st.session_state["pending_language"] = opt
            st.session_state["show_welcome_popup"] = True
            st.rerun()

    spoken = f"{c['title']} {user_display_name}. {c['question']}" if user_display_name else f"{c['title']} {c['question']}"
    tts_res = synthesize_speech_edge(spoken, lang_code)
    if tts_res.status == "ok" and tts_res.audio_bytes:
        st.audio(tts_res.audio_bytes, format=tts_res.mime_type, autoplay=True)
        if tts_res.warning:
            st.caption(f"ℹ️ {tts_res.warning}")

    b1, b2, b3 = st.columns(3, gap="small")
    if b1.button(f"📝 {c['opt_details']}", key="tg_pop_details", type="primary", use_container_width=True):
        st.session_state.pop("show_welcome_popup", None)
        _go("onboarding")
    if b2.button(f"🎙️ {c['opt_ask']}", key="tg_pop_ask", use_container_width=True):
        st.session_state.pop("show_welcome_popup", None)
        _go("ai_advisor")
    if b3.button(f"🏡 {c['opt_dashboard']}", key="tg_pop_dash", use_container_width=True):
        st.session_state.pop("show_welcome_popup", None)
        st.session_state["welcome_completed"] = True
        st.rerun()
