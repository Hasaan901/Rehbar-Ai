from __future__ import annotations
import logging
import sqlite3
import streamlit as st
import config
from services.auth import clear_per_user_session_state, get_session_user, revoke_session
from services.regions import get_default_region_id, get_region_pack, list_region_ids
from storage.database import InvalidDatabaseSchema, UnsupportedSchemaVersion, initialize_database
from ui.layout import apply_styles,configure_page
from ui.translations import canonical_language, is_rtl, t
from views import assistant, auth, call_session, climate, copilot_home, dashboard, economics, farm_profile, govt_portal, overview, placeholders, report, rotation, season_planner, voice_assistant
logging.basicConfig(level=logging.INFO,format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("kisan_ai")
PAGE_IDS = ("overview", "season_planner", "call_session", "farm_profile", "climate", "rotation", "economics", "assistant", "voice", "dashboard", "report")
PAGE_LABEL_KEYS = {
    "overview": "nav_overview",
    "farm_profile": "nav_farm",
    "climate": "nav_climate",
    "rotation": "nav_rotation",
    "economics": "nav_economics",
    "assistant": "nav_assistant",
    "voice": "nav_voice",
    "dashboard": "nav_dashboard",
    "report": "nav_report",
}
def main() -> None:
    configure_page()
    apply_styles()
    if "language" not in st.session_state:
        try:
            st.session_state.language = config.DEFAULT_LANGUAGE if canonical_language(config.DEFAULT_LANGUAGE) in ("en", "ur", "pa") else "English"
        except ValueError:
            st.session_state.language = "English"
    pending_language = st.session_state.pop("pending_language", None)
    if pending_language in ("English", "اردو", "پنجابی"):
        st.session_state.language = pending_language
    if "page" not in st.session_state:
        st.session_state.page = "overview"
    pending_page = st.session_state.pop("pending_navigation_page", None)
    if pending_page in PAGE_IDS:
        st.session_state.page = pending_page
        # Widget state may only be set before its keyed widget is created.
        st.session_state.navigation_page = pending_page
    language = st.session_state.language
    db_ok = True
    try:
        initialize_database(config.DATABASE_PATH)
    except (OSError, sqlite3.Error, UnsupportedSchemaVersion, InvalidDatabaseSchema) as exc:
        db_ok = False
        logger.error("Local database initialization failed: %s", type(exc).__name__)
        if isinstance(exc, UnsupportedSchemaVersion):
            message = t(language, "db_incompatible").format(version=exc.found)
        elif isinstance(exc, InvalidDatabaseSchema) or getattr(exc, "sqlite_errorcode", None) in {
            sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB,
        }:
            message = t(language, "db_corrupt")
        else:
            message = t(language, "db_unavailable")
        st.error(message)

    current_user = get_session_user(st.session_state) if db_ok else None
    with st.sidebar:
        brand_svg = (
            '<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<rect width="36" height="36" rx="8" fill="#E8F0E3"/>'
            '<path d="M18 27V12" stroke="#163A2E" stroke-width="2.2" stroke-linecap="round"/>'
            '<path d="M18 19C14.2 19 11.5 16.4 11.5 12.6C15.2 12.6 18 15.2 18 19Z" stroke="#163A2E" stroke-width="2" stroke-linejoin="round"/>'
            '<path d="M18 16C21.8 16 24.5 13.4 24.5 9.6C20.8 9.6 18 12.2 18 16Z" fill="#163A2E"/>'
            '<path d="M12.5 27H23.5" stroke="#163A2E" stroke-width="2.2" stroke-linecap="round"/>'
            '</svg>'
        )
        st.markdown(
            f'<div class="brand"><div class="brand-mark">{brand_svg}</div>'
            f'<div><div class="brand-name">Rehbar Ai</div>'
            f'<div class="brand-sub">{t(st.session_state.language,"brand_tagline")}</div></div></div>',
            unsafe_allow_html=True,
        )
        st.caption(t(st.session_state.language,"lang"))
        st.radio(t(st.session_state.language,"lang"),("English","اردو","پنجابی"),key="language",horizontal=True,label_visibility="collapsed")
        lang = st.session_state.language
        if is_rtl(lang):
            st.markdown(
                '<style>[data-testid="stSidebar"] [role="radiogroup"]{direction:rtl;}'
                '[data-testid="stSidebar"] [role="radio"]{text-align:right;'
                'font-family:"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif;}</style>',
                unsafe_allow_html=True,
            )
        if current_user is not None:
            st.divider()
            _lang_code = canonical_language(lang)
            region_ids = list_region_ids()
            if "active_region_id" not in st.session_state or st.session_state.active_region_id not in region_ids:
                st.session_state.active_region_id = get_default_region_id()
            st.selectbox(
                {
                    "en": "Region Pack",
                    "ur": "علاقائی پیک",
                    "pa": "علاقائی پیک",
                }.get(_lang_code, "Region Pack"),
                region_ids,
                index=region_ids.index(st.session_state.active_region_id),
                format_func=lambda rid: get_region_pack(rid).localized_label(_lang_code),
                key="active_region_id",
            )
            if "app_mode" not in st.session_state:
                st.session_state.app_mode = "farmer_voice"
            _role_heading = {
                "en": "Demo Role View",
                "ur": "ڈیمو کردار کا انتخاب",
                "pa": "ڈیمو کردار دی چون",
            }.get(_lang_code, "Demo Role View")
            _mode_labels = {
                "farmer_voice": {
                    "en": "Farmer Voice Co-Pilot",
                    "ur": "کسان وائس کو پائلٹ",
                    "pa": "کسان وائس کو پائلٹ",
                }.get(_lang_code, "Farmer Voice Co-Pilot"),
                "govt_portal": {
                    "en": "Govt / Co-op Command (Demo)",
                    "ur": "سرکاری کمانڈ (ڈیمو)",
                    "pa": "سرکاری کمانڈ (ڈیمو)",
                }.get(_lang_code, "Govt / Co-op Command (Demo)"),
                "advanced_tabs": {
                    "en": "Advanced / Officer Mode",
                    "ur": "ایڈوانسڈ / آفیسر موڈ",
                    "pa": "ایڈوانسڈ / آفیسر موڈ",
                }.get(_lang_code, "Advanced / Officer Mode"),
            }
            st.radio(
                _role_heading,
                ("farmer_voice", "govt_portal", "advanced_tabs"),
                format_func=lambda m: _mode_labels[m],
                key="app_mode",
            )
            st.caption(
                {
                    "en": "Role switcher enabled for live demo; production enforces officer RBAC.",
                    "ur": "لائیو ڈیمو کے لیے کردار تبدیل کریں؛ پروڈکشن میں آفیسر اجازت لازم ہے۔",
                    "pa": "لائیو ڈیمو لئی کردار بدلو؛ پروڈکشن وچ آفیسر اجازت لازمی اے۔",
                }.get(_lang_code, "Role switcher enabled for live demo; production enforces officer RBAC.")
            )
            if st.session_state.app_mode == "advanced_tabs":
                st.divider()
                active_page_ids = PAGE_IDS if config.VOICE_ENABLED else tuple(pid for pid in PAGE_IDS if pid != "voice")
                if st.session_state.page not in active_page_ids:
                    st.session_state.page = "overview"
                selected_page = st.radio(
                    t(lang, "navigation"),
                    active_page_ids,
                    index=active_page_ids.index(st.session_state.page),
                    format_func=lambda page_id: (
                        {"en": "Farm Report", "ur": "فارم رپورٹ", "pa": "کھیت رپورٹ"}.get(canonical_language(lang), "Farm Report")
                        if page_id == "report" else
                        {"en": "Season Planner (AI)", "ur": "سیزن پلانر", "pa": "سیزن پلانر"}.get(canonical_language(lang), "Season Planner (AI)")
                        if page_id == "season_planner" else
                        {"en": "Call Rehbar Ai", "ur": "کالنگ سیشن", "pa": "کالنگ سیشن"}.get(canonical_language(lang), "Call Rehbar Ai")
                        if page_id == "call_session" else
                        t(lang, PAGE_LABEL_KEYS[page_id])
                    ),
                    key="navigation_page",
                    label_visibility="collapsed",
                )
                st.session_state.page = selected_page
        st.divider()
        st.caption(t(st.session_state.language, "module_caption"))
        if current_user is not None:
            st.markdown('<div class="sidebar-account-spacer"></div>', unsafe_allow_html=True)
            initials = "".join(part[0].upper() for part in current_user.display_name.split()[:2] if part) or "U"
            st.markdown(
                f'<div class="sidebar-user-card">'
                f'<div class="sidebar-avatar">{initials}</div>'
                f'<div class="sidebar-user-meta">'
                f'<div class="sidebar-user-name">{current_user.display_name}</div>'
                f'<div class="sidebar-user-handle">@{current_user.username}</div>'
                f'</div></div>',
                unsafe_allow_html=True,
            )
            if st.button(auth.auth_text(lang, "logout_btn"), key="kisan_logout_btn", use_container_width=True):
                revoke_session(st.session_state.get("auth_session_token"))
                clear_per_user_session_state(st.session_state)
                st.rerun()

    if not db_ok:
        return
    if current_user is None:
        # Clear any stale user data from session_state before showing login.
        if st.session_state.get("auth_session_token"):
            st.session_state.pop("auth_session_token", None)
        auth.render_login(st.session_state.language)
        return

    owner_id = current_user.id
    st.session_state["_active_owner_id"] = owner_id
    active_region = st.session_state.get("active_region_id", get_default_region_id())
    if st.session_state.get("app_mode", "farmer_voice") == "farmer_voice":
        copilot_home.render(
            st.session_state.language,
            owner_id=owner_id,
            region_id=active_region,
            strip_names=(current_user.display_name, current_user.username),
        )
        return
    if st.session_state.get("app_mode") == "govt_portal":
        govt_portal.render(st.session_state.language, officer_name=current_user.display_name, region_id=active_region)
        return
    if st.session_state.page=="overview": overview.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="season_planner": season_planner.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="call_session": call_session.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="farm_profile": farm_profile.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="climate": climate.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="rotation": rotation.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="economics": economics.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="assistant": assistant.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="voice": voice_assistant.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="dashboard": dashboard.render(st.session_state.language, owner_id=owner_id)
    elif st.session_state.page=="report": report.render(st.session_state.language, owner_id=owner_id)
    else: placeholders.render(st.session_state.page,st.session_state.language)
if __name__ == "__main__": main()
