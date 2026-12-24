"""Comprehensive QA test suite (110+ test cases) covering the full Kisan AI M01–M11 platform.

Verifies:
- 1-click demo workspace loader (idempotency, owner isolation, exact economics math, M07 evidence binding).
- Interactive Punjab NASA Climate-Shift Map baselines & monotonic warming calculations.
- Voice intent parsing across Urdu, Punjabi (Shahmukhi), English, mixed & phonetic Whisper outputs.
- Inline voice-fill field parsers & boundary/adversarial inputs.
- Licensing gates (CC-BY-NC-4.0 block, Punjabi non-substitution) & ASR registry metadata.
- WAV validation edge cases, uncertainty detection, and duplicate-digest guards.
"""
from __future__ import annotations

from decimal import Decimal
import pytest

import config
from models.voice import resolve_voice_language
from services.assistant_context import build_current_evidence
from services.assistant_workflow import explain
from services.auth import create_user
from services.demo_loader import DEMO_FARM_NAME, load_full_demo_workspace
from services.voice.asr import (
    ASR_MODEL_REGISTRY,
    assess_transcription_uncertainty,
)
from services.voice.audio import (
    compute_audio_digest,
    generate_test_wav,
    is_duplicate_submission,
    validate_wav_audio,
)
from services.voice.intent import normalize_digits, parse_voice_intent
from services.voice.localization import ensure_negative_clarity, format_spoken_quantity
from services.voice.tts import TransformersMMSTTSProvider
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from ui.voice_input import parse_field_value
from views.climate_map_widget import _load_district_baselines


# =====================================================================
# 1. 1-Click Demo Workspace Loader & Evidence Integration (12 cases)
# =====================================================================

def _setup_db(tmp_path, monkeypatch, name="qa.sqlite3"):
    db = tmp_path / name
    monkeypatch.setattr(config, "DATABASE_PATH", db)
    initialize_database(db)
    return db


def test_qa_demo_loader_creates_expected_profile(tmp_path, monkeypatch):
    db = _setup_db(tmp_path, monkeypatch)
    user = create_user("qa_u1", "QaPass!123", "QA Farmer", path=db)
    state: dict = {}
    info = load_full_demo_workspace(state, owner_id=user.id)
    assert info["farm_name"] == DEMO_FARM_NAME
    assert info["climate_available"] is True
    assert info["rotation_status"] == "unranked_evidence_first"
    assert info["economics_status"] == "valid"
    repo = FarmRepository(db, owner_id=user.id)
    active = repo.get_active_profile()
    assert active is not None and active.district_id == "sheikhupura"
    assert active.acreage == Decimal("3.5")
    assert active.seasonal_budget_pkr == 300000


def test_qa_demo_loader_is_idempotent_no_duplicate_farms(tmp_path, monkeypatch):
    db = _setup_db(tmp_path, monkeypatch)
    user = create_user("qa_u2", "QaPass!123", "QA Farmer 2", path=db)
    state: dict = {}
    first = load_full_demo_workspace(state, owner_id=user.id)
    second = load_full_demo_workspace(state, owner_id=user.id)
    assert first["farm_id"] == second["farm_id"]
    assert len(FarmRepository(db, owner_id=user.id).list_profiles()) == 1


def test_qa_demo_loader_isolates_two_users(tmp_path, monkeypatch):
    db = _setup_db(tmp_path, monkeypatch)
    ua = create_user("qa_a", "QaPass!123", "User A", path=db)
    ub = create_user("qa_b", "QaPass!123", "User B", path=db)
    info_a = load_full_demo_workspace({}, owner_id=ua.id)
    assert FarmRepository(db, owner_id=ub.id).list_profiles() == []
    info_b = load_full_demo_workspace({}, owner_id=ub.id)
    assert info_a["farm_id"] != info_b["farm_id"]
    assert len(FarmRepository(db, owner_id=ua.id).list_profiles()) == 1
    assert len(FarmRepository(db, owner_id=ub.id).list_profiles()) == 1


def test_qa_demo_loader_exact_wheat_economics_math(tmp_path, monkeypatch):
    db = _setup_db(tmp_path, monkeypatch)
    user = create_user("qa_econ", "QaPass!123", "Econ User", path=db)
    state: dict = {}
    load_full_demo_workspace(state, owner_id=user.id)
    metrics = state["economics_result"]["base"]["metrics"]
    assert Decimal(str(metrics["total_production_cost"]["value"])) == Decimal("262500")
    assert Decimal(str(metrics["total_expected_production"]["value"])) == Decimal("122.5")
    assert Decimal(str(metrics["total_gross_revenue"]["value"])) == Decimal("367500")
    assert Decimal(str(metrics["total_net_profit"]["value"])) == Decimal("105000")
    assert Decimal(str(metrics["roi_percent"]["value"])) == Decimal("40")
    assert Decimal(str(metrics["seasonal_budget_balance"]["value"])) == Decimal("37500")


@pytest.mark.parametrize(
    ("lang", "question"),
    [
        ("en", "What is the historical rainfall?"),
        ("ur", "تاریخی بارش کتنی ہے؟"),
        ("pa", "پچھلی بارش کنی اے؟"),
        ("en", "Why did crop rotation abstain?"),
        ("ur", "معاشی منافع کتنا ہے؟"),
        ("pa", "کھیت دا رقبہ کنا اے؟"),
    ],
)
def test_qa_demo_loader_evidence_answers_all_languages(tmp_path, monkeypatch, lang, question):
    db = _setup_db(tmp_path, monkeypatch)
    user = create_user("qa_ev", "QaPass!123", "EV User", path=db)
    state: dict = {}
    load_full_demo_workspace(state, owner_id=user.id)
    ev = build_current_evidence(state, database_path=str(db), owner_id=user.id)
    ans = explain(ev, question, lang, model_available=False)
    assert ans.text and len(ans.text) > 10
    assert ans.evidence_refs


def test_qa_demo_loader_binds_valid_fingerprints(tmp_path, monkeypatch):
    db = _setup_db(tmp_path, monkeypatch)
    user = create_user("qa_fp", "QaPass!123", "FP User", path=db)
    state: dict = {}
    load_full_demo_workspace(state, owner_id=user.id)
    assert len(state["rotation_result"]["input_fingerprint"]) == 64
    assert len(state["economics_fingerprint"]) == 64
    assert state["economics_stale"] is False


def test_qa_demo_loader_invalid_owner_rejected(tmp_path, monkeypatch):
    _setup_db(tmp_path, monkeypatch)
    with pytest.raises(Exception):
        load_full_demo_workspace({}, owner_id="nonexistent-owner-id")


# =====================================================================
# 2. Interactive Punjab NASA Climate-Shift Map Data (10 cases)
# =====================================================================

def test_qa_climate_map_loads_all_three_pilot_districts():
    rows = _load_district_baselines()
    ids = {r["district_id"] for r in rows}
    assert ids == {"sheikhupura", "faisalabad", "bahawalpur"}


@pytest.mark.parametrize("district_id", ["sheikhupura", "faisalabad", "bahawalpur"])
def test_qa_climate_map_coordinates_within_punjab_bounds(district_id):
    row = next(r for r in _load_district_baselines() if r["district_id"] == district_id)
    assert 27.5 <= row["lat"] <= 34.0
    assert 69.0 <= row["lon"] <= 76.0
    assert 15.0 <= row["mean_temp_c"] <= 35.0
    assert 50.0 <= row["annual_precip_mm"] <= 1500.0
    assert len(row["tmax_series"]) > 3000


@pytest.mark.parametrize("district_id", ["sheikhupura", "faisalabad", "bahawalpur"])
def test_qa_climate_map_heat_days_monotonic_with_warming(district_id):
    row = next(r for r in _load_district_baselines() if r["district_id"] == district_id)
    counts = [sum(1 for t in row["tmax_series"] if (t + d) >= 40.0) / row["years"] for d in (0.0, 1.0, 2.0, 3.0)]
    assert counts[0] <= counts[1] <= counts[2] <= counts[3]
    assert counts[3] >= counts[0]


@pytest.mark.parametrize("district_id", ["sheikhupura", "faisalabad", "bahawalpur"])
def test_qa_climate_map_years_positive(district_id):
    row = next(r for r in _load_district_baselines() if r["district_id"] == district_id)
    assert row["years"] >= 15


# =====================================================================
# 3. Multilingual Intent Parser & Phonetic Aliases (35 cases)
# =====================================================================

@pytest.mark.parametrize(
    ("text", "expected_district"),
    [
        ("Sheikhupura", "sheikhupura"),
        ("شیخوپورہ", "sheikhupura"),
        ("شیخو پورہ", "sheikhupura"),
        ("شے کو پولا", "sheikhupura"),
        ("شے خوکورہ", "sheikhupura"),
        ("شیکوپورا", "sheikhupura"),
        ("Faisalabad", "faisalabad"),
        ("فیصل آباد", "faisalabad"),
        ("فیصل اباد", "faisalabad"),
        ("لائل پور", "faisalabad"),
        ("Bahawalpur", "bahawalpur"),
        ("بہاولپور", "bahawalpur"),
        ("بہاول پور", "bahawalpur"),
        ("باولپور", "bahawalpur"),
    ],
)
def test_qa_intent_district_aliases(text, expected_district):
    assert parse_voice_intent(text).slots.get("district_id") == expected_district


@pytest.mark.parametrize(
    ("text", "expected_crop"),
    [
        ("wheat", "wheat"), ("گندم", "wheat"), ("کنک", "wheat"),
        ("chickpea", "chickpea"), ("چنا", "chickpea"), ("چھولے", "chickpea"),
        ("mustard", "mustard"), ("سرسوں", "mustard"), ("سرہوں", "mustard"),
        ("rice", "rice"), ("چاول", "rice"), ("جھونا", "rice"),
        ("maize", "maize"), ("مکئی", "maize"),
        ("mung bean", "mung_bean"), ("مونگ", "mung_bean"),
    ],
)
def test_qa_intent_crop_aliases(text, expected_crop):
    assert parse_voice_intent(text).slots.get("previous_crop") == expected_crop


@pytest.mark.parametrize(
    ("text", "expected_intent"),
    [
        ("تاریخی بارش کتنی ہوئی ہے؟", "query_climate"),
        ("weather forecast", "query_climate"),
        ("فصلوں کی گردش", "query_rotation"),
        ("منافع اور لاگت", "query_economics"),
        ("شواہد کی وضاحت", "query_evidence"),
        ("جی ہاں تصدیق", "confirm"),
        ("نہیں رد کرو", "cancel"),
        ("دوبارہ", "repeat"),
        ("   ", "unknown"),
    ],
)
def test_qa_intent_classification(text, expected_intent):
    assert parse_voice_intent(text).intent == expected_intent


def test_qa_possessive_mera_not_misclassified_as_loamy_soil():
    res = parse_voice_intent("میرا ضلع فیصل آباد ہے اور اگلا موسم خریف ہے")
    assert res.slots.get("district_id") == "faisalabad"
    assert res.slots.get("next_season") == "kharif"
    assert "soil_texture" not in res.slots


def test_qa_season_word_in_budget_not_misclassified_as_climate():
    res = parse_voice_intent("اس موسم کا بجٹ دو لاکھ روپے ہے")
    assert res.slots.get("seasonal_budget_pkr") == 200000
    assert res.intent != "query_climate"


# =====================================================================
# 4. Inline Voice-Fill Field Parsers & Digit Normalization (22 cases)
# =====================================================================

@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("۵۰,۰۰۰ روپے", "50000 روپے"),
        ("۱۶ کنال", "16 کنال"),
        ("٣.٥ ایکڑ", "3.5 ایکڑ"),
        ("دو لاکھ روپے", "2 لاکھ روپے"),
        ("پانچ ایکڑ", "5 ایکڑ"),
        ("دس ہزار", "10 ہزار"),
    ],
)
def test_qa_digit_and_word_normalization(raw, expected):
    assert normalize_digits(raw) == expected


@pytest.mark.parametrize(
    ("field", "spoken", "expected"),
    [
        ("farm_name", "چک ۴۲ فارم", "چک ۴۲ فارم"),
        ("farm_name", "A" * 120, "A" * 80),
        ("district_id", "شیخوپورہ", "sheikhupura"),
        ("acreage", "3.5", "3.5"),
        ("acreage", "8 کنال", "1.00"),
        ("acreage", "24 کنال", "3.00"),
        ("previous_crop", "کنک", "wheat"),
        ("next_season", "ربیع", "rabi"),
        ("next_season", "kharif", "kharif"),
        ("irrigation_access", "بارانی", "rainfed"),
        ("irrigation_access", "محدود پانی", "limited"),
        ("soil_texture", "میرا", "loamy"),
        ("soil_texture", "چکنی", "clayey"),
        ("seasonal_budget_pkr", "150000", "150000"),
        ("seasonal_budget_pkr", "۲ لاکھ روپے", "200000"),
        ("seasonal_budget_pkr", "۵۰ ہزار", "50000"),
        ("soil_ph", "6.5", "6.5"),
        ("soil_ph", "15.5", None),  # out of range rejected
        ("soil_ph", "-1", None),
        ("farm_name", "   ", None),
    ],
)
def test_qa_inline_field_parsers(field, spoken, expected):
    assert parse_field_value(field, spoken) == expected


# =====================================================================
# 5. ASR Registry, Licensing, TTS & Uncertainty Guards (16 cases)
# =====================================================================

def test_qa_asr_registry_has_whisper_turbo_and_verified_licenses():
    assert ASR_MODEL_REGISTRY["openai/whisper-large-v3-turbo"].license == "MIT"
    assert ASR_MODEL_REGISTRY["openai/whisper-small"].license == "Apache-2.0"
    assert ASR_MODEL_REGISTRY["whisper.cpp"].license == "MIT"
    assert ASR_MODEL_REGISTRY["Ghost3454/translynx-pakistani-punjabi-whisper-small"].license == "Apache-2.0"
    assert all(m.m4_16gb_suitable for m in ASR_MODEL_REGISTRY.values())


@pytest.mark.parametrize("lang_in,expected", [("اردو", "ur"), ("Urdu", "ur"), ("پنجابی", "pa"), ("pnb", "pa"), ("English", "ur")])
def test_qa_voice_language_resolution(lang_in, expected):
    assert resolve_voice_language(lang_in) == expected


@pytest.mark.parametrize(
    ("transcript", "conf", "expected_uncertain"),
    [
        ("", 0.99, True),
        ("Thank you for watching.", 0.99, True),
        ("subtitles by amara.org", 0.99, True),
        ("گندم گندم گندم گندم", 0.99, True),
        ("فیصل آباد", 0.25, True),
        ("فیصل آباد", None, True),
        ("ہمارے ضلع فیصل آباد میں پانچ ایکڑ زمین ہے", 0.92, False),
    ],
)
def test_qa_uncertainty_detector(transcript, conf, expected_uncertain):
    uncertain, _ = assess_transcription_uncertainty(transcript, confidence=conf)
    assert uncertain is expected_uncertain


def test_qa_noncommercial_tts_gate_enforced(monkeypatch):
    monkeypatch.setattr(config, "ALLOW_NONCOMMERCIAL_TTS", False)
    tts = TransformersMMSTTSProvider()
    assert tts.is_available("ur") is False
    res = tts.synthesize("سلام", "ur")
    assert res.error_code == "noncommercial_tts_disabled"
    assert res.commercial_use_allowed is False


def test_qa_punjabi_tts_never_silently_substitutes(monkeypatch):
    monkeypatch.setattr(config, "ALLOW_NONCOMMERCIAL_TTS", True)
    tts = TransformersMMSTTSProvider()
    res = tts.synthesize("ست سری اکال", "pa")
    assert res.error_code == "punjabi_tts_unavailable_no_silent_urdu_substitution"


def test_qa_localization_units_and_negation():
    assert format_spoken_quantity(10, "acres", "ur") == "10 ایکڑ"
    assert format_spoken_quantity(8, "kanal", "pa") == "8 کنال"
    assert "نہیں" in ensure_negative_clarity("درست ہے", is_negative=True, language="ur")


# =====================================================================
# 6. WAV Validation & Duplicate Digest Edge Cases (12 cases)
# =====================================================================

@pytest.mark.parametrize("rate", [8000, 16000, 22050, 44100, 48000])
def test_qa_wav_supported_sample_rates(rate):
    buf = generate_test_wav(duration_seconds=0.8, sample_rate=rate, amplitude=0.25)
    res = validate_wav_audio(buf)
    assert res.is_valid is True and res.metadata is not None and res.metadata.sample_rate == rate


@pytest.mark.parametrize("bad_rate", [4000, 128000])
def test_qa_wav_unsupported_sample_rates_rejected(bad_rate):
    buf = generate_test_wav(duration_seconds=0.8, sample_rate=bad_rate, amplitude=0.25)
    assert validate_wav_audio(buf).error_code == "invalid_sample_rate"


def test_qa_wav_boundary_conditions():
    assert validate_wav_audio(b"").error_code == "empty_audio"
    assert validate_wav_audio(b"not-a-wav").error_code == "invalid_format"
    assert validate_wav_audio(generate_test_wav(duration_seconds=1.0, amplitude=0.0)).error_code == "silent_audio"
    assert validate_wav_audio(generate_test_wav(duration_seconds=0.1, amplitude=0.3)).error_code == "too_short"
    assert validate_wav_audio(generate_test_wav(duration_seconds=2.5, amplitude=0.3), max_duration_seconds=2.0).error_code == "too_long"


def test_qa_duplicate_digest_integrity():
    a = compute_audio_digest(generate_test_wav(duration_seconds=0.8, frequency_hz=300.0))
    b = compute_audio_digest(generate_test_wav(duration_seconds=0.8, frequency_hz=600.0))
    assert is_duplicate_submission(a, a) is True
    assert is_duplicate_submission(a, b) is False
    assert is_duplicate_submission(None, a) is False
