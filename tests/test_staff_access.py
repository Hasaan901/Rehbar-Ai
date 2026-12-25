"""Release acceptance for authenticated staff authority and legacy role rows."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import app
from services.auth import create_session, create_user, get_or_create_demo_user
from services.rbac import assign_user_role, get_effective_role, list_users_by_role
from storage.database import initialize_database
from storage.nextgen_tables import connect_nextgen


@pytest.fixture
def db(tmp_path, monkeypatch):
    path = tmp_path / "staff.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", path)
    monkeypatch.setattr(app.config, "ALLOW_DEMO_LOGIN", True)
    initialize_database(path)
    return path


def _open_workspace(user, db, *, mode=None, old_role=None):
    test = AppTest.from_file(str(Path(app.__file__)), default_timeout=20)
    test.session_state["auth_session_token"] = create_session(user.id, path=db)
    if mode:
        test.session_state["app_mode"] = mode
    if old_role:
        test.session_state["effective_role"] = old_role
        test.session_state["_pending_app_mode"] = mode
    return test.run()


def _legacy_assignment(db, user, role, source):
    with connect_nextgen(db) as connection:
        connection.execute(
            "INSERT INTO user_role_assignments(user_id, role, assigned_by, updated_at) VALUES (?, ?, ?, datetime('now'))",
            (user.id, role, source),
        )


@pytest.mark.parametrize(("role", "mode", "source"), [
    ("government_officer", "govt_portal", "self_registration"),
    ("extension_worker", "extension_portal", None),
])
def test_legacy_unverified_staff_and_stale_route_state_are_ignored(db, role, mode, source):
    user = create_user("legacy_staff", "LocalStaffQA!123", "Legacy Staff", path=db)
    _legacy_assignment(db, user, role, source)
    assert get_effective_role(user, db_path=db) == "farmer"
    assert list_users_by_role(role, db_path=db) == []
    view = _open_workspace(user, db, mode=mode, old_role=role)
    assert not view.exception
    assert view.radio(key="app_mode").value == "welcome_assistant"
    assert "Government Officer Portal" not in view.radio(key="app_mode").options
    assert "Extension Worker Portal" not in view.radio(key="app_mode").options


@pytest.mark.parametrize(("role", "mode"), [
    ("government_officer", "govt_portal"),
    ("extension_worker", "extension_portal"),
])
def test_verified_staff_access_updates_on_next_rerun(db, role, mode):
    user = create_user("approved_staff", "LocalStaffQA!123", "Approved Staff", path=db)
    assign_user_role(user_id=user.id, role=role, db_path=db)
    opposite_mode = "extension_portal" if mode == "govt_portal" else "govt_portal"
    view = _open_workspace(user, db, mode=opposite_mode)
    assert not view.exception
    assert view.radio(key="app_mode").value == mode
    assert len(view.radio(key="app_mode").options) == 1
    assign_user_role(user_id=user.id, role="farmer", db_path=db)
    view.run()
    assert not view.exception
    assert view.radio(key="app_mode").value == "welcome_assistant"


def test_demo_uses_reserved_identity_and_denies_staff_routes(db):
    demo = get_or_create_demo_user(path=db)
    assert demo == get_or_create_demo_user(path=db)
    with pytest.raises(ValueError):
        create_user(demo.username, "LocalStaffQA!123", "Reserved", path=db)
    with pytest.raises(ValueError):
        create_user("JUDGE_DEMO", "LocalStaffQA!123", "Reserved", path=db)
    with pytest.raises(ValueError):
        assign_user_role(user_id=demo.id, role="government_officer", db_path=db)
    view = _open_workspace(demo, db, mode="govt_portal", old_role="government_officer")
    assert not view.exception
    assert view.radio(key="app_mode").options == ["Classic Tools"]
    assert "Farm Profile" not in view.radio(key="navigation_page").options
    assert "AI Farm Assistant" not in view.radio(key="navigation_page").options
