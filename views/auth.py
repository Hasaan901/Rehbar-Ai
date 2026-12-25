"""Refined Agri-Tech Editorial split-screen Landing, Login & Role Entry view."""
from __future__ import annotations

from html import escape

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
from services.rbac import assign_user_role, get_effective_role
from ui.components import render_language_picker
from ui.translations import canonical_language, is_rtl

_ROLE_LABELS = {
    "farmer": {"en": "Farmer", "ur": "کسان", "pa": "کسان"},
    "extension_worker": {"en": "Extension worker", "ur": "زرعی کارکن", "pa": "زرعی ورکر"},
    "government_officer": {"en": "Government officer", "ur": "سرکاری افسر", "pa": "سرکاری افسر"},
}
_DEMO_ROLE_LABEL = {"en": "Demo role", "ur": "ڈیمو کا کردار", "pa": "ڈیمو دا کردار"}


_COPY = {
    "en": {
        "brand": "Rehbar Ai",
        "eyebrow": "Punjab, Pakistan",
        "title": "Plan every season\nwith real evidence.",
        "subtitle": "Twenty years of NASA POWER climate data, crop guidance, and clear cost estimates.",
        "stat_1_val": "20 yrs",
        "stat_1_lbl": "Daily climate (2006–2025)",
        "stat_2_val": "3 districts",
        "stat_2_lbl": "Sheikhupura · Faisalabad · Bahawalpur",
        "stat_3_val": "Local-first",
        "stat_3_lbl": "Private per-account data",
        "form_heading": "Welcome back",
        "form_sub": "Sign in to your farm workspace.",
        "role_heading": "Workspace role",
        "tab_login": "Sign in",
        "tab_register": "Create account",
        "username": "Username",
        "display_name": "Full name",
        "password": "Password",
        "confirm_password": "Confirm password",
        "login_btn": "Continue to workspace",
        "register_btn": "Create account",
        "reg_disabled": "Self-registration is disabled on this deployment. Ask your administrator for an account.",
        "auth_error": "Invalid username or password.",
        "pw_mismatch": "Passwords do not match.",
        "reg_success": "Account created. You are now signed in.",
        "logout_btn": "Sign out",
        "signed_in_as": "Signed in as",
        "terms_title": "Terms & Conditions",
        "terms_body": (
            "**Decision support only.** Rehbar Ai summarizes historical NASA POWER observations, registered crop references, "
            "and user-entered budgets. It does not replace a licensed agronomist or guarantee yields or prices.\n\n"
            "**No fabricated advice.** When required inputs are missing or stale, the app abstains instead of guessing.\n\n"
            "**Privacy.** Farm profiles, budgets, and conversations are isolated to your account and are never sold or shared."
        ),
        "terms_footer": "By continuing, you agree to the Rehbar Ai Terms & Conditions.",
        "demo_btn": "Explore demo",
        "demo_note": "Try the workspace with sample data from a 3.5-acre farm in Sheikhupura.",
    },
    "ur": {
        "brand": "Rehbar Ai",
        "eyebrow": "پنجاب، پاکستان",
        "title": "ہر موسم کی منصوبہ بندی،\nٹھوس شواہد کے ساتھ۔",
        "subtitle": "20 سال کا NASA POWER موسمی ڈیٹا، فصلوں کی گردش اور واضح معاشی حساب — صرف آپ کے فارم کے لیے۔",
        "stat_1_val": "20 سال",
        "stat_1_lbl": "روزانہ موسم (2006–2025)",
        "stat_2_val": "3 اضلاع",
        "stat_2_lbl": "شیخوپورہ · فیصل آباد · بہاولپور",
        "stat_3_val": "مکمل رازداری",
        "stat_3_lbl": "صرف آپ کے اکاؤنٹ تک محدود",
        "form_heading": "خوش آمدید",
        "form_sub": "اپنے فارم ورک اسپیس میں داخل ہوں۔",
        "role_heading": "ورک اسپیس کردار",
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
        "terms_title": "شرائط و ضوابط",
        "terms_body": (
            "**صرف فیصلہ سازی میں معاونت۔** رہبر تاریخی NASA POWER مشاہدات، فصل حوالہ جات اور آپ کے درج کردہ بجٹ کا خلاصہ پیش کرتا ہے۔ "
            "یہ ماہر زرعی مشورے کا متبادل نہیں اور پیداوار یا قیمت کی ضمانت نہیں دیتا۔\n\n"
            "**اندازے سے پرہیز۔** ضروری ڈیٹا نامکمل یا پرانا ہونے پر نظام صاف انکار کرتا ہے۔\n\n"
            "**رازداری۔** آپ کا تمام ڈیٹا صرف آپ کے اکاؤنٹ تک محدود رہتا ہے اور کبھی فروخت نہیں کیا جاتا۔"
        ),
        "terms_footer": "آگے بڑھ کر آپ رہبر کی شرائط و ضوابط سے اتفاق کرتے ہیں۔",
        "demo_btn": "ڈیمو دیکھیں",
        "demo_note": "شیخوپورہ کے 3.5 ایکڑ مثالی کھیت کا مکمل ڈیمو فوراً کھل جائے گا۔",
    },
    "pa": {
        "brand": "Rehbar Ai",
        "eyebrow": "پنجاب، پاکستان",
        "title": "ہر موسم دی منصوبہ بندی،\nپکے ثبوتاں دے نال۔",
        "subtitle": "20 سال دا موسم، فصلاں دی رہنمائی تے خرچے دا حساب۔",
        "stat_1_val": "20 سال",
        "stat_1_lbl": "روزانہ موسم (2006–2025)",
        "stat_2_val": "3 ضلعے",
        "stat_2_lbl": "شیخوپورہ · فیصل آباد · بہاولپور",
        "stat_3_val": "پکی رازداری",
        "stat_3_lbl": "صرف تہاڈے اکاؤنٹ واسطے",
        "form_heading": "جی آیاں نوں",
        "form_sub": "اپنے کھیت دے ورک اسپیس وچ آؤ۔",
        "role_heading": "ورک اسپیس کردار",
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
        "terms_title": "شرائط تے رازداری",
        "terms_body": (
            "**صرف فیصلہ سازی دی مدد۔** رہبر پچھلے NASA POWER ڈیٹا، فصل حوالہ جات تے تہاڈے دتے بجٹ دا خلاصہ دیندا اے۔ "
            "ایہہ ماہر زرعی مشورے دا بدل نئیں۔\n\n"
            "**اندازے توں بچاؤ۔** ڈیٹا ادھورا یا پرانا ہون تے نظام صاف دسدا اے۔\n\n"
            "**رازداری۔** تہاڈا ڈیٹا صرف تہاڈے اکاؤنٹ واسطے رہندا اے۔"
        ),
        "terms_footer": "اگے ودھ کے تسیں رہبر دیاں شرائط نال متفق او۔",
        "demo_btn": "ڈیمو ویکھو",
        "demo_note": "شیخوپورہ دے 3.5 ایکڑ مثالی کھیت دا مکمل ڈیمو فوراں کھل جائے گا۔",
    },
}


def auth_text(language: str, key: str) -> str:
    lang = canonical_language(language)
    return _COPY.get(lang, _COPY["en"])[key]


def _set_post_login_route(role: str, *, is_new_signup: bool = False) -> None:
    st.session_state["effective_role"] = role
    st.session_state["page"] = "overview"
    if role == "government_officer":
        st.session_state["app_mode"] = "govt_portal"
    elif role == "extension_worker":
        st.session_state["app_mode"] = "extension_portal"
    elif is_new_signup:
        st.session_state["app_mode"] = "welcome_assistant"
    else:
        st.session_state["app_mode"] = "farmer_platform"
        st.session_state["show_welcome_popup"] = True


def _role_picker(label: str, lang: str, key: str) -> str:
    return st.selectbox(label, tuple(_ROLE_LABELS), format_func=lambda role: _ROLE_LABELS[role][lang], key=key)


def _render_sign_in(language: str) -> None:
    with st.form("kisan_login_form", clear_on_submit=False, border=False):
        username = st.text_input(auth_text(language, "username"), key="login_username", max_chars=32)
        password = st.text_input(auth_text(language, "password"), type="password", key="login_password", max_chars=128)
        if st.form_submit_button(auth_text(language, "login_btn"), type="primary", width="stretch"):
            try:
                user = authenticate_user(username, password)
            except AuthError:
                st.error(auth_text(language, "auth_error"))
            else:
                clear_per_user_session_state(st.session_state)
                st.session_state["auth_session_token"] = create_session(user.id)
                _set_post_login_route(get_effective_role(user))
                st.rerun()


def _render_registration(language: str, lang: str) -> None:
    with st.form("kisan_register_form", clear_on_submit=False, border=False):
        role = _role_picker(auth_text(language, "role_heading"), lang, "registration_role")
        username = st.text_input(auth_text(language, "username"), key="reg_username", max_chars=32)
        display_name = st.text_input(auth_text(language, "display_name"), key="reg_display_name", max_chars=80)
        password = st.text_input(auth_text(language, "password"), type="password", key="reg_password", max_chars=128)
        confirm = st.text_input(auth_text(language, "confirm_password"), type="password", key="reg_confirm_password", max_chars=128)
        if st.form_submit_button(auth_text(language, "register_btn"), type="primary", width="stretch"):
            if password != confirm:
                st.error(auth_text(language, "pw_mismatch"))
                return
            try:
                user = create_user(username, password, display_name)
            except RegistrationError as exc:
                st.error(str(exc))
                return
            assign_user_role(user_id=user.id, role=role, assigned_by="self_registration")
            clear_per_user_session_state(st.session_state)
            st.session_state["auth_session_token"] = create_session(user.id)
            _set_post_login_route(role, is_new_signup=True)
            st.rerun()


def _render_demo(language: str, lang: str) -> None:
    with st.container(key="landing_demo"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            explore = st.button(auth_text(language, "demo_btn"), key="kisan_demo_login_btn", width="stretch")
            with st.popover(_DEMO_ROLE_LABEL[lang]):
                role = _role_picker(_DEMO_ROLE_LABEL[lang], lang, "demo_role")
        if explore:
            try:
                demo_user = get_or_create_demo_user()
            except AuthError as exc:
                st.error(str(exc))
            else:
                clear_per_user_session_state(st.session_state)
                st.session_state["auth_session_token"] = create_session(demo_user.id)
                _set_post_login_route(role)
                try:
                    load_full_demo_workspace(st.session_state, owner_id=demo_user.id)
                except Exception:
                    pass
                st.rerun()
        st.caption(auth_text(language, "demo_note"))


def render_login(language: str) -> None:
    lang = canonical_language(language)
    direction = "rtl" if is_rtl(language) else "ltr"
    copy = _COPY[lang]
    with st.container(key="landing"):
        with st.container(key="landing_hero"):
            st.html(
                f'<section class="landing-hero" lang="{lang}" dir="{direction}" aria-labelledby="landing-title">'
                f'<p class="landing-brand">{escape(copy["brand"])} <span>{escape(copy["eyebrow"])}</span></p>'
                f'<h1 id="landing-title">{escape(copy["title"])}</h1>'
                f'<p class="landing-description">{escape(copy["subtitle"])}</p></section>'
            )
        with st.container(key="landing_account"):
            render_language_picker(language, "public_language")
            st.html(
                f'<div class="landing-account-title" lang="{lang}" dir="{direction}">'
                f'<h2>{escape(copy["form_heading"])}</h2><p>{escape(copy["form_sub"])}</p></div>'
            )
            if config.ALLOW_SELF_REGISTRATION:
                sign_in, register = st.tabs([copy["tab_login"], copy["tab_register"]])
                with sign_in:
                    _render_sign_in(language)
                    if config.ALLOW_DEMO_LOGIN:
                        _render_demo(language, lang)
                with register:
                    _render_registration(language, lang)
            else:
                _render_sign_in(language)
                if config.ALLOW_DEMO_LOGIN:
                    _render_demo(language, lang)
                st.caption(copy["reg_disabled"])
            st.caption(copy["terms_footer"])
            with st.expander(copy["terms_title"]):
                st.markdown(copy["terms_body"])
        with st.container(key="landing_evidence"):
            evidence = "".join(
                f'<div><dt>{escape(copy[f"stat_{index}_val"])}</dt>'
                f'<dd>{escape(copy[f"stat_{index}_lbl"])}</dd></div>'
                for index in (1, 2, 3)
            )
            st.html(f'<dl class="landing-evidence" lang="{lang}" dir="{direction}">{evidence}</dl>')
