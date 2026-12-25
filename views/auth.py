"""Full-bleed photographic split-screen multilingual login & registration view."""
from __future__ import annotations

import base64
from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st

import config
from services.auth import (
    AuthError,
    RegistrationError,
    authenticate_user,
    clear_per_user_session_state,
    create_session,
    create_user,
    get_or_create_demo_user,
)
from services.demo_loader import load_full_demo_workspace
from services.rbac import assign_user_role, get_effective_role, localized_role_label
from ui.translations import canonical_language, is_rtl

_HERO_PATH = Path(__file__).resolve().parents[1] / "assets" / "login_hero.jpg"


@lru_cache(maxsize=1)
def _hero_data_uri() -> str:
    try:
        raw = _HERO_PATH.read_bytes()
    except OSError:
        return ""
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")


_COPY = {
    "en": {
        "brand": "Rehbar Ai",
        "eyebrow": "Punjab, Pakistan",
        "title": "Plan every season\nwith real evidence.",
        "subtitle": "20 years of NASA POWER climate baselines, rotation comparisons, and clear seasonal economics — private to your farm.",
        "stat_1": "2006–2025 daily climate",
        "stat_2": "Sheikhupura · Faisalabad · Bahawalpur",
        "form_heading": "Sign in to your workspace",
        "form_sub": "Access your saved farms, analyses, and reports.",
        "tab_login": "Sign in",
        "tab_register": "Create account",
        "username": "Username",
        "display_name": "Full name",
        "password": "Password",
        "confirm_password": "Confirm password",
        "login_btn": "Continue",
        "register_btn": "Create account",
        "reg_disabled": "Self-registration is disabled on this deployment. Ask your administrator for an account.",
        "auth_error": "Invalid username or password.",
        "pw_mismatch": "Passwords do not match.",
        "reg_success": "Account created. You are now signed in.",
        "logout_btn": "Sign out",
        "signed_in_as": "Signed in as",
        "security_note": "Salted scrypt passwords · SHA-256 session tokens.",
        "terms_title": "Terms & Conditions",
        "terms_body": (
            "**Decision support only.** Rehbar Ai summarizes historical NASA POWER observations, registered crop references, "
            "and user-entered budgets. It does not replace a licensed agronomist or guarantee yields or prices.\n\n"
            "**No fabricated advice.** When required inputs are missing or stale, the app abstains instead of guessing.\n\n"
            "**Privacy.** Farm profiles, budgets, and conversations are isolated to your account and are never sold or shared."
        ),
        "terms_footer": "By continuing, you agree to the Rehbar Ai Terms & Conditions.",
        "demo_btn": "One-Click Judge Demo (No Signup)",
        "demo_note": "Opens a preloaded 3.5-acre Sheikhupura sandbox with sample climate, crop, and budget data.",
    },
    "ur": {
        "brand": "Rehbar Ai",
        "eyebrow": "پنجاب، پاکستان",
        "title": "ہر موسم کی منصوبہ بندی،\nٹھوس شواہد کے ساتھ۔",
        "subtitle": "20 سال کا NASA POWER موسمی ڈیٹا، فصلوں کی گردش اور واضح معاشی حساب — صرف آپ کے فارم کے لیے۔",
        "stat_1": "2006–2025 روزانہ موسم",
        "stat_2": "شیخوپورہ · فیصل آباد · بہاولپور",
        "form_heading": "اپنے اکاؤنٹ میں سائن ان کریں",
        "form_sub": "اپنے محفوظ فارم، تجزیے اور رپورٹس تک رسائی حاصل کریں۔",
        "tab_login": "سائن ان",
        "tab_register": "نیا اکاؤنٹ",
        "username": "صارف نام",
        "display_name": "پورا نام",
        "password": "پاس ورڈ",
        "confirm_password": "پاس ورڈ دوبارہ لکھیں",
        "login_btn": "آگے بڑھیں",
        "register_btn": "اکاؤنٹ بنائیں",
        "reg_disabled": "اس تنصیب پر خودکار رجسٹریشن بند ہے۔ منتظم سے رابطہ کریں۔",
        "auth_error": "غلط صارف نام یا پاس ورڈ۔",
        "pw_mismatch": "پاس ورڈ ایک جیسے نہیں ہیں۔",
        "reg_success": "اکاؤنٹ بن گیا ہے۔ آپ اب سائن ان ہیں۔",
        "logout_btn": "سائن آؤٹ",
        "signed_in_as": "سائن ان صارف",
        "security_note": "پاس ورڈ scrypt اور سیشن SHA-256 سے محفوظ ہیں۔",
        "terms_title": "شرائط و ضوابط",
        "terms_body": (
            "**صرف فیصلہ سازی میں معاونت۔** رہبر تاریخی NASA POWER مشاہدات، فصل حوالہ جات اور آپ کے درج کردہ بجٹ کا خلاصہ پیش کرتا ہے۔ "
            "یہ ماہر زرعی مشورے کا متبادل نہیں اور پیداوار یا قیمت کی ضمانت نہیں دیتا۔\n\n"
            "**اندازے سے پرہیز۔** ضروری ڈیٹا نامکمل یا پرانا ہونے پر نظام صاف انکار کرتا ہے۔\n\n"
            "**رازداری۔** آپ کا تمام ڈیٹا صرف آپ کے اکاؤنٹ تک محدود رہتا ہے اور کبھی فروخت نہیں کیا جاتا۔"
        ),
        "terms_footer": "آگے بڑھ کر آپ رہبر کی شرائط و ضوابط سے اتفاق کرتے ہیں۔",
        "demo_btn": "جج ڈیمو میں فوری داخل ہوں (بغیر اکاؤنٹ)",
        "demo_note": "شیخوپورہ کے 3.5 ایکڑ مثالی کھیت کا مکمل ڈیمو فوراً کھل جائے گا۔",
    },
    "pa": {
        "brand": "Rehbar Ai",
        "eyebrow": "پنجاب، پاکستان",
        "title": "ہر موسم دی منصوبہ بندی،\nپکے ثبوتاں دے نال۔",
        "subtitle": "20 سال دا NASA POWER موسمی ڈیٹا، فصلاں دی واری تے صاف حساب کتاب — صرف تہاڈے کھیت لئی۔",
        "stat_1": "2006–2025 روزانہ موسم",
        "stat_2": "شیخوپورہ · فیصل آباد · بہاولپور",
        "form_heading": "اپنے اکاؤنٹ وچ سائن ان کرو",
        "form_sub": "اپنے محفوظ کھیت، تجزیے تے رپورٹاں ویکھو۔",
        "tab_login": "سائن ان",
        "tab_register": "نواں اکاؤنٹ",
        "username": "یوزر نیم",
        "display_name": "پورا ناں",
        "password": "پاس ورڈ",
        "confirm_password": "پاس ورڈ فیر لکھو",
        "login_btn": "اگے چلو",
        "register_btn": "اکاؤنٹ بناؤ",
        "reg_disabled": "ایتھے آپ اکاؤنٹ بنان دی اجازت بند اے۔ منتظم نال رابطہ کرو۔",
        "auth_error": "غلط یوزر نیم یا پاس ورڈ۔",
        "pw_mismatch": "پاس ورڈ آپس وچ نئیں ملدے۔",
        "reg_success": "اکاؤنٹ بن گیا اے۔ تسیں ہن سائن ان ہو۔",
        "logout_btn": "سائن آؤٹ",
        "signed_in_as": "سائن ان یوزر",
        "security_note": "پاس ورڈ scrypt تے سیشن SHA-256 نال محفوظ نیں۔",
        "terms_title": "شرائط تے رازداری",
        "terms_body": (
            "**صرف فیصلہ سازی دی مدد۔** رہبر پچھلے NASA POWER ڈیٹا، فصل حوالہ جات تے تہاڈے دتے بجٹ دا خلاصہ دیندا اے۔ "
            "ایہہ ماہر زرعی مشورے دا بدل نئیں۔\n\n"
            "**اندازے توں بچاؤ۔** ڈیٹا ادھورا یا پرانا ہون تے نظام صاف دسدا اے۔\n\n"
            "**رازداری۔** تہاڈا ڈیٹا صرف تہاڈے اکاؤنٹ واسطے رہندا اے۔"
        ),
        "terms_footer": "اگے ودھ کے تسیں رہبر دیاں شرائط نال متفق او۔",
        "demo_btn": "جج ڈیمو وچ فوری آؤ (بنا اکاؤنٹ)",
        "demo_note": "شیخوپورہ دے 3.5 ایکڑ مثالی کھیت دا مکمل ڈیمو فوراں کھل جائے گا۔",
    },
}


def auth_text(language: str, key: str) -> str:
    lang = canonical_language(language)
    return _COPY.get(lang, _COPY["en"])[key]


def render_login(language: str) -> None:
    rtl = is_rtl(language)
    direction = "rtl" if rtl else "ltr"
    align = "right" if rtl else "left"
    font_css = 'font-family:"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif;' if rtl else ""
    hero_uri = _hero_data_uri()
    bg_css = (
        f'background-image: linear-gradient(180deg, rgba(12,35,26,0.34) 0%, rgba(12,35,26,0.12) 42%, rgba(12,35,26,0.86) 100%), url("{hero_uri}");'
        f'background-size: cover; background-position: center;'
        if hero_uri
        else "background: linear-gradient(155deg, #143E30, #235E45);"
    )

    st.markdown(
        f"""
        <style>
        /* Hide sidebar & top chrome exclusively on the login screen for a full-bleed canvas */
        [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
        header[data-testid="stHeader"] {{ display: none !important; }}
        [data-testid="stMainBlockContainer"] {{
            max-width: 1260px !important;
            padding: 1.6rem 2rem 1.5rem !important;
        }}
        .photo-panel {{
            {bg_css}
            border-radius: 18px;
            min-height: 78vh;
            padding: 2rem 2.2rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            color: #FFFFFF;
            direction: {direction};
            text-align: {align};
            {font_css}
            box-shadow: 0 20px 50px rgba(15, 42, 31, 0.18);
        }}
        .photo-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
        }}
        .photo-brand {{
            font-size: 1.15rem; font-weight: 700; letter-spacing: -0.02em;
            color: #FFFFFF; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
        }}
        .photo-loc {{
            font-size: 0.78rem; color: rgba(255,255,255,0.88);
            letter-spacing: {"0" if rtl else "0.06em"};
            text-transform: {"none" if rtl else "uppercase"};
        }}
        .photo-headline {{
            font-size: clamp(2rem, 3.2vw, 2.75rem);
            font-weight: 700;
            color: #FFFFFF;
            line-height: {"1.85" if rtl else "1.1"};
            letter-spacing: {"0" if rtl else "-0.03em"};
            white-space: pre-line;
            margin: 0 0 0.75rem;
            text-shadow: 0 2px 16px rgba(0,0,0,0.28);
        }}
        .photo-sub {{
            font-size: 0.96rem;
            color: rgba(245, 247, 243, 0.92);
            max-width: 46ch;
            line-height: {"1.9" if rtl else "1.55"};
            margin: 0 0 1.25rem;
        }}
        .photo-stats {{
            display: flex;
            flex-wrap: wrap;
            gap: 1.4rem;
            border-top: 1px solid rgba(255,255,255,0.28);
            padding-top: 0.85rem;
            font-size: 0.8rem;
            color: rgba(255,255,255,0.88);
        }}
        .form-header {{
            direction: {direction}; text-align: {align}; {font_css}
            margin: 1.4rem 0 0.9rem;
        }}
        .form-header h2 {{
            color: #143E30 !important; font-size: 1.55rem !important;
            margin: 0 0 0.25rem !important; letter-spacing: {"0" if rtl else "-0.025em"};
        }}
        .form-header p {{ color: #5B6B62; font-size: 0.9rem; margin: 0; }}
        [data-testid="stForm"] {{
            background: transparent; border: 0; padding: 0.2rem 0 0; box-shadow: none;
        }}
        [data-testid="stForm"] [data-baseweb="input"] {{
            border: 1px solid #C8D3C6 !important; border-radius: 8px !important;
            background: #FFFFFF !important;
        }}
        [data-testid="stForm"] [data-baseweb="input"]:focus-within {{
            border-color: #143E30 !important; box-shadow: 0 0 0 2px rgba(20,62,48,0.12) !important;
        }}
        .login-terms {{
            font-size: 0.78rem; color: #65736A; margin-top: 0.7rem;
            direction: {direction}; text-align: {align}; {font_css}
        }}
        {"[data-testid='stMain'] label,[data-testid='stMain'] [data-testid='stAlert'],[data-testid='stMain'] [data-testid='stMarkdownContainer']{direction:rtl;text-align:right;}" if rtl else ""}
        @media (max-width: 900px) {{
            .photo-panel {{ min-height: 280px; padding: 1.35rem; margin-bottom: 1rem; }}
            [data-testid="stMainBlockContainer"] {{ padding: 0.9rem 1rem !important; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.35, 1], gap="large")
    with left:
        st.markdown(
            f"""
            <div class="photo-panel">
              <div class="photo-top">
                <div class="photo-brand">{escape(auth_text(language, "brand"))}</div>
                <div class="photo-loc">{escape(auth_text(language, "eyebrow"))}</div>
              </div>
              <div>
                <div class="photo-headline">{escape(auth_text(language, "title"))}</div>
                <p class="photo-sub">{escape(auth_text(language, "subtitle"))}</p>
                <div class="photo-stats">
                  <span>{escape(auth_text(language, "stat_1"))}</span>
                  <span>{escape(auth_text(language, "stat_2"))}</span>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown("<div style='height:0.6rem'></div>", unsafe_allow_html=True)
        lc1, lc2, lc3 = st.columns(3)
        for col, opt in zip((lc1, lc2, lc3), ("English", "اردو", "پنجابی")):
            if col.button(
                opt,
                key=f"auth_lang_{opt}",
                type="primary" if st.session_state.get("language") == opt else "secondary",
                use_container_width=True,
            ):
                st.session_state["pending_language"] = opt
                st.rerun()

        st.markdown(
            f"""
            <div class="form-header">
              <h2>{escape(auth_text(language, "form_heading"))}</h2>
              <p>{escape(auth_text(language, "form_sub"))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Role entry cards (Farmer / Government Officer / Agricultural Extension Worker)
        if "landing_selected_role" not in st.session_state:
            st.session_state["landing_selected_role"] = "farmer"
        _role_meta = [
            (
                "farmer",
                "🌾",
                {"en": "Farmer", "ur": "کسان", "pa": "کسان"}.get(canonical_language(language), "Farmer"),
                {"en": "Onboarding, farm tools & AI advisor.", "ur": "رہنمائی، کھیت ٹولز اور اے آئی مشیر۔", "pa": "رہنمائی، کھیت ٹولز تے اے آئی مشیر۔"}.get(canonical_language(language), ""),
            ),
            (
                "government_officer",
                "🏛️",
                {"en": "Govt Officer", "ur": "سرکاری آفیسر", "pa": "سرکاری افسر"}.get(canonical_language(language), "Govt Officer"),
                {"en": "Regional data, maps & relief.", "ur": "علاقائی ڈیٹا، نقشے اور امداد۔", "pa": "علاقائی ڈیٹا، نقشے تے امداد۔"}.get(canonical_language(language), ""),
            ),
            (
                "extension_worker",
                "🧑‍🌾",
                {"en": "Extension Worker", "ur": "توسیعی کارکن", "pa": "توسیعی کارکن"}.get(canonical_language(language), "Extension Worker"),
                {"en": "Assigned farmers & field visits.", "ur": "مقررہ کسان اور کھیت دورے۔", "pa": "مقررہ کسان تے کھیت دورے۔"}.get(canonical_language(language), ""),
            ),
        ]
        # Render cards in one row and buttons in a separate row so every button
        # stays locked on the exact same horizontal baseline across all viewports.
        card_cols = st.columns(3, gap="small")
        for col, (r_key, r_icon, r_title, r_desc) in zip(card_cols, _role_meta):
            is_sel = st.session_state["landing_selected_role"] == r_key
            active_cls = " active" if is_sel else ""
            col.markdown(
                f'<div class="rh-role-card{active_cls}" dir="{"rtl" if rtl else "ltr"}">'
                f'<div class="rh-role-icon">{r_icon}</div>'
                f'<div class="rh-role-title">{escape(r_title)}</div>'
                f'<p class="rh-role-desc">{escape(r_desc)}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
        btn_cols = st.columns(3, gap="small")
        for col, (r_key, _r_icon, _r_title, _r_desc) in zip(btn_cols, _role_meta):
            is_sel = st.session_state["landing_selected_role"] == r_key
            btn_lbl = (
                {"en": "✓ Selected", "ur": "✓ منتخب", "pa": "✓ چنیا گیا"}[canonical_language(language)]
                if is_sel
                else {"en": "Select", "ur": "منتخب کریں", "pa": "چنو"}[canonical_language(language)]
            )
            if col.button(
                btn_lbl,
                key=f"landing_role_btn_{r_key}",
                type="primary" if is_sel else "secondary",
                use_container_width=True,
            ):
                st.session_state["landing_selected_role"] = r_key
                st.rerun()

        selected_role = st.session_state.get("landing_selected_role", "farmer")
        st.caption(
            {
                "en": f"Entering as: {localized_role_label(selected_role, 'en')}. Existing accounts always keep their assigned permissions.",
                "ur": f"داخلہ بحیثیت: {localized_role_label(selected_role, 'ur')}۔ موجودہ اکاؤنٹس اپنی اصل اجازت برقرار رکھتے ہیں۔",
                "pa": f"داخلہ بطور: {localized_role_label(selected_role, 'pa')}۔ پرانے اکاؤنٹس دی اجازت اصل ای رہندی اے۔",
            }[canonical_language(language)]
        )

        if config.ALLOW_SELF_REGISTRATION:
            login_tab, reg_tab = st.tabs([auth_text(language, "tab_login"), auth_text(language, "tab_register")])
        else:
            login_tab = st.container()
            reg_tab = None

        with login_tab:
            with st.form("kisan_login_form", clear_on_submit=False):
                username = st.text_input(auth_text(language, "username"), key="login_username", max_chars=32)
                password = st.text_input(auth_text(language, "password"), type="password", key="login_password", max_chars=128)
                submitted = st.form_submit_button(auth_text(language, "login_btn"), type="primary", use_container_width=True)
            if submitted:
                try:
                    user = authenticate_user(username, password)
                except AuthError:
                    st.error(auth_text(language, "auth_error"))
                else:
                    clear_per_user_session_state(st.session_state)
                    st.session_state["auth_session_token"] = create_session(user.id)
                    eff_role = get_effective_role(user)
                    st.session_state["effective_role"] = eff_role
                    st.session_state["page"] = "overview"
                    if eff_role == "government_officer":
                        st.session_state["app_mode"] = "govt_portal"
                    elif eff_role == "extension_worker":
                        st.session_state["app_mode"] = "extension_portal"
                    else:
                        st.session_state["app_mode"] = "farmer_platform"
                    st.rerun()
            if config.ALLOW_DEMO_LOGIN:
                if st.button(auth_text(language, "demo_btn"), key="kisan_demo_login_btn", use_container_width=True):
                    try:
                        demo_user = get_or_create_demo_user()
                    except AuthError as exc:
                        st.error(str(exc))
                    else:
                        clear_per_user_session_state(st.session_state)
                        st.session_state["auth_session_token"] = create_session(demo_user.id)
                        st.session_state["page"] = "overview"
                        st.session_state["effective_role"] = selected_role
                        if selected_role == "government_officer":
                            st.session_state["app_mode"] = "govt_portal"
                        elif selected_role == "extension_worker":
                            st.session_state["app_mode"] = "extension_portal"
                        else:
                            st.session_state["app_mode"] = "farmer_platform"
                        try:
                            load_full_demo_workspace(st.session_state, owner_id=demo_user.id)
                        except Exception:
                            pass
                        st.rerun()
                st.caption(auth_text(language, "demo_note"))

        if reg_tab is not None:
            with reg_tab:
                with st.form("kisan_register_form", clear_on_submit=False):
                    reg_username = st.text_input(auth_text(language, "username"), key="reg_username", max_chars=32)
                    reg_display = st.text_input(auth_text(language, "display_name"), key="reg_display_name", max_chars=80)
                    reg_password = st.text_input(auth_text(language, "password"), type="password", key="reg_password", max_chars=128)
                    reg_confirm = st.text_input(auth_text(language, "confirm_password"), type="password", key="reg_confirm_password", max_chars=128)
                    reg_submitted = st.form_submit_button(auth_text(language, "register_btn"), type="primary", use_container_width=True)
                if reg_submitted:
                    if reg_password != reg_confirm:
                        st.error(auth_text(language, "pw_mismatch"))
                    else:
                        try:
                            user = create_user(reg_username, reg_password, reg_display)
                        except RegistrationError as exc:
                            st.error(str(exc))
                        else:
                            assign_user_role(user_id=user.id, role=selected_role, assigned_by="self_registration")
                            clear_per_user_session_state(st.session_state)
                            st.session_state["auth_session_token"] = create_session(user.id)
                            st.session_state["effective_role"] = selected_role
                            st.session_state["page"] = "overview"
                            if selected_role == "government_officer":
                                st.session_state["app_mode"] = "govt_portal"
                            elif selected_role == "extension_worker":
                                st.session_state["app_mode"] = "extension_portal"
                            else:
                                st.session_state["app_mode"] = "farmer_platform"
                            st.success(auth_text(language, "reg_success"))
                            st.rerun()
        else:
            st.info(auth_text(language, "reg_disabled"))

        st.markdown(f'<p class="login-terms">{escape(auth_text(language, "terms_footer"))}</p>', unsafe_allow_html=True)
        with st.expander(auth_text(language, "terms_title"), expanded=False):
            st.markdown(auth_text(language, "terms_body"))
        st.caption(auth_text(language, "security_note"))
