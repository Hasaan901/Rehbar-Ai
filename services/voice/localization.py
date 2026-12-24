"""Spoken prompt localization and quantity formatting for Urdu and Punjabi Shahmukhi (M11-C).

Never mixes Eastern Punjabi Gurmukhi with Pakistani Punjabi Shahmukhi.
Ensures numerical quantities, units, and negative statements are preserved explicitly.
"""
from __future__ import annotations

from models.voice import VoiceLanguage

SPOKEN_PROMPTS: dict[VoiceLanguage, dict[str, str]] = {
    "ur": {
        "welcome": "رہبر میں خوش آمدید۔ آپ اردو یا پنجابی میں بات کر سکتے ہیں۔",
        "ask_farm_name": "اپنے فارم کا نام بتائیں۔",
        "ask_district": "آپ کا فارم کس ضلع میں ہے؟ شیخوپورہ، فیصل آباد، یا بہاولپور؟",
        "ask_acreage": "آپ کی زمین کتنے ایکڑ یا کنال ہے؟",
        "ask_previous_crop": "پچھلی فصل کون سی تھی؟ گندم، چنا، سرسوں، چاول، مکئی، مونگ، خالی زمین، یا معلوم نہیں؟",
        "ask_next_season": "اگلا موسم کون سا ہے؟ ربیع یا خریف؟",
        "ask_irrigation": "آبپاشی کی سہولت کیسی ہے؟ بارانی، محدود، پکی آبپاشی، یا معلوم نہیں؟",
        "ask_soil_texture": "مٹی کی قسم کون سی ہے؟ ریتلی، میرا، چکنی، یا معلوم نہیں؟",
        "ask_budget": "اس موسم کے لیے کل فارم کا بجٹ کتنے روپے ہے؟ صفر روپے بھی درست ہے۔",
        "ask_soil_ph": "اگر مٹی کا ٹیسٹ ہوا ہے تو پی ایچ بتائیں، ورنہ کہیں نہیں یا معلوم نہیں۔",
        "confirm_profile": "براہِ کرم تصدیق کریں: {summary}۔ کیا یہ معلومات محفوظ کر دوں؟ ہاں یا نہیں کہیں۔",
        "profile_saved": "آپ کا فارم پروفائل کامیابی سے محفوظ ہو گیا ہے اور اب فعال فارم ہے۔",
        "profile_cancelled": "کوئی معلومات محفوظ نہیں کی گئیں۔ آپ دوبارہ شروع کر سکتے ہیں۔",
        "missing_evidence": "ابھی شواہد مکمل نہیں ہیں: {missing}۔ اس لیے میں اندازے سے جواب نہیں دے سکتا۔",
        "uncertainty": "مجھے آپ کی بات واضح سمجھ نہیں آئی۔ براہِ کرم دوبارہ واضح بولیں۔",
        "abstention": "موجودہ شواہد اس درجہ بندی کی حمایت نہیں کرتے، اس لیے میں کسی ایک فصل کی سفارش نہیں کر رہا۔",
        "error_generic": "معاف کیجیے، اس وقت یہ عمل مکمل نہیں ہو سکا۔ براہِ کرم دوبارہ کوشش کریں۔",
        "tts_unavailable": "اس ڈیوائس پر آواز میں جواب دستیاب نہیں ہے؛ تحریری جواب دکھایا جا رہا ہے۔",
    },
    "pa": {
        "welcome": "رہبر وچ جی آیاں نوں۔ تسیں اردو یا پنجابی وچ گل کر سکدے او۔",
        "ask_farm_name": "اپنے کھیت دا ناں دسو۔",
        "ask_district": "تہاڈا کھیت کیہڑے ضلعے وچ اے؟ شیخوپورہ، فیصل آباد، یا بہاولپور؟",
        "ask_acreage": "تہاڈی زمین کنے ایکڑ یا کنال اے؟",
        "ask_previous_crop": "پچھلی فصل کیہڑی سی؟ کنک، چھولے، سرہوں، جھونا، مکئی، مونگ، ویہلا، یا پتا نہیں؟",
        "ask_next_season": "اگلا موسم کیہڑا اے؟ ربیع یا خریف؟",
        "ask_irrigation": "آبپاشی دی سہولت کیہو جیہی اے؟ بارانی، تھوڑی، پکی آبپاشی، یا پتا نہیں؟",
        "ask_soil_texture": "مٹی دی قسم کیہڑی اے؟ ریتیلی، میرا، چکنی، یا پتا نہیں؟",
        "ask_budget": "ایس موسم لئی سارے کھیت دا کل بجٹ کنے روپے اے؟ صفر روپے وی ٹھیک اے۔",
        "ask_soil_ph": "جے مٹی دا ٹیسٹ ہویا اے تے پی ایچ دسو، نئیں تے آکھو نئیں یا پتا نہیں۔",
        "confirm_profile": "مہربانی کر کے پکا کرو: {summary}۔ کیہ ایہہ معلومات محفوظ کر دیواں؟ ہاں یا نہیں آکھو۔",
        "profile_saved": "تہاڈا کھیت پروفائل محفوظ ہو گیا اے تے ہن فعال کھیت اے۔",
        "profile_cancelled": "کوئی معلومات محفوظ نہیں کیتیاں گئیاں۔ تسیں فیر شروع کر سکدے او۔",
        "missing_evidence": "ہالے ثبوت پورے نہیں نیں: {missing}۔ ایس لئی میں اندازے نال جواب نہیں دے سکدا۔",
        "uncertainty": "مینوں تہاڈی گل صاف سمجھ نہیں آئی۔ مہربانی کر کے فیر صاف بولو۔",
        "abstention": "موجودہ ثبوت ایس درجہ بندی دی حمایت نہیں کردے، ایس لئی میں کسے اک فصل دی سفارش نہیں کردا۔",
        "error_generic": "معافی چاہندا آں، ایس ویلے ایہہ کم پورا نہیں ہو سکیا۔ فیر کوشش کرو۔",
        "tts_unavailable": "ایس ڈیوائس تے آواز وچ جواب موجود نہیں؛ لکھت وچ جواب وکھایا جا رہیا اے۔",
    },
}

_UNIT_LABELS: dict[VoiceLanguage, dict[str, str]] = {
    "ur": {"acre": "ایکڑ", "acres": "ایکڑ", "kanal": "کنال", "pkr": "روپے", "mm": "ملی میٹر", "c": "ڈگری سینٹی گریڈ"},
    "pa": {"acre": "ایکڑ", "acres": "ایکڑ", "kanal": "کنال", "pkr": "روپے", "mm": "ملی میٹر", "c": "ڈگری سینٹی گریڈ"},
}


def get_spoken_prompt(language: VoiceLanguage, key: str, **kwargs: object) -> str:
    """Resolve a localized spoken prompt string with explicit placeholder substitution."""
    prompts = SPOKEN_PROMPTS[language]
    if key not in prompts:
        raise KeyError(f"Missing spoken prompt key '{key}' for language '{language}'")
    template = prompts[key]
    return template.format(**kwargs) if kwargs else template


def format_spoken_quantity(value: object, unit: str, language: VoiceLanguage) -> str:
    """Format a numerical quantity with its localized spoken unit."""
    unit_key = unit.lower().strip()
    label = _UNIT_LABELS[language].get(unit_key, unit)
    return f"{value} {label}"


def ensure_negative_clarity(text: str, *, is_negative: bool, language: VoiceLanguage) -> str:
    """Ensure negative statements keep an explicit negation marker in spoken output."""
    cleaned = (text or "").strip()
    if not is_negative:
        return cleaned
    neg_markers = ("نہیں", "نئیں", "ناں", "بغیر", "نہ")
    if any(m in cleaned for m in neg_markers):
        return cleaned
    prefix = "نہیں — " if language == "ur" else "نئیں — "
    return f"{prefix}{cleaned}"
