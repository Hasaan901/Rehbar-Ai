"""Versioned SQLite initialization and short-lived local connections."""
from __future__ import annotations

from contextlib import contextmanager
import sqlite3
from pathlib import Path
from typing import Iterator

import config

SCHEMA_VERSION = 3


class UnsupportedSchemaVersion(RuntimeError):
    def __init__(self, found: str, supported: int = SCHEMA_VERSION) -> None:
        self.found = found
        self.supported = supported
        super().__init__(f"Unsupported database schema version: {found} (this app supports {supported}).")


class InvalidDatabaseSchema(RuntimeError):
    """An existing SQLite file is missing required Kisan AI metadata."""


@contextmanager
def _connection(path: Path, *, readonly: bool = False) -> Iterator[sqlite3.Connection]:
    if readonly:
        connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=3)
    else:
        connection = sqlite3.connect(path, timeout=10)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def backup_database(source_path: str | Path, destination_path: str | Path) -> Path:
    """Create a consistent online SQLite backup copy."""
    src = Path(source_path).expanduser()
    dst = Path(destination_path).expanduser()
    if not src.is_file():
        raise FileNotFoundError(f"Database file does not exist: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True, timeout=10) as src_conn:
        with sqlite3.connect(dst, timeout=10) as dst_conn:
            src_conn.backup(dst_conn)
    return dst


def _create_auth_and_isolation_tables(connection: sqlite3.Connection) -> None:
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            display_name TEXT NOT NULL CHECK(length(trim(display_name)) BETWEEN 1 AND 80),
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'farmer' CHECK(role IN ('farmer','admin')),
            is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
            failed_login_attempts INTEGER NOT NULL DEFAULT 0 CHECK(failed_login_attempts >= 0),
            locked_until TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            token_hash TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            created_at TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            revoked INTEGER NOT NULL DEFAULT 0 CHECK(revoked IN (0, 1))
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_settings (
            user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
            active_profile_id TEXT NULL REFERENCES farm_profiles(id) ON DELETE SET NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS user_conversations (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            farm_id TEXT NULL REFERENCES farm_profiles(id) ON DELETE SET NULL,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            language TEXT NOT NULL CHECK(language IN ('en','ur','pa')),
            kind TEXT NULL CHECK(kind IS NULL OR kind IN ('generated','fallback')),
            reason TEXT NULL,
            created_at TEXT NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS rate_limit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            scope TEXT NOT NULL,
            created_at REAL NOT NULL
        )
    """)
    connection.execute("CREATE INDEX IF NOT EXISTS idx_farm_profiles_owner_id ON farm_profiles(owner_id)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_user_sessions_expires_at ON user_sessions(expires_at)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_user_conversations_user_created ON user_conversations(user_id, created_at)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_rate_limit_user_scope ON rate_limit_events(user_id, scope, created_at)")


def _create_v2(connection: sqlite3.Connection) -> None:
    district_values = ",".join(f"'{value}'" for value in config.PILOT_DISTRICTS)
    crop_values = ",".join(f"'{value}'" for value in config.CROP_OPTIONS)
    connection.execute(f"""
        CREATE TABLE farm_profiles (
            id TEXT PRIMARY KEY,
            farm_name TEXT NOT NULL CHECK(length(trim(farm_name)) BETWEEN 1 AND 80),
            district_id TEXT NOT NULL CHECK(district_id IN ({district_values})),
            location_mode TEXT NOT NULL CHECK(location_mode IN ('district_default','custom_coordinates')),
            latitude REAL NULL CHECK(latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
            longitude REAL NULL CHECK(longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
            acreage REAL NOT NULL CHECK(acreage > 0),
            previous_crop TEXT NOT NULL CHECK(previous_crop IN ({crop_values})),
            previous_crop_other TEXT NULL CHECK(previous_crop_other IS NULL OR length(previous_crop_other) <= 100),
            next_season TEXT NOT NULL CHECK(next_season IN ('rabi','kharif')),
            irrigation_access TEXT NOT NULL CHECK(irrigation_access IN ('rainfed','limited','reliable','unknown')),
            soil_texture TEXT NOT NULL CHECK(soil_texture IN ('sandy','loamy','clayey','unknown')),
            soil_ph REAL NULL CHECK(soil_ph IS NULL OR (soil_ph >= 0 AND soil_ph <= 14)),
            seasonal_budget_pkr INTEGER NOT NULL CHECK(seasonal_budget_pkr >= 0),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            owner_id TEXT NULL REFERENCES users(id) ON DELETE CASCADE,
            CHECK((latitude IS NULL) = (longitude IS NULL)),
            CHECK((location_mode = 'district_default' AND latitude IS NULL) OR
                  (location_mode = 'custom_coordinates' AND latitude IS NOT NULL)),
            CHECK((previous_crop = 'other' AND previous_crop_other IS NOT NULL AND length(trim(previous_crop_other)) > 0) OR
                  (previous_crop <> 'other' AND previous_crop_other IS NULL))
        )
    """)
    connection.execute("""
        CREATE TABLE app_settings (
            singleton_id INTEGER PRIMARY KEY CHECK(singleton_id = 1),
            active_profile_id TEXT NULL REFERENCES farm_profiles(id) ON DELETE SET NULL
        )
    """)
    connection.execute("INSERT INTO app_settings(singleton_id, active_profile_id) VALUES (1, NULL)")


def _migrate_v2_to_v3(connection: sqlite3.Connection) -> None:
    """Add owner_id (NULL for legacy quarantined records) and auth tables transactionally."""
    profile_columns = {row[1] for row in connection.execute("PRAGMA table_info(farm_profiles)")}
    if "owner_id" not in profile_columns:
        connection.execute("ALTER TABLE farm_profiles ADD COLUMN owner_id TEXT NULL REFERENCES users(id) ON DELETE CASCADE")
    _create_auth_and_isolation_tables(connection)
    connection.execute("UPDATE app_metadata SET value = ? WHERE key = ?", (str(SCHEMA_VERSION), "schema_version"))


def initialize_database(path: str | Path) -> None:
    db_path = Path(path).expanduser()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    # Create a consistent pre-migration backup when upgrading an existing v2 file.
    if db_path.is_file() and db_path.stat().st_size > 0:
        try:
            with sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=3) as probe:
                has_meta = probe.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='app_metadata'"
                ).fetchone()
                if has_meta:
                    ver_row = probe.execute(
                        "SELECT value FROM app_metadata WHERE key = 'schema_version'"
                    ).fetchone()
                    if ver_row and ver_row[0] == "2":
                        bak_path = db_path.with_suffix(db_path.suffix + ".v2.bak")
                        if not bak_path.exists():
                            backup_database(db_path, bak_path)
        except sqlite3.Error:
            pass

    with _connection(db_path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        if not tables:
            connection.execute("CREATE TABLE app_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
            _create_v2(connection)
            _create_auth_and_isolation_tables(connection)
            connection.execute("INSERT INTO app_metadata(key, value) VALUES (?, ?)",
                               ("schema_version", str(SCHEMA_VERSION)))
            return
        if "app_metadata" not in tables:
            raise InvalidDatabaseSchema("Existing SQLite database has no app_metadata table.")
        metadata_columns = {row[1]: row for row in connection.execute("PRAGMA table_info(app_metadata)")}
        if not {"key", "value"}.issubset(metadata_columns) or not metadata_columns["key"][5] or not metadata_columns["value"][3]:
            raise InvalidDatabaseSchema("app_metadata table is malformed.")
        rows = connection.execute("SELECT value FROM app_metadata WHERE key = ?", ("schema_version",)).fetchall()
        if len(rows) != 1:
            raise InvalidDatabaseSchema("Database schema version is missing or duplicated.")
        version = rows[0][0]
        if version == "1":
            if {"farm_profiles", "app_settings"} & tables:
                raise InvalidDatabaseSchema("Version 1 database contains conflicting M02 tables.")
            _create_v2(connection)
            _create_auth_and_isolation_tables(connection)
            connection.execute("UPDATE app_metadata SET value = ? WHERE key = ?", (str(SCHEMA_VERSION), "schema_version"))
        elif version == "2":
            required = {"farm_profiles", "app_settings"}
            if not required.issubset(tables):
                raise InvalidDatabaseSchema("Version 2 database is missing required tables.")
            _migrate_v2_to_v3(connection)
        elif version == str(SCHEMA_VERSION):
            required = {"farm_profiles", "app_settings", "users", "user_sessions", "user_settings", "user_conversations"}
            if not required.issubset(tables):
                raise InvalidDatabaseSchema("Version 3 database is missing required tables.")
            profile_columns = {row[1] for row in connection.execute("PRAGMA table_info(farm_profiles)")}
            settings_columns = {row[1] for row in connection.execute("PRAGMA table_info(app_settings)")}
            expected_profile_columns = {"id", "farm_name", "district_id", "location_mode", "latitude", "longitude",
                "acreage", "previous_crop", "previous_crop_other", "next_season", "irrigation_access",
                "soil_texture", "soil_ph", "seasonal_budget_pkr", "created_at", "updated_at", "owner_id"}
            if not expected_profile_columns.issubset(profile_columns) or not {"singleton_id", "active_profile_id"}.issubset(settings_columns):
                raise InvalidDatabaseSchema("Version 3 database tables are malformed.")
            foreign_keys = connection.execute("PRAGMA foreign_key_list(app_settings)").fetchall()
            if not any(row[2] == "farm_profiles" and row[3] == "active_profile_id" and row[6].upper() == "SET NULL" for row in foreign_keys):
                raise InvalidDatabaseSchema("Version 3 active-farm reference is not protected by a foreign key.")
        else:
            raise UnsupportedSchemaVersion(str(version))


def database_health(path: str | Path) -> tuple[bool, str]:
    db_path = Path(path).expanduser()
    if not db_path.is_file():
        return False, "Database has not been initialized."
    try:
        with _connection(db_path, readonly=True) as connection:
            result = connection.execute("PRAGMA quick_check").fetchone()
            if not result or result[0] != "ok":
                return False, "Database health check failed: SQLite integrity check did not return ok."
            row = connection.execute("SELECT value FROM app_metadata WHERE key = ?", ("schema_version",)).fetchone()
        if row is None:
            return False, "Database schema version is missing."
        if row[0] != str(SCHEMA_VERSION):
            return False, f"Unsupported database schema version: {row[0]}"
        return True, f"SQLite ready (schema {row[0]})."
    except (sqlite3.DatabaseError, InvalidDatabaseSchema, OSError) as exc:
        return False, f"Database health check failed: {exc}"
