"""M11-A Voice Accessibility Assistant view inside the existing Streamlit shell."""
from __future__ import annotations

from html import escape
import streamlit as st

from models.voice import VoiceSessionState, resolve_voice_language
from services.voice.asr import get_default_asr_provider, transcribe_audio
from services.voice.audio import (
    compute_audio_digest,
    is_duplicate_submission,
    validate_wav_audio,
)
from services.voice.dialogue import (
    FarmDialogueState,
    process_dialogue_turn,
    start_farm_dialogue,
)
from services.voice.orchestration import answer_voice_question
from services.voice.readiness import check_voice_readiness
from services.voice.tts import TransformersMMSTTSProvider, get_default_tts_provider
from services.assistant import check_ollama
from ui.translations import canonical_language
from ui.voice_translations import vt

_SESSION_STATE_KEY = "kisan_voice_state"
_SESSION_OWNER_KEY = "kisan_voice_owner_id"


def _effective_owner_key(owner_id: str | None) -> str:
    if owner_id:
        return str(owner_id)
    return "anonymous"


def _get_or_init_state(language: str, owner_id: str | None) -> VoiceSessionState:
    """Return an owner-isolated ephemeral ``VoiceSessionState``."""
    owner_key = _effective_owner_key(owner_id)
    stored_owner = st.session_state.get(_SESSION_OWNER_KEY)
    state = st.session_state.get(_SESSION_STATE_KEY)

    if stored_owner != owner_key or not isinstance(state, VoiceSessionState):
        state = VoiceSessionState(
            voice_language=resolve_voice_language(language),
            status="idle",
            attempt_counter=0,
        )
        st.session_state[_SESSION_OWNER_KEY] = owner_key
        st.session_state[_SESSION_STATE_KEY] = state
        st.session_state.pop("kisan_voice_replay_now", None)
        st.session_state.pop("kisan_voice_dialogue", None)
        st.session_state.pop("kisan_voice_last_response", None)
        st.session_state.pop("kisan_voice_last_transcript", None)
        st.session_state.pop("kisan_voice_last_tts_bytes", None)
    return state


def _clear_recording(state: VoiceSessionState, *, bump_attempt: bool = True, cancelled: bool = True) -> None:
    """Erase in-memory audio bytes and optionally advance the widget key to reset ``st.audio_input``."""
    state.audio_bytes = None
    state.audio_digest = None
    state.validation = None
    state.duplicate_detected = False
    state.error_key = None
    state.status = "cancelled" if cancelled else "idle"
    state.status_message_key = "state_cancelled" if cancelled else "state_idle"
    if bump_attempt:
        state.attempt_counter += 1


def _reset_voice_session(language: str, owner_id: str | None) -> None:
    """Completely reset ephemeral voice state for the current owner."""
    state = _get_or_init_state(language, owner_id)
    next_attempt = state.attempt_counter + 1
    fresh = VoiceSessionState(
        voice_language=resolve_voice_language(language),
        status="idle",
        attempt_counter=next_attempt,
    )
    st.session_state[_SESSION_OWNER_KEY] = _effective_owner_key(owner_id)
    st.session_state[_SESSION_STATE_KEY] = fresh
    for k in ("kisan_voice_dialogue", "kisan_voice_last_response", "kisan_voice_last_transcript", "kisan_voice_last_tts_bytes"):
        st.session_state.pop(k, None)


def _read_audio_input_bytes(audio_value: object, *, max_bytes: int | None = None) -> bytes | None:
    """Read raw bytes from Streamlit's ``UploadedFile``/BytesIO with a safe upper bound."""
    if audio_value is None:
        return None
    import config
    limit = (config.VOICE_MAX_BYTES if max_bytes is None else max_bytes) + 1
    if isinstance(audio_value, (bytes, bytearray)):
        return bytes(audio_value[:limit])
    declared_size = getattr(audio_value, "size", None)
    if isinstance(declared_size, int) and declared_size > limit:
        # Preserve oversized signal without buffering arbitrarily large payloads.
        return b"\x00" * limit
    if hasattr(audio_value, "read"):
        if hasattr(audio_value, "seek"):
            try:
                audio_value.seek(0)
            except Exception:
                pass
        try:
            data = audio_value.read(limit)
        except TypeError:
            data = audio_value.read()
        return bytes(data[:limit]) if data is not None else None
    if hasattr(audio_value, "getvalue"):
        data = audio_value.getvalue()
        return bytes(data[:limit]) if data is not None else None
    return None


def _render_step_strip(language: str, current_step: int, *, direction: str = "ltr", locale_cls: str = "locale-english") -> None:
    steps = (
        (1, "🌐", vt(language, "step_1")),
        (2, "🎙️", vt(language, "step_2")),
        (3, "🔊", vt(language, "step_3")),
    )
    cards = []
    for num, icon, label in steps:
        active_cls = "voice-step-active" if num == current_step else ("voice-step-done" if num < current_step else "")
        cards.append(
            f'<div class="voice-step {active_cls}">'
            f'<span class="voice-step-icon" aria-hidden="true">{icon}</span>'
            f'<span class="voice-step-num"><bdi dir="ltr">{num}</bdi></span>'
            f'<span class="voice-step-label">{escape(label)}</span>'
            f"</div>"
        )
    st.markdown(f'<div class="voice-page {locale_cls}" dir="{direction}"><div class="voice-steps">{"".join(cards)}</div></div>', unsafe_allow_html=True)


def _render_readiness_panel(language: str, readiness) -> None:
    with st.expander(f"ℹ️ {vt(language, 'readiness_heading')}", expanded=False):
        rows = [
            (
                "🎙️",
                vt(language, "record_label"),
                readiness.ready_for_recording,
                vt(language, "status_ready" if readiness.ready_for_recording else "status_unavailable"),
            ),
            (
                "📝",
                vt(language, "asr_label"),
                False,
                vt(language, "status_pending_module"),
            ),
            (
                "🔊",
                vt(language, "tts_label"),
                False,
                vt(language, "status_pending_module"),
            ),
        ]
        html_rows = []
        for icon, label, ok, badge in rows:
            cls = "ready" if ok else "not-ready"
            html_rows.append(
                f'<div class="status-row">'
                f'<span>{icon} {escape(label)}</span>'
                f'<span class="pill {cls}">{escape(badge)}</span>'
                f"</div>"
            )
        st.markdown("".join(html_rows), unsafe_allow_html=True)
        st.caption(vt(language, readiness.summary_key))


def _render_metadata_cards(language: str, meta, attempt_counter: int) -> None:
    channels_label = vt(language, "meta_mono") if meta.channels == 1 else vt(language, "meta_stereo")
    items = (
        ("⏱️", vt(language, "meta_duration"), vt(language, "meta_seconds").format(value=meta.duration_seconds)),
        ("📶", vt(language, "meta_sample_rate"), vt(language, "meta_hz").format(value=meta.sample_rate)),
        ("💾", vt(language, "meta_size"), vt(language, "meta_kb").format(value=meta.byte_size / 1024.0)),
        ("🎧", vt(language, "meta_channels"), channels_label),
    )
    cols = st.columns(4)
    for col, (icon, label, value) in zip(cols, items):
        col.markdown(
            f'<div class="voice-meta-card">'
            f'<div class="voice-meta-label">{icon} {escape(label)}</div>'
            f'<div class="voice-meta-value"><bdi dir="ltr">{escape(value)}</bdi></div>'
            f"</div>",
            unsafe_allow_html=True,
        )
    st.caption(vt(language, "meta_attempt").format(count=attempt_counter + 1))


def render(language: str, *, owner_id: str | None = None) -> None:
    """Render the M11-A mobile-first multilingual voice accessibility page."""
    lang_id = canonical_language(language)
    is_rtl_lang = lang_id in {"ur", "pa"}
    direction = "rtl" if is_rtl_lang else "ltr"
    locale_cls = "locale-urdu" if lang_id == "ur" else "locale-punjabi" if lang_id == "pa" else "locale-english"

    state = _get_or_init_state(language, owner_id)
    readiness = check_voice_readiness()

    st.markdown(
        f'<div class="voice-page {locale_cls}" lang="{lang_id}" dir="{direction}">'
        f'<section class="voice-hero">'
        f'<div class="eyebrow">🎙️ {escape(vt(language, "eyebrow"))}</div>'
        f'<h1 class="voice-title">{escape(vt(language, "title"))}</h1>'
        f'<p class="lead">{escape(vt(language, "lead"))}</p>'
        f"</section></div>",
        unsafe_allow_html=True,
    )

    if not readiness.feature_enabled:
        st.warning(f"🔇 **{vt(language, 'feature_disabled_title')}**\n\n{vt(language, 'feature_disabled_body')}")
        _render_readiness_panel(language, readiness)
        return

    if not readiness.streamlit_audio_available:
        st.warning(f"⚠️ **{vt(language, 'audio_unavailable_title')}**\n\n{vt(language, 'audio_unavailable_body')}")
        _render_readiness_panel(language, readiness)
        return

    if not readiness.local_asr_installed:
        _vc = canonical_language(language)
        st.info({
            "en": "Cloud preview mode — local Whisper ASR runs on-device. Voice capture checks and guided text/browser speech controls remain available.",
            "ur": "کلاؤڈ پری ویو موڈ — لوکل Whisper سپیچ ماڈل ڈیوائس پر چلتا ہے۔ آڈیو چیک اور گائیڈڈ ٹیکسٹ/اسپیچ کنٹرول دستیاب ہیں۔",
            "pa": "کلاؤڈ پری ویو موڈ — لوکل Whisper ماڈل ڈیوائس تے چلدا اے۔ آڈیو چیک تے ٹیکسٹ/اسپیچ کنٹرول موجود نیں۔",
        }.get(_vc, "Cloud preview mode — local Whisper ASR runs on-device. Voice capture checks and guided text/browser speech controls remain available."))

    current_step = 3 if state.audio_bytes else 2
    _render_step_strip(language, current_step, direction=direction, locale_cls=locale_cls)

    # 1. Explicit Urdu / Punjabi Shahmukhi voice language selection
    st.markdown(f'<div class="voice-page {locale_cls}" dir="{direction}"><h3 class="voice-section-heading">🌐 {escape(vt(language, "lang_heading"))}</h3></div>', unsafe_allow_html=True)
    lang_col1, lang_col2 = st.columns(2)
    ur_selected = state.voice_language == "ur"
    pa_selected = state.voice_language == "pa"
    if lang_col1.button(
        f"🇵🇰  {vt(language, 'lang_ur')}",
        key="voice_select_ur",
        type="primary" if ur_selected else "secondary",
        use_container_width=True,
    ):
        state.voice_language = "ur"
        st.rerun()
    if lang_col2.button(
        f"🌾  {vt(language, 'lang_pa')}",
        key="voice_select_pa",
        type="primary" if pa_selected else "secondary",
        use_container_width=True,
    ):
        state.voice_language = "pa"
        st.rerun()

    st.caption(
        vt(language, "lang_selected_ur" if state.voice_language == "ur" else "lang_selected_pa")
    )

    # 2. Push-to-talk recording
    st.markdown(
        f'<div class="voice-page {locale_cls}" dir="{direction}">'
        f'<div class="voice-card">'
        f'<h3 class="voice-section-heading">🎙️ {escape(vt(language, "record_heading"))}</h3>'
        f'<p class="voice-prompt">{escape(vt(language, "record_prompt"))}</p>'
        f"</div></div>",
        unsafe_allow_html=True,
    )

    # Put the experimental free-speech microphone inside a collapsed expander so the
    # stage-ready 0800-KISAN-AI IVR keypad helpline stays front and center.
    with st.expander("Experimental: Free-speech microphone (local Whisper)", expanded=False):
        st.caption(
            "Local Whisper ASR is available for experimentation, though free-speech recognition "
            "may mishear rural Urdu/Punjabi accents. Use keypad 1–4 above for 100% reliable answers."
        )
        recorder_key = f"voice_audio_input_{_effective_owner_key(owner_id)}_{state.attempt_counter}"
        recorded = st.audio_input(
            vt(language, "record_label"),
            key=recorder_key,
            label_visibility="visible",
        )

    new_bytes = _read_audio_input_bytes(recorded)
    if new_bytes is not None:
        digest = compute_audio_digest(new_bytes)
        if digest != state.audio_digest:
            state.audio_bytes = new_bytes
            state.audio_digest = digest
            state.duplicate_detected = False
            result = validate_wav_audio(new_bytes)
            state.validation = result
            if result.is_valid:
                state.status = "validated"
                state.error_key = None
                state.status_message_key = "state_validated"
            else:
                state.status = "error"
                state.error_key = result.error_message_key or "err_read_error"
                state.status_message_key = "state_error"

    # 3. Ephemeral playback, validation feedback, replay, retry, cancel controls
    if state.audio_bytes is not None:
        st.markdown(
            f'<h3 class="voice-section-heading">🔊 {escape(vt(language, "playback_heading"))}</h3>',
            unsafe_allow_html=True,
        )
        # Keyless autoplay toggle is triggered only via explicit Replay button.
        replay_now = st.session_state.pop("kisan_voice_replay_now", False)
        st.audio(state.audio_bytes, format="audio/wav", autoplay=bool(replay_now))

        if state.validation is not None and state.validation.is_valid and state.validation.metadata is not None:
            st.success(f"✅ {vt(language, 'state_validated')}")
            for warn_key in state.validation.warnings:
                st.warning(f"⚠️ {vt(language, warn_key)}")
            _render_metadata_cards(language, state.validation.metadata, state.attempt_counter)
        elif state.validation is not None and not state.validation.is_valid:
            err_key = state.validation.error_message_key or "err_read_error"
            st.error(f"❌ {vt(language, err_key)}")
            if state.validation.metadata is not None:
                _render_metadata_cards(language, state.validation.metadata, state.attempt_counter)

        if state.duplicate_detected:
            st.info(f"ℹ️ {vt(language, 'duplicate_notice')}")

        c_replay, c_check, c_retry, c_cancel = st.columns(4)
        if c_replay.button(f"▶️ {vt(language, 'btn_replay')}", key="voice_btn_replay", use_container_width=True):
            st.session_state["kisan_voice_replay_now"] = True
            st.rerun()
        if c_check.button(
            f"✔️ {vt(language, 'btn_confirm')}",
            key="voice_btn_confirm",
            type="primary",
            disabled=not (state.validation and state.validation.is_valid),
            use_container_width=True,
        ):
            if is_duplicate_submission(state.audio_digest, state.last_processed_digest):
                state.duplicate_detected = True
            else:
                state.duplicate_detected = False
                state.last_processed_digest = state.audio_digest
                state.status = "validated"
                state.status_message_key = "state_validated"
                # Run genuine local ASR -> Dialogue/Orchestration -> TTS when voice models are installed.
                asr_provider = get_default_asr_provider(state.voice_language)
                if asr_provider.is_available(state.voice_language):
                    with st.spinner("Processing speech locally…"):
                        tr = transcribe_audio(state.audio_bytes, state.voice_language, provider=asr_provider)
                    st.session_state["kisan_voice_last_transcript"] = tr
                    if tr.text:
                        v_mode = st.session_state.get("kisan_voice_mode", "qa")
                        allow_ur_fb = bool(st.session_state.get("kisan_voice_allow_ur_for_pa", False))
                        if state.voice_language == "pa" and allow_ur_fb:
                            tts_provider = TransformersMMSTTSProvider()
                        else:
                            tts_provider = get_default_tts_provider(state.voice_language)
                        if v_mode == "farm_profile" and owner_id:
                            dlg: FarmDialogueState | None = st.session_state.get("kisan_voice_dialogue")
                            if dlg is None or dlg.language != state.voice_language:
                                dlg, _ = start_farm_dialogue(state.voice_language)
                                st.session_state["kisan_voice_dialogue"] = dlg
                            turn = process_dialogue_turn(dlg, tr.text, owner_id=owner_id)
                            st.session_state["kisan_voice_last_response"] = turn.reply_text
                            if state.voice_language == "ur" and tts_provider.is_available("ur"):
                                synth = tts_provider.synthesize(turn.reply_text, "ur")
                                st.session_state["kisan_voice_last_tts_bytes"] = synth.audio_bytes
                            elif state.voice_language == "pa" and allow_ur_fb and isinstance(tts_provider, TransformersMMSTTSProvider):
                                synth = tts_provider.synthesize(turn.reply_text, "pa", allow_urdu_fallback_for_punjabi=True)
                                st.session_state["kisan_voice_last_tts_bytes"] = synth.audio_bytes
                            else:
                                st.session_state.pop("kisan_voice_last_tts_bytes", None)
                        else:
                            ollama_ok = check_ollama().model_available
                            ev_res = answer_voice_question(
                                tr.text,
                                st.session_state,
                                language=state.voice_language,
                                owner_id=owner_id,
                                model_available=ollama_ok,
                                tts_provider=tts_provider if state.voice_language == "ur" else None,
                            )
                            st.session_state["kisan_voice_last_response"] = ev_res.text
                            if ev_res.tts and ev_res.tts.audio_bytes:
                                st.session_state["kisan_voice_last_tts_bytes"] = ev_res.tts.audio_bytes
                            elif state.voice_language == "pa" and allow_ur_fb and isinstance(tts_provider, TransformersMMSTTSProvider):
                                synth = tts_provider.synthesize(ev_res.text, "pa", allow_urdu_fallback_for_punjabi=True)
                                st.session_state["kisan_voice_last_tts_bytes"] = synth.audio_bytes
                            else:
                                st.session_state.pop("kisan_voice_last_tts_bytes", None)
                    # Auto-play newly generated TTS reply once and reset the mic
                    # immediately so farmers can speak the next answer without clicking "Record again".
                    if st.session_state.get("kisan_voice_last_tts_bytes"):
                        st.session_state["kisan_voice_tts_autoplay"] = True
                    _clear_recording(state, bump_attempt=True, cancelled=False)
            st.rerun()
        if c_retry.button(f"🔄 {vt(language, 'btn_retry')}", key="voice_btn_retry", use_container_width=True):
            _clear_recording(state, bump_attempt=True, cancelled=False)
            st.rerun()
        if c_cancel.button(f"✖️ {vt(language, 'btn_cancel')}", key="voice_btn_cancel", use_container_width=True):
            _clear_recording(state, bump_attempt=True, cancelled=True)
            st.rerun()
    else:
        if state.status == "cancelled":
            st.info(f"🗑️ {vt(language, 'state_cancelled')}")
        else:
            st.info(f"🎙️ {vt(language, 'state_idle')}")
        st.caption(f"🔒 {vt(language, 'mic_permission_hint')}")

    # In-App Kisan Helpline IVR Call Simulator (Option 3)
    st.markdown(
        f"""
        <style>
        .ivr-screen {{
            background: linear-gradient(160deg, #102F25 0%, #164435 100%);
            color: #F5F7F3; border-radius: 18px; padding: 1.25rem 1.45rem;
            margin: 0.4rem auto 0.9rem; max-width: 520px; direction: {direction};
            border: 1px solid rgba(193,220,145,0.28);
            box-shadow: 0 12px 28px rgba(16,47,37,0.16);
        }}
        .ivr-top {{ display:flex; justify-content:space-between; align-items:center; font-size:0.75rem; color:#C1DC91; letter-spacing:0.06em; margin-bottom:0.45rem; }}
        .ivr-title {{ font-size:1.35rem; font-weight:700; color:#FFFFFF; margin:0 0 0.2rem; }}
        .ivr-sub {{ font-size:0.84rem; color:#D5E3D3; margin:0; line-height:1.6; }}
        .ivr-menu {{ display:grid; grid-template-columns:1fr 1fr; gap:6px 14px; margin-top:0.85rem; padding-top:0.75rem; border-top:1px solid rgba(255,255,255,0.16); font-size:0.82rem; color:#EAF1E8; }}
        </style>
        <div class="ivr-screen">
          <div class="ivr-top">
            <span>{"KISAN HELPLINE · DEMO" if lang_id == "en" else "کسان ہیلپ لائن · ڈیمو"}</span>
            <span>0800-KISAN-AI</span>
          </div>
          <div class="ivr-title">{"Ready to answer" if lang_id == "en" else "کال کے لیے تیار" if lang_id == "ur" else "کال لئی تیار"}</div>
          <p class="ivr-sub">{"Press a keypad number below for an instant spoken answer from your validated farm evidence." if lang_id == "en" else "فوری آواز میں جواب سننے کے لیے نیچے کی پیڈ سے نمبر دبائیں۔" if lang_id == "ur" else "فوری جواب لئی تھلے کی پیڈ توں نمبر دباؤ۔"}</p>
          <div class="ivr-menu">
            <span><strong>1</strong> · {"Rainfall" if state.voice_language == "en" else "تاریخی بارش" if state.voice_language == "ur" else "پچھلی بارش"}</span>
            <span><strong>2</strong> · {"Rotation" if state.voice_language == "ur" else "فصلاں دی واری"}</span>
            <span><strong>3</strong> · {"Profit & budget" if lang_id == "en" else "منافع اور بجٹ" if state.voice_language == "ur" else "منافع تے بجٹ"}</span>
            <span><strong>4</strong> · {"My farm" if lang_id == "en" else "میرے فارم کی تفصیل" if state.voice_language == "ur" else "میرے کھیت دی تفصیل"}</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    quick_items = {
        "ur": (
            ("q_rain", "1 · تاریخی بارش", "تاریخی بارش کتنی ہے؟"),
            ("q_rot", "2 · فصلوں کی گردش", "فصلوں کی گردش کا موازنہ فیصلہ روک کیوں رہا ہے؟"),
            ("q_econ", "3 · منافع اور بجٹ", "معاشی منافع کتنا ہے؟"),
            ("q_farm", "4 · میرے فارم کی تفصیل", "فارم کا رقبہ اور مٹی کیا ہے؟"),
        ),
        "pa": (
            ("q_rain", "1 · پچھلی بارش", "پچھلی بارش کنی اے؟"),
            ("q_rot", "2 · فصلاں دی واری", "فصل دی واری دی درجہ بندی کیوں رکی؟"),
            ("q_econ", "3 · منافع تے بجٹ", "معاشی منافع کنا اے؟"),
            ("q_farm", "4 · میرے کھیت دی تفصیل", "کھیت دا رقبہ تے مٹی کیہ اے؟"),
        ),
    }[state.voice_language]
    _, pad_center, _ = st.columns([0.8, 2.4, 0.8])
    with pad_center:
        q_cols = st.columns(2)
        for idx, (q_key, q_label, q_text) in enumerate(quick_items):
            if q_cols[idx % 2].button(q_label, key=f"voice_quick_{q_key}", use_container_width=True):
                allow_ur_fb = bool(st.session_state.get("kisan_voice_allow_ur_for_pa", False))
                tts_p = (
                    TransformersMMSTTSProvider()
                    if (state.voice_language == "ur" or allow_ur_fb)
                    else get_default_tts_provider(state.voice_language)
                )
                ollama_ok = check_ollama().model_available
                ev_res = answer_voice_question(
                    q_text,
                    st.session_state,
                    language=state.voice_language,
                    owner_id=owner_id,
                    model_available=ollama_ok,
                    tts_provider=tts_p if state.voice_language == "ur" else None,
                )
                st.session_state["kisan_voice_last_response"] = ev_res.text
                st.session_state["kisan_voice_last_transcript"] = None
                if ev_res.tts and ev_res.tts.audio_bytes:
                    st.session_state["kisan_voice_last_tts_bytes"] = ev_res.tts.audio_bytes
                    st.session_state["kisan_voice_tts_autoplay"] = True
                elif state.voice_language == "pa" and allow_ur_fb and isinstance(tts_p, TransformersMMSTTSProvider):
                    synth = tts_p.synthesize(ev_res.text, "pa", allow_urdu_fallback_for_punjabi=True)
                    st.session_state["kisan_voice_last_tts_bytes"] = synth.audio_bytes
                    if synth.audio_bytes:
                        st.session_state["kisan_voice_tts_autoplay"] = True
                else:
                    st.session_state.pop("kisan_voice_last_tts_bytes", None)
                st.rerun()

        # Utility keypad row: 0 Replay · * Switch language · # End call
        u1, u2, u3 = st.columns(3)
        if u1.button("0 · Replay", key="ivr_replay", use_container_width=True, disabled=not st.session_state.get("kisan_voice_last_tts_bytes")):
            st.session_state["kisan_voice_tts_autoplay"] = True
            st.rerun()
        if u2.button("* · UR / PA", key="ivr_switch_lang", use_container_width=True):
            state.voice_language = "pa" if state.voice_language == "ur" else "ur"
            st.rerun()
        if u3.button("# · End call", key="ivr_end_call", use_container_width=True):
            _reset_voice_session(language, owner_id)
            st.rerun()
        st.caption("Local IVR call simulator — powered by the same validated evidence engine designed for Twilio/PSTN helpline deployment.")

    # Live voice pipeline controls & last spoken response
    voice_mode = st.radio(
        {"en": "Voice mode", "ur": "آواز کا طریقہ", "pa": "آواز دا طریقہ"}[lang_id],
        ("qa", "farm_profile"),
        format_func=lambda m: (
            {"en": "💬 Ask farm evidence", "ur": "💬 کھیت کے شواہد پوچھیں", "pa": "💬 کھیت دے ثبوت پچھو"}[lang_id]
            if m == "qa"
            else {"en": "🌱 Create farm profile by voice", "ur": "🌱 آواز سے فارم پروفائل بنائیں", "pa": "🌱 آواز نال کھیت پروفائل بناؤ"}[lang_id]
        ),
        horizontal=True,
        key="kisan_voice_mode",
    )
    if state.voice_language == "pa":
        st.checkbox(
            "Allow Urdu voice fallback for Punjabi text (explicit disclosure: non-commercial MMS-TTS Urdu, not Punjabi Shahmukhi voice)",
            value=False,
            key="kisan_voice_allow_ur_for_pa",
        )
    if voice_mode == "farm_profile":
        dlg_state: FarmDialogueState | None = st.session_state.get("kisan_voice_dialogue")
        if dlg_state is None or dlg_state.language != state.voice_language:
            dlg_state, first_turn = start_farm_dialogue(state.voice_language)
            st.session_state["kisan_voice_dialogue"] = dlg_state
            st.session_state["kisan_voice_last_response"] = first_turn.reply_text
        st.caption(f"Current step: **{dlg_state.current_field or dlg_state.status}**")

    last_tr = st.session_state.get("kisan_voice_last_transcript")
    if last_tr is not None:
        st.markdown(f"**Transcript ({last_tr.provider_id} · {last_tr.model_id} · {last_tr.latency_ms:.0f} ms):** {escape(last_tr.text or '—')}")
        if last_tr.is_uncertain:
            st.warning(f"⚠️ Uncertain speech detected: {', '.join(last_tr.uncertainty_reasons)}")
    last_resp = st.session_state.get("kisan_voice_last_response")
    if last_resp:
        st.info(f"🗣️ {last_resp}")
    last_tts = st.session_state.get("kisan_voice_last_tts_bytes")
    if last_tts:
        autoplay_tts = bool(st.session_state.pop("kisan_voice_tts_autoplay", False))
        st.audio(last_tts, format="audio/wav", autoplay=autoplay_tts)
        st.caption("Voice output generated locally with facebook/mms-tts-urd-script_arabic (CC-BY-NC-4.0, non-commercial demo only).")

    st.divider()
    st.caption(f"🔒 {vt(language, 'privacy_note')}")
    st.caption(f"ℹ️ {vt(language, 'm11a_scope_note')}")

    if st.button(f"🧹 {vt(language, 'btn_reset_session')}", key="voice_btn_reset_session"):
        _reset_voice_session(language, owner_id)
        st.rerun()

    _render_readiness_panel(language, readiness)
