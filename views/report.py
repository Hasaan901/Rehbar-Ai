"""Optional on-demand PDF export for validated local farm evidence."""
from __future__ import annotations

import streamlit as st

from services.assistant_context import AssistantReadinessError, build_current_evidence
from services.farm_report import ReportError, build_farm_report
from ui.translations import canonical_language, is_rtl


_UI = {
 "en": {"title":"Farm evidence report","intro":"Download a read-only PDF of current, validated farm evidence.","build":"Prepare PDF report","ready":"The report is ready to download.","missing":"A current farm profile and validated results are required before a report can be prepared.","error":"The report could not be prepared from current evidence.","button":"Download PDF","privacy":"The report excludes farm names, exact coordinates, internal identifiers and dependency fingerprints. It retains source references, warnings and limitations."},
 "ur": {"title":"فارم شواہد کی رپورٹ","intro":"موجودہ تصدیق شدہ فارم شواہد کی صرف مطالعے والی PDF حاصل کریں۔","build":"PDF رپورٹ تیار کریں","ready":"رپورٹ ڈاؤن لوڈ کے لیے تیار ہے۔","missing":"رپورٹ سے پہلے موجودہ فارم پروفائل اور تصدیق شدہ نتائج درکار ہیں۔","error":"موجودہ شواہد سے رپورٹ تیار نہیں ہو سکی۔","button":"PDF ڈاؤن لوڈ کریں","privacy":"رپورٹ میں فارم کا نام، عین نقاط، اندرونی شناختیں اور انحصاری فنگرپرنٹس شامل نہیں۔ ماخذ، تنبیہات اور حدود برقرار رہتی ہیں۔"},
 "pa": {"title":"فارم ثبوت رپورٹ","intro":"موجودہ تصدیق شدہ فارم ثبوت دی صرف مطالعے والی PDF لو۔","build":"PDF رپورٹ تیار کرو","ready":"رپورٹ ڈاؤن لوڈ لئی تیار اے۔","missing":"رپورٹ توں پہلاں موجودہ فارم پروفائل تے تصدیق شدہ نتیجے چاہیدے نیں۔","error":"موجودہ ثبوت توں رپورٹ تیار نئیں ہو سکی۔","button":"PDF ڈاؤن لوڈ کرو","privacy":"رپورٹ وچ فارم دا ناں، عین نقاط، اندرونی شناختاں تے انحصاری فنگرپرنٹس شامل نئیں۔ ماخذ، خبرداریاں تے حدّاں برقرار رہندیاں نیں۔"},
}


def render(language: str, *, owner_id: str | None = None) -> None:
    lang=canonical_language(language)
    labels=_UI[lang]
    if is_rtl(language):
        st.markdown('<style>[data-testid="stMain"]{direction:rtl;text-align:right;}</style>',unsafe_allow_html=True)
    st.title(labels["title"])
    st.write(labels["intro"])
    st.caption(labels["privacy"])
    # Revalidate on every rerun before offering a previously prepared download.
    # The fingerprints stay local and never appear in the exported document.
    if st.session_state.get("farm_report_pdf"):
        try:
            current = build_current_evidence(st.session_state, owner_id=owner_id)
            if (dict(current.dependency_fingerprints) != st.session_state.get("farm_report_dependencies")
                    or st.session_state.get("farm_report_owner_id") != owner_id):
                raise AssistantReadinessError("report_dependencies_changed")
        except AssistantReadinessError:
            st.session_state.pop("farm_report_pdf", None)
            st.session_state.pop("farm_report_dependencies", None)
            st.session_state.pop("farm_report_owner_id", None)
    if st.button(labels["build"],type="primary",key="farm_report_prepare"):
        try:
            # Rebuild authoritative dependencies on the export action. Session
            # fingerprints alone do not establish that retained results are current.
            contract=build_current_evidence(st.session_state, owner_id=owner_id)
            pdf=build_farm_report(contract,lang)
        except AssistantReadinessError:
            st.session_state.pop("farm_report_pdf",None)
            st.session_state.pop("farm_report_owner_id",None)
            st.error(labels["missing"])
            return
        except ReportError as exc:
            st.session_state.pop("farm_report_pdf",None)
            st.session_state.pop("farm_report_owner_id",None)
            st.error(f"{labels['error']} {exc}")
            return
        st.session_state["farm_report_pdf"]=pdf
        st.session_state["farm_report_owner_id"]=owner_id
        st.session_state["farm_report_language"]=lang
        st.session_state["farm_report_dependencies"]=dict(contract.dependency_fingerprints)
    pdf=st.session_state.get("farm_report_pdf")
    if pdf and st.session_state.get("farm_report_language")==lang:
        st.success(labels["ready"])
        st.download_button(labels["button"],data=pdf,file_name="rehbar_ai_farm_evidence_report.pdf",
            mime="application/pdf",key="farm_report_download")


__all__=["render"]
