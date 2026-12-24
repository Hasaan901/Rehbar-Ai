"""Parameterized, owner-scoped SQLite repository for validated farm profiles."""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
import sqlite3
import uuid

import config
from models.farm_profile import FarmProfile, FarmProfileInput, validate_profile_input
from storage.database import _connection

_FIELDS = ("farm_name", "district_id", "location_mode", "latitude", "longitude", "acreage",
           "previous_crop", "previous_crop_other", "next_season", "irrigation_access",
           "soil_texture", "soil_ph", "seasonal_budget_pkr", "created_at", "updated_at", "owner_id")


class FarmRepository:
    def __init__(self, path: str | Path | None = None, *, owner_id: str | None = None):
        self.path = Path(path if path is not None else config.DATABASE_PATH).expanduser()
        self.owner_id = owner_id.strip() if isinstance(owner_id, str) and owner_id.strip() else None

    def _resolve_owner(self, owner_id: str | None) -> str | None:
        if owner_id is not None:
            resolved = owner_id.strip() if isinstance(owner_id, str) and owner_id.strip() else None
            if self.owner_id is not None and resolved != self.owner_id:
                raise PermissionError("Cross-user farm repository access denied.")
            return resolved
        return self.owner_id

    @staticmethod
    def _record(row: sqlite3.Row | tuple | None) -> FarmProfile | None:
        if row is None:
            return None
        values = dict(zip(("id", *_FIELDS), row))
        values["acreage"] = Decimal(str(values["acreage"]))
        values["latitude"] = None if values["latitude"] is None else Decimal(str(values["latitude"]))
        values["longitude"] = None if values["longitude"] is None else Decimal(str(values["longitude"]))
        values["soil_ph"] = None if values["soil_ph"] is None else Decimal(str(values["soil_ph"]))
        return FarmProfile(**values)

    @staticmethod
    def _values(profile: FarmProfileInput) -> tuple:
        return tuple(float(profile.acreage) if key == "acreage" else
                     float(profile.latitude) if key == "latitude" and profile.latitude is not None else
                     float(profile.longitude) if key == "longitude" and profile.longitude is not None else
                     float(profile.soil_ph) if key == "soil_ph" and profile.soil_ph is not None else
                     getattr(profile, key) for key in _FIELDS[:-3])

    def create_profile(self, validated_input: FarmProfileInput | dict[str, object], *, owner_id: str | None = None) -> FarmProfile:
        resolved_owner = self._resolve_owner(owner_id)
        profile = validate_profile_input(validated_input)
        profile_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        values = (profile_id, *self._values(profile), now, now, resolved_owner)
        columns = ", ".join(("id", *_FIELDS))
        placeholders = ", ".join("?" for _ in range(len(values)))
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(f"INSERT INTO farm_profiles ({columns}) VALUES ({placeholders})", values)
            if resolved_owner is not None:
                connection.execute("INSERT OR IGNORE INTO user_settings(user_id, active_profile_id) VALUES (?, NULL)", (resolved_owner,))
                connection.execute("UPDATE user_settings SET active_profile_id = ? WHERE user_id = ? AND active_profile_id IS NULL", (profile_id, resolved_owner))
            else:
                connection.execute("INSERT OR IGNORE INTO app_settings(singleton_id) VALUES (1)")
                connection.execute("UPDATE app_settings SET active_profile_id = ? WHERE singleton_id = 1 AND active_profile_id IS NULL", (profile_id,))
            row = connection.execute(f"SELECT {columns} FROM farm_profiles WHERE id = ?", (profile_id,)).fetchone()
        record = self._record(row)
        assert record is not None
        return record

    def get_profile(self, profile_id: str, *, owner_id: str | None = None) -> FarmProfile | None:
        resolved_owner = self._resolve_owner(owner_id)
        try:
            profile_id = str(uuid.UUID(str(profile_id)))
        except (ValueError, TypeError, AttributeError):
            return None
        with _connection(self.path, readonly=True) as connection:
            if resolved_owner is not None:
                row = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE id = ? AND owner_id = ?",
                    (profile_id, resolved_owner),
                ).fetchone()
            else:
                row = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE id = ? AND owner_id IS NULL",
                    (profile_id,),
                ).fetchone()
        return self._record(row)

    def list_profiles(self, *, owner_id: str | None = None) -> list[FarmProfile]:
        resolved_owner = self._resolve_owner(owner_id)
        with _connection(self.path, readonly=True) as connection:
            if resolved_owner is not None:
                rows = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE owner_id = ? ORDER BY created_at, farm_name COLLATE NOCASE, id",
                    (resolved_owner,),
                ).fetchall()
            else:
                rows = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE owner_id IS NULL ORDER BY created_at, farm_name COLLATE NOCASE, id"
                ).fetchall()
        return [self._record(row) for row in rows]  # type: ignore[misc]

    def update_profile(self, profile_id: str, validated_input: FarmProfileInput | dict[str, object], *, owner_id: str | None = None) -> FarmProfile | None:
        resolved_owner = self._resolve_owner(owner_id)
        try:
            profile_id = str(uuid.UUID(str(profile_id)))
        except (ValueError, TypeError, AttributeError):
            return None
        profile = validate_profile_input(validated_input)
        now = datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")
        update_fields = _FIELDS[:-3]
        assignments = ", ".join(f"{field} = ?" for field in update_fields)
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if resolved_owner is not None:
                cursor = connection.execute(
                    f"UPDATE farm_profiles SET {assignments}, updated_at = ? WHERE id = ? AND owner_id = ?",
                    (*self._values(profile), now, profile_id, resolved_owner),
                )
                row = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE id = ? AND owner_id = ?",
                    (profile_id, resolved_owner),
                ).fetchone() if cursor.rowcount else None
            else:
                cursor = connection.execute(
                    f"UPDATE farm_profiles SET {assignments}, updated_at = ? WHERE id = ? AND owner_id IS NULL",
                    (*self._values(profile), now, profile_id),
                )
                row = connection.execute(
                    f"SELECT id, {', '.join(_FIELDS)} FROM farm_profiles WHERE id = ? AND owner_id IS NULL",
                    (profile_id,),
                ).fetchone() if cursor.rowcount else None
        return self._record(row)

    def delete_profile(self, profile_id: str, *, owner_id: str | None = None) -> bool:
        resolved_owner = self._resolve_owner(owner_id)
        try:
            profile_id = str(uuid.UUID(str(profile_id)))
        except (ValueError, TypeError, AttributeError):
            return False
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if resolved_owner is not None:
                cursor = connection.execute(
                    "DELETE FROM farm_profiles WHERE id = ? AND owner_id = ?",
                    (profile_id, resolved_owner),
                )
            else:
                cursor = connection.execute(
                    "DELETE FROM farm_profiles WHERE id = ? AND owner_id IS NULL",
                    (profile_id,),
                )
        return cursor.rowcount > 0

    def set_active_profile(self, profile_id: str, *, owner_id: str | None = None) -> bool:
        resolved_owner = self._resolve_owner(owner_id)
        try:
            profile_id = str(uuid.UUID(str(profile_id)))
        except (ValueError, TypeError, AttributeError):
            return False
        with _connection(self.path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            if resolved_owner is not None:
                exists = connection.execute(
                    "SELECT 1 FROM farm_profiles WHERE id = ? AND owner_id = ?",
                    (profile_id, resolved_owner),
                ).fetchone()
                if not exists:
                    return False
                connection.execute("INSERT OR IGNORE INTO user_settings(user_id, active_profile_id) VALUES (?, NULL)", (resolved_owner,))
                connection.execute("UPDATE user_settings SET active_profile_id = ? WHERE user_id = ?", (profile_id, resolved_owner))
            else:
                exists = connection.execute(
                    "SELECT 1 FROM farm_profiles WHERE id = ? AND owner_id IS NULL",
                    (profile_id,),
                ).fetchone()
                if not exists:
                    return False
                connection.execute("INSERT OR IGNORE INTO app_settings(singleton_id) VALUES (1)")
                connection.execute("UPDATE app_settings SET active_profile_id = ? WHERE singleton_id = 1", (profile_id,))
        return True

    def clear_active_profile(self, *, owner_id: str | None = None) -> None:
        resolved_owner = self._resolve_owner(owner_id)
        with _connection(self.path) as connection:
            if resolved_owner is not None:
                connection.execute("INSERT OR IGNORE INTO user_settings(user_id, active_profile_id) VALUES (?, NULL)", (resolved_owner,))
                connection.execute("UPDATE user_settings SET active_profile_id = NULL WHERE user_id = ?", (resolved_owner,))
            else:
                connection.execute("INSERT OR IGNORE INTO app_settings(singleton_id) VALUES (1)")
                connection.execute("UPDATE app_settings SET active_profile_id = NULL WHERE singleton_id = 1")

    def get_active_profile(self, *, owner_id: str | None = None) -> FarmProfile | None:
        resolved_owner = self._resolve_owner(owner_id)
        with _connection(self.path) as connection:
            if resolved_owner is not None:
                connection.execute("INSERT OR IGNORE INTO user_settings(user_id, active_profile_id) VALUES (?, NULL)", (resolved_owner,))
                row = connection.execute(
                    f"""
                    SELECT p.id, {', '.join('p.' + field for field in _FIELDS)}
                    FROM user_settings s
                    LEFT JOIN farm_profiles p ON p.id = s.active_profile_id AND p.owner_id = s.user_id
                    WHERE s.user_id = ?
                    """,
                    (resolved_owner,),
                ).fetchone()
            else:
                connection.execute("INSERT OR IGNORE INTO app_settings(singleton_id) VALUES (1)")
                row = connection.execute(
                    f"""
                    SELECT p.id, {', '.join('p.' + field for field in _FIELDS)}
                    FROM app_settings s
                    LEFT JOIN farm_profiles p ON p.id = s.active_profile_id AND p.owner_id IS NULL
                    WHERE s.singleton_id = 1
                    """
                ).fetchone()
        return self._record(row) if row and row[0] is not None else None


def get_active_farm_context(path: str | Path | None = None, *, owner_id: str | None = None) -> FarmProfile | None:
    """Reusable future-module contract; callers pass owner_id for authenticated user isolation."""
    return FarmRepository(path, owner_id=owner_id).get_active_profile()
