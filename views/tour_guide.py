"""Welcome Assistant (Step 1) — shown right after farmer signup.

Greets the farmer in English, Urdu, or Punjabi, speaks the message aloud using
free edge-tts (with honest browser/text fallback), and asks "What would you
like to do?" with large one-tap options plus optional voice/text routing.
"""
from __future__ import annotations

from html import escape
import streamlit as st

from services.auth import get_session_user
from services.voice.audio import compute_audio_digest
from services.voice.cloud_speech import (
    speech_backend_status,
    stt_privacy_notice,
    synthesize_speech_edge,
    transcribe_audio_cloud_or_local,
)
from ui.components import render_language_picker
from ui.translations import canonical_language, is_rtl

_COPY = {
    "en": {
        "kicker": "Welcome to Rehbar Ai",
        "title": "Assalam-o-Alaikum!",
        "question": "What would you like to do?",
        "sub": "Choose where to start. You can change your language below.",
        "opt_details": "Fill Farm Details",
        "opt_dashboard": "Open My Dashboard",
        "opt_ask": "Ask a Question",
        "voice_or_type": "Or speak / type what you want to do",
        "type_placeholder": "e.g. 'farm details', 'dashboard', or 'ask a question'",
        "go_btn": "Go",
        "skip_btn": "Skip for now → Dashboard",
    },
    "ur": {
        "kicker": "رہبر اے آئی میں خوش آمدید",
        "title": "السلام علیکم!",
        "question": "آپ کیا کرنا چاہتے ہیں؟",
        "sub": "اپنا اگلا قدم منتخب کریں۔ زبان نیچے بدل سکتے ہیں۔",
        "opt_details": "کھیت کی تفصیل لکھیں",
        "opt_dashboard": "میرا ڈیش بورڈ کھولیں",
        "opt_ask": "سوال پوچھیں",
        "voice_or_type": "یا بول کر یا لکھ کر بتائیں",
        "type_placeholder": "مثال: تفصیل، ڈیش بورڈ یا سوال",
        "go_btn": "آگے بڑھیں",
        "skip_btn": "ابھی چھوڑیں ← ڈیش بورڈ",
    },
    "pa": {
        "kicker": "رہبر اے آئی وچ جی آیاں نوں",
        "title": "السلام علیکم!",
        "question": "تسیں کی کرنا چاہندے او؟",
        "sub": "اگلا قدم چنو۔ زبان تھلے بدل سکدے او۔",
        "opt_details": "کھیت دی تفصیل دیو",
        "opt_dashboard": "میرا ڈیش بورڈ کھولو",
        "opt_ask": "سوال پچھو",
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


def _reopen_welcome_popup() -> None:
    st.session_state["show_welcome_popup"] = True


def render(language: str, *, user_display_name: str = "", modal: bool = False) -> None:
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

    with st.container(key="welcome_choices"):
        if st.button(c["opt_details"], key="tg_go_details", type="primary", width="stretch"):
            _go("onboarding")
        if st.button(c["opt_ask"], key="tg_go_ask", width="stretch"):
            _go("ai_advisor")
        if st.button(c["opt_dashboard"], key="tg_go_dashboard", width="stretch"):
            _go("farmer_platform")

    render_language_picker(language, "welcome_language", before_rerun=_reopen_welcome_popup if modal else None)
    listen = {"en": "Listen to the greeting", "ur": "خوش آمدید کا پیغام سنیں", "pa": "جی آیاں نوں دا پیغام سنو"}
    if st.button(listen[lang_code], key="welcome_listen"):
        tts_res = synthesize_speech_edge(f"{c['title']} {c['question']}", lang_code)
        if tts_res.status == "ok" and tts_res.audio_bytes:
            st.audio(tts_res.audio_bytes, format=tts_res.mime_type, autoplay=True)
            if tts_res.warning:
                st.caption(tts_res.warning)
        elif tts_res.error_message:
            st.warning(tts_res.error_message)

    if modal:
        return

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


@st.dialog("Rehbar AI Assistant", width="medium")
def open_welcome_popup(language: str, *, owner_id: str, user_display_name: str = "") -> None:
    user = get_session_user(st.session_state)
    if user is None or user.id != owner_id:
        st.rerun()
    render(language, user_display_name=user_display_name, modal=True)
