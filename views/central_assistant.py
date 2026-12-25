"""Central Multilingual Voice-First AI Agricultural Assistant (Stage 4).

Supports:
- Voice-first primary interaction:
  1. Interactive browser microphone hub (Web Speech API live SpeechRecognition
     with honest permission/error/unsupported handling, animated idle/listening/
     processing/speaking states, live interim+final transcript, one-click copy).
  2. Native Streamlit microphone capture (st.audio_input) wired to the existing
     local ASR service (services/voice/asr.py) for end-to-end voice -> AI reply
     with zero disk persistence of raw farmer audio.
- Automatic spoken responses via browser Web Speech API (speechSynthesis) with
  Listen/Replay, Pause, Resume, Stop & auto-speak toggle (en / ur / pa).
- Smaller optional text fallback for users who prefer typing.
- Evidence-grounded answers using farmer's saved onboarding profile, climate baselines,
  region reference rates, early warnings, and government scheme catalog.
- Profile update proposals requiring EXPLICIT user confirmation before writing to SQLite.
- Direct creation of support requests to extension workers.
"""
from __future__ import annotations

from html import escape
import json
import re
import streamlit as st
import streamlit.components.v1 as components

import config
from models.voice import resolve_voice_language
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
from services.voice.asr import get_default_asr_provider, transcribe_audio
from services.voice.audio import compute_audio_digest, validate_wav_audio
from ui.translations import canonical_language

_SPEECH_LOCALES = {"en": "en-US", "ur": "ur-PK", "pa": "pa-PK"}

_VOICE_COPY = {
    "en": {
        "tap_to_speak": "Tap to speak",
        "listening": "Listening... speak naturally",
        "processing": "Processing your question...",
        "speaking": "Speaking response aloud...",
        "idle_hint": "Tap the microphone to talk in English, Urdu, or Punjabi.",
        "stop_listen": "Stop listening",
        "unsupported_stt": "Live browser speech recognition is not supported here. Use Chrome/Edge or the audio recorder below.",
        "denied_stt": "Microphone permission denied. Please allow microphone access in your browser settings.",
        "no_mic_stt": "No microphone detected on this device.",
        "no_speech_stt": "No speech was heard. Tap the microphone and try again.",
        "listen": "Replay",
        "pause": "Pause",
        "resume": "Resume",
        "stop": "Stop",
        "copy_tx": "Copy transcript",
        "copied_tx": "Copied!",
        "auto_speak": "Automatically speak AI replies aloud",
        "rec_label": "Record & Ask (auto-transcribes and answers immediately)",
        "asr_ready": "Local speech-to-text model is ready for recorded voice questions.",
        "asr_missing": "Local Whisper ASR model is not installed on this server. Live browser mic preview above still works where supported, and text input is available below.",
        "text_fallback": "Prefer typing? Enter a question (optional)",
    },
    "ur": {
        "tap_to_speak": "بولنے کے لیے دبائیں",
        "listening": "سن رہے ہیں... آرام سے بولیں",
        "processing": "آپ کا سوال سمجھا جا رہا ہے...",
        "speaking": "جواب سنایا جا رہا ہے...",
        "idle_hint": "انگریزی، اردو یا پنجابی میں بات کرنے کے لیے مائیک دبائیں۔",
        "stop_listen": "سننا بند کریں",
        "unsupported_stt": "اس براؤزر میں براہِ راست آواز کی پہچان دستیاب نہیں۔ نیچے ریکارڈر یا لکھ کر سوال کریں۔",
        "denied_stt": "مائیکروفون کی اجازت مسترد کر دی گئی۔ براہ کرم براؤزر سیٹنگز میں مائیک کی اجازت دیں۔",
        "no_mic_stt": "اس ڈیوائس پر کوئی مائیکروفون نہیں ملا۔",
        "no_speech_stt": "کوئی آواز سنائی نہیں دی۔ دوبارہ کوشش کریں۔",
        "listen": "دوبارہ سنیں",
        "pause": "وقفہ",
        "resume": "جاری",
        "stop": "بند",
        "copy_tx": "لکھائی کاپی کریں",
        "copied_tx": "کاپی ہو گیا!",
        "auto_speak": "AI کا جواب خودکار طور پر آواز میں سنائیں",
        "rec_label": "آواز ریکارڈ کر کے فوراً سوال پوچھیں",
        "asr_ready": "مقامی وائس ماڈل ریکارڈ شدہ سوالات کے لیے تیار ہے۔",
        "asr_missing": "سرور پر مقامی Whisper ماڈل انسٹال نہیں۔ براؤزر مائیک یا نیچے لکھ کر سوال پوچھیں۔",
        "text_fallback": "لکھنا پسند کرتے ہیں؟ سوال لکھیں (اختیاری)",
    },
    "pa": {
        "tap_to_speak": "بولن لئی دباؤ",
        "listening": "سن رہے آں... آرام نال بولو",
        "processing": "تہاڈا سوال سمجھیا جا رہیا اے...",
        "speaking": "جواب سنایا جا رہیا اے...",
        "idle_hint": "انگریزی، اردو یا پنجابی وچ گل کرن لئی مائیک دباؤ۔",
        "stop_listen": "سننا بند کرو",
        "unsupported_stt": "اس براؤزر وچ لائیو آواز دی پچھان دستیاب نئیں۔ تھلے ریکارڈر یا لکھ کے پچھو۔",
        "denied_stt": "مائیکروفون دی اجازت نئیں ملی۔ براہ کرم براؤزر سیٹنگز وچ اجازت دیو۔",
        "no_mic_stt": "اس ڈیوائس تے مائیکروفون نئیں لبھیا۔",
        "no_speech_stt": "کوئی آواز نئیں سنی گئی۔ مڑ کوشش کرو۔",
        "listen": "مڑ سنو",
        "pause": "روکو",
        "resume": "چالو",
        "stop": "بند",
        "copy_tx": "لکھائی کاپی کرو",
        "copied_tx": "کاپی ہو گیا!",
        "auto_speak": "AI دا جواب اپنے آپ آواز وچ سناؤ",
        "rec_label": "آواز ریکارڈ کر کے فوراں پچھو",
        "asr_ready": "مقامی وائس ماڈل ریکارڈ سوالاں لئی تیار اے۔",
        "asr_missing": "سرور تے مقامی Whisper ماڈل انسٹال نئیں۔ براؤزر مائیک یا لکھ کے سوال پچھو۔",
        "text_fallback": "لکھنا چاہندے او؟ سوال لکھو (اختیاری)",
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


def render_speech_player(text: str, lang_code: str, widget_id: str, *, auto_play: bool = False) -> None:
    """Browser Web Speech API player with Replay, Pause, Resume, Stop & optional auto-speak."""
    c = _VOICE_COPY.get(lang_code, _VOICE_COPY["en"])
    speech_lang = _SPEECH_LOCALES.get(lang_code, "en-US")
    safe_text = json.dumps(text).replace("</", "<\\/")
    safe_lang = json.dumps(speech_lang).replace("</", "<\\/")
    safe_auto = "true" if auto_play else "false"
    components.html(
        f"""
        <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-family:system-ui,sans-serif;font-size:12px;">
          <button id="play_{widget_id}" style="background:#143E30;color:#fff;border:0;border-radius:8px;padding:6px 12px;cursor:pointer;">🔊 {c['listen']}</button>
          <button id="pause_{widget_id}" style="background:#F4F7F3;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:6px 10px;cursor:pointer;">⏸ {c['pause']}</button>
          <button id="resume_{widget_id}" style="background:#F4F7F3;color:#143E30;border:1px solid #C8DAC0;border-radius:8px;padding:6px 10px;cursor:pointer;">▶ {c['resume']}</button>
          <button id="stop_{widget_id}" style="background:#FCECEC;color:#9E2A2B;border:1px solid #EBC6C6;border-radius:8px;padding:6px 10px;cursor:pointer;">⏹ {c['stop']}</button>
          <span id="status_{widget_id}" style="color:#5A6B61;font-size:11px;"></span>
        </div>
        <script>
          const stEl = document.getElementById("status_{widget_id}");
          const supported = 'speechSynthesis' in window;
          if (!supported && stEl) stEl.textContent = "Voice playback not supported in this browser; read the text above.";
          function speakNow() {{
            if (!supported) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance({safe_text});
            u.lang = {safe_lang};
            u.rate = 0.96;
            u.onstart = () => {{ if (stEl) stEl.textContent = "Speaking ({speech_lang})..."; }};
            u.onpause = () => {{ if (stEl) stEl.textContent = "Paused"; }};
            u.onresume = () => {{ if (stEl) stEl.textContent = "Speaking ({speech_lang})..."; }};
            u.onend = () => {{ if (stEl) stEl.textContent = ""; }};
            u.onerror = () => {{ if (stEl) stEl.textContent = "Playback stopped or unavailable."; }};
            window.speechSynthesis.speak(u);
          }}
          const playBtn = document.getElementById("play_{widget_id}");
          const pauseBtn = document.getElementById("pause_{widget_id}");
          const resumeBtn = document.getElementById("resume_{widget_id}");
          const stopBtn = document.getElementById("stop_{widget_id}");
          if (playBtn) playBtn.onclick = speakNow;
          if (pauseBtn) pauseBtn.onclick = () => {{ if (supported) window.speechSynthesis.pause(); }};
          if (resumeBtn) resumeBtn.onclick = () => {{ if (supported) window.speechSynthesis.resume(); }};
          if (stopBtn) stopBtn.onclick = () => {{
            if (supported) window.speechSynthesis.cancel();
            if (stEl) stEl.textContent = "";
          }};
          if ({safe_auto} && supported) {{
            setTimeout(speakNow, 180);
          }}
        </script>
        """,
        height=46,
    )


def render_voice_first_stage(
    lang_code: str,
    widget_id: str,
    *,
    last_reply: str | None = None,
    auto_speak: bool = True,
    is_processing: bool = False,
) -> None:
    """Central microphone hub with real Web Speech API STT + TTS & honest states."""
    c = _VOICE_COPY.get(lang_code, _VOICE_COPY["en"])
    speech_lang = _SPEECH_LOCALES.get(lang_code, "en-US")
    rtl = lang_code in ("ur", "pa")
    safe_lang = json.dumps(speech_lang).replace("</", "<\\/")
    safe_reply = json.dumps(last_reply or "").replace("</", "<\\/")
    safe_auto = "true" if (auto_speak and bool(last_reply)) else "false"
    init_state = "processing" if is_processing else "idle"
    copy_json = json.dumps(c).replace("</", "<\\/")

    components.html(
        f"""
        <style>
          * {{ box-sizing: border-box; }}
          body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: transparent; }}
          .vf-stage {{
            border: 1px solid #D5E1D0;
            border-radius: 16px;
            background: #FFFFFF;
            padding: 18px 18px 14px;
            text-align: center;
            direction: {"rtl" if rtl else "ltr"};
          }}
          .vf-mic-wrap {{
            position: relative;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            width: 96px;
            height: 96px;
            margin: 4px auto 8px;
          }}
          .vf-ring {{
            position: absolute;
            inset: 0;
            border-radius: 999px;
            border: 2px solid #C8DAC0;
            transition: transform 0.3s ease, border-color 0.3s ease, opacity 0.3s ease;
          }}
          @keyframes vfBreath {{
            0%, 100% {{ transform: scale(1); opacity: 0.55; }}
            50% {{ transform: scale(1.1); opacity: 0.9; }}
          }}
          @keyframes vfPulse {{
            0% {{ transform: scale(1); opacity: 0.85; }}
            100% {{ transform: scale(1.32); opacity: 0; }}
          }}
          .vf-stage[data-state="idle"] .vf-ring {{
            animation: vfBreath 3.6s ease-in-out infinite;
          }}
          .vf-stage[data-state="listening"] .vf-ring {{
            border-color: #143E30;
            animation: vfPulse 1.4s ease-out infinite;
          }}
          .vf-stage[data-state="processing"] .vf-ring {{
            border-color: #B0894C;
            border-top-color: transparent;
            animation: vfSpin 1s linear infinite;
          }}
          .vf-stage[data-state="speaking"] .vf-ring {{
            border-color: #2D6A4F;
            animation: vfPulse 1.8s ease-out infinite;
          }}
          @keyframes vfSpin {{
            from {{ transform: rotate(0deg); }}
            to {{ transform: rotate(360deg); }}
          }}
          .vf-mic-btn {{
            position: relative;
            z-index: 2;
            width: 74px;
            height: 74px;
            border-radius: 999px;
            border: 0;
            background: #143E30;
            color: #FFFFFF;
            cursor: pointer;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 6px 18px rgba(20, 62, 48, 0.22);
            transition: transform 0.16s ease, background 0.16s ease;
          }}
          .vf-mic-btn:hover {{ background: #1F5140; transform: scale(1.03); }}
          .vf-stage[data-state="listening"] .vf-mic-btn {{ background: #9E2A2B; }}
          .vf-stage[data-state="speaking"] .vf-mic-btn {{ background: #245B43; }}
          .vf-status {{
            font-size: 15px;
            font-weight: 700;
            color: #143E30;
            margin: 2px 0 4px;
          }}
          .vf-hint {{
            font-size: 12px;
            color: #5A6B61;
            margin: 0 0 10px;
          }}
          .vf-error {{
            display: none;
            background: #FCECEC;
            color: #842029;
            border: 1px solid #F1C4C4;
            border-radius: 10px;
            padding: 8px 12px;
            font-size: 12px;
            margin: 8px auto;
            max-width: 520px;
          }}
          .vf-tx-box {{
            display: none;
            background: #FAF8F3;
            border: 1px solid #DCE4D8;
            border-radius: 10px;
            padding: 9px 12px;
            margin: 8px auto;
            max-width: 560px;
            text-align: {"right" if rtl else "left"};
          }}
          .vf-tx-text {{
            font-size: 13px;
            color: #1B2821;
            min-height: 18px;
            word-break: break-word;
          }}
          .vf-controls {{
            display: flex;
            flex-wrap: wrap;
            gap: 6px;
            justify-content: center;
            margin-top: 8px;
          }}
          .vf-ctrl-btn {{
            border-radius: 8px;
            border: 1px solid #C8DAC0;
            background: #F4F7F3;
            color: #143E30;
            font-size: 12px;
            font-weight: 600;
            padding: 5px 11px;
            cursor: pointer;
          }}
          .vf-ctrl-btn.stop {{
            background: #FCECEC;
            border-color: #EBC6C6;
            color: #9E2A2B;
          }}
          .vf-ctrl-btn:disabled {{ opacity: 0.45; cursor: not-allowed; }}
        </style>
        <div class="vf-stage" id="stage_{widget_id}" data-state="{init_state}">
          <div class="vf-mic-wrap">
            <div class="vf-ring"></div>
            <button class="vf-mic-btn" id="mic_{widget_id}" type="button" aria-label="{c['tap_to_speak']}">
              <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/>
                <path d="M19 10v2a7 7 0 0 1-14 0v-2"/>
                <line x1="12" x2="12" y1="19" y2="22"/>
              </svg>
            </button>
          </div>
          <div class="vf-status" id="st_{widget_id}">{c['processing'] if is_processing else c['tap_to_speak']}</div>
          <div class="vf-hint" id="hint_{widget_id}">{c['idle_hint']}</div>
          <div class="vf-error" id="err_{widget_id}"></div>
          <div class="vf-tx-box" id="txbox_{widget_id}">
            <div class="vf-tx-text" id="tx_{widget_id}"></div>
            <div style="margin-top:6px;">
              <button class="vf-ctrl-btn" id="copy_{widget_id}" type="button">📋 {c['copy_tx']}</button>
            </div>
          </div>
          <div class="vf-controls">
            <button class="vf-ctrl-btn" id="replay_{widget_id}" type="button">🔊 {c['listen']}</button>
            <button class="vf-ctrl-btn" id="pause_{widget_id}" type="button">⏸ {c['pause']}</button>
            <button class="vf-ctrl-btn" id="resume_{widget_id}" type="button">▶ {c['resume']}</button>
            <button class="vf-ctrl-btn stop" id="stop_{widget_id}" type="button">⏹ {c['stop']}</button>
          </div>
        </div>
        <script>
          const COPY = {copy_json};
          const LANG = {safe_lang};
          const LAST_REPLY = {safe_reply};
          const AUTO_SPEAK = {safe_auto};
          const stage = document.getElementById("stage_{widget_id}");
          const micBtn = document.getElementById("mic_{widget_id}");
          const stEl = document.getElementById("st_{widget_id}");
          const errEl = document.getElementById("err_{widget_id}");
          const txBox = document.getElementById("txbox_{widget_id}");
          const txEl = document.getElementById("tx_{widget_id}");
          const copyBtn = document.getElementById("copy_{widget_id}");
          const replayBtn = document.getElementById("replay_{widget_id}");
          const pauseBtn = document.getElementById("pause_{widget_id}");
          const resumeBtn = document.getElementById("resume_{widget_id}");
          const stopBtn = document.getElementById("stop_{widget_id}");

          const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
          const ttsOk = 'speechSynthesis' in window;
          let rec = null;
          let listening = false;
          let finalTranscript = "";

          function setState(state, label) {{
            if (stage) stage.setAttribute("data-state", state);
            if (stEl) stEl.textContent = label;
          }}
          function showError(msg) {{
            if (!errEl) return;
            if (!msg) {{ errEl.style.display = "none"; errEl.textContent = ""; return; }}
            errEl.style.display = "block";
            errEl.textContent = msg;
          }}
          function speakReply(text) {{
            if (!ttsOk || !text) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance(text);
            u.lang = LANG;
            u.rate = 0.96;
            u.onstart = () => setState("speaking", COPY.speaking);
            u.onpause = () => setState("idle", COPY.pause);
            u.onresume = () => setState("speaking", COPY.speaking);
            u.onend = () => setState("idle", COPY.tap_to_speak);
            u.onerror = () => setState("idle", COPY.tap_to_speak);
            window.speechSynthesis.speak(u);
          }}

          if (!SpeechRec) {{
            showError(COPY.unsupported_stt);
          }}

          if (!LAST_REPLY || !ttsOk) {{
            replayBtn.disabled = true;
            pauseBtn.disabled = true;
            resumeBtn.disabled = true;
            stopBtn.disabled = true;
          }}

          micBtn.onclick = () => {{
            if (ttsOk) window.speechSynthesis.cancel();
            if (!SpeechRec) {{
              showError(COPY.unsupported_stt);
              return;
            }}
            if (listening && rec) {{
              rec.stop();
              return;
            }}
            showError("");
            finalTranscript = "";
            try {{
              rec = new SpeechRec();
              rec.lang = LANG;
              rec.continuous = false;
              rec.interimResults = true;
              rec.onstart = () => {{
                listening = true;
                setState("listening", COPY.listening);
                if (txBox) txBox.style.display = "block";
                if (txEl) txEl.textContent = "";
              }};
              rec.onresult = (event) => {{
                let interim = "";
                for (let i = event.resultIndex; i < event.results.length; i++) {{
                  const chunk = event.results[i][0].transcript;
                  if (event.results[i].isFinal) finalTranscript += chunk + " ";
                  else interim += chunk;
                }}
                const display = (finalTranscript + interim).trim();
                if (txEl) txEl.textContent = display;
              }};
              rec.onerror = (event) => {{
                listening = false;
                setState("idle", COPY.tap_to_speak);
                if (event.error === "not-allowed" || event.error === "service-not-allowed") showError(COPY.denied_stt);
                else if (event.error === "audio-capture") showError(COPY.no_mic_stt);
                else if (event.error === "no-speech") showError(COPY.no_speech_stt);
                else showError("Speech recognition error: " + event.error);
              }};
              rec.onend = () => {{
                listening = false;
                if (finalTranscript.trim()) {{
                  setState("idle", COPY.tap_to_speak);
                }} else if (stage.getAttribute("data-state") === "listening") {{
                  setState("idle", COPY.tap_to_speak);
                }}
              }};
              rec.start();
            }} catch (e) {{
              listening = false;
              setState("idle", COPY.tap_to_speak);
              showError(COPY.denied_stt);
            }}
          }};

          copyBtn.onclick = async () => {{
            const txt = (txEl ? txEl.textContent : "").trim();
            if (!txt) return;
            try {{
              await navigator.clipboard.writeText(txt);
              copyBtn.textContent = "✓ " + COPY.copied_tx;
              setTimeout(() => {{ copyBtn.textContent = "📋 " + COPY.copy_tx; }}, 1400);
            }} catch (e) {{
              // Fallback silent if clipboard blocked inside iframe
            }}
          }};

          replayBtn.onclick = () => speakReply(LAST_REPLY);
          pauseBtn.onclick = () => {{ if (ttsOk) window.speechSynthesis.pause(); }};
          resumeBtn.onclick = () => {{ if (ttsOk) window.speechSynthesis.resume(); }};
          stopBtn.onclick = () => {{
            if (ttsOk) window.speechSynthesis.cancel();
            setState("idle", COPY.tap_to_speak);
          }};

          if (AUTO_SPEAK && LAST_REPLY) {{
            setTimeout(() => speakReply(LAST_REPLY), 220);
          }}
        </script>
        """,
        height=295,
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


def _submit_query(
    query: str,
    owner_id: str,
    profile: dict | None,
    lang_code: str,
    history_key: str,
    pending_key: str,
    auto_speak_key: str,
) -> None:
    reply, src, upd = _generate_evidence_reply(query, owner_id, profile, lang_code)
    st.session_state[history_key].append({"role": "user", "text": query.strip()})
    st.session_state[history_key].append({"role": "assistant", "text": reply, "source": src})
    st.session_state[auto_speak_key] = True
    if upd:
        st.session_state[pending_key] = upd


def render(language: str, *, owner_id: str, compact: bool = False) -> None:
    lang = canonical_language(language)
    profile = get_onboarding_profile(owner_id)
    scope = "c" if compact else "f"

    if not compact:
        st.markdown(
            """
            <div class="rh-page-banner">
              <div class="rh-banner-kicker">VOICE-FIRST AI AGRICULTURAL ASSISTANT · EVIDENCE-GROUNDED</div>
              <h2>Rehbar AI Voice Advisor</h2>
              <p>Speak naturally in English, Urdu, or Punjabi. Listens via microphone, responds clearly, and reads every answer aloud automatically.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    c_lang, c_auto = st.columns([1.4, 1], vertical_alignment="center")
    with c_lang:
        speech_lang_choice = st.radio(
            "Assistant language",
            ("en", "ur", "pa"),
            index=("en", "ur", "pa").index(lang) if lang in ("en", "ur", "pa") else 0,
            format_func=lambda c: {"en": "English", "ur": "اردو", "pa": "پنجابی"}[c],
            horizontal=True,
            key=f"ca_voice_lang_{scope}",
        )
    with c_auto:
        vcopy = _VOICE_COPY.get(speech_lang_choice, _VOICE_COPY["en"])
        auto_speak = st.toggle(
            vcopy["auto_speak"],
            value=True,
            key=f"ca_auto_speak_{scope}",
        )

    history_key = "ca_chat_history"
    if history_key not in st.session_state:
        st.session_state[history_key] = []
    pending_key = "ca_pending_profile_update"
    should_speak_key = f"ca_should_speak_{scope}"

    last_assistant_reply = next(
        (m["text"] for m in reversed(st.session_state[history_key]) if m["role"] == "assistant"),
        None,
    )
    should_auto_speak_now = bool(auto_speak and st.session_state.pop(should_speak_key, False) and last_assistant_reply)

    # 1. Central Voice-First Hub (full mode)
    if not compact:
        render_voice_first_stage(
            speech_lang_choice,
            widget_id=f"main_{scope}",
            last_reply=last_assistant_reply,
            auto_speak=should_auto_speak_now,
        )

    # 2. Native Streamlit Microphone Capture -> Local Whisper ASR -> Auto-Reply
    asr_ready = False
    asr_provider = None
    voice_lang = resolve_voice_language(speech_lang_choice)
    if getattr(config, "VOICE_ENABLED", True):
        try:
            asr_provider = get_default_asr_provider(voice_lang)
            asr_ready = bool(asr_provider.is_available(voice_lang))
        except Exception:
            asr_ready = False

        with st.container(border=True):
            st.caption(f"🎙️ {vcopy['rec_label']}")
            digest_key = f"ca_mic_digest_{scope}"
            attempt_key = f"ca_mic_attempt_{scope}"
            attempt = int(st.session_state.get(attempt_key, 0))
            audio = st.audio_input(
                vcopy["rec_label"],
                key=f"ca_audio_input_{scope}_{attempt}",
                label_visibility="collapsed",
            )
            if asr_ready:
                st.caption(f"● {vcopy['asr_ready']}")
            else:
                st.caption(f"○ {vcopy['asr_missing']}")

            raw_audio = _read_audio_bytes(audio)
            if raw_audio:
                digest = compute_audio_digest(raw_audio)
                if digest != st.session_state.get(digest_key):
                    val_res = validate_wav_audio(raw_audio)
                    if not val_res.is_valid:
                        st.error(f"Audio could not be processed ({val_res.error_code or 'invalid_audio'}). Please record again.")
                    elif not asr_ready or asr_provider is None:
                        st.warning(vcopy["asr_missing"])
                        st.session_state[digest_key] = digest
                    else:
                        with st.spinner(vcopy["processing"]):
                            tr = transcribe_audio(raw_audio, voice_lang, provider=asr_provider)
                        st.session_state[digest_key] = digest
                        st.session_state[attempt_key] = attempt + 1
                        if tr.text and tr.text.strip():
                            _submit_query(
                                tr.text.strip(),
                                owner_id,
                                profile,
                                speech_lang_choice,
                                history_key,
                                pending_key,
                                should_speak_key,
                            )
                            st.rerun()
                        else:
                            st.warning(vcopy["no_speech_stt"])

    # 3. Pending profile update confirmation gate
    if st.session_state.get(pending_key):
        pending = st.session_state[pending_key]
        with st.container(border=True):
            st.warning(f"⚠️ **Confirm Profile Update:** Rehbar AI wants to update: `{pending}`")
            b1, b2 = st.columns(2)
            if b1.button("✅ Confirm & Save Update", key=f"ca_confirm_upd_{scope}", type="primary", use_container_width=True):
                save_onboarding_draft(owner_id, pending, onboarding_status=(profile or {}).get("onboarding_status", "in_progress"))
                log_profile_update_audit(owner_id, source="ai_assistant_confirmed", changed_fields=pending, confirmed_by_user=True)
                st.session_state.pop(pending_key, None)
                st.success("Profile updated and audited with your permission.")
                st.rerun()
            if b2.button("Cancel", key=f"ca_cancel_upd_{scope}", use_container_width=True):
                st.session_state.pop(pending_key, None)
                st.rerun()

    # 4. Conversation history with spoken reply controls
    recent = st.session_state[history_key][-10:]
    for idx, msg in enumerate(recent):
        if msg["role"] == "user":
            st.markdown(f'<div class="rh-assistant-bubble-user">{escape(msg["text"])}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="rh-assistant-bubble-ai">{escape(msg["text"]).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
            if msg.get("source"):
                st.markdown(f'<div class="rh-source-note">{escape(msg["source"])}</div>', unsafe_allow_html=True)
            is_latest = idx == len(recent) - 1
            render_speech_player(
                msg["text"],
                speech_lang_choice,
                f"{scope}_{idx}",
                auto_play=(compact and is_latest and should_auto_speak_now),
            )

    # 5. Quick prompts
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
                _submit_query(txt, owner_id, profile, speech_lang_choice, history_key, pending_key, should_speak_key)
                st.rerun()

    # 6. Smaller optional text fallback
    with st.form(f"ca_form_{scope}", clear_on_submit=True):
        tc1, tc2 = st.columns([4, 1], vertical_alignment="bottom")
        user_q = tc1.text_input(
            vcopy["text_fallback"],
            placeholder="Type a question if you prefer not to speak...",
            label_visibility="visible",
        )
        submitted = tc2.form_submit_button("Ask", type="secondary", use_container_width=True)
    if submitted and user_q.strip():
        _submit_query(user_q, owner_id, profile, speech_lang_choice, history_key, pending_key, should_speak_key)
        st.rerun()

    # 7. Quick action: Create Extension Worker Support Request right from assistant
    if not compact:
        with st.expander("Need field help? Create an Extension Worker Support Request"):
            with st.form("ca_ext_sr_form", clear_on_submit=True):
                cat = st.selectbox("Category", ["Pest / Disease", "Soil Health", "Irrigation / Water", "Fertilizer / Seed", "Financial / Scheme"])
                subj = st.text_input("Short subject")
                desc = st.text_area("Describe the field issue")
                if st.form_submit_button("Send to Extension Team", type="primary"):
                    if subj.strip() and desc.strip():
                        create_support_request(
                            owner_id=owner_id,
                            district_id=(profile or {}).get("district_id") or "sheikhupura",
                            tehsil=(profile or {}).get("tehsil"),
                            category=cat,
                            subject=subj,
                            description=desc,
                        )
                        st.success("Support request sent to your district extension queue.")
                    else:
                        st.warning("Please enter both subject and description.")
