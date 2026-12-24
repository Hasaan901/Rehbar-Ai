"""Comprehensive D01 authentication, session security, migration, and cross-user isolation tests."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sqlite3

import pytest

from models.farm_profile import validate_profile_input
from services.auth import (
    AuthError,
    RegistrationError,
    authenticate_user,
    check_and_record_rate_limit,
    claim_legacy_profiles,
    clear_per_user_session_state,
    create_session,
    create_user,
    get_session_user,
    list_legacy_unowned_profiles,
    reset_user_password,
    revoke_session,
    set_user_active,
    validate_session,
    verify_password,
)
from services.planning_dashboard import build_planning_dashboard
from storage.conversation_repository import ConversationRepository
from storage.database import SCHEMA_VERSION, initialize_database
from storage.farm_repository import FarmRepository, get_active_farm_context


def _farm_input(name: str, district: str = "sheikhupura", acreage: str = "5"):
    return validate_profile_input(
        dict(
            farm_name=name,
            district_id=district,
            acreage=acreage,
            previous_crop="rice",
            next_season="rabi",
            irrigation_access="limited",
            soil_texture="loamy",
            seasonal_budget_pkr="150000",
        )
    )


def test_password_hashing_no_plaintext_and_generic_errors(tmp_path):
    db = tmp_path / "auth.sqlite3"
    initialize_database(db)
    user = create_user("farmer_a", "StrongPass!23", "Farmer A", path=db)
    with sqlite3.connect(db) as conn:
        pw_hash = conn.execute("SELECT password_hash FROM users WHERE id = ?", (user.id,)).fetchone()[0]
    assert "StrongPass!23" not in pw_hash
    assert pw_hash.startswith("scrypt$")
    assert verify_password("StrongPass!23", pw_hash)
    assert not verify_password("WrongPass!23", pw_hash)

    with pytest.raises(RegistrationError):
        create_user("farmer_a", "AnotherPass!99", "Dup", path=db)
    with pytest.raises(RegistrationError):
        create_user("short_pw", "1234", "Short", path=db)

    with pytest.raises(AuthError) as exc_unknown:
        authenticate_user("does_not_exist", "WrongPass!23", path=db)
    with pytest.raises(AuthError) as exc_wrong:
        authenticate_user("farmer_a", "WrongPass!23", path=db)
    assert str(exc_unknown.value) == str(exc_wrong.value)


def test_login_throttling_locks_account(tmp_path):
    db = tmp_path / "throttle.sqlite3"
    initialize_database(db)
    create_user("locked_user", "CorrectPass!1", "Locked", path=db)
    for _ in range(5):
        with pytest.raises(AuthError):
            authenticate_user("locked_user", "BadPass!1", path=db, max_failed_attempts=5, lockout_seconds=900)
    # Even the correct password must be rejected while locked.
    with pytest.raises(AuthError):
        authenticate_user("locked_user", "CorrectPass!1", path=db, max_failed_attempts=5, lockout_seconds=900)


def test_session_hashing_expiration_revocation_and_spoof_rejection(tmp_path):
    db = tmp_path / "sessions.sqlite3"
    initialize_database(db)
    user = create_user("sess_user", "ValidPass!99", "Sess User", path=db)
    token = create_session(user.id, path=db, ttl_seconds=3600)
    with sqlite3.connect(db) as conn:
        stored = conn.execute("SELECT token_hash FROM user_sessions").fetchone()[0]
    assert stored != token
    assert validate_session(token, path=db).id == user.id

    # Spoofed Streamlit session_state without valid cryptographic token must fail closed.
    spoofed = {"auth_user_id": user.id, "username": user.username, "role": "admin"}
    assert get_session_user(spoofed, path=db) is None

    # Logout invalidates token immediately.
    revoke_session(token, path=db)
    assert validate_session(token, path=db) is None

    # Expired session is rejected.
    token2 = create_session(user.id, path=db, ttl_seconds=3600)
    past = (datetime.now(timezone.utc) - timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE user_sessions SET expires_at = ?", (past,))
    assert validate_session(token2, path=db) is None

    # Disabling user revokes active sessions.
    token3 = create_session(user.id, path=db, ttl_seconds=3600)
    assert set_user_active("sess_user", False, path=db)
    assert validate_session(token3, path=db) is None
    assert set_user_active("sess_user", True, path=db)
    assert reset_user_password("sess_user", "NewStrongPass!9", path=db)
    assert authenticate_user("sess_user", "NewStrongPass!9", path=db).id == user.id

    # Session state cleaner preserves language only.
    state = {"language": "اردو", "auth_session_token": "x", "rotation_result": {"secret": 1}, "economics_result": {}}
    clear_per_user_session_state(state)
    assert list(state.keys()) == ["language"]


def test_cross_user_farm_dashboard_and_conversation_isolation(tmp_path):
    db = tmp_path / "isolation.sqlite3"
    initialize_database(db)
    user_a = create_user("alice", "AlicePass!123", "Alice", path=db)
    user_b = create_user("bob", "BobPass!4567", "Bob", path=db)

    repo_a = FarmRepository(db, owner_id=user_a.id)
    repo_b = FarmRepository(db, owner_id=user_b.id)
    repo_unscoped = FarmRepository(db)

    farm_a = repo_a.create_profile(_farm_input("Alice Farm", "sheikhupura", "7"))
    farm_b = repo_b.create_profile(_farm_input("Bob Private Farm", "faisalabad", "12"))

    # User A cannot see, read, edit, delete, or activate User B's farm.
    assert [f.id for f in repo_a.list_profiles()] == [farm_a.id]
    assert repo_a.get_profile(farm_b.id) is None
    assert repo_a.update_profile(farm_b.id, _farm_input("Hijacked")) is None
    assert not repo_a.delete_profile(farm_b.id)
    assert not repo_a.set_active_profile(farm_b.id)
    assert repo_a.get_active_profile().id == farm_a.id
    assert repo_b.get_active_profile().id == farm_b.id

    # Cross-owner argument override raises PermissionError.
    with pytest.raises(PermissionError):
        repo_a.list_profiles(owner_id=user_b.id)
    with pytest.raises(PermissionError):
        repo_a.delete_profile(farm_b.id, owner_id=user_b.id)

    # Unscoped repository cannot access either user's owned farms.
    assert repo_unscoped.list_profiles() == []
    assert repo_unscoped.get_profile(farm_a.id) is None
    assert repo_unscoped.get_profile(farm_b.id) is None
    assert not repo_unscoped.delete_profile(farm_b.id)

    # SQL-injection-like ID does not bypass ownership.
    assert repo_a.get_profile(f"{farm_b.id}' OR '1'='1") is None
    assert not repo_a.delete_profile(f"{farm_b.id}' OR '1'='1")

    # Helper context & planning dashboard are isolated.
    assert get_active_farm_context(db, owner_id=user_a.id).id == farm_a.id
    assert get_active_farm_context(db, owner_id=user_b.id).id == farm_b.id
    dash_a = build_planning_dashboard({}, database_path=str(db), owner_id=user_a.id)
    dash_b = build_planning_dashboard({}, database_path=str(db), owner_id=user_b.id)
    assert dash_a["farm"]["name"] == "Alice Farm"
    assert dash_b["farm"]["name"] == "Bob Private Farm"

    # Conversation history isolation.
    conv_a = ConversationRepository(db, owner_id=user_a.id)
    conv_b = ConversationRepository(db, owner_id=user_b.id)
    conv_b.append_turn(role="user", content="Bob private question", language="en", farm_id=farm_b.id)
    conv_b.append_turn(role="assistant", content="Bob private answer", language="en", farm_id=farm_b.id, kind="fallback")
    assert conv_a.list_turns() == []
    assert conv_a.clear(farm_id=farm_b.id) == 0
    assert len(conv_b.list_turns(farm_id=farm_b.id)) == 2


def test_v2_migration_quarantines_legacy_farms_and_creates_backup(tmp_path):
    db = tmp_path / "legacy_v2.sqlite3"
    # Build a minimal schema v2 database with one pre-existing farm record.
    with sqlite3.connect(db) as conn:
        conn.execute("CREATE TABLE app_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        conn.execute("INSERT INTO app_metadata VALUES ('schema_version', '2')")
        conn.execute("""
            CREATE TABLE farm_profiles (
                id TEXT PRIMARY KEY, farm_name TEXT NOT NULL, district_id TEXT NOT NULL,
                location_mode TEXT NOT NULL, latitude REAL, longitude REAL,
                acreage REAL NOT NULL, previous_crop TEXT NOT NULL, previous_crop_other TEXT,
                next_season TEXT NOT NULL, irrigation_access TEXT NOT NULL, soil_texture TEXT NOT NULL,
                soil_ph REAL, seasonal_budget_pkr INTEGER NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL
            )
        """)
        conn.execute("CREATE TABLE app_settings (singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1), active_profile_id TEXT REFERENCES farm_profiles(id) ON DELETE SET NULL)")
        conn.execute(
            "INSERT INTO farm_profiles VALUES ('11111111-1111-1111-1111-111111111111','Legacy Farm','sheikhupura','district_default',NULL,NULL,4,'rice',NULL,'rabi','limited','loamy',NULL,100000,'2026-01-01T00:00:00Z','2026-01-01T00:00:00Z')"
        )
        conn.execute("INSERT INTO app_settings VALUES (1, '11111111-1111-1111-1111-111111111111')")

    initialize_database(db)
    bak = db.with_suffix(db.suffix + ".v2.bak")
    assert bak.is_file()
    with sqlite3.connect(db) as conn:
        ver = conn.execute("SELECT value FROM app_metadata WHERE key='schema_version'").fetchone()[0]
    assert ver == str(SCHEMA_VERSION)

    user = create_user("owner1", "OwnerPass!99", "Owner One", path=db)
    repo = FarmRepository(db, owner_id=user.id)
    # Quarantined legacy record is NOT automatically assigned or visible to new user.
    assert repo.list_profiles() == []
    legacy = list_legacy_unowned_profiles(path=db)
    assert len(legacy) == 1 and legacy[0][1] == "Legacy Farm"

    # Explicit controlled claim assigns ownership.
    assert claim_legacy_profiles("owner1", [legacy[0][0]], path=db) == 1
    assert len(repo.list_profiles()) == 1
    assert list_legacy_unowned_profiles(path=db) == []


def test_per_user_rate_limit_is_isolated(tmp_path):
    db = tmp_path / "rate.sqlite3"
    initialize_database(db)
    user_a = create_user("rate_a", "PassWord!11", "Rate A", path=db)
    user_b = create_user("rate_b", "PassWord!22", "Rate B", path=db)
    for _ in range(3):
        allowed, _ = check_and_record_rate_limit(user_a.id, "assistant", max_requests=3, window_seconds=60, path=db)
        assert allowed
    allowed, retry = check_and_record_rate_limit(user_a.id, "assistant", max_requests=3, window_seconds=60, path=db)
    assert not allowed and retry >= 1
    # User B is unaffected by User A's limit.
    allowed_b, _ = check_and_record_rate_limit(user_b.id, "assistant", max_requests=3, window_seconds=60, path=db)
    assert allowed_b


def test_concurrent_rate_limit_atomicity_and_backup_restore(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from storage.database import backup_database

    db = tmp_path / "concurrent.sqlite3"
    initialize_database(db)
    user = create_user("conc_user", "ConcPass!123", "Concurrent User", path=db)

    def attempt(_):
        allowed, _ = check_and_record_rate_limit(user.id, "assistant", max_requests=5, window_seconds=60, path=db)
        return allowed

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(12)))
    assert results.count(True) == 5
    assert results.count(False) == 7

    # Verify online backup and restoration preserves users and farms.
    repo = FarmRepository(db, owner_id=user.id)
    farm = repo.create_profile(_farm_input("Backup Farm"))
    backup_path = tmp_path / "backup.sqlite3"
    backup_database(db, backup_path)
    restored_repo = FarmRepository(backup_path, owner_id=user.id)
    assert len(restored_repo.list_profiles()) == 1
    assert restored_repo.get_profile(farm.id).farm_name == "Backup Farm"

