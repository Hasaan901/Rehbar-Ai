import sqlite3

import pytest

from models.farm_profile import FarmProfileInput, ProfileValidationError, validate_profile_input
from storage.database import initialize_database
from storage.farm_repository import FarmRepository, get_active_farm_context


@pytest.fixture
def repository(tmp_path):
    path = tmp_path / "farms.sqlite3"
    initialize_database(path)
    return FarmRepository(path)


def valid(**changes):
    values = dict(farm_name="Demo", district_id="sheikhupura", acreage="5", previous_crop="rice",
                  next_season="rabi", irrigation_access="limited", soil_texture="loamy", seasonal_budget_pkr="150000")
    values.update(changes)
    return validate_profile_input(values)


def test_crud_persistence_unicode_duplicates_and_active_selection(repository):
    first = repository.create_profile(valid(farm_name="فارم <A>"))
    assert repository.get_profile(first.id).farm_name == "فارم <A>"
    assert repository.get_active_profile().id == first.id
    second = repository.create_profile(valid(farm_name="فارم <A>"))
    assert repository.get_active_profile().id == first.id
    assert len(repository.list_profiles()) == 2
    assert repository.set_active_profile(second.id)
    assert get_active_farm_context(repository.path).id == second.id
    updated = repository.update_profile(first.id, valid(farm_name="Changed", seasonal_budget_pkr="0"))
    assert updated.id == first.id and updated.created_at == first.created_at
    assert updated.updated_at >= first.updated_at
    assert repository.get_active_profile().id == second.id
    assert repository.delete_profile(first.id)
    assert repository.get_profile(first.id) is None
    assert repository.get_active_profile().id == second.id
    assert not repository.delete_profile("bad-id")
    assert repository.get_profile("bad-id") is None


def test_active_delete_clears_without_selecting_other(repository):
    first = repository.create_profile(valid(farm_name="A"))
    repository.create_profile(valid(farm_name="B"))
    assert repository.delete_profile(first.id)
    assert repository.get_active_profile() is None


def test_database_check_constraints_reject_invalid_budget(repository):
    profile = repository.create_profile(valid())
    with sqlite3.connect(repository.path) as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("UPDATE farm_profiles SET seasonal_budget_pkr = -1 WHERE id = ?", (profile.id,))
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute("UPDATE farm_profiles SET latitude = 31, longitude = NULL WHERE id = ?", (profile.id,))


def test_invalid_direct_repository_call_writes_nothing(repository):
    with pytest.raises(ProfileValidationError):
        repository.create_profile(FarmProfileInput("", "bad", "0", "unknown", "rabi", "unknown", "unknown", -1))
    assert repository.list_profiles() == []


def test_injection_like_input_is_ordinary_data_and_fk_is_enabled(repository):
    text = "Farm'); DROP TABLE farm_profiles; --"
    profile = repository.create_profile(valid(farm_name=text))
    assert repository.get_profile(profile.id).farm_name == text
    with sqlite3.connect(repository.path) as connection:
        connection.execute("PRAGMA foreign_keys=ON")
        assert connection.execute("SELECT count(*) FROM farm_profiles").fetchone()[0] == 1
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []


def test_invalid_active_profile_is_rejected(repository):
    assert not repository.set_active_profile("00000000-0000-0000-0000-000000000000")
    assert repository.get_active_profile() is None
