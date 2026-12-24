"""Unit tests for Google OAuth 2.0 verification and login privacy policy."""
from __future__ import annotations

import pytest

import config
from services.auth import AuthError
from services.google_auth import (
    GoogleProfile,
    build_google_auth_url,
    exchange_code_and_verify_user,
    find_or_provision_google_user,
    is_google_oauth_configured,
)
from storage.database import initialize_database


def test_google_oauth_unconfigured_by_default(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_ID", raising=False)
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET", raising=False)
    assert is_google_oauth_configured() is False
    with pytest.raises(AuthError):
        build_google_auth_url("csrf-state")


def test_google_auth_url_requests_minimal_scopes_and_csrf_state(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-client-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "https://kisan-ai-punjab.streamlit.app")
    assert is_google_oauth_configured() is True
    url = build_google_auth_url("state-xyz-123")
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert "state=state-xyz-123" in url
    assert "scope=openid+email+profile" in url
    assert "gmail" not in url.lower() and "drive" not in url.lower()


def test_unverified_google_email_is_rejected(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-client-secret")

    class _FakeResp:
        def __init__(self, status_code, payload):
            self.status_code = status_code
            self._payload = payload

        def json(self):
            return self._payload

    monkeypatch.setattr("services.google_auth.requests.post", lambda *_a, **_k: _FakeResp(200, {"access_token": "tok"}))
    monkeypatch.setattr(
        "services.google_auth.requests.get",
        lambda *_a, **_k: _FakeResp(200, {"sub": "12345", "email": "u@example.com", "email_verified": False, "name": "Test"}),
    )
    with pytest.raises(AuthError, match="not verified"):
        exchange_code_and_verify_user("code-abc")


def test_verified_google_user_provisions_idempotently(tmp_path, monkeypatch):
    db = tmp_path / "oauth.sqlite3"
    monkeypatch.setattr(config, "DATABASE_PATH", db)
    initialize_database(db)
    profile = GoogleProfile(sub="google-sub-999", email="farmer@example.com", email_verified=True, name="Verified Farmer")
    first = find_or_provision_google_user(profile)
    second = find_or_provision_google_user(profile)
    assert first.id == second.id
    assert first.display_name == "Verified Farmer"
    assert first.username.startswith("g_")
