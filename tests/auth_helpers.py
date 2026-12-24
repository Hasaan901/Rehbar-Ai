"""Shared synthetic authentication helpers for AppTest and integration tests."""
from __future__ import annotations

from pathlib import Path

from services.auth import AuthUser, create_session, create_user
from storage.database import initialize_database
from storage.farm_repository import FarmRepository


def provision_and_authenticate_apptest(
    test,
    db_path: Path,
    *,
    username: str = "test_farmer",
    password: str = "TestPass!123",
    display_name: str = "Test Farmer",
    app_mode: str | None = "advanced_tabs",
) -> tuple[AuthUser, FarmRepository]:
    """Initialize DB, provision a real synthetic user, and attach a valid session token.

    Legacy M01-M11 AppTests target the multi-tab views inside Advanced / Officer Mode.
    Pass ``app_mode=None`` to verify the default Voice-First Co-Pilot landing screen.
    """
    initialize_database(db_path)
    user = create_user(username, password, display_name, path=db_path)
    token = create_session(user.id, path=db_path)
    test.session_state["auth_session_token"] = token
    if app_mode is not None:
        test.session_state["app_mode"] = app_mode
    return user, FarmRepository(db_path, owner_id=user.id)
