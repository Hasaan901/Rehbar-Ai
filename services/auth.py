"""Application-level authentication, session management, and per-user rate limiting.

Uses Python's standard-library OpenSSL `hashlib.scrypt` password hashing,
cryptographically random opaque session tokens (stored only as SHA-256 digests),
constant-time comparisons, login throttling, and parameterized SQLite queries.
No plaintext passwords or default credentials are stored or accepted.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
from pathlib import Path
import re
import secrets
import sqlite3
import time
import uuid

import config
from storage.database import _connection

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,31}$")
_SCRYPT_N = 16384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 64
_GENERIC_AUTH_ERROR = "Invalid username or password."
_MIN_PASSWORD_LEN = 8
_MAX_PASSWORD_LEN = 128
_DEMO_USERNAME = "!rehbar-demo"
_LEGACY_DEMO_USERNAME = "judge_demo"


class AuthError(ValueError):
    """Generic, safe-to-display authentication or authorization error."""


class RegistrationError(ValueError):
    """Validation error for account registration or provisioning."""


@dataclass(frozen=True)
class AuthUser:
    id: str
    username: str
    display_name: str
    role: str = "farmer"
    is_active: bool = True


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="microseconds").replace("+00:00", "Z")


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except (ValueError, TypeError):
        return None


def hash_password(password: str) -> str:
    """Hash a password using OpenSSL scrypt with a per-user 16-byte random salt."""
    if not isinstance(password, str) or len(password) < _MIN_PASSWORD_LEN or len(password) > _MAX_PASSWORD_LEN:
        raise RegistrationError(f"Password must be between {_MIN_PASSWORD_LEN} and {_MAX_PASSWORD_LEN} characters.")
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        dklen=_SCRYPT_DKLEN,
    )
    return f"scrypt${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification against a stored scrypt hash."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != "scrypt":
        return False
    try:
        n, r, p = int(parts[1]), int(parts[2]), int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
        if n < 1024 or r < 1 or p < 1 or len(salt) < 16 or len(expected) < 32:
            return False
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=n,
            r=r,
            p=p,
            dklen=len(expected),
        )
    except (ValueError, OverflowError):
        return False
    return hmac.compare_digest(actual, expected)


def _hash_session_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _db_path(path: str | Path | None = None) -> Path:
    return Path(path if path is not None else config.DATABASE_PATH).expanduser()


def normalize_username(username: str) -> str:
    cleaned = str(username or "").strip()
    if not _USERNAME_RE.fullmatch(cleaned):
        raise RegistrationError(
            "Username must be 3-32 characters using letters, digits, dots, underscores, or hyphens."
        )
    return cleaned


def create_user(
    username: str,
    password: str,
    display_name: str,
    *,
    role: str = "farmer",
    path: str | Path | None = None,
) -> AuthUser:
    """Provision a new user account with a scrypt-hashed password."""
    clean_username = normalize_username(username)
    if clean_username.casefold() == _LEGACY_DEMO_USERNAME:
        raise RegistrationError("This username is reserved.")
    return _create_user(clean_username, password, display_name, role=role, path=path)


def _create_user(
    clean_username: str, password: str, display_name: str, *,
    role: str, path: str | Path | None,
) -> AuthUser:
    clean_display = str(display_name or "").strip()
    if not (1 <= len(clean_display) <= 80) or any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in clean_display):
        raise RegistrationError("Display name must be 1-80 characters without control characters.")
    if role not in {"farmer", "admin"}:
        raise RegistrationError("Invalid role.")
    password_hash = hash_password(password)
    user_id = str(uuid.uuid4())
    now = _iso(_utc_now())
    try:
        with _connection(_db_path(path)) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                INSERT INTO users (id, username, display_name, password_hash, role, is_active,
                                   failed_login_attempts, locked_until, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, 1, 0, NULL, ?, ?)
                """,
                (user_id, clean_username, clean_display, password_hash, role, now, now),
            )
            connection.execute(
                "INSERT OR IGNORE INTO user_settings (user_id, active_profile_id) VALUES (?, NULL)",
                (user_id,),
            )
    except sqlite3.IntegrityError as exc:
        raise RegistrationError("An account with that username already exists.") from exc
    return AuthUser(id=user_id, username=clean_username, display_name=clean_display, role=role, is_active=True)


def is_demo_user(user: AuthUser) -> bool:
    return user.username.casefold() in {_DEMO_USERNAME, _LEGACY_DEMO_USERNAME}


def get_or_create_demo_user(*, path: str | Path | None = None) -> AuthUser:
    """Use an internal account name that cannot be claimed by public signup."""
    db_file = _db_path(path)

    def stored_demo() -> AuthUser | None:
        with _connection(db_file) as connection:
            row = connection.execute(
                "SELECT id, username, display_name, role, is_active FROM users WHERE username = ?",
                (_DEMO_USERNAME,),
            ).fetchone()
        if row is None:
            return None
        if not row[4] or row[3] != "farmer":
            raise AuthError("Demo account is unavailable.")
        return AuthUser(id=row[0], username=row[1], display_name=row[2], role=row[3])

    demo = stored_demo()
    if demo is not None:
        return demo
    try:
        return _create_user(_DEMO_USERNAME, secrets.token_urlsafe(32), "Rehbar Demo", role="farmer", path=db_file)
    except RegistrationError:
        # A second request may have provisioned the account while this one waited.
        demo = stored_demo()
        if demo is None:
            raise AuthError("Demo account is unavailable.") from None
        return demo


def authenticate_user(
    username: str,
    password: str,
    *,
    path: str | Path | None = None,
    max_failed_attempts: int | None = None,
    lockout_seconds: int | None = None,
) -> AuthUser:
    """Verify credentials with throttling and generic error messages."""
    clean_username = str(username or "").strip()
    raw_password = password if isinstance(password, str) else ""
    if not clean_username or not raw_password or len(clean_username) > 64 or len(raw_password) > _MAX_PASSWORD_LEN:
        raise AuthError(_GENERIC_AUTH_ERROR)
    max_attempts = config.AUTH_MAX_FAILED_LOGINS if max_failed_attempts is None else max_failed_attempts
    lockout = config.AUTH_LOCKOUT_SECONDS if lockout_seconds is None else lockout_seconds
    now = _utc_now()
    now_iso = _iso(now)
    auth_failed = False
    authenticated_user: AuthUser | None = None
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT id, username, display_name, password_hash, role, is_active,
                   failed_login_attempts, locked_until
            FROM users WHERE username = ? COLLATE NOCASE
            """,
            (clean_username,),
        ).fetchone()
        if row is None:
            # Perform dummy scrypt check to equalize timing roughly for unknown users.
            hashlib.scrypt(
                raw_password.encode("utf-8"),
                salt=b"\x00" * 16,
                n=_SCRYPT_N,
                r=_SCRYPT_R,
                p=_SCRYPT_P,
                dklen=_SCRYPT_DKLEN,
            )
            auth_failed = True
        else:
            user_id, db_username, display_name, stored_hash, role, is_active, attempts, locked_until = row
            locked_dt = _parse_iso(locked_until)
            if not is_active or (locked_dt is not None and locked_dt > now):
                auth_failed = True
            elif not verify_password(raw_password, stored_hash):
                new_attempts = int(attempts) + 1
                new_locked_until = _iso(now + timedelta(seconds=lockout)) if new_attempts >= max_attempts else None
                connection.execute(
                    """
                    UPDATE users
                    SET failed_login_attempts = ?, locked_until = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (new_attempts, new_locked_until, now_iso, user_id),
                )
                auth_failed = True
            else:
                connection.execute(
                    """
                    UPDATE users
                    SET failed_login_attempts = 0, locked_until = NULL, updated_at = ?
                    WHERE id = ?
                    """,
                    (now_iso, user_id),
                )
                authenticated_user = AuthUser(
                    id=user_id, username=db_username, display_name=display_name, role=role, is_active=bool(is_active)
                )
    if auth_failed or authenticated_user is None:
        raise AuthError(_GENERIC_AUTH_ERROR)
    return authenticated_user


def create_session(
    user_id: str,
    *,
    path: str | Path | None = None,
    ttl_seconds: int | None = None,
) -> str:
    """Create a cryptographically random opaque session token stored hashed in SQLite."""
    ttl = config.AUTH_SESSION_TTL_SECONDS if ttl_seconds is None else max(60, int(ttl_seconds))
    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_session_token(raw_token)
    now = _utc_now()
    expires = now + timedelta(seconds=ttl)
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "DELETE FROM user_sessions WHERE expires_at <= ? OR revoked = 1",
            (_iso(now),),
        )
        connection.execute(
            """
            INSERT INTO user_sessions (token_hash, user_id, created_at, expires_at, last_seen_at, revoked)
            VALUES (?, ?, ?, ?, ?, 0)
            """,
            (token_hash, user_id, _iso(now), _iso(expires), _iso(now)),
        )
    return raw_token


def validate_session(raw_token: str | None, *, path: str | Path | None = None) -> AuthUser | None:
    """Return the authenticated user only if the hashed session token is valid, active, and unexpired."""
    if not isinstance(raw_token, str) or len(raw_token) < 20 or len(raw_token) > 256:
        return None
    token_hash = _hash_session_token(raw_token)
    now = _utc_now()
    db = _db_path(path)
    if not db.is_file():
        return None
    with _connection(db) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            """
            SELECT u.id, u.username, u.display_name, u.role, u.is_active,
                   s.expires_at, s.revoked
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.token_hash = ?
            """,
            (token_hash,),
        ).fetchone()
        if row is None:
            return None
        user_id, username, display_name, role, is_active, expires_at, revoked = row
        expires_dt = _parse_iso(expires_at)
        if revoked or not is_active or expires_dt is None or expires_dt <= now:
            return None
        connection.execute(
            "UPDATE user_sessions SET last_seen_at = ? WHERE token_hash = ?",
            (_iso(now), token_hash),
        )
        return AuthUser(id=user_id, username=username, display_name=display_name, role=role, is_active=True)


def revoke_session(raw_token: str | None, *, path: str | Path | None = None) -> None:
    """Invalidate a session token on logout."""
    if not isinstance(raw_token, str) or not raw_token:
        return
    token_hash = _hash_session_token(raw_token)
    db = _db_path(path)
    if not db.is_file():
        return
    with _connection(db) as connection:
        connection.execute("UPDATE user_sessions SET revoked = 1 WHERE token_hash = ?", (token_hash,))


def revoke_all_user_sessions(user_id: str, *, path: str | Path | None = None) -> None:
    with _connection(_db_path(path)) as connection:
        connection.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user_id,))


def set_user_active(username: str, is_active: bool, *, path: str | Path | None = None) -> bool:
    now_iso = _iso(_utc_now())
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if row is None:
            return False
        user_id = row[0]
        connection.execute("UPDATE users SET is_active = ?, updated_at = ? WHERE id = ?", (1 if is_active else 0, now_iso, user_id))
        if not is_active:
            connection.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user_id,))
    return True


def reset_user_password(username: str, new_password: str, *, path: str | Path | None = None) -> bool:
    password_hash = hash_password(new_password)
    now_iso = _iso(_utc_now())
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (username,)).fetchone()
        if row is None:
            return False
        user_id = row[0]
        connection.execute(
            """
            UPDATE users
            SET password_hash = ?, failed_login_attempts = 0, locked_until = NULL, updated_at = ?
            WHERE id = ?
            """,
            (password_hash, now_iso, user_id),
        )
        connection.execute("UPDATE user_sessions SET revoked = 1 WHERE user_id = ?", (user_id,))
    return True


def list_users(*, path: str | Path | None = None) -> list[AuthUser]:
    with _connection(_db_path(path), readonly=True) as connection:
        rows = connection.execute(
            "SELECT id, username, display_name, role, is_active FROM users ORDER BY username COLLATE NOCASE"
        ).fetchall()
    return [AuthUser(id=r[0], username=r[1], display_name=r[2], role=r[3], is_active=bool(r[4])) for r in rows]


def list_legacy_unowned_profiles(*, path: str | Path | None = None) -> list[tuple[str, str, str]]:
    """Return (id, farm_name, district_id) for quarantined legacy profiles without owner_id."""
    with _connection(_db_path(path), readonly=True) as connection:
        rows = connection.execute(
            "SELECT id, farm_name, district_id FROM farm_profiles WHERE owner_id IS NULL ORDER BY created_at, id"
        ).fetchall()
    return [(r[0], r[1], r[2]) for r in rows]


def claim_legacy_profiles(
    target_username: str,
    profile_ids: list[str] | None = None,
    *,
    path: str | Path | None = None,
) -> int:
    """Explicit administrator operation to assign quarantined legacy farms to a specific user."""
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        user_row = connection.execute(
            "SELECT id FROM users WHERE username = ? COLLATE NOCASE AND is_active = 1",
            (target_username,),
        ).fetchone()
        if user_row is None:
            raise AuthError("Target active user was not found.")
        target_id = user_row[0]
        if profile_ids is None:
            cursor = connection.execute(
                "UPDATE farm_profiles SET owner_id = ? WHERE owner_id IS NULL",
                (target_id,),
            )
            return cursor.rowcount
        updated = 0
        for pid in profile_ids:
            try:
                norm_id = str(uuid.UUID(str(pid)))
            except (ValueError, TypeError, AttributeError):
                continue
            cursor = connection.execute(
                "UPDATE farm_profiles SET owner_id = ? WHERE id = ? AND owner_id IS NULL",
                (target_id, norm_id),
            )
            updated += cursor.rowcount
        return updated


def check_and_record_rate_limit(
    user_id: str,
    scope: str = "assistant",
    *,
    max_requests: int | None = None,
    window_seconds: int | None = None,
    path: str | Path | None = None,
) -> tuple[bool, int]:
    """SQLite-backed per-user sliding window rate limiter.

    Returns (allowed, retry_after_seconds).
    """
    limit = config.ASSISTANT_RATE_LIMIT_REQUESTS if max_requests is None else max(1, int(max_requests))
    window = config.ASSISTANT_RATE_LIMIT_WINDOW_SECONDS if window_seconds is None else max(1, int(window_seconds))
    now = time.time()
    cutoff = now - window
    with _connection(_db_path(path)) as connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute("DELETE FROM rate_limit_events WHERE created_at < ?", (cutoff,))
        rows = connection.execute(
            "SELECT created_at FROM rate_limit_events WHERE user_id = ? AND scope = ? ORDER BY created_at ASC",
            (user_id, scope),
        ).fetchall()
        if len(rows) >= limit:
            oldest = float(rows[0][0])
            retry_after = max(1, int(window - (now - oldest)) + 1)
            return False, retry_after
        connection.execute(
            "INSERT INTO rate_limit_events (user_id, scope, created_at) VALUES (?, ?, ?)",
            (user_id, scope, now),
        )
    return True, 0


def get_session_user(session_state: object, *, path: str | Path | None = None) -> AuthUser | None:
    """Validate the cryptographic session token in Streamlit session_state against SQLite.

    Never trusts bare user_id/username keys in session_state.
    """
    token = session_state.get("auth_session_token") if hasattr(session_state, "get") else None
    return validate_session(token, path=path)


def clear_per_user_session_state(session_state: object) -> None:
    """Clear all user-specific cached state from Streamlit session_state on logout/switch."""
    preserve = {"language"}
    for key in list(session_state.keys()):
        if key not in preserve:
            try:
                del session_state[key]
            except KeyError:
                pass


__all__ = [
    "AuthError",
    "AuthUser",
    "RegistrationError",
    "authenticate_user",
    "check_and_record_rate_limit",
    "claim_legacy_profiles",
    "clear_per_user_session_state",
    "create_session",
    "create_user",
    "get_session_user",
    "hash_password",
    "list_legacy_unowned_profiles",
    "list_users",
    "normalize_username",
    "reset_user_password",
    "revoke_all_user_sessions",
    "revoke_session",
    "set_user_active",
    "validate_session",
    "verify_password",
]
