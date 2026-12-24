from models.assistant_evidence import build_evidence
from services.farm_report import ReportError, _build_html, _font_data_uri, _section_data, build_farm_report
from ui.translations import TRANSLATIONS
from tests.test_assistant_evidence import fixture


def make_contract():
    return build_evidence(**fixture())


def test_pdf_report_is_a_valid_read_only_artifact_and_keeps_units_and_sources():
    contract=make_contract()
    pdf=build_farm_report(contract,"en")
    assert pdf.startswith(b"%PDF-")
    sections=dict(_section_data(contract,"en"))
    assert any("Historical precipitation mean (mm): 1.23" in line for line in sections["Climate"])
    assert any("Sources: NASA-POWER" in line for line in sections["Climate"])
    assert any("Dataset checksum" in line and "c0c0" in line for line in sections["Climate"])
    assert any("PKR" in line for line in sections["Economic analysis"])


def test_report_preserves_m05_abstention_without_manufacturing_a_leader():
    sections=dict(_section_data(make_contract(),"en"))
    rotation=" ".join(sections["Crop rotation comparison"])
    assert "M05 abstained from ranking candidates." in rotation
    assert "Conditional leader:" not in rotation


def test_report_projection_excludes_private_farm_values_and_internal_fingerprints():
    contract=make_contract()
    sections=dict(_section_data(contract,"en"))
    projected=" ".join(" ".join(lines) for lines in sections.values())
    for private in ("Ayesha Khan","farm-secret-1","31.4","73.1","farm_fingerprint","dependency_fingerprint","rot-current","econ-current"):
        assert private not in projected


def test_report_includes_warnings_and_limitations_as_evidence():
    sections=dict(_section_data(make_contract(),"en"))
    assert any("SYNTHETIC_INPUTS_PRESENT" in line for line in sections["Economic analysis"])
    assert any("regional" in line for line in sections["Climate"])


def test_report_generates_english_urdu_and_shahmukhi_punjabi_pdfs():
    contract=make_contract()
    for language in ("en","ur","pa"):
        pdf=build_farm_report(contract,language)
        assert pdf.startswith(b"%PDF-")
        assert _section_data(contract,language)


def test_pdf_body_labels_are_localized_in_all_supported_languages():
    contract=make_contract()
    expected={
        "en":("Farm acreage", "Previous crop", "Historical precipitation mean (mm)", "Calculation classification"),
        "ur":("فارم کا رقبہ", "پچھلی فصل", "تاریخی اوسط بارش (ملی میٹر)", "حساب کی درجہ بندی"),
        "pa":("کھیت دا رقبہ", "پچھلی فصل", "پچھلی اوسط بارش (ملی میٹر)", "حساب دی درجہ بندی"),
    }
    english_body_labels=("District:", "Farm acreage:", "Previous crop:", "Historical precipitation mean", "Calculation classification:")
    for language, phrases in expected.items():
        sections=dict(_section_data(contract,language))
        body=" ".join(line for rows in sections.values() for line in rows)
        for phrase in phrases:
            assert phrase in body
        if language != "en":
            assert not any(label in body for label in english_body_labels)
        labels=TRANSLATIONS[{"en":"English","ur":"اردو","pa":"پنجابی"}[language]]
        for key in ("report_district", "report_provenance", "report_sources", "report_warnings", "report_limitations"):
            assert labels["report_"+key.removeprefix("report_")]


def test_rtl_pdf_embeds_bundled_font_and_reports_missing_font_safely(monkeypatch):
    from pathlib import Path
    import pytest
    import services.farm_report as report
    assert _font_data_uri().startswith("data:font/ttf;base64,")
    assert b"SIL OPEN FONT LICENSE Version 1.1" in Path("assets/fonts/OFL.txt").read_bytes()
    monkeypatch.setattr(report, "_FONT_PATH", Path("missing-noto-font.ttf"))
    with pytest.raises(ReportError, match="font is missing"):
        _build_html(make_contract(),"ur")


def test_rtl_html_uses_shaped_font_direction_isolation_and_safe_layout():
    from playwright.sync_api import sync_playwright
    html=_build_html(make_contract(),"pa",prepared="2026-12-18T00:00:00+00:00")
    assert "dir='rtl'" in html and "unicode-bidi:isolate" in html and "KisanNastaliq" in html
    assert "\ufffd" not in html
    def inspect_render():
        with sync_playwright() as playwright:
            browser=playwright.chromium.launch()
            page=browser.new_page(viewport={"width":900,"height":1000})
            page.set_content(html,wait_until="load")
            page.evaluate("document.fonts.ready")
            result=page.evaluate("""() => {
          const fontReady=document.fonts.check('14px KisanNastaliq');
          const canvas=document.createElement('canvas'), ctx=canvas.getContext('2d');
          ctx.font='18px KisanNastaliq';
          const joined=ctx.measureText('لا').width;
          const separate=ctx.measureText('ل').width+ctx.measureText('ا').width;
          const body=document.body, bounds=[...document.querySelectorAll('h1,h2,td,th,p')].map(e=>{
            const r=e.getBoundingClientRect(); return r.left>=0 && r.right<=innerWidth && e.scrollWidth<=e.clientWidth+1;
          });
          return {fontReady,joined,separate,dir:document.documentElement.dir,allWithinBounds:bounds.every(Boolean),count:bounds.length};
            }""")
            browser.close()
            return result
    # The full suite may already have Playwright's event loop on this thread.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        result=pool.submit(inspect_render).result()
    assert result["fontReady"] is True
    assert result["dir"]=="rtl"
    assert result["joined"]>0 and result["joined"]<result["separate"]
    assert result["allWithinBounds"] and result["count"]>10


def test_prepared_download_is_removed_when_evidence_changes(monkeypatch):
    from types import SimpleNamespace
    import views.report as report

    state={"farm_report_pdf":b"%PDF-old", "farm_report_language":"en",
           "farm_report_dependencies":{"farm":"old"}}
    downloads=[]
    fake=SimpleNamespace(session_state=state, markdown=lambda *a,**k:None,
        title=lambda *a,**k:None, write=lambda *a,**k:None, caption=lambda *a,**k:None,
        button=lambda *a,**k:False, success=lambda *a,**k:None,
        download_button=lambda *a,**k:downloads.append(k))
    monkeypatch.setattr(report,"st",fake)
    monkeypatch.setattr(report,"build_current_evidence",lambda state, **_kwargs:SimpleNamespace(dependency_fingerprints={"farm":"new"}))
    report.render("en")
    assert "farm_report_pdf" not in state and not downloads


def test_prepared_download_is_removed_when_current_evidence_unavailable(monkeypatch):
    from types import SimpleNamespace
    import views.report as report

    state={"farm_report_pdf":b"%PDF-old", "farm_report_dependencies":{"farm":"old"}}
    fake=SimpleNamespace(session_state=state, markdown=lambda *a,**k:None,
        title=lambda *a,**k:None, write=lambda *a,**k:None, caption=lambda *a,**k:None,
        button=lambda *a,**k:False)
    monkeypatch.setattr(report,"st",fake)
    def unavailable(state, **_kwargs):
        raise report.AssistantReadinessError("stale")
    monkeypatch.setattr(report,"build_current_evidence",unavailable)
    report.render("en")
    assert "farm_report_pdf" not in state


def test_localized_descriptions_preserve_evidence_codes_and_values():
    for language, mode, sensitivity in (("ur", "پہلے شواہد", "ایک وقت میں ایک عامل"),
                                        ("pa", "پہلاں ثبوت", "اک واری اک عامل")):
        rows=" ".join(line for _, section in _section_data(make_contract(),language) for line in section)
        assert mode in rows and sensitivity in rows
        assert "SYNTHETIC_INPUTS_PRESENT" in rows and "123.450" in rows
        assert "one_factor_at_a_time" not in rows
        assert "catalog identity" not in rows


def test_report_rejects_unvalidated_contract_and_language():
    import pytest
    with pytest.raises(ReportError): build_farm_report({},"en")
    with pytest.raises(ReportError): build_farm_report(make_contract(),"fr")
