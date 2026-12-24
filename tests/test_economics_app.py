from pathlib import Path
from decimal import Decimal
from datetime import date
import hashlib

from streamlit.testing.v1 import AppTest

import app
from ui.economic_translations import ECONOMIC_TEXT
from storage.farm_repository import FarmRepository
from storage.database import initialize_database
from models.rotation import FarmContextSnapshot


def start(monkeypatch, tmp_path, language="English"):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db = tmp_path / "app.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    if language != "English":
        test.radio(key="language").set_value(language).run()
    return test


def test_economic_page_no_farm_guidance_and_full_demo_flow(monkeypatch, tmp_path):
    test = start(monkeypatch, tmp_path)
    assert not test.exception
    assert any("Create or select a farm" in item.value for item in test.info)
    test.checkbox(key="economics_demo").set_value(True).run()
    test.checkbox(key="economics_demo_ack").set_value(True).run()
    for key in ("economics_base_yield_adj", "economics_base_price_adj", "economics_base_cost_adj"):
        control = test.number_input(key=key)
        assert control.value == 0 and control.disabled
    test.button(key="economics_calculate").click().run()
    assert not test.exception
    assert "economics_result" in test.session_state
    assert Decimal(test.session_state["economics_result"]["base"]["metrics"]["total_net_profit"]["value"]) == Decimal("105000")
    assert "SCENARIO_ADJUSTMENTS_NOT_ACKNOWLEDGED" in test.session_state["economics_result"]["warnings"]
    test.checkbox(key="economics_scenario_ack").set_value(True).run()
    test.button(key="economics_calculate").click().run()
    assert Decimal(test.session_state["economics_result"]["scenarios"]["scenarios"]["adverse"]["metrics"]["total_net_profit"]) == Decimal("-68250.00000")


def test_synthetic_inputs_are_not_loaded_before_explicit_acknowledgment(monkeypatch, tmp_path):
    test = start(monkeypatch, tmp_path)
    test.checkbox(key="economics_demo").set_value(True).run()
    assert "economics_area_demo" not in test.session_state
    assert "economics_cost_seed_demo" not in test.session_state
    assert "economics_result" not in test.session_state or test.session_state["economics_result"] is None


def test_documented_reference_captures_source_and_date(monkeypatch, tmp_path):
    test = start(monkeypatch, tmp_path)
    test.selectbox(key="economics_provenance").set_value("documented_reference").run()
    assert not test.exception
    test.text_input(key="economics_source_reference").set_value("Local documented reference").run()
    test.date_input(key="economics_reference_date").set_value(date(2026, 12, 16)).run()
    assert not test.exception


def test_economics_language_switch_translations_complete(monkeypatch, tmp_path):
    expected = set(ECONOMIC_TEXT["English"])
    assert all(set(ECONOMIC_TEXT[language]) == expected for language in ECONOMIC_TEXT)
    for language, catalog in ECONOMIC_TEXT.items():
        for key, value in catalog.items():
            if key.startswith("warning_"):
                assert key.removeprefix("warning_") not in value
    for language in ECONOMIC_TEXT:
        test = start(monkeypatch, tmp_path / language.replace("/", "_"), language)
        assert not test.exception
        assert ECONOMIC_TEXT[language]["title"] in "\n".join(item.value for item in test.title)


def test_stale_input_invalidates_result_and_language_does_not_affect_fingerprint(monkeypatch, tmp_path):
    test = start(monkeypatch, tmp_path)
    test.checkbox(key="economics_demo").set_value(True).run()
    test.checkbox(key="economics_demo_ack").set_value(True).run()
    test.button(key="economics_calculate").click().run()
    assert test.session_state["economics_result"]
    previous = test.session_state["economics_fingerprint"]
    test.number_input(key="economics_budget_demo").set_value(200000).run()
    assert test.session_state["economics_result"] is None
    assert test.session_state["economics_stale"] is True
    test.number_input(key="economics_budget_demo").set_value(300000).run()
    assert test.session_state["economics_result"] is None
    test.button(key="economics_calculate").click().run()
    assert test.session_state["economics_result"]
    previous = test.session_state["economics_fingerprint"]
    test.checkbox(key="economics_scenario_ack").set_value(True).run()
    test.button(key="economics_calculate").click().run()
    assert test.session_state["economics_result"]["status"] == "valid"
    previous = test.session_state["economics_fingerprint"]
    test.radio(key="language").set_value("اردو").run()
    assert test.session_state["economics_fingerprint"] == previous


def test_invalid_scenario_clears_valid_result_and_blocks_export(monkeypatch, tmp_path):
    test = start(monkeypatch, tmp_path)
    test.checkbox(key="economics_demo").set_value(True).run()
    test.checkbox(key="economics_demo_ack").set_value(True).run()
    test.checkbox(key="economics_scenario_ack").set_value(True).run()
    test.button(key="economics_calculate").click().run()
    assert test.session_state["economics_result"]["status"] == "valid"
    import views.economics as economics_view
    constructor = economics_view.ScenarioAdjustment
    def reject_adverse(scenario_id, *args, **kwargs):
        if getattr(scenario_id, "value", scenario_id) == "adverse":
            raise ValueError("invalid scenario")
        return constructor(scenario_id, *args, **kwargs)
    monkeypatch.setattr(economics_view, "ScenarioAdjustment", reject_adverse)
    test.run()
    assert not test.exception
    assert test.session_state["economics_result"] is None
    assert test.session_state["economics_stale"] is True
    assert any("previous result is stale" in item.value for item in test.warning)
    assert not any("Download privacy-reduced JSON" in item.label for item in test.button)
    monkeypatch.setattr(economics_view, "ScenarioAdjustment", constructor)
    test.run()
    test.button(key="economics_calculate").click().run()
    assert not test.exception
    assert test.session_state["economics_result"]["status"] == "valid"


def test_financial_display_formats_without_changing_machine_values():
    from views.economics import _display
    assert _display(Decimal("1234567.89123")) == "1,234,567.89"
    assert _display(Decimal("-1234.5")) == "-1,234.5"
    assert _display(None) == "Unavailable"


def test_active_farm_context_is_read_without_mutating_profile(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "active.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    farm = repository.create_profile({"farm_name": "Economics Test Farm", "district_id": "sheikhupura",
        "acreage": "2.5", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "125000"})
    before = repository.get_profile(farm.id)
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    assert not test.exception
    assert any("Economics Test Farm" in item.value for item in test.info)
    after = repository.get_profile(farm.id)
    assert before == after
    token = hashlib.sha256(f"{farm.id}:{farm.updated_at}".encode()).hexdigest()[:12]
    test.checkbox(key=f"economics_area_override_{token}").set_value(True).run()
    area_override_key = f"economics_area_user_{token}_override"
    test.number_input(key=area_override_key).set_value(3).run()
    assert any("cannot exceed active farm acreage" in item.value for item in test.error)
    assert repository.get_profile(farm.id) == before


def test_farm_overrides_restore_profile_values_when_disabled(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "override_restore.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    farm = repository.create_profile({"farm_name": "Override Farm", "district_id": "sheikhupura",
        "acreage": "2.5", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "125000"})
    token = hashlib.sha256(f"{farm.id}:{farm.updated_at}".encode()).hexdigest()[:12]
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    assert test.number_input(key=f"economics_area_user_{token}_farm").value == 2.5
    assert test.number_input(key=f"economics_budget_user_{token}_farm").value == 125000
    test.checkbox(key=f"economics_area_override_{token}").set_value(True).run()
    area_key = f"economics_area_user_{token}_override"
    test.number_input(key=area_key).set_value(1.75).run()
    assert test.session_state["economics_area_source"] == "explicit_override"
    test.checkbox(key=f"economics_area_override_{token}").set_value(False).run()
    assert test.number_input(key=f"economics_area_user_{token}_farm").value == 2.5
    assert test.session_state["economics_area_source"] == "farm_profile"
    test.checkbox(key=f"economics_budget_override_{token}").set_value(True).run()
    test.number_input(key=f"economics_budget_user_{token}_override").set_value(90000).run()
    assert test.session_state["economics_budget_source"] == "explicit_override"
    test.checkbox(key=f"economics_budget_override_{token}").set_value(False).run()
    assert test.number_input(key=f"economics_budget_user_{token}_farm").value == 125000
    assert test.session_state["economics_budget_source"] == "farm_profile"


def test_farm_switch_and_budget_update_invalidate_and_refresh_context(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "farm_updates.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    first = repository.create_profile({"farm_name": "First", "district_id": "sheikhupura",
        "acreage": "2.5", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "125000"})
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    assert not test.exception
    test.number_input(key="economics_yield_user").set_value(1).run()
    test.number_input(key="economics_price_user").set_value(1).run()
    for category in ("seed", "fertilizer", "irrigation", "land_preparation", "labour", "crop_protection", "harvesting", "transportation", "land_rent", "other"):
        test.number_input(key=f"economics_cost_{category}_user").set_value(0).run()
    test.button(key="economics_calculate").click().run()
    assert test.session_state["economics_result"]["status"] == "valid"
    updated = repository.update_profile(first.id, {"farm_name": "First", "district_id": "sheikhupura",
        "acreage": "2.5", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "250000"})
    assert updated
    test.run()
    assert test.session_state["economics_result"] is None
    assert test.session_state["economics_stale"] is True
    refreshed_token = hashlib.sha256(f"{first.id}:{updated.updated_at}".encode()).hexdigest()[:12]
    assert test.number_input(key=f"economics_budget_user_{refreshed_token}_farm").value == 250000
    second = repository.create_profile({"farm_name": "Second", "district_id": "faisalabad",
        "acreage": "1.5", "previous_crop": "unknown", "next_season": "kharif",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "90000"})
    repository.set_active_profile(second.id)
    test.run()
    assert test.session_state["economics_result"] is None
    assert any("Second" in item.value for item in test.info)


def test_current_unranked_m05_candidates_are_available_for_independent_economics(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "m05_candidates.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    farm = repository.create_profile({"farm_name": "Candidate Farm", "district_id": "sheikhupura",
        "acreage": "3", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "100000"})
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    profile = FarmContextSnapshot.from_profile(farm).to_dict()
    test.session_state["rotation_result_control_fingerprint"] = "candidate-fingerprint"
    test.session_state["rotation_result"] = {"comparison_id": "comparison-1", "input_fingerprint": "candidate-fingerprint",
        "ranking_status": "ranking_unavailable", "blocking_reason_codes": [], "farm_context": profile,
        "candidate_results": [{"crop_id": "rice", "scenario_index": None}]}
    test.run()
    assert not test.exception
    candidates = next(item for item in test.multiselect if item.key == "economics_m05_candidates")
    assert candidates.options == ["rice"]
    assert any("Unranked candidates remain eligible" in item.value for item in test.caption)


def test_location_only_farm_change_invalidates_imported_m05_candidates(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "m05_location_stale.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    farm = repository.create_profile({"farm_name": "Candidate Farm", "district_id": "sheikhupura",
        "acreage": "3", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "100000"})
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    snapshot = FarmContextSnapshot.from_profile(farm)
    test.session_state["rotation_result_control_fingerprint"] = "candidate-fingerprint"
    test.session_state["rotation_result"] = {"comparison_id": "comparison-1", "input_fingerprint": "candidate-fingerprint",
        "ranking_status": "ranking_unavailable", "blocking_reason_codes": [], "farm_context": snapshot.to_dict(),
        "candidate_results": [{"crop_id": "rice", "scenario_index": None}]}
    test.run()
    assert next(item for item in test.multiselect if item.key == "economics_m05_candidates").options == ["rice"]
    changed = repository.update_profile(farm.id, {"farm_name": farm.farm_name, "district_id": farm.district_id,
        "location_mode": "custom_coordinates", "latitude": "31.2", "longitude": "73.1",
        "acreage": str(farm.acreage), "previous_crop": farm.previous_crop, "next_season": farm.next_season,
        "irrigation_access": farm.irrigation_access, "soil_texture": farm.soil_texture,
        "seasonal_budget_pkr": str(farm.seasonal_budget_pkr)})
    assert changed
    test.run()
    assert next(item for item in test.multiselect if item.key == "economics_m05_candidates").options == []


def test_farm_name_only_change_invalidates_imported_m05_candidates(monkeypatch, tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    database = tmp_path / "m05_name_stale.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", database)
    test = AppTest.from_file(str(Path(app.__file__)))
    _, repository = provision_and_authenticate_apptest(test, database)
    farm = repository.create_profile({"farm_name": "Old Farm Name", "district_id": "sheikhupura",
        "acreage": "3", "previous_crop": "unknown", "next_season": "rabi",
        "irrigation_access": "unknown", "soil_texture": "unknown", "seasonal_budget_pkr": "100000"})
    test.run()
    test.radio(key="navigation_page").set_value("economics").run()
    test.session_state["rotation_result_control_fingerprint"] = "name-fingerprint"
    test.session_state["rotation_result"] = {"comparison_id": "name-comparison", "input_fingerprint": "name-fingerprint",
        "ranking_status": "ranking_unavailable", "blocking_reason_codes": [],
        "farm_context": FarmContextSnapshot.from_profile(farm).to_dict(),
        "candidate_results": [{"crop_id": "rice", "scenario_index": None}]}
    test.run()
    assert next(item for item in test.multiselect if item.key == "economics_m05_candidates").options == ["rice"]
    updated = repository.update_profile(farm.id, {"farm_name": "Renamed Farm", "district_id": farm.district_id,
        "acreage": str(farm.acreage), "previous_crop": farm.previous_crop, "next_season": farm.next_season,
        "irrigation_access": farm.irrigation_access, "soil_texture": farm.soil_texture,
        "seasonal_budget_pkr": str(farm.seasonal_budget_pkr)})
    assert updated
    test.run()
    assert next(item for item in test.multiselect if item.key == "economics_m05_candidates").options == []
