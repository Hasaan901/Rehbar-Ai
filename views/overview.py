from __future__ import annotations

from html import escape
import re

import streamlit as st

import config
from services.assistant import check_ollama
from services.diagnostics import python_environment_ready
from storage.database import database_health
from storage.farm_repository import FarmRepository
from ui.translations import canonical_language, district_names, t


def _database_detail(healthy: bool, message: str, language: str) -> str:
    if healthy:
        match = re.search(r"schema (\d+)", message)
        return t(language, "db_ready").format(version=match.group(1) if match else "?")
    if "Unsupported database schema version:" in message:
        version = message.rsplit(" ", 1)[-1]
        return t(language, "db_incompatible").format(version=version)
    if "not been initialized" in message:
        return t(language, "db_unavailable")
    return t(language, "db_corrupt")


def _ollama_detail(ollama, language: str) -> tuple[str, str]:
    if ollama.available:
        service_detail = t(language, "ollama_running")
    elif "timed out" in ollama.message.lower():
        service_detail = t(language, "ollama_timeout")
    elif "invalid" in ollama.message.lower() or "failed" in ollama.message.lower():
        service_detail = t(language, "ollama_error")
    else:
        service_detail = t(language, "ollama_unavailable")

    if ollama.model_available:
        model_detail = t(language, "model_ready").format(model=config.OLLAMA_MODEL)
    elif ollama.available:
        model_detail = t(language, "model_missing").format(model=config.OLLAMA_MODEL)
    else:
        model_detail = t(language, "model_needs_server").format(model=config.OLLAMA_MODEL)
    return service_detail, model_detail


def _status_card(label: str, healthy: bool, detail: str, language: str) -> str:
    status_key = "status_available" if healthy else "status_unavailable"
    status_class = "ready" if healthy else "not-ready"
    return (
        '<article class="status-card">'
        f'<div class="status-row"><h3>{escape(label)}</h3>'
        f'<span class="pill {status_class}">{escape(t(language, status_key))}</span></div>'
        f'<p class="note">{escape(detail)}</p></article>'
    )


def render(language: str, *, owner_id: str | None = None, demo: bool = False) -> None:
    language_id = canonical_language(language)
    is_urdu = language_id == "ur"
    is_rtl = language_id in {"ur", "pa"}
    direction = "rtl" if is_rtl else "ltr"
    locale_class = "locale-urdu" if is_urdu else "locale-punjabi" if language_id == "pa" else "locale-english"
    language_tag = language_id

    db_ok, db_message = database_health(config.DATABASE_PATH)
    try:
        active_farm = FarmRepository(owner_id=owner_id).get_active_profile()
    except Exception:
        active_farm = None
    ollama = check_ollama()
    python_ok, python_detail = python_environment_ready()
    ollama_detail, model_detail = _ollama_detail(ollama, language)

    checks = (
        (t(language, "database"), db_ok, _database_detail(db_ok, db_message, language)),
        (t(language, "ollama"), ollama.available, ollama_detail),
        (t(language, "model"), ollama.model_available, model_detail),
        (
            t(language, "python"),
            python_ok,
            t(language, "python_ready" if python_ok else "python_unavailable").format(detail=python_detail),
        ),
    )
    readiness_html = "".join(_status_card(*check, language) for check in checks)

    start_year, end_year = config.CLIMATE_PERIOD
    year_count = end_year - start_year + 1
    district_count = len(config.SUPPORTED_DISTRICTS)
    visible_districts = district_names(config.SUPPORTED_DISTRICTS, language)
    district_line = " · ".join(escape(name) for name in visible_districts)
    year_span = f'<bdi class="numeric-ltr" dir="ltr">{start_year}–{end_year}</bdi>'
    scope_note = (
        f'{escape(t(language, "districts"))}: {district_line} · {year_span} · {escape(t(language, "planned"))}'
    )

    hero_lines = "<br>".join(escape(line) for line in t(language, "hero").split("\n"))
    features = (
        ("🌦️", "cap_climate", "cap_climate_desc"),
        ("🌾", "cap_rotation", "cap_rotation_desc"),
        ("💬", "cap_assistant", "cap_assistant_desc"),
    )
    feature_html = "".join(
        '<article class="feature-card">'
        f'<div class="feature-icon" aria-hidden="true">{icon}</div>'
        f'<h3>{escape(t(language, title_key))}</h3>'
        f'<p>{escape(t(language, description_key))}</p></article>'
        for icon, title_key, description_key in features
    )

    scope_values = (
        (district_count, "districts"),
        (year_count, "years"),
        (6, "crops"),
    )
    scope_html = "".join(
        '<article class="scope-card">'
        f'<div class="scope-label">{escape(t(language, label_key))}</div>'
        f'<div class="scope-value"><bdi dir="ltr">{value}</bdi></div></article>'
        for value, label_key in scope_values
    )

    farm_status = (f'<p class="note">{escape(t(language, "overview_active_farm"))}: '
                   f'<bdi dir="auto">{escape(active_farm.farm_name)}</bdi> · '
                   f'{escape(district_names((config.PILOT_DISTRICTS[active_farm.district_id],), language)[0])}</p>'
                   if active_farm else f'<p class="note">{escape(t(language, "overview_no_active_farm"))}</p>')
    page_html = f'''
<main class="kisan-overview {locale_class}" lang="{language_tag}" dir="{direction}">
  <section class="hero" aria-labelledby="overview-title">
    <div class="eyebrow">{escape(t(language, "eyebrow"))}</div>
    <h1 id="overview-title">{hero_lines}</h1>
    <p class="lead">{escape(t(language, "intro"))}</p>
    <span class="tag">{escape(t(language, "prototype"))}</span>
  </section>
  <section class="overview-section" aria-labelledby="scope-title">
    <h2 id="scope-title">{escape(t(language, "scope"))}</h2>
    <div class="scope-grid">{scope_html}</div>
    <p class="scope-caption">{scope_note}</p>
  </section>
  <section class="overview-section" aria-labelledby="capabilities-title">
    <h2 id="capabilities-title">{escape(t(language, "capabilities"))}</h2>
    <p class="section-intro">{escape(t(language, "cap_intro"))}</p>
    <div class="feature-grid">{feature_html}</div>
  </section>
  <section class="overview-section" aria-labelledby="readiness-title">
    <h2 id="readiness-title">{escape(t(language, "readiness"))}</h2>
    <p class="section-intro">{escape(t(language, "readiness_intro"))}</p>
    <div class="readiness-grid">{readiness_html}</div>
  </section>
  <section class="overview-section" aria-label="{escape(t(language, 'farm_title'))}">
    <h2>{escape(t(language, 'nav_farm'))}</h2>{farm_status}
  </section>
  <p class="prototype-note">🌱 {escape(t(language, "prototype_note"))}</p>
</main>'''
    st.markdown(page_html, unsafe_allow_html=True)
    destinations = (
        ("farm_profile", "nav_farm"), ("climate", "nav_climate"),
        ("rotation", "nav_rotation"), ("economics", "nav_economics"),
        ("assistant", "nav_assistant"),
        *( (("voice", "nav_voice"),) if config.VOICE_ENABLED else () ),
        ("dashboard", "nav_dashboard"), ("report", "nav_report"),
    )
    if demo:
        from services.demo_loader import DEMO_PAGE_IDS
        destinations = tuple(item for item in destinations if item[0] in DEMO_PAGE_IDS)
    st.subheader({
        "en": "Open a project area", "ur": "متعلقہ صفحہ کھولیں",
        "pa": "متعلقہ صفحہ کھولو",
    }[language_id])
    for offset in range(0, len(destinations), 4):
        columns = st.columns(4)
        for column, (page_id, label_key) in zip(columns, destinations[offset:offset + 4]):
            label = t(language, label_key) if label_key != "nav_report" else {
                "en": "Farm Report", "ur": "فارم رپورٹ", "pa": "کھیت رپورٹ"
            }[language_id]
            if column.button(label, key=f"overview_go_{page_id}"):
                st.session_state.pending_navigation_page = page_id
                st.session_state.page = page_id
                st.rerun()

    # One-click hackathon demo workspace loader (uses real M02+M04+M05+M06 engines).
    st.markdown("---")
    demo_c1, demo_c2 = st.columns([3, 1])
    demo_c1.caption(
        "Need an instant end-to-end demo? Load the 3.5-acre Sheikhupura wheat farm, "
        "offline NASA climate snapshot, crop rotation comparison, and farm economics in one click."
    )
    if owner_id and demo_c2.button("⚡ Load Demo Workspace", key="overview_load_demo", type="primary", use_container_width=True):
        try:
            from services.demo_loader import load_full_demo_workspace
            info = load_full_demo_workspace(st.session_state, owner_id=owner_id)
            st.success(f"Loaded **{info['farm_name']}** — Climate, Rotation & Economics ready for Voice, AI Assistant, Dashboard & PDF!")
        except Exception as exc:
            st.error(f"Could not load demo workspace: {type(exc).__name__}")

    # Interactive Punjab NASA POWER Climate-Shift Map + Warming Slider
    try:
        from views.climate_map_widget import render_punjab_climate_map
        render_punjab_climate_map(language)
    except Exception:
        pass
