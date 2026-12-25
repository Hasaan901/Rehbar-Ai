"""Refined Agri-Tech Editorial split-screen Landing, Login & Role Entry view."""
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
from services.rbac import assign_user_role, get_effective_role
from ui.translations import canonical_language, is_rtl

_HERO_PATH = Path(__file__).resolve().parents[1] / "assets" / "login_hero.jpg"

_BRAND_MARK_SVG = (
    '<svg width="34" height="34" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
    '<rect width="36" height="36" rx="10" fill="rgba(250,248,243,0.14)" stroke="rgba(217,196,152,0.55)" stroke-width="1"/>'
    '<path d="M18 26.5V12.5" stroke="#FAF8F3" stroke-width="2" stroke-linecap="round"/>'
    '<path d="M18 19.2C14.3 19.2 11.6 16.6 11.6 12.9C15.2 12.9 18 15.5 18 19.2Z" stroke="#FAF8F3" stroke-width="1.8" stroke-linejoin="round"/>'
    '<path d="M18 16.1C21.7 16.1 24.4 13.5 24.4 9.8C20.8 9.8 18 12.4 18 16.1Z" fill="#D9C498"/>'
    '<path d="M12.5 26.5H23.5" stroke="#D9C498" stroke-width="2" stroke-linecap="round"/>'
    '</svg>'
)

_ROLE_ITEMS = (
    (
        "farmer",
        {
            "en": ("Farmer", "Field plans & climate"),
            "ur": ("کسان", "کھیت منصوبہ اور موسم"),
            "pa": ("کسان", "کھیت پلان تے موسم"),
        },
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22V8"/><path d="M12 14c-4.5 0-7-2.6-7-7 4.4 0 7 2.5 7 7Z"/><path d="M12 11c4.5 0 7-2.6 7-7-4.4 0-7 2.5-7 7Z"/><path d="M7 22h10"/></svg>',
    ),
    (
        "extension_worker",
        {
            "en": ("Extension", "Advisory & field visits"),
            "ur": ("زرعی کارکن", "رہنمائی اور فیلڈ وزٹ"),
            "pa": ("زرعی ورکر", "رہنمائی تے فیلڈ وزٹ"),
        },
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M19 8v6"/><path d="M22 11h-6"/></svg>',
    ),
    (
        "government_officer",
        {
            "en": ("Officer", "District oversight"),
            "ur": ("سرکاری افسر", "ضلعی نگرانی"),
            "pa": ("سرکاری افسر", "ضلعی نگرانی"),
        },
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 21h18"/><path d="M5 21V9l7-5 7 5v12"/><path d="M9 21v-6h6v6"/></svg>',
    ),
)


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
        "brand_sub": "Agricultural Intelligence",
        "eyebrow": "Punjab, Pakistan",
        "kicker": "Evidence-led Agronomy",
        "title": "Plan every season\nwith real evidence.",
        "subtitle": "Twenty years of NASA POWER climate baselines, deterministic crop rotations, and clear seasonal economics — private to your farm.",
        "stat_1_val": "20 yrs",
        "stat_1_lbl": "Daily climate (2006–2025)",
        "stat_2_val": "3 districts",
        "stat_2_lbl": "Sheikhupura · Faisalabad · Bahawalpur",
        "stat_3_val": "Local-first",
        "stat_3_lbl": "Private per-account data",
        "form_heading": "Welcome back",
        "form_sub": "Choose your workspace role and sign in to continue.",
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
        "security_note": "Salted scrypt passwords · SHA-256 session tokens · Zero data resale.",
        "terms_title": "Terms & Conditions",
        "terms_body": (
            "**Decision support only.** Rehbar Ai summarizes historical NASA POWER observations, registered crop references, "
            "and user-entered budgets. It does not replace a licensed agronomist or guarantee yields or prices.\n\n"
            "**No fabricated advice.** When required inputs are missing or stale, the app abstains instead of guessing.\n\n"
            "**Privacy.** Farm profiles, budgets, and conversations are isolated to your account and are never sold or shared."
        ),
        "terms_footer": "By continuing, you agree to the Rehbar Ai Terms & Conditions.",
        "demo_kicker": "Instant preview",
        "demo_btn": "One-Click Judge Demo (No Signup)",
        "demo_note": "Opens a preloaded 3.5-acre Sheikhupura sandbox with sample climate, crop, and budget data.",
        "demo_sep": "or explore instantly",
    },
    "ur": {
        "brand": "Rehbar Ai",
        "brand_sub": "زرعی ذہانت کا نظام",
        "eyebrow": "پنجاب، پاکستان",
        "kicker": "شواہد پر مبنی کاشتکاری",
        "title": "ہر موسم کی منصوبہ بندی،\nٹھوس شواہد کے ساتھ۔",
        "subtitle": "20 سال کا NASA POWER موسمی ڈیٹا، فصلوں کی گردش اور واضح معاشی حساب — صرف آپ کے فارم کے لیے۔",
        "stat_1_val": "20 سال",
        "stat_1_lbl": "روزانہ موسم (2006–2025)",
        "stat_2_val": "3 اضلاع",
        "stat_2_lbl": "شیخوپورہ · فیصل آباد · بہاولپور",
        "stat_3_val": "مکمل رازداری",
        "stat_3_lbl": "صرف آپ کے اکاؤنٹ تک محدود",
        "form_heading": "خوش آمدید",
        "form_sub": "اپنا کردار منتخب کریں اور اپنے ورک اسپیس میں داخل ہوں۔",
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
        "security_note": "پاس ورڈ scrypt اور سیشن SHA-256 سے محفوظ ہیں۔",
        "terms_title": "شرائط و ضوابط",
        "terms_body": (
            "**صرف فیصلہ سازی میں معاونت۔** رہبر تاریخی NASA POWER مشاہدات، فصل حوالہ جات اور آپ کے درج کردہ بجٹ کا خلاصہ پیش کرتا ہے۔ "
            "یہ ماہر زرعی مشورے کا متبادل نہیں اور پیداوار یا قیمت کی ضمانت نہیں دیتا۔\n\n"
            "**اندازے سے پرہیز۔** ضروری ڈیٹا نامکمل یا پرانا ہونے پر نظام صاف انکار کرتا ہے۔\n\n"
            "**رازداری۔** آپ کا تمام ڈیٹا صرف آپ کے اکاؤنٹ تک محدود رہتا ہے اور کبھی فروخت نہیں کیا جاتا۔"
        ),
        "terms_footer": "آگے بڑھ کر آپ رہبر کی شرائط و ضوابط سے اتفاق کرتے ہیں۔",
        "demo_kicker": "فوری جائزہ",
        "demo_btn": "جج ڈیمو میں فوری داخل ہوں (بغیر اکاؤنٹ)",
        "demo_note": "شیخوپورہ کے 3.5 ایکڑ مثالی کھیت کا مکمل ڈیمو فوراً کھل جائے گا۔",
        "demo_sep": "یا فوری ڈیمو دیکھیں",
    },
    "pa": {
        "brand": "Rehbar Ai",
        "brand_sub": "زرعی سمجھ بوجھ",
        "eyebrow": "پنجاب، پاکستان",
        "kicker": "پکے ثبوتاں نال کاشتکاری",
        "title": "ہر موسم دی منصوبہ بندی،\nپکے ثبوتاں دے نال۔",
        "subtitle": "20 سال دا NASA POWER موسمی ڈیٹا، فصلاں دی واری تے صاف حساب کتاب — صرف تہاڈے کھیت لئی۔",
        "stat_1_val": "20 سال",
        "stat_1_lbl": "روزانہ موسم (2006–2025)",
        "stat_2_val": "3 ضلعے",
        "stat_2_lbl": "شیخوپورہ · فیصل آباد · بہاولپور",
        "stat_3_val": "پکی رازداری",
        "stat_3_lbl": "صرف تہاڈے اکاؤنٹ واسطے",
        "form_heading": "جی آیاں نوں",
        "form_sub": "اپنا کردار چنو تے اپنے ورک اسپیس وچ آؤ۔",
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
        "security_note": "پاس ورڈ scrypt تے سیشن SHA-256 نال محفوظ نیں۔",
        "terms_title": "شرائط تے رازداری",
        "terms_body": (
            "**صرف فیصلہ سازی دی مدد۔** رہبر پچھلے NASA POWER ڈیٹا، فصل حوالہ جات تے تہاڈے دتے بجٹ دا خلاصہ دیندا اے۔ "
            "ایہہ ماہر زرعی مشورے دا بدل نئیں۔\n\n"
            "**اندازے توں بچاؤ۔** ڈیٹا ادھورا یا پرانا ہون تے نظام صاف دسدا اے۔\n\n"
            "**رازداری۔** تہاڈا ڈیٹا صرف تہاڈے اکاؤنٹ واسطے رہندا اے۔"
        ),
        "terms_footer": "اگے ودھ کے تسیں رہبر دیاں شرائط نال متفق او۔",
        "demo_kicker": "فوری جھلک",
        "demo_btn": "جج ڈیمو وچ فوری آؤ (بنا اکاؤنٹ)",
        "demo_note": "شیخوپورہ دے 3.5 ایکڑ مثالی کھیت دا مکمل ڈیمو فوراں کھل جائے گا۔",
        "demo_sep": "یا فوراں ڈیمو ویکھو",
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


def render_login(language: str) -> None:
    lang_code = canonical_language(language)
    rtl = is_rtl(language)
    direction = "rtl" if rtl else "ltr"
    align = "right" if rtl else "left"
    font_rtl = '"Noto Nastaliq Urdu","Geeza Pro",Tahoma,sans-serif'
    font_display = font_rtl if rtl else '"Iowan Old Style","Palatino Linotype","Book Antiqua",Georgia,serif'
    font_body = font_rtl if rtl else '-apple-system,BlinkMacSystemFont,"Segoe UI","Inter",sans-serif'
    hero_uri = _hero_data_uri()
    bg_css = (
        f'background-image: linear-gradient(180deg, rgba(14,43,33,0.46) 0%, rgba(14,43,33,0.14) 38%, rgba(14,43,33,0.82) 78%, rgba(10,31,24,0.94) 100%), url("{hero_uri}");'
        f'background-size: cover; background-position: center;'
        if hero_uri
        else "background: linear-gradient(155deg, #0E2B21 0%, #143E30 58%, #215742 100%);"
    )

    st.markdown(
        f"""
        <style>
        /* Editorial full-bleed canvas exclusively on Landing / Login */
        [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"],
        header[data-testid="stHeader"] {{ display: none !important; }}
        .stApp {{ background: #FAF8F3 !important; }}
        [data-testid="stMainBlockContainer"] {{
            max-width: 1320px !important;
            padding: 1.5rem 2rem 1.4rem !important;
        }}

        /* Left Photographic Editorial Panel */
        .photo-panel {{
            {bg_css}
            border-radius: 22px;
            min-height: 82vh;
            padding: 2.2rem 2.4rem;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            color: #FAF8F3;
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
            border: 1px solid rgba(217, 196, 152, 0.24);
            box-shadow: 0 24px 60px rgba(14, 43, 33, 0.20);
            position: relative;
            overflow: hidden;
            animation: rhFadeInUp 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
        }}
        .photo-panel::after {{
            content: "";
            position: absolute;
            inset: 0;
            border-radius: 22px;
            pointer-events: none;
            box-shadow: inset 0 1px 0 rgba(255,255,255,0.18);
        }}
        .photo-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
        }}
        .photo-brand-wrap {{
            display: flex;
            align-items: center;
            gap: 0.72rem;
        }}
        .photo-brand {{
            font-family: "Iowan Old Style","Palatino Linotype",Georgia,serif;
            font-size: 1.3rem;
            font-weight: 600;
            letter-spacing: -0.015em;
            color: #FAF8F3;
            line-height: 1.1;
        }}
        .photo-brand-sub {{
            font-size: 0.66rem;
            letter-spacing: {"0" if rtl else "0.12em"};
            text-transform: {"none" if rtl else "uppercase"};
            color: #D9C498;
            margin-top: 2px;
        }}
        .photo-loc {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.72rem;
            font-weight: 600;
            color: #FAF8F3;
            background: rgba(14, 43, 33, 0.46);
            border: 1px solid rgba(217, 196, 152, 0.42);
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            padding: 0.36rem 0.78rem;
            border-radius: 999px;
            letter-spacing: {"0" if rtl else "0.08em"};
            text-transform: {"none" if rtl else "uppercase"};
        }}
        .photo-loc-dot {{
            width: 6px; height: 6px; border-radius: 999px; background: #D9C498;
        }}
        .photo-kicker {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: {"0" if rtl else "0.14em"};
            text-transform: {"none" if rtl else "uppercase"};
            color: #E3CE9E;
            margin-bottom: 0.85rem;
        }}
        .photo-kicker::before {{
            content: "";
            width: 22px;
            height: 1.5px;
            background: #D9C498;
            display: inline-block;
        }}
        .photo-headline {{
            font-family: {font_display};
            font-size: clamp(2.15rem, 3.6vw, 3.2rem);
            font-weight: 600;
            color: #FFFFFF;
            line-height: {"1.8" if rtl else "1.06"};
            letter-spacing: {"0" if rtl else "-0.025em"};
            white-space: pre-line;
            margin: 0 0 0.95rem;
            text-shadow: 0 4px 20px rgba(0,0,0,0.32);
        }}
        .photo-sub {{
            font-size: 0.96rem;
            color: rgba(250, 248, 243, 0.9);
            max-width: 48ch;
            line-height: {"1.9" if rtl else "1.62"};
            margin: 0 0 1.6rem;
        }}
        .photo-evidence-bar {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.9rem;
            background: rgba(14, 43, 33, 0.52);
            border: 1px solid rgba(250, 248, 243, 0.16);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border-radius: 14px;
            padding: 0.95rem 1.15rem;
        }}
        .photo-stat-val {{
            font-family: {font_display};
            font-size: 1.08rem;
            font-weight: 600;
            color: #FAF8F3;
            line-height: 1.2;
        }}
        .photo-stat-lbl {{
            font-size: 0.72rem;
            color: rgba(232, 240, 227, 0.82);
            margin-top: 0.18rem;
            line-height: 1.35;
        }}

        /* Right Auth Studio */
        .auth-studio-head {{
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
            margin: 1.15rem 0 0.85rem;
        }}
        .auth-studio-kicker {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.68rem;
            font-weight: 700;
            letter-spacing: {"0" if rtl else "0.12em"};
            text-transform: {"none" if rtl else "uppercase"};
            color: #8C6A43;
            margin-bottom: 0.35rem;
        }}
        .auth-studio-kicker::before {{
            content: "";
            width: 16px;
            height: 1.5px;
            background: #B0894C;
            display: inline-block;
        }}
        .auth-studio-head h2 {{
            font-family: {font_display} !important;
            color: #143E30 !important;
            font-size: 1.95rem !important;
            font-weight: 600 !important;
            line-height: {"1.6" if rtl else "1.12"} !important;
            letter-spacing: {"0" if rtl else "-0.02em"} !important;
            margin: 0 0 0.25rem !important;
        }}
        .auth-studio-head p {{
            color: #5C6B62;
            font-size: 0.88rem;
            margin: 0;
            line-height: {"1.75" if rtl else "1.5"};
        }}
        .role-section-label {{
            font-size: 0.68rem;
            font-weight: 700;
            color: #66756C;
            text-transform: {"none" if rtl else "uppercase"};
            letter-spacing: {"0" if rtl else "0.1em"};
            margin: 0.55rem 0 0.4rem;
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
        }}
        .rh-entry-role {{
            background: #FFFFFF;
            border: 1px solid #D6DFD1;
            border-radius: 12px;
            padding: 0.62rem 0.68rem 0.52rem;
            display: flex;
            flex-direction: column;
            gap: 0.22rem;
            min-height: 76px;
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
            box-shadow: 0 1px 3px rgba(14,43,33,0.03);
            transition: border-color 0.16s ease, box-shadow 0.16s ease;
        }}
        .rh-entry-role.is-active {{
            background: linear-gradient(180deg, #F3F7EF 0%, #FFFFFF 100%);
            border: 1.5px solid #143E30;
            box-shadow: 0 4px 14px rgba(20, 62, 48, 0.08);
        }}
        .rh-entry-role-top {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            color: #143E30;
        }}
        .rh-entry-role.is-active .rh-entry-role-top {{
            color: #143E30;
        }}
        .rh-entry-dot {{
            width: 7px; height: 7px; border-radius: 999px;
            background: #D6DFD1;
        }}
        .rh-entry-role.is-active .rh-entry-dot {{
            background: #B0894C;
            box-shadow: 0 0 0 3px rgba(176,137,76,0.2);
        }}
        .rh-entry-title {{
            font-size: 0.82rem;
            font-weight: 700;
            color: #143E30;
            line-height: 1.25;
        }}
        .rh-entry-sub {{
            font-size: 0.7rem;
            color: #66756C;
            line-height: 1.3;
        }}
        /* Compact role selector button underneath card */
        .role-btn-tight button {{
            min-height: 1.9rem !important;
            padding: 0.25rem 0.45rem !important;
            font-size: 0.74rem !important;
        }}

        [data-testid="stForm"] {{
            background: #FFFFFF;
            border: 1px solid #D6DFD1;
            border-radius: 16px;
            padding: 1.05rem 1.15rem 1.1rem;
            margin: 0.2rem 0 0.75rem !important;
            box-shadow: 0 6px 20px rgba(14, 43, 33, 0.04);
        }}
        [data-testid="stForm"] [data-baseweb="input"] {{
            border: 1px solid #CFD7CA !important;
            border-radius: 10px !important;
            background: #FAF8F3 !important;
        }}
        [data-testid="stForm"] [data-baseweb="input"]:focus-within {{
            border-color: #143E30 !important;
            background: #FFFFFF !important;
            box-shadow: 0 0 0 3px rgba(20,62,48,0.10) !important;
        }}
        [data-testid="stMain"] button[data-testid="stBaseButton-primary"],
        [data-testid="stMain"] button[data-testid="stBaseButton-secondary"],
        [data-testid="stFormSubmitButton"] button {{
            height: auto !important;
            min-height: 2.45rem !important;
            padding: 0.48rem 0.9rem !important;
            line-height: 1.25 !important;
            border-radius: 10px !important;
            margin: 0.1rem 0 !important;
        }}
        .demo-sep {{
            display: flex;
            align-items: center;
            gap: 0.75rem;
            margin: 0.7rem 0 0.55rem;
            color: #7A867E;
            font-size: 0.7rem;
            letter-spacing: {"0" if rtl else "0.08em"};
            text-transform: {"none" if rtl else "uppercase"};
            font-weight: 600;
        }}
        .demo-sep::before, .demo-sep::after {{
            content: ""; flex: 1; height: 1px; background: #DCE3D7;
        }}
        .demo-card-top {{
            background: linear-gradient(120deg, #F7F1E5 0%, #F2F6EE 100%);
            border: 1px solid rgba(176,137,76,0.34);
            border-radius: 12px;
            padding: 0.62rem 0.85rem;
            margin-bottom: 0.4rem;
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
        }}
        .demo-card-kicker {{
            font-size: 0.64rem;
            font-weight: 700;
            letter-spacing: {"0" if rtl else "0.1em"};
            text-transform: {"none" if rtl else "uppercase"};
            color: #8C6A43;
        }}
        .demo-card-note {{
            font-size: 0.76rem;
            color: #4F6056;
            margin-top: 0.15rem;
            line-height: 1.4;
        }}
        .login-terms {{
            font-size: 0.76rem;
            color: #66756C;
            margin-top: 0.65rem;
            direction: {direction};
            text-align: {align};
            font-family: {font_body};
        }}
        {"[data-testid='stMain'] label,[data-testid='stMain'] [data-testid='stAlert'],[data-testid='stMain'] [data-testid='stMarkdownContainer']{direction:rtl;text-align:right;}" if rtl else ""}
        @media (max-width: 960px) {{
            .photo-panel {{ min-height: 320px; padding: 1.45rem; margin-bottom: 1rem; border-radius: 16px; }}
            .photo-evidence-bar {{ grid-template-columns: 1fr; gap: 0.55rem; }}
            [data-testid="stMainBlockContainer"] {{ padding: 0.9rem 1rem !important; }}
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    left, right = st.columns([1.28, 1], gap="large")
    with left:
        st.markdown(
            f"""
            <div class="photo-panel">
              <div class="photo-top">
                <div class="photo-brand-wrap">
                  {_BRAND_MARK_SVG}
                  <div>
                    <div class="photo-brand">{escape(auth_text(language, "brand"))}</div>
                    <div class="photo-brand-sub">{escape(auth_text(language, "brand_sub"))}</div>
                  </div>
                </div>
                <div class="photo-loc"><span class="photo-loc-dot"></span>{escape(auth_text(language, "eyebrow"))}</div>
              </div>
              <div>
                <div class="photo-kicker">{escape(auth_text(language, "kicker"))}</div>
                <div class="photo-headline">{escape(auth_text(language, "title"))}</div>
                <p class="photo-sub">{escape(auth_text(language, "subtitle"))}</p>
                <div class="photo-evidence-bar">
                  <div>
                    <div class="photo-stat-val">{escape(auth_text(language, "stat_1_val"))}</div>
                    <div class="photo-stat-lbl">{escape(auth_text(language, "stat_1_lbl"))}</div>
                  </div>
                  <div>
                    <div class="photo-stat-val">{escape(auth_text(language, "stat_2_val"))}</div>
                    <div class="photo-stat-lbl">{escape(auth_text(language, "stat_2_lbl"))}</div>
                  </div>
                  <div>
                    <div class="photo-stat-val">{escape(auth_text(language, "stat_3_val"))}</div>
                    <div class="photo-stat-lbl">{escape(auth_text(language, "stat_3_lbl"))}</div>
                  </div>
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        # Language segmented switcher
        lc1, lc2, lc3 = st.columns(3, gap="small")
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
            <div class="auth-studio-head">
              <div class="auth-studio-kicker">{escape(auth_text(language, "brand"))}</div>
              <h2>{escape(auth_text(language, "form_heading"))}</h2>
              <p>{escape(auth_text(language, "form_sub"))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Interactive Role Entry cards
        if "landing_selected_role" not in st.session_state:
            st.session_state["landing_selected_role"] = "farmer"
        selected_role = st.session_state["landing_selected_role"]

        st.markdown(
            f'<div class="role-section-label">{escape(auth_text(language, "role_heading"))}</div>',
            unsafe_allow_html=True,
        )
        rcols = st.columns(3, gap="small")
        for rcol, (role_id, labels_map, icon_svg) in zip(rcols, _ROLE_ITEMS):
            r_title, r_sub = labels_map.get(lang_code, labels_map["en"])
            active = selected_role == role_id
            with rcol:
                st.markdown(
                    f'<div class="rh-entry-role {"is-active" if active else ""}">'
                    f'<div class="rh-entry-role-top">{icon_svg}<span class="rh-entry-dot"></span></div>'
                    f'<div class="rh-entry-title">{escape(r_title)}</div>'
                    f'<div class="rh-entry-sub">{escape(r_sub)}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                btn_lbl = ("✓ " if active else "") + r_title
                if st.button(
                    btn_lbl,
                    key=f"auth_role_{role_id}",
                    type="primary" if active else "secondary",
                    use_container_width=True,
                ):
                    st.session_state["landing_selected_role"] = role_id
                    st.rerun()

        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)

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
                    _set_post_login_route(get_effective_role(user))
                    st.rerun()
            if config.ALLOW_DEMO_LOGIN:
                st.markdown(
                    f'<div class="demo-sep">{escape(auth_text(language, "demo_sep"))}</div>',
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'<div class="demo-card-top">'
                    f'<div class="demo-card-kicker">{escape(auth_text(language, "demo_kicker"))}</div>'
                    f'<div class="demo-card-note">{escape(auth_text(language, "demo_note"))}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
                if st.button(auth_text(language, "demo_btn"), key="kisan_demo_login_btn", use_container_width=True):
                    try:
                        demo_user = get_or_create_demo_user()
                    except AuthError as exc:
                        st.error(str(exc))
                    else:
                        clear_per_user_session_state(st.session_state)
                        st.session_state["auth_session_token"] = create_session(demo_user.id)
                        _set_post_login_route(selected_role)
                        try:
                            load_full_demo_workspace(st.session_state, owner_id=demo_user.id)
                        except Exception:
                            pass
                        st.rerun()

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
                            _set_post_login_route(selected_role, is_new_signup=True)
                            st.success(auth_text(language, "reg_success"))
                            st.rerun()
        else:
            st.info(auth_text(language, "reg_disabled"))

        st.markdown(f'<p class="login-terms">{escape(auth_text(language, "terms_footer"))}</p>', unsafe_allow_html=True)
        with st.expander(auth_text(language, "terms_title"), expanded=False):
            st.markdown(auth_text(language, "terms_body"))
        st.caption(auth_text(language, "security_note"))
