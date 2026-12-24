"""M07-B farmer interface for grounded, local-only explanations."""
from __future__ import annotations

from hashlib import sha256
import streamlit as st

import config
from services.assistant import check_ollama
from services.assistant_context import (AssistantReadinessError, build_current_evidence,
    private_values_for_profile)
from services.assistant_workflow import Explanation, deterministic_facts, explain
from services.auth import check_and_record_rate_limit
from storage.conversation_repository import ConversationRepository
from storage.farm_repository import get_active_farm_context
from ui.assistant_translations import at
from ui.translations import canonical_language, is_rtl


def _signature(contract, language: str, question: str) -> tuple[tuple[str, str], ...]:
    dependencies=tuple(sorted((str(key), str(value)) for key, value in contract.dependency_fingerprints.items()))
    return (*dependencies,("language",language),("question_sha256",sha256(question.encode("utf-8")).hexdigest()))


def _render_explanation(result: Explanation, language: str) -> None:
    label = "generated" if result.kind == "generated" else "fallback"
    st.markdown(f"**{at(language, label)}**")
    if result.reason:
        message=at(language,"fallback_"+result.reason)
        if message!="fallback_"+result.reason: st.caption(message)
    # Streamlit escapes Markdown HTML by default; do not enable unsafe HTML.
    st.markdown(result.text)
    if result.kind == "generated" and result.serialized_evidence:
        label={"en":"Authoritative evidence values", "ur":"مستند شواہد کی قدریں",
               "pa":"مستند ثبوت دیاں قدراں"}.get(canonical_language(language), "Authoritative evidence values")
        facts=deterministic_facts(result.serialized_evidence, canonical_language(language))
        if facts:
            st.markdown(f"**{label}**")
            st.write(facts)
    if result.evidence_refs:
        # Source identifiers are untrusted catalog data; display as literal text.
        st.text(f"{at(language, 'refs')}: {', '.join(result.evidence_refs)}")
    if result.serialized_evidence:
        import json
        try:
            payload=json.loads(result.serialized_evidence)
            limitations=[]
            for item in payload.get("evidence",[]):
                limitations.extend(item.get("limitations",[]))
                limitations.extend(item.get("data",{}).get("limitations",[]))
            limitations=list(dict.fromkeys(x for x in limitations if isinstance(x,str)))
            if limitations:
                with st.expander(at(language,"limits")):
                    for limitation in limitations: st.write(f"• {limitation}")
        except (ValueError, TypeError):
            pass


def render(language: str, *, owner_id: str | None = None) -> None:
    lang=canonical_language(language)
    if is_rtl(language):
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;}</style>',unsafe_allow_html=True)
    st.title(at(language,"title")); st.write(at(language,"intro")); st.caption(at(language,"lang"))
    try:
        farm=get_active_farm_context(owner_id=owner_id)
    except Exception:
        farm=None
    if farm is None:
        st.info(at(language,"status_no_farm"))
        st.caption(at(language,"not_saved"))
        return
    st.info(f"{at(language,'farm')}: {farm.farm_name} · {farm.district_id} · {farm.acreage} acres")
    status=check_ollama(model=config.OLLAMA_MODEL)
    if status.available and status.model_available:
        st.success(at(language,"model_ready"))
    else:
        st.warning(at(language,"model_missing"))
        st.info({
            "en": "Cloud preview mode — local Ollama LLM runs on-device. Deterministic evidence answers remain available below.",
            "ur": "کلاؤڈ پری ویو موڈ — لوکل Ollama ماڈل ڈیوائس پر چلتا ہے۔ مستند شواہد پر مبنی جوابات نیچے دستیاب ہیں۔",
            "pa": "کلاؤڈ پری ویو موڈ — لوکل Ollama ماڈل ڈیوائس تے چلدا اے۔ پکے ثبوتاں دے جواب تھلے موجود نیں۔",
        }.get(lang, "Cloud preview mode — local Ollama LLM runs on-device. Deterministic evidence answers remain available below."))

    contract=None; readiness_error=None
    try:
        contract=build_current_evidence(st.session_state, owner_id=owner_id)
        st.success(at(language,"evidence_ready"))
        rotation=next((item.data for item in contract.evidence if item.domain=="rotation"),{})
        economics=next((item.data for item in contract.evidence if item.domain=="economics"),{})
        scenarios=economics.get("scenarios",{})
        st.caption(f"{at(language,'context')}: {at(language,'scenario')}: "
            f"{rotation.get('ranking_status','—')} / {scenarios.get('evaluated_count','—')} of {scenarios.get('scenario_count','—')}")
    except AssistantReadinessError as exc:
        readiness_error = str(exc).split(":", 1)[0]
        step_hints = {
            "en": {
                "no_active_farm": "Missing active farm — open Farm Profile and create or select a farm.",
                "climate_unavailable": "Climate snapshot unavailable — open Climate Intelligence and load historical data.",
                "current_rotation_required": "Crop rotation not run yet — open Crop Rotation and click Compare crops.",
                "stale_rotation": "Crop rotation is stale — open Crop Rotation and click Compare crops again.",
                "current_farm_economics_required": "Farm economics not run yet for this farm — open Farm Economics (do not use synthetic demo mode) and click Calculate economics.",
                "stale_economics": "Farm economics is stale — open Farm Economics and click Calculate economics again.",
                "catalog_evidence_unavailable": "Crop catalog evidence unavailable for the selected crop.",
            },
            "ur": {
                "no_active_farm": "فعال فارم موجود نہیں — فارم پروفائل کھولیں۔",
                "climate_unavailable": "موسمیاتی ڈیٹا دستیاب نہیں — موسمیاتی معلومات میں جا کر تاریخی ڈیٹا لوڈ کریں۔",
                "current_rotation_required": "فصلوں کی گردش کا موازنہ ابھی نہیں کیا گیا — فصلوں کی گردش صفحے پر موازنہ چلائیں۔",
                "stale_rotation": "فصلوں کی گردش کا نتیجہ پرانا ہے — دوبارہ موازنہ چلائیں۔",
                "current_farm_economics_required": "اس فارم کی معاشی حساب ابھی نہیں ہوئی — فارم معاشیات صفحے پر حساب لگائیں۔",
                "stale_economics": "معاشی حساب پرانا ہے — دوبارہ حساب لگائیں۔",
                "catalog_evidence_unavailable": "منتخب فصل کے لیے کیٹلاگ شواہد دستیاب نہیں۔",
            },
            "pa": {
                "no_active_farm": "فعال کھیت موجود نہیں — کھیت پروفائل کھولو۔",
                "climate_unavailable": "موسمی ڈیٹا دستیاب نہیں — موسمیاتی معلومات وچ جا کے پچھلا ڈیٹا لوڈ کرو۔",
                "current_rotation_required": "فصل دی واری دا موازنہ حالے نئیں ہویا — فصل دی واری صفحے تے موازنہ چلاؤ۔",
                "stale_rotation": "فصل دی واری دا نتیجہ پرانا اے — دوبارہ موازنہ چلاؤ۔",
                "current_farm_economics_required": "اس کھیت دا معاشی حساب حالے نئیں ہویا — فارم معاشیات صفحے تے حساب لاؤ۔",
                "stale_economics": "معاشی حساب پرانا اے — دوبارہ حساب لاؤ۔",
                "catalog_evidence_unavailable": "چنی فصل لئی کیٹلاگ ثبوت دستیاب نہیں۔",
            },
        }
        hint = step_hints.get(lang, step_hints["en"]).get(readiness_error)
        st.warning(f"{at(language, 'evidence_missing')}" + (f"\n\n**Next step:** {hint}" if hint else ""))

    previous=st.session_state.get("assistant_explanation")
    previous_signature=st.session_state.get("assistant_explanation_signature")
    if previous is not None and (contract is None or previous_signature != _signature(contract,lang,st.session_state.get("assistant_question",""))):
        st.session_state.pop("assistant_explanation",None)
        st.session_state.pop("assistant_explanation_signature",None)
        previous=None

    st.subheader(at(language,"suggest"))
    suggestions=(("climate","q_climate"),("rotation","q_rotation"),("economics","q_economics"),("soil","q_soil"))
    cols=st.columns(2)
    for index,(key,label) in enumerate(suggestions):
        if cols[index%2].button(at(language,label),key=f"assistant_suggest_{key}"):
            st.session_state["assistant_question"]=at(language,label)
    from ui.voice_input import apply_pending_voice_fills, render_question_mic
    apply_pending_voice_fills()
    q_l, q_r = st.columns([9, 1])
    question=q_l.text_area(at(language,"question"),max_chars=500,key="assistant_question",height=100)
    render_question_mic("assistant_question", language, help_text="Speak your question in Urdu or Punjabi", container=q_r)
    action_cols = st.columns([2, 1])
    run=action_cols[0].button(at(language,"ask"),type="primary",key="assistant_generate",disabled=bool(st.session_state.get("assistant_busy")))
    conv_repo = ConversationRepository(owner_id=owner_id) if owner_id else None
    reset_label = {"en": "Reset conversation", "ur": "گفتگو صاف کریں", "pa": "گل بات صاف کرو"}.get(lang, "Reset conversation")
    if conv_repo is not None and action_cols[1].button(reset_label, key="assistant_reset_conversation"):
        conv_repo.clear(farm_id=farm.id)
        st.session_state.pop("assistant_explanation", None)
        st.session_state.pop("assistant_explanation_signature", None)
        st.rerun()
    st.caption(at(language,"not_saved"))
    if run:
        if contract is None:
            st.error(at(language,"error_context"))
        else:
            if owner_id:
                allowed, retry_after = check_and_record_rate_limit(owner_id, "assistant")
                if not allowed:
                    msg = {
                        "en": f"Too many assistant requests. Please wait {retry_after} seconds and try again.",
                        "ur": f"درخواستوں کی حد پوری ہو گئی ہے۔ براہ کرم {retry_after} سیکنڈ بعد دوبارہ کوشش کریں۔",
                        "pa": f"درخواستاں دی حد پوری ہو گئی اے۔ {retry_after} سیکنڈ بعد فیر کوشش کرو۔",
                    }.get(lang, f"Please wait {retry_after} seconds.")
                    st.warning(msg)
                    return
            # Rebuild immediately before inference rather than trusting a prior
            # render or Streamlit state fingerprint.
            try:
                current=build_current_evidence(st.session_state, owner_id=owner_id)
            except AssistantReadinessError:
                st.error(at(language,"error_context")); return
            if _signature(current,lang,question)!=_signature(contract,lang,question):
                contract=current
            st.session_state["assistant_busy"]=True
            try:
                with st.spinner(at(language,"busy")):
                    result=explain(current,question,lang,private_values=private_values_for_profile(farm),
                        model_available=bool(status.available and status.model_available))
                st.session_state["assistant_explanation"]=result
                st.session_state["assistant_explanation_signature"]=_signature(current,lang,question)
                if conv_repo is not None and result.reason != "privacy_or_question_rejected":
                    conv_repo.append_turn(role="user", content=question, language=lang, farm_id=farm.id)
                    conv_repo.append_turn(role="assistant", content=result.text, language=lang,
                        farm_id=farm.id, kind=result.kind, reason=result.reason)
            finally:
                st.session_state["assistant_busy"]=False
            if result.reason=="privacy_or_question_rejected":
                st.error(at(language,"error_privacy"))
            _render_explanation(result,language)
    elif previous is not None:
        _render_explanation(previous,language)

    if conv_repo is not None:
        history = conv_repo.list_turns(farm_id=farm.id, limit=10)
        if history:
            hist_title = {"en": "Recent conversation (private to your account)",
                          "ur": "حالیہ گفتگو (صرف آپ کے اکاؤنٹ کے لیے)",
                          "pa": "پچھلی گل بات (صرف تہاڈے اکاؤنٹ لئی)"}.get(lang, "Recent conversation")
            with st.expander(hist_title, expanded=False):
                for turn in history:
                    prefix = "You" if turn.role == "user" else f"Assistant ({turn.kind or 'info'})"
                    st.markdown(f"**{prefix}:**")
                    st.write(turn.content)
