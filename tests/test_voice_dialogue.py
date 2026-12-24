"""Tests for M11-D deterministic conversational farm profile agent."""
from __future__ import annotations

from decimal import Decimal
import pytest

from services.auth import create_user
from services.voice.dialogue import process_dialogue_turn, start_farm_dialogue
from storage.database import initialize_database
from storage.farm_repository import FarmRepository


def _setup_user_db(tmp_path, username="voice_farmer"):
    db = tmp_path / "dialogue.sqlite3"
    initialize_database(db)
    user = create_user(username, "VoicePass!123", "Voice Farmer", path=db)
    return db, user.id


def test_full_urdu_dialogue_confirms_before_saving_and_blocks_duplicates(tmp_path):
    db, owner_id = _setup_user_db(tmp_path)
    repo = FarmRepository(db, owner_id=owner_id)

    state, res = start_farm_dialogue("ur")
    assert res.current_field == "farm_name"

    turns = (
        "چک نمبر ۴۲ فارم",
        "فیصل آباد",
        "۱۶ کنال",  # 2.00 acres
        "گندم",
        "خریف",
        "پکی آبپاشی",
        "میرا",
        "۲ لاکھ روپے",
        "نہیں",  # skip optional soil pH
    )
    for utterance in turns:
        res = process_dialogue_turn(state, utterance, owner_id=owner_id, db_path=db)

    # Must NOT write before explicit confirmation.
    assert res.status == "awaiting_confirmation"
    assert res.needs_confirmation is True
    assert repo.list_profiles() == []
    assert "2.00 ایکڑ" in res.reply_text
    assert "200000 روپے" in res.reply_text

    # Confirm saves once and sets active profile.
    saved = process_dialogue_turn(state, "جی ہاں تصدیق ہے", owner_id=owner_id, db_path=db)
    assert saved.status == "saved"
    assert saved.saved_profile is not None
    assert saved.saved_profile.district_id == "faisalabad"
    assert saved.saved_profile.acreage == Decimal("2.00")
    assert saved.saved_profile.seasonal_budget_pkr == 200000
    assert saved.saved_profile.soil_ph is None
    assert repo.get_active_profile().id == saved.saved_profile.id
    assert len(repo.list_profiles()) == 1

    # Repeated confirmation must NOT create a duplicate profile.
    dup = process_dialogue_turn(state, "جی ہاں", owner_id=owner_id, db_path=db)
    assert dup.status == "saved"
    assert state.duplicate_write_blocked is True
    assert len(repo.list_profiles()) == 1


def test_cancel_prevents_accidental_write(tmp_path):
    db, owner_id = _setup_user_db(tmp_path, "cancel_user")
    repo = FarmRepository(db, owner_id=owner_id)
    state, _ = start_farm_dialogue("pa")
    for utterance in ("میرا کھیت", "شیخوپورہ", "5", "کنک", "ربیع", "بارانی", "ریتیلی", "0", "نئیں"):
        res = process_dialogue_turn(state, utterance, owner_id=owner_id, db_path=db)
    assert res.status == "awaiting_confirmation"
    cancelled = process_dialogue_turn(state, "نہیں رد کرو", owner_id=owner_id, db_path=db)
    assert cancelled.status == "cancelled"
    assert repo.list_profiles() == []


def test_ambiguous_input_asks_for_clarification_instead_of_guessing(tmp_path):
    db, owner_id = _setup_user_db(tmp_path, "ambig_user")
    state, _ = start_farm_dialogue("ur")
    process_dialogue_turn(state, "Test Farm", owner_id=owner_id, db_path=db)
    res = process_dialogue_turn(state, "شیخوپورہ یا فیصل آباد", owner_id=owner_id, db_path=db)
    assert res.prompt_key == "uncertainty"
    assert res.current_field == "district_id"
    assert "district_id" not in state.collected


def test_requires_owner_id(tmp_path):
    state, _ = start_farm_dialogue("ur")
    with pytest.raises(ValueError):
        process_dialogue_turn(state, "My Farm", owner_id="", db_path=tmp_path / "x.sqlite3")
