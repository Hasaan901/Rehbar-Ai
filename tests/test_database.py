import sqlite3

import pytest

from storage.database import (
    SCHEMA_VERSION,
    UnsupportedSchemaVersion,
    database_health,
    initialize_database,
    InvalidDatabaseSchema,
)


def _write_schema_version(path, version):
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.execute(
            "CREATE TABLE app_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        connection.execute(
            "INSERT INTO app_metadata(key, value) VALUES (?, ?)",
            ("schema_version", str(version)),
        )


def _schema_version(path):
    with sqlite3.connect(path) as connection:
        return connection.execute(
            "SELECT value FROM app_metadata WHERE key = ?", ("schema_version",)
        ).fetchone()[0]


def test_fresh_database_initializes_and_is_healthy(tmp_path):
    path = tmp_path / "nested" / "test.sqlite3"
    initialize_database(path)
    healthy, message = database_health(path)
    assert healthy
    assert f"schema {SCHEMA_VERSION}" in message
    assert _schema_version(path) == str(SCHEMA_VERSION)


def test_repeated_initialization_is_idempotent(tmp_path):
    path = tmp_path / "test.sqlite3"
    initialize_database(path)
    initialize_database(path)
    assert _schema_version(path) == str(SCHEMA_VERSION)


def test_version_one_database_migrates_and_preserves_metadata(tmp_path):
    path = tmp_path / "supported.sqlite3"
    _write_schema_version(path, 1)
    with sqlite3.connect(path) as connection:
        connection.execute("INSERT INTO app_metadata(key, value) VALUES (?, ?)", ("keep", "data"))
        connection.execute("CREATE TABLE unrelated_user_data (id INTEGER PRIMARY KEY, payload TEXT)")
        connection.execute("INSERT INTO unrelated_user_data(payload) VALUES ('preserved')")
    initialize_database(path)
    assert database_health(path)[0]
    assert _schema_version(path) == str(SCHEMA_VERSION)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT value FROM app_metadata WHERE key='keep'").fetchone()[0] == "data"
        assert connection.execute("SELECT name FROM sqlite_master WHERE name='farm_profiles'").fetchone()
        assert connection.execute("SELECT payload FROM unrelated_user_data").fetchone()[0] == "preserved"


def test_migration_failure_rolls_back_schema_and_version(tmp_path, monkeypatch):
    import storage.database as database
    path = tmp_path / "failure.sqlite3"
    _write_schema_version(path, 1)
    def broken(connection):
        connection.execute("CREATE TABLE partial_change (id INTEGER)")
        raise RuntimeError("migration failed")
    monkeypatch.setattr(database, "_create_v2", broken)
    with pytest.raises(RuntimeError):
        initialize_database(path)
    with sqlite3.connect(path) as connection:
        assert connection.execute("SELECT value FROM app_metadata WHERE key='schema_version'").fetchone()[0] == "1"
        assert connection.execute("SELECT name FROM sqlite_master WHERE name='partial_change'").fetchone() is None


def test_malformed_existing_schema_is_explicit(tmp_path):
    path = tmp_path / "malformed.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE unrelated (id INTEGER)")
    with pytest.raises(InvalidDatabaseSchema):
        initialize_database(path)


def test_unsupported_schema_is_reported_and_never_overwritten(tmp_path):
    path = tmp_path / "future.sqlite3"
    _write_schema_version(path, 99)
    with pytest.raises(UnsupportedSchemaVersion, match="supports 3"):
        initialize_database(path)
    assert _schema_version(path) == "99"
    healthy, message = database_health(path)
    assert not healthy
    assert "Unsupported database schema version: 99" in message


def test_uninitialized_database_is_unavailable(tmp_path):
    healthy, message = database_health(tmp_path / "missing.sqlite3")
    assert not healthy
    assert "not been initialized" in message


def test_corrupt_database_health_check_fails_clearly(tmp_path):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"this is not a SQLite database")
    healthy, message = database_health(path)
    assert not healthy
    assert "health check failed" in message.lower()
