"""Privacy-reduced multilingual PDF report built from validated evidence."""
from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

from models.assistant_evidence import AssistantEvidence
from ui.translations import TRANSLATIONS, canonical_language, crop_label, district_label, t
from ui.economic_translations import ECONOMIC_TEXT


class ReportError(ValueError):
    """The report cannot be rendered safely from the supplied evidence."""


_LANGUAGE_NAMES = {"en": "English", "ur": "اردو", "pa": "پنجابی"}
_FONT_PATH = Path(__file__).resolve().parents[1] / "assets" / "fonts" / "NotoNastaliqUrdu[wght].ttf"


def _labels(language: str) -> Mapping[str, str]:
    return TRANSLATIONS[_LANGUAGE_NAMES[canonical_language(language)]]


def _canonical_or_report_error(language: str) -> str:
    try:
        return canonical_language(language)
    except (KeyError, ValueError) as exc:
        raise ReportError("Unsupported report language") from exc


def _label(labels: Mapping[str, str], key: str) -> str:
    return labels.get("report_" + key, labels["report_value"])


def _language_name(labels: Mapping[str, str]) -> str:
    return next(name for name in ("English", "اردو", "پنجابی") if TRANSLATIONS[name] is labels)


def _display_text(value: str, labels: Mapping[str, str]) -> str:
    """Translate known display values and retain source identifiers verbatim."""
    if _language_name(labels) == "English":
        return value
    translated = labels.get("report_value_" + value)
    if translated:
        return translated
    economic = ECONOMIC_TEXT[_language_name(labels)].get(value)
    if economic:
        return f"{economic} ({value})"
    rotation_keys = {
        "UNSUPPORTED_AGRONOMIC_COMPUTATION": "rotation_status_evidence",
        "CLIMATE_DATA_UNAVAILABLE": "rotation_climate_required",
        "CLIMATE_LOCATION_MISMATCH": "rotation_reason_climate_location",
        "CLIMATE_DATA_INSUFFICIENT": "rotation_reason_climate_insufficient",
        "CLIMATE_REPORTING_WINDOW_MISMATCH": "rotation_reason_climate_window",
        "CLIMATE_DATASET_INVALID": "rotation_reason_climate_identity",
        "INCONSISTENT_FACTOR_PROVENANCE": "rotation_reason_provenance",
    }
    if value in rotation_keys:
        return f"{labels[rotation_keys[value]]} ({value})"
    return value


def _value(value: Any, labels: Mapping[str, str]) -> str:
    if value is None:
        return labels["report_unavailable"]
    if isinstance(value, bool):
        return labels["report_yes"] if value else labels["report_no"]
    if isinstance(value, Mapping):
        parts = []
        for key, child in value.items():
            key_text = str(key)
            localized = labels.get("report_key_" + key_text)
            # Preserve unknown schema identifiers so distinct values remain identifiable.
            shown_key = localized if localized else f"{labels['report_value']} ({key_text})"
            if key_text == "classification" and isinstance(child, str):
                rendered = labels.get("report_class_" + child, child)
            elif key_text in {"ranking_status", "status"} and isinstance(child, str):
                rendered = labels.get("report_ranking_" + child, labels.get("report_class_" + child, _display_text(child, labels)))
            elif key_text == "support" and isinstance(child, str):
                rendered = labels.get("report_support_" + child.replace(" ", "_"), child)
            else:
                rendered = _value(child, labels)
            parts.append(f"{shown_key}: {rendered}")
        return "; ".join(parts)
    if isinstance(value, (list, tuple)):
        return ", ".join(_value(child, labels) for child in value) or labels["report_unavailable"]
    text = " ".join(str(value).split())
    return _display_text(text, labels)


def _classification(value: Any, labels: Mapping[str, str]) -> str:
    if value is None:
        return labels["report_unavailable"]
    return labels.get("report_class_" + str(value), _value(value, labels))


def _crop(value: Any, language: str, labels: Mapping[str, str]) -> str:
    if not isinstance(value, str) or not value:
        return labels["report_unavailable"]
    try:
        localized = crop_label(value, language)
    except (KeyError, ValueError):
        localized = value
    return f"{localized} ({value})" if localized != value else value


def _season(value: Any, language: str, labels: Mapping[str, str]) -> str:
    if not isinstance(value, str):
        return _value(value, labels)
    keys = {"rabi": "season_rabi", "kharif": "season_kharif"}
    try:
        return t(language, keys[value.lower()])
    except (KeyError, ValueError):
        return value


def _section_data(contract: AssistantEvidence, language: str = "en"):
    """Produce localized, privacy-reduced display rows without changing values."""
    lang = canonical_language(language)
    labels = _labels(lang)
    items = {item.domain: item for item in contract.evidence}
    sections: list[tuple[str, list[str]]] = []

    def field(key: str, value: Any, suffix: str = "") -> str:
        rendered = _value(value, labels)
        return f"{_label(labels, key)}: {rendered}{suffix}"

    def section(domain: str, lines: list[str]) -> None:
        item = items.get(domain)
        if item is None:
            return
        rows = list(lines)
        if item.provenance:
            rows.append(field("provenance", item.provenance))
        if item.source_ids:
            rows.append(field("sources", item.source_ids))
        for attribute, label in (("warnings", "warnings"), ("limitations", "limitations"), ("uncertainty", "uncertainty")):
            values = getattr(item, attribute)
            if values:
                rows.append(field(label, values))
        heading_key = {"farm_profile": "farm", "knowledge_base": "knowledge", "climate": "climate",
                       "rotation": "rotation", "economics": "economics"}[domain]
        sections.append((labels["report_" + heading_key], rows))

    farm = items.get("farm_profile")
    if farm:
        data = farm.data
        district = district_label(data.get("district_id", ""), lang)
        previous = _crop(data.get("previous_crop"), lang, labels)
        season = _season(data.get("next_season"), lang, labels)
        irrigation = t(lang, "irrigation_" + str(data.get("irrigation_access")))
        soil = t(lang, "soil_" + str(data.get("soil_texture")))
        lines = [field("district", district), field("acreage", data.get("acreage"), " " + labels["report_acres"]),
                 field("previous_crop", previous), field("next_season", season), field("irrigation", irrigation),
                 field("soil", soil)]
        if data.get("seasonal_budget_pkr") is not None:
            lines.append(field("budget", data["seasonal_budget_pkr"], " " + labels["report_pkr"]))
        if data.get("soil_ph") is not None:
            lines.append(field("soil_ph", data["soil_ph"]))
        section("farm_profile", lines)

    knowledge = items.get("knowledge_base")
    if knowledge:
        data = knowledge.data
        names = data.get("names") or {}
        crop_name = names.get(lang) if isinstance(names, Mapping) else None
        crop_id = data.get("crop_id")
        if not crop_name and isinstance(crop_id, str):
            try:
                crop_name = crop_label(crop_id, lang)
            except (KeyError, ValueError):
                crop_name = crop_id
        crop_value = f"{_value(crop_name, labels)} ({_value(crop_id, labels)})"
        lines = [field("crop", crop_value), field("catalog", data.get("catalog_identity")),
                 field("supported_seasons", data.get("mvp_supported_seasons"))]
        if data.get("evidence"):
            lines.append(field("evidence", data["evidence"]))
        section("knowledge_base", lines)

    climate = items.get("climate")
    if climate:
        data = climate.data
        district = district_label(data.get("district_id", ""), lang)
        lines = [field("dataset", data.get("dataset_identity")), field("location", district),
                 field("period", f"{data.get('period_start')} – {data.get('period_end')}")]
        for key, label in (("historical_precipitation_mean_mm", "precipitation"),
                           ("historical_temperature_mean_c", "temperature")):
            if data.get(key) is not None:
                lines.append(field(label, data[key]))
        if isinstance(data.get("forecast_values"), Mapping):
            lines.append(field("forecast", data["forecast_values"]))
        section("climate", lines)

    rotation = items.get("rotation")
    if rotation:
        data = rotation.data
        status = str(data.get("ranking_status", ""))
        localized_status = labels.get("report_ranking_" + status, status)
        mode = data.get("analysis_mode")
        localized_mode = labels.get("report_value_" + str(mode), mode)
        lines = [field("analysis_mode", localized_mode), field("ranking_status", localized_status)]
        if status in {"unranked_evidence_first", "ranking_unavailable"}:
            lines.append(labels["report_abstain"])
        elif status in {"no_clear_scenario_leader", "sensitive_scenario"}:
            lines.append(labels["report_no_leader"])
        elif status == "conditional_scenario_leader" and data.get("scenario_leader"):
            lines.append(field("conditional_leader", _crop(data["scenario_leader"], lang, labels)))
        if data.get("ordered_candidates"):
            lines.append(field("candidate_order", [_crop(x, lang, labels) for x in data["ordered_candidates"]]))
        if data.get("blocking_reason_codes"):
            lines.append(field("blockers", data["blocking_reason_codes"]))
        section("rotation", lines)

    economics = items.get("economics")
    if economics:
        data = economics.data
        lines = [field("calculation_class", _classification(data.get("calculation_classification"), labels)),
                 field("crop", _crop(data.get("crop_id"), lang, labels)),
                 field("cultivated_acreage", data.get("acreage"), " " + labels["report_acres"])]
        if data.get("profit_pkr") is not None:
            lines.append(field("base_profit", data["profit_pkr"], " " + _value(data.get("unit") or labels["report_pkr"], labels)))
        scenarios = data.get("scenarios") or {}
        if scenarios:
            coverage = f"{scenarios.get('evaluated_count')} {labels['report_evaluated_of']} {scenarios.get('scenario_count')}; {labels['report_complete']}: {labels['report_yes'] if scenarios.get('coverage_complete') else labels['report_no']}"
            lines.append(field("scenario_coverage", coverage))
        if data.get("sensitivity"):
            lines.append(field("sensitivity", data["sensitivity"]))
        if data.get("crop_comparison"):
            lines.append(field("comparison", data["crop_comparison"]))
        section("economics", lines)
    return sections


def _font_data_uri() -> str:
    """Load the bundled OFL font; fail explicitly instead of emitting tofu."""
    try:
        font = _FONT_PATH.read_bytes()
    except OSError as exc:
        raise ReportError("Bundled Noto Nastaliq Urdu font is missing; cannot safely render an RTL report") from exc
    if len(font) < 1024 or font[:4] not in (b"\x00\x01\x00\x00", b"OTTO"):
        raise ReportError("Bundled RTL font is invalid; cannot safely render an RTL report")
    return "data:font/ttf;base64," + base64.b64encode(font).decode("ascii")


def _clean_long_value(text: str) -> str:
    """Drop redundant 'Unavailable' noise from deeply nested dict dumps for readability."""
    if "; " not in text or len(text) < 220:
        return text
    parts = [p.strip() for p in text.split("; ") if p.strip()]
    kept = [
        p for p in parts
        if not p.endswith(": Unavailable")
        and not p.endswith(": دستیاب نہیں")
        and not p.endswith(": دستیاب نئیں")
    ]
    return " · ".join(kept) if kept else text


def _render_section_html(heading: str, lines: list[str], rtl: bool) -> str:
    from html import escape
    rows_html: list[str] = []
    notes_html: list[str] = []
    for line in lines:
        if ": " in line:
            label, raw_val = line.split(": ", 1)
            if len(raw_val) > 180 and "; " in raw_val:
                cleaned = _clean_long_value(raw_val)
                notes_html.append(
                    f"<div class='detail-box'><div class='detail-label'>{escape(label)}</div>"
                    f"<div class='detail-body'><bdi dir='auto'>{escape(cleaned)}</bdi></div></div>"
                )
            else:
                rows_html.append(
                    f"<tr><th>{escape(label)}</th>"
                    f"<td><bdi dir='auto'>{escape(raw_val)}</bdi></td></tr>"
                )
        else:
            notes_html.append(f"<p class='callout-line'><bdi dir='auto'>{escape(line)}</bdi></p>")

    table_html = f"<table class='kv-table'><tbody>{''.join(rows_html)}</tbody></table>" if rows_html else ""
    return (
        f"<section class='section-card'>"
        f"<h2>{escape(heading)}</h2>"
        f"{table_html}"
        f"{''.join(notes_html)}"
        f"</section>"
    )


def _build_html(contract: AssistantEvidence, language: str, prepared: str | None = None) -> str:
    lang = _canonical_or_report_error(language)
    if lang not in _LANGUAGE_NAMES:
        raise ReportError("Unsupported report language")
    labels = _labels(lang)
    rtl = lang in {"ur", "pa"}
    direction = "rtl" if rtl else "ltr"
    font_face = ""
    if rtl:
        uri = _font_data_uri()
        font_face = f'@font-face{{font-family:"KisanNastaliq";src:url("{uri}") format("truetype");font-style:normal;font-weight:400 700;font-display:block}}'
    prepared = prepared or datetime.now(timezone.utc).isoformat(timespec="seconds")
    from html import escape

    hero = (
        f"<header class='hero'>"
        f"<div class='hero-badge'>Rehbar Ai</div>"
        f"<h1>{escape(labels['report_title'])}</h1>"
        f"<p class='hero-notice'>{escape(labels['report_notice'])}</p>"
        f"<div class='hero-meta'>"
        f"<span>{escape(labels['report_generated'])}: <bdi dir='ltr'>{escape(_value(contract.created_at, labels))}</bdi></span>"
        f"<span>{escape(labels['report_prepared'])}: <bdi dir='ltr'>{escape(prepared)}</bdi></span>"
        f"</div>"
        f"</header>"
    )

    sections = _section_data(contract, lang)

    # Compact executive KPI strip from farm/climate/economics if present
    kpi_items: list[tuple[str, str]] = []
    sec_map = dict(sections)
    for sec_key, field_prefixes in (
        ("report_farm", ("report_district", "report_acreage", "report_budget")),
        ("report_climate", ("report_precipitation", "report_temperature")),
        ("report_economics", ("report_base_profit",)),
    ):
        sec_title = labels.get(sec_key)
        rows = sec_map.get(sec_title, []) if sec_title else []
        for pref in field_prefixes:
            lbl = labels.get(pref)
            if not lbl:
                continue
            match = next((r for r in rows if r.startswith(lbl + ": ")), None)
            if match:
                val = match.split(": ", 1)[1]
                if len(val) <= 32:
                    kpi_items.append((lbl, val))
    kpi_html = ""
    if kpi_items:
        cards = "".join(
            f"<div class='kpi-card'><div class='kpi-lbl'>{escape(k)}</div>"
            f"<div class='kpi-val'><bdi dir='auto'>{escape(v)}</bdi></div></div>"
            for k, v in kpi_items[:6]
        )
        kpi_html = f"<div class='kpi-grid'>{cards}</div>"

    blocks = [hero, kpi_html]
    if rtl:
        blocks.append(f"<p class='rtl-note'>{escape(labels['report_rtl_note'])}</p>")
    for heading, lines in sections:
        blocks.append(_render_section_html(heading, lines, rtl))
    if contract.omitted:
        blocks.append(
            f"<section class='section-card'><h2>{escape(labels['report_omitted'])}</h2>"
            f"<p class='detail-body'><bdi dir='auto'>{escape(_value(contract.omitted, labels))}</bdi></p></section>"
        )

    family = '"KisanNastaliq", sans-serif' if rtl else '-apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif'
    align = "right" if rtl else "left"
    css = f'''{font_face}
@page{{size:A4;margin:13mm 13mm 15mm 13mm;@bottom-left{{content:"Rehbar Ai";font-size:7.5pt;color:#65736A}}@bottom-right{{content:counter(page) " / " counter(pages);font-size:7.5pt;color:#65736A}}}}
html,body{{margin:0;padding:0;direction:{direction};unicode-bidi:plaintext;background:#fff}}
body{{box-sizing:border-box;color:#1D2A23;font-family:{family};font-size:{"10pt" if rtl else "9pt"};line-height:{"1.85" if rtl else "1.45"};text-align:{align};overflow-wrap:anywhere}}
.hero{{background:linear-gradient(135deg,#143E30,#1F5A45);color:#F5F7F3;border-radius:10px;padding:14px 18px;margin-bottom:10px;page-break-inside:avoid}}
.hero-badge{{display:inline-block;background:rgba(193,220,145,.2);border:1px solid #C1DC91;color:#C1DC91;border-radius:999px;padding:2px 9px;font-size:7.5pt;font-weight:700;letter-spacing:.08em;margin-bottom:4px}}
.hero h1{{color:#fff;font-size:{"18pt" if rtl else "17pt"};line-height:{"1.7" if rtl else "1.2"};margin:2px 0 4px}}
.hero-notice{{color:#E4EDE1;font-size:{"9pt" if rtl else "8.8pt"};margin:0 0 6px}}
.hero-meta{{display:flex;flex-wrap:wrap;gap:14px;font-size:7.6pt;color:#C8DAC8;border-top:1px solid rgba(255,255,255,.2);padding-top:5px}}
.kpi-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:7px;margin-bottom:10px;page-break-inside:avoid}}
.kpi-card{{background:#F4F8F2;border:1px solid #D8E4D3;border-radius:8px;padding:7px 10px}}
.kpi-lbl{{font-size:7.5pt;color:#567047;margin-bottom:2px}}
.kpi-val{{font-size:{"10.5pt" if rtl else "11pt"};font-weight:700;color:#143E30}}
.section-card{{background:#fff;border:1px solid #DCE5D8;border-radius:9px;padding:9px 12px;margin-bottom:9px;page-break-inside:avoid}}
.section-card h2{{color:#143E30;font-size:{"12.5pt" if rtl else "11pt"};line-height:{"1.7" if rtl else "1.3"};margin:0 0 6px;padding-bottom:3px;border-bottom:2px solid #C1DC91}}
.kv-table{{width:100%;border-collapse:collapse;font-size:{"9.2pt" if rtl else "8.4pt"}}}
.kv-table th{{width:30%;text-align:{align};color:#36513D;font-weight:650;padding:3.5px 6px;border-bottom:1px solid #EEF2EB;vertical-align:top;background:#FAFBF9}}
.kv-table td{{padding:3.5px 6px;border-bottom:1px solid #EEF2EB;color:#1D2A23;vertical-align:top}}
.kv-table tr:last-child th,.kv-table tr:last-child td{{border-bottom:0}}
.detail-box{{background:#F8FAF6;border:1px solid #E5ECE1;border-radius:6px;padding:6px 8px;margin-top:6px}}
.detail-label{{font-size:7.8pt;font-weight:700;color:#36513D;margin-bottom:2px}}
.detail-body{{font-size:{"8.5pt" if rtl else "7.8pt"};color:#3F4D44;line-height:{"1.75" if rtl else "1.45"}}}
.callout-line{{background:#E8F0E3;color:#20543D;border-radius:6px;padding:4px 8px;margin:5px 0 0;font-size:{"8.8pt" if rtl else "8.2pt"}}}
.rtl-note{{color:#526174;font-size:8pt;margin:0 0 6px}}
bdi{{unicode-bidi:isolate}}'''
    return f"<!doctype html><html lang='{lang}' dir='{direction}'><head><meta charset='utf-8'><style>{css}</style></head><body>{''.join(blocks)}</body></html>"


def build_farm_report(contract: AssistantEvidence, language: str = "en") -> bytes:
    """Render a read-only PDF from a current, validated privacy-reduced contract."""
    if type(contract) is not AssistantEvidence:
        raise ReportError("A validated AssistantEvidence contract is required")
    _canonical_or_report_error(language)
    if not contract.evidence:
        raise ReportError("No validated evidence is available")
    html = _build_html(contract, language)

    def render_with_chromium() -> bytes:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_content(html, wait_until="load")
            page.evaluate("document.fonts.ready")
            if canonical_language(language) in {"ur", "pa"}:
                font_ready = page.evaluate("document.fonts.check('12px KisanNastaliq')")
                if not font_ready:
                    browser.close()
                    raise ReportError("Bundled RTL font did not load; report was not generated")
            pdf = page.pdf(format="A4", print_background=True, prefer_css_page_size=True)
            browser.close()
            return pdf

    try:
        with ThreadPoolExecutor(max_workers=1, thread_name_prefix="kisan-pdf") as pool:
            pdf = pool.submit(render_with_chromium).result()
    except ReportError:
        raise
    except Exception as exc:
        raise ReportError(f"Local Chromium PDF rendering failed: {type(exc).__name__}") from exc
    if not isinstance(pdf, bytes) or not pdf.startswith(b"%PDF-"):
        raise ReportError("Chromium did not return a valid PDF")
    return pdf


__all__ = ["ReportError", "build_farm_report", "_section_data", "_build_html", "_font_data_uri"]
