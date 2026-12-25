"""Floating voice companion using native Streamlit recording and playback."""
from __future__ import annotations

from html import escape
import streamlit as st

from services.auth import get_session_user
from services.onboarding_service import get_onboarding_profile
from services.voice.audio import compute_audio_digest
from services.voice.cloud_speech import (
    get_groq_api_key,
    speech_backend_status,
    stt_privacy_notice,
    synthesize_speech_edge,
    transcribe_audio_cloud_or_local,
)
from ui.components import render_language_picker
from ui.translations import canonical_language, is_rtl
from views.central_assistant import _generate_evidence_reply

_COPY = {
    "en": {
        "btn": "Ask Rehbar",
        "title": "Rehbar Voice Agent",
        "subtitle": "Record a question or type it below.",
        "greeting": "Assalam-o-Alaikum! Ask me about your farm, crops, or local weather.",
        "rec_label": "Tap to record your question",
        "type_label": "Or type a quick question",
        "ask_btn": "Send",
        "go_details": "Fill Farm Details",
        "go_weather": "Weather & Alerts",
        "go_full": "Full Voice Advisor",
    },
    "ur": {
        "btn": "رہبر سے پوچھیں",
        "title": "رہبر وائس ایجنٹ",
        "subtitle": "سوال ریکارڈ کریں یا نیچے لکھیں۔",
        "greeting": "السلام علیکم! مجھ سے کھیت، موسم یا فصل کے بارے میں پوچھیں۔",
        "rec_label": "سوال ریکارڈ کرنے کے لیے دبائیں",
        "type_label": "یا لکھ کر سوال پوچھیں",
        "ask_btn": "بھیجیں",
        "go_details": "کھیت کی تفصیل",
        "go_weather": "موسم اور الرٹ",
        "go_full": "مکمل وائس مشیر",
    },
    "pa": {
        "btn": "رہبر توں پچھو",
        "title": "رہبر وائس ایجنٹ",
        "subtitle": "سوال ریکارڈ کرو یا تھلے لکھو۔",
        "greeting": "السلام علیکم! میرے کولوں کھیت، موسم یا فصل بارے پچھو۔",
        "rec_label": "سوال ریکارڈ کرن لئی دباؤ",
        "type_label": "یا لکھ کے سوال پچھو",
        "ask_btn": "بھیجو",
        "go_details": "کھیت دی تفصیل",
        "go_weather": "موسم تے الرٹ",
        "go_full": "پورا وائس مشیر",
    },
}


def _ask_groq_llm_grounded(query: str, evidence_reply: str, lang_code: str) -> str:
    """Optional free-tier Groq Llama rewrite strictly grounded in deterministic evidence."""
    api_key = get_groq_api_key()
    if not api_key:
        return evidence_reply
    try:
        import requests

        lang_name = {"en": "English", "ur": "Urdu (Nastaliq script)", "pa": "Pakistani Punjabi (Shahmukhi script)"}.get(lang_code, "English")
        resp = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": "llama-3.3-70b-versatile",
                "temperature": 0.2,
                "max_tokens": 220,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            f"You are Rehbar Ai, a calm, respectful farm assistant for Punjab small farmers. "
                            f"Answer strictly in {lang_name} in 2-3 short spoken-friendly sentences. "
                            "Use ONLY facts from the provided EVIDENCE. Never invent prices, yields, weather, or alerts."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"QUESTION: {query}\n\nEVIDENCE:\n{evidence_reply}",
                    },
                ],
            },
            timeout=12,
        )
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"].strip()
            if content:
                return content
    except Exception:
        pass
    return evidence_reply


def _navigate_from_agent(target: str) -> None:
    if target == "onboarding":
        st.session_state["_pending_app_mode"] = "onboarding"
    elif target == "weather":
        st.session_state["_pending_app_mode"] = "farmer_platform"
        st.session_state["_pending_farmer_module"] = "weather_climate"
    else:
        st.session_state["_pending_app_mode"] = "farmer_platform"
        st.session_state["_pending_farmer_module"] = "ai_advisor"
    st.session_state["welcome_completed"] = True
    st.rerun()



_GREETING_PLAYBACK = {"en": "Listen to greeting", "ur": "خوش آمدید کا پیغام سنیں", "pa": "جی آیاں نوں دا پیغام سنو"}
_PLAYBACK = {"en": "Listen to reply", "ur": "جواب سنیں", "pa": "جواب سنو"}
_PROCESSING = {"en": "Processing recording…", "ur": "ریکارڈنگ پر کارروائی جاری ہے…", "pa": "ریکارڈنگ تے کم ہو رہیا اے…"}
_THINKING = {"en": "Preparing your reply…", "ur": "جواب تیار ہو رہا ہے…", "pa": "جواب تیار ہو رہیا اے…"}
_MIC_HELP = {
    "en": "If the mic is blocked, allow microphone access in your browser or type below.",
    "ur": "اگر مائیک بند ہے تو براؤزر میں اجازت دیں یا نیچے لکھیں۔",
    "pa": "جے مائیک بند اے، براؤزر وچ اجازت دیو یا تھلے لکھو۔",
}
_CLOUD_ANSWER = {
    "en": "Groq may also process your question and relevant farm context to write a reply.",
    "ur": "جواب تیار کرنے کے لیے Groq آپ کے سوال اور متعلقہ کھیت کی معلومات کو بھی استعمال کر سکتا ہے۔",
    "pa": "جواب لکھن لئی Groq تہاڈا سوال تے کھیت دی متعلقہ معلومات وی ورت سکدا اے۔",
}
_CLOUD_PLAYBACK = {
    "en": "Online speech sends the reply text to Microsoft for playback.",
    "ur": "آواز میں جواب سنانے کے لیے جواب کا متن Microsoft کو بھیجا جاتا ہے۔",
    "pa": "جواب آواز وچ سناؤن لئی جواب دی لکھائی Microsoft نوں گھلی جاندی اے۔",
}
_STT_UNAVAILABLE = {
    "en": "Speech-to-text is unavailable. You can still type a question.",
    "ur": "آواز کو متن میں بدلنے کی سہولت دستیاب نہیں۔ آپ سوال لکھ سکتے ہیں۔",
    "pa": "آواز نوں لکھائی وچ بدلن دی سہولت موجود نہیں۔ تسی سوال لکھ سکدے او۔",
}


def _answer(query: str, owner_id: str, lang: str) -> None:
    profile = get_onboarding_profile(owner_id)
    evidence, source, update = _generate_evidence_reply(query, owner_id, profile, lang)
    reply = _ask_groq_llm_grounded(query, evidence, lang)
    st.session_state["fab_last_reply"] = reply
    st.session_state["fab_last_source"] = source
    st.session_state.setdefault("ca_chat_history", []).extend([
        {"role": "user", "text": query},
        {"role": "assistant", "text": evidence, "source": source},
    ])
    if update:
        st.session_state["ca_pending_profile_update"] = update


def _on_dismiss() -> None:
    st.session_state["fab_restore_focus"] = True


def _render_panel(language: str, owner_id: str) -> None:
    # Dialog widget interactions can rerun this fragment without running app.main.
    user = get_session_user(st.session_state)
    if user is None or user.id != owner_id:
        st.rerun()
    lang = canonical_language(language)
    direction = "rtl" if is_rtl(language) else "ltr"
    c = _COPY[lang]
    st.html(
        f'<div class="voice-panel-intro" lang="{lang}" dir="{direction}">'
        '<span class="voice-panel-mascot" aria-hidden="true">✦</span>'
        f'<div><strong>{escape(c["greeting"])}</strong><p>{escape(c["subtitle"])}</p></div></div>'
    )
    status = speech_backend_status(lang)
    if status["sends_audio_externally"]:
        st.caption(stt_privacy_notice(lang))
        st.caption(_CLOUD_ANSWER[lang])
    elif status["stt_provider"] == "none":
        st.caption(_STT_UNAVAILABLE[lang])

    if status["edge_tts_available"]:
        st.caption(_CLOUD_PLAYBACK[lang])

    attempt = st.session_state.get("fab_mic_attempt", 0)
    audio = st.audio_input(c["rec_label"], key=f"fab_audio_input_{attempt}",
                           disabled=status["stt_provider"] == "none")
    if status["stt_provider"] != "none":
        st.caption(_MIC_HELP[lang])

    play_reply = False
    if audio is not None:
        raw = audio.getvalue()
        digest = compute_audio_digest(raw)
        # Process each widget's clip once, but accept a new recording with identical bytes.
        if (attempt, digest) != st.session_state.get("fab_mic_digest"):
            st.session_state["fab_mic_digest"] = (attempt, digest)
            st.session_state["fab_mic_attempt"] = attempt + 1
            with st.spinner(_PROCESSING[lang]):
                result = transcribe_audio_cloud_or_local(raw, lang)
            if result.status == "ok" and result.text:
                with st.spinner(_THINKING[lang]):
                    _answer(result.text, owner_id, lang)
                play_reply = True
            elif result.error_message:
                st.warning(result.error_message)

    with st.form("fab_text_form", clear_on_submit=True, border=False):
        typed = st.text_input(c["type_label"], key="fab_text_q")
        if st.form_submit_button(c["ask_btn"], type="primary", width="stretch") and typed.strip():
            with st.spinner(_THINKING[lang]):
                _answer(typed.strip(), owner_id, lang)
            play_reply = True

    last_reply = st.session_state.get("fab_last_reply")
    last_source = st.session_state.get("fab_last_source")
    if last_reply:
        st.html(
            f'<div class="rh-assistant-bubble-ai voice-panel-reply" dir="auto">'
            f'{escape(last_reply)}</div>'
        )
        if last_source:
            st.caption(last_source)
    listen = _PLAYBACK[lang] if last_reply else _GREETING_PLAYBACK[lang]
    if st.button(listen, key="fab_play_btn") or play_reply:
        spoken = synthesize_speech_edge(last_reply or c["greeting"], lang)
        if spoken.status == "ok" and spoken.audio_bytes:
            st.audio(spoken.audio_bytes, format=spoken.mime_type, autoplay=True)
            if spoken.warning:
                st.caption(spoken.warning)
        elif spoken.error_message:
            st.warning(spoken.error_message)

    with st.expander({"en": "More options", "ur": "مزید اختیارات", "pa": "ہور چوناں"}[lang]):
        render_language_picker(language, "fab_language")
        for target, label in (("onboarding", "go_details"), ("weather", "go_weather"), ("ai_advisor", "go_full")):
            if st.button(c[label], key=f"fab_nav_{target}", width="stretch"):
                _navigate_from_agent(target)


def render_floating_agent(language: str, *, owner_id: str) -> None:
    """Keep the launcher outside the workspace scroll area and open a native dialog."""
    copy = _COPY[canonical_language(language)]
    opened = st.button(copy["btn"], icon=":material/mic:", key="voice_launcher", type="primary", width="content")
    if st.session_state.pop("fab_restore_focus", False):
        st.html(
            """<script>
            requestAnimationFrame(() => {
                document.querySelector(".st-key-voice_launcher button")?.focus({preventScroll: true});
            });
            </script>""",
            unsafe_allow_javascript=True,
        )
    if opened:
        st.dialog(copy["title"], width="medium", on_dismiss=_on_dismiss)(_render_panel)(language, owner_id)
