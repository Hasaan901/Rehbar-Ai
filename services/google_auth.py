"""Standards-compliant Google OAuth 2.0 sign-in with strict email verification.

Reads credentials from environment variables or Streamlit ``st.secrets``:
- ``GOOGLE_CLIENT_ID``
- ``GOOGLE_CLIENT_SECRET``
- ``GOOGLE_REDIRECT_URI`` (defaults to ``http://127.0.0.1:8501``)

Requests minimal read-only scopes (``openid email profile``) and strictly
requires ``email_verified == True`` from Google's OpenID Connect userinfo
endpoint before creating or returning a local ``AuthUser``.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import os
import secrets
from urllib.parse import urlencode

import requests

from services.auth import AuthError, AuthUser, create_user
from storage.database import _connection
import config

_GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
_GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
_GOOGLE_SCOPES = "openid email profile"


@dataclass(frozen=True)
class GoogleProfile:
    sub: str
    email: str
    email_verified: bool
    name: str


def _setting(name: str, default: str = "") -> str:
    env_val = os.getenv(name, "").strip()
    if env_val:
        return env_val
    try:
        import streamlit as st
        sec_val = st.secrets.get(name, "")
        if sec_val:
            return str(sec_val).strip()
    except Exception:
        pass
    return default


def google_oauth_config() -> dict[str, str]:
    return {
        "client_id": _setting("GOOGLE_CLIENT_ID"),
        "client_secret": _setting("GOOGLE_CLIENT_SECRET"),
        "redirect_uri": _setting("GOOGLE_REDIRECT_URI", "http://127.0.0.1:8501"),
    }


def is_google_oauth_configured() -> bool:
    cfg = google_oauth_config()
    return bool(cfg["client_id"] and cfg["client_secret"] and cfg["redirect_uri"])


def generate_oauth_state() -> str:
    return secrets.token_urlsafe(32)


def build_google_auth_url(state: str) -> str:
    """Build the official Google OAuth 2.0 authorization URL with CSRF state."""
    cfg = google_oauth_config()
    if not (cfg["client_id"] and cfg["client_secret"]):
        raise AuthError("Google OAuth credentials are not configured.")
    params = {
        "client_id": cfg["client_id"],
        "redirect_uri": cfg["redirect_uri"],
        "response_type": "code",
        "scope": _GOOGLE_SCOPES,
        "state": state,
        "access_type": "online",
        "prompt": "select_account",
    }
    return f"{_GOOGLE_AUTH_URL}?{urlencode(params)}"


def exchange_code_and_verify_user(code: str, *, timeout: float = 10.0) -> GoogleProfile:
    """Exchange an authorization code with Google and verify ``email_verified``."""
    cfg = google_oauth_config()
    if not (cfg["client_id"] and cfg["client_secret"]):
        raise AuthError("Google OAuth credentials are not configured.")
    if not code or len(code) > 2048:
        raise AuthError("Invalid Google authorization code.")

    token_resp = requests.post(
        _GOOGLE_TOKEN_URL,
        data={
            "code": code,
            "client_id": cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "redirect_uri": cfg["redirect_uri"],
            "grant_type": "authorization_code",
        },
        timeout=timeout,
    )
    if token_resp.status_code != 200:
        raise AuthError("Google token verification failed.")
    access_token = token_resp.json().get("access_token")
    if not access_token:
        raise AuthError("Google did not return an access token.")

    info_resp = requests.get(
        _GOOGLE_USERINFO_URL,
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=timeout,
    )
    if info_resp.status_code != 200:
        raise AuthError("Google account profile check failed.")
    info = info_resp.json()
    sub = str(info.get("sub") or "").strip()
    email = str(info.get("email") or "").strip()
    verified = bool(info.get("email_verified") is True)
    name = str(info.get("name") or email.split("@", 1)[0] or "Farmer").strip()[:80]
    if not sub or not email:
        raise AuthError("Incomplete Google account details.")
    if not verified:
        raise AuthError("Google email address is not verified.")
    return GoogleProfile(sub=sub, email=email, email_verified=True, name=name)


def find_or_provision_google_user(profile: GoogleProfile) -> AuthUser:
    """Return an existing owner-isolated local user for this verified Google ``sub`` or create one."""
    if not profile.email_verified:
        raise AuthError("Google email must be verified before login.")
    digest = hashlib.sha256(f"google:{profile.sub}".encode("utf-8")).hexdigest()[:20]
    username = f"g_{digest}"
    with _connection(config.DATABASE_PATH.expanduser(), readonly=True) as conn:
        row = conn.execute(
            "SELECT id, username, display_name, role, is_active FROM users WHERE username = ?",
            (username,),
        ).fetchone()
    if row is not None:
        if not bool(row[4]):
            raise AuthError("This account has been deactivated.")
        return AuthUser(id=row[0], username=row[1], display_name=row[2], role=row[3], is_active=True)

    # Create with a cryptographically random password so password login is never exposed.
    random_pw = secrets.token_urlsafe(32)
    return create_user(username, random_pw, profile.name)
