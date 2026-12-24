from pathlib import Path

from streamlit.testing.v1 import AppTest

import app
from services.climate import district_locations, get_historical_dataset, resolve_climate_location
from storage.farm_repository import FarmRepository


def test_three_verified_genuine_snapshots_have_verified_checksums():
    for district_id in ("sheikhupura","faisalabad","bahawalpur"):
        location=resolve_climate_location(district_id)
        result=get_historical_dataset(location,offline=True)
        assert result["cache_status"]=="verified_genuine_snapshot"
        assert len(result["records"])==7305
        assert result["manifest"]["quality_summary"]["quality"]["dates_with_all_required_variables_valid"]==7305


def test_location_provenance_and_farm_resolution_preserve_profile(tmp_path):
    locations=district_locations()
    assert set(locations)=={"sheikhupura","faisalabad","bahawalpur"}
    repo=FarmRepository(tmp_path/"farm.sqlite3")
    from storage.database import initialize_database
    initialize_database(repo.path)
    farm=repo.create_profile({"farm_name":"Test farm","district_id":"faisalabad","location_mode":"custom_coordinates",
      "latitude":"31.4","longitude":"73.1","acreage":"2","previous_crop":"wheat","previous_crop_other":"",
      "next_season":"rabi","irrigation_access":"unknown","soil_texture":"unknown","soil_ph":"",
      "seasonal_budget_pkr":"0"})
    before=repo.get_profile(farm.id)
    loc=resolve_climate_location("faisalabad",use_active_farm=True,active_farm=farm)
    assert loc.location_type=="custom_farm_coordinates" and loc.membership_verified is False
    assert repo.get_profile(farm.id)==before


def test_climate_empty_state_renders_without_network_or_ollama(monkeypatch,tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db=tmp_path/"app.sqlite3"
    monkeypatch.setattr(app.config,"DATABASE_PATH",db)
    test=AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test,db)
    test.run()
    test.radio(key="navigation_page").set_value("climate").run()
    assert not test.exception
    assert "Historical data have not been loaded" in " ".join(x.value for x in test.info)
    assert test.button(key="climate_load_button")


def test_climate_offline_dashboard_uses_real_snapshot(monkeypatch,tmp_path):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db=tmp_path/"app.sqlite3"
    monkeypatch.setattr(app.config,"DATABASE_PATH",db)
    test=AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test,db)
    test.run()
    test.radio(key="navigation_page").set_value("climate").run()
    test.toggle(key="climate_offline_mode").set_value(True).run()
    test.button(key="climate_load_button").click().run(timeout=30)
    assert not test.exception
    assert "Offline verified snapshot" in " ".join(x.value for x in test.success)
    assert len(test.metric) >= 4
