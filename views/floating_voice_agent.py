"""Floating bottom-right Voice AI Agent widget (Rehbar Ai).

Renders a calm, refined floating voice launcher pinned to the bottom-right
corner across farmer workspaces using native Streamlit st.popover so voice
capture (st.audio_input -> Groq Whisper), edge-tts playback (st.audio), and
navigation buttons all interact directly with Python state (no iframe limits).

Inspired by the voice-first waveform-bubble + round-mic pattern:
- Deep forest green (#143E30) speech bubble with animated waveform bars
- Round microphone trigger (real Groq Whisper STT with privacy notice)
- Automatic spoken reply via free edge-tts (with honest browser fallback)
- Zero Ollama dependency; optional text fallback always available
"""
from __future__ import annotations

from html import escape
import streamlit as st

from services.onboarding_service import get_onboarding_profile
from services.voice.audio import compute_audio_digest
from services.voice.cloud_speech import (
    get_groq_api_key,
    speech_backend_status,
    stt_privacy_notice,
    synthesize_speech_edge,
    transcribe_audio_cloud_or_local,
)
from ui.translations import canonical_language, is_rtl
from views.central_assistant import _generate_evidence_reply

_COPY = {
    "en": {
        "btn": "🎙️ Talk",
        "title": "Rehbar Voice Agent",
        "subtitle": "Tap the mic below and speak naturally.",
        "greeting": "Assalam-o-Alaikum! I'm listening. Ask about your farm, weather, crops, or say 'fill farm details'.",
        "rec_label": "Tap to record your question",
        "type_label": "Or type a quick question",
        "ask_btn": "Send",
        "go_details": "Fill Farm Details",
        "go_weather": "Weather & Alerts",
        "go_full": "Full Voice Advisor",
    },
    "ur": {
        "btn": "🎙️ بولیں",
        "title": "رہبر وائس ایجنٹ",
        "subtitle": "نیچے مائیک دبائیں اور آرام سے بولیں۔",
        "greeting": "السلام علیکم! میں سن رہا ہوں۔ کھیت، موسم یا فصل کے بارے میں پوچھیں۔",
        "rec_label": "سوال ریکارڈ کرنے کے لیے دبائیں",
        "type_label": "یا لکھ کر سوال پوچھیں",
        "ask_btn": "بھیجیں",
        "go_details": "کھیت کی تفصیل",
        "go_weather": "موسم اور الرٹ",
        "go_full": "مکمل وائس مشیر",
    },
    "pa": {
        "btn": "🎙️ بولو",
        "title": "رہبر وائس ایجنٹ",
        "subtitle": "تھلے مائیک دباؤ تے آرام نال بولو۔",
        "greeting": "السلام علیکم! میں سن رہیا آں۔ کھیت، موسم یا فصل بارے پچھو۔",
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


def render_floating_agent(language: str, *, owner_id: str) -> None:
    """Render the pinned bottom-right floating voice assistant popover."""
    lang_code = canonical_language(language)
    rtl = is_rtl(language)
    c = _COPY.get(lang_code, _COPY["en"])
    direction = "rtl" if rtl else "ltr"

    st.markdown('<div class="rh-fab-anchor"></div>', unsafe_allow_html=True)
    with st.popover(c["btn"], help=c["title"]):
        # Waveform speech-bubble visual (right-side voice agent pattern)
        st.markdown(
            f"""
            <div class="rh-fab-card" style="direction:{direction};text-align:{'right' if rtl else 'left'};">
              <div class="rh-fab-wave-bubble" aria-hidden="true">
                <span class="rh-wbar b1"></span>
                <span class="rh-wbar b2"></span>
                <span class="rh-wbar b3"></span>
                <span class="rh-wbar b4"></span>
                <span class="rh-wbar b5"></span>
                <span class="rh-wbar b6"></span>
                <span class="rh-wbar b7"></span>
              </div>
              <div class="rh-fab-title">{escape(c['title'])}</div>
              <div class="rh-fab-sub">{escape(c['subtitle'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Compact language picker
        lc1, lc2, lc3 = st.columns(3, gap="small")
        for col, opt in zip((lc1, lc2, lc3), ("English", "اردو", "پنجابی")):
            if col.button(
                opt,
                key=f"fab_lang_{opt}",
                type="primary" if st.session_state.get("language") == opt else "secondary",
                use_container_width=True,
            ):
                st.session_state["pending_language"] = opt
                st.rerun()

        # Quick status + privacy disclosure
        status_info = speech_backend_status(lang_code)
        if status_info["sends_audio_externally"]:
            st.caption(stt_privacy_notice(lang_code))

        # Show last reply + spoken MP3 playback
        align = "right" if rtl else "left"
        last_reply = st.session_state.get("fab_last_reply") or c["greeting"]
        last_source = st.session_state.get("fab_last_source")
        st.markdown(
            f'<div class="rh-assistant-bubble-ai" style="max-width:100%;direction:{direction};text-align:{align};">'
            f'{escape(last_reply)}</div>',
            unsafe_allow_html=True,
        )
        if last_source:
            st.caption(last_source)

        should_play = bool(st.session_state.pop("fab_autoplay", False))
        play_req = st.button("🔊 " + {"en": "Listen", "ur": "سنیں", "pa": "سنو"}.get(lang_code, "Listen"), key="fab_play_btn", use_container_width=False)
        if should_play or play_req:
            tts_res = synthesize_speech_edge(last_reply, lang_code)
            if tts_res.status == "ok" and tts_res.audio_bytes:
                st.audio(tts_res.audio_bytes, format=tts_res.mime_type, autoplay=True)
                if tts_res.warning:
                    st.caption(f"ℹ️ {tts_res.warning}")
            elif tts_res.error_message:
                st.caption(f"ℹ️ {tts_res.error_message}")

        # Real microphone capture -> Groq Whisper STT -> grounded reply
        attempt = int(st.session_state.get("fab_mic_attempt", 0))
        audio = st.audio_input(
            c["rec_label"],
            key=f"fab_audio_input_{attempt}",
            label_visibility="visible",
        )
        if audio is not None:
            raw = audio.getvalue() if hasattr(audio, "getvalue") else audio.read()
            digest = compute_audio_digest(raw)
            if digest != st.session_state.get("fab_mic_digest"):
                st.session_state["fab_mic_digest"] = digest
                st.session_state["fab_mic_attempt"] = attempt + 1
                with st.spinner("Processing voice..."):
                    stt = transcribe_audio_cloud_or_local(raw, lang_code)
                if stt.status == "ok" and stt.text:
                    profile = get_onboarding_profile(owner_id)
                    ev_reply, src, upd = _generate_evidence_reply(stt.text, owner_id, profile, lang_code)
                    spoken_reply = _ask_groq_llm_grounded(stt.text, ev_reply, lang_code)
                    st.session_state["fab_last_reply"] = spoken_reply
                    st.session_state["fab_last_source"] = src
                    st.session_state["fab_autoplay"] = True
                    st.session_state.setdefault("ca_chat_history", []).append({"role": "user", "text": stt.text})
                    st.session_state["ca_chat_history"].append({"role": "assistant", "text": ev_reply, "source": src})
                    if upd:
                        st.session_state["ca_pending_profile_update"] = upd
                    st.rerun()
                elif stt.error_message:
                    st.warning(stt.error_message)

        # Optional quick text input
        with st.form("fab_text_form", clear_on_submit=True):
            tc1, tc2 = st.columns([3.5, 1], vertical_alignment="bottom")
            typed = tc1.text_input(c["type_label"], key="fab_text_q", label_visibility="collapsed", placeholder=c["type_label"])
            if tc2.form_submit_button(c["ask_btn"], use_container_width=True) and typed.strip():
                profile = get_onboarding_profile(owner_id)
                ev_reply, src, upd = _generate_evidence_reply(typed.strip(), owner_id, profile, lang_code)
                spoken_reply = _ask_groq_llm_grounded(typed.strip(), ev_reply, lang_code)
                st.session_state["fab_last_reply"] = spoken_reply
                st.session_state["fab_last_source"] = src
                st.session_state["fab_autoplay"] = True
                st.session_state.setdefault("ca_chat_history", []).append({"role": "user", "text": typed.strip()})
                st.session_state["ca_chat_history"].append({"role": "assistant", "text": ev_reply, "source": src})
                if upd:
                    st.session_state["ca_pending_profile_update"] = upd
                st.rerun()

        # Quick navigation buttons
        n1, n2, n3 = st.columns(3, gap="small")
        if n1.button(c["go_details"], key="fab_nav_details", use_container_width=True):
            _navigate_from_agent("onboarding")
        if n2.button(c["go_weather"], key="fab_nav_weather", use_container_width=True):
            _navigate_from_agent("weather")
        if n3.button(c["go_full"], key="fab_nav_full", type="primary", use_container_width=True):
            _navigate_from_agent("ai_advisor")
