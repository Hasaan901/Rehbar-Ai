from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import app
from services.assistant import OllamaStatus
from models.farm_profile import validate_profile_input
from storage.farm_repository import FarmRepository
from ui.translations import t


def _run_app(monkeypatch, tmp_path, ollama=None, database_health=None, db_name="app.sqlite3"):
    from tests.auth_helpers import provision_and_authenticate_apptest
    db = tmp_path / db_name
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    if ollama is not None:
        monkeypatch.setattr("views.overview.check_ollama", lambda: ollama)
    if database_health is not None:
        monkeypatch.setattr("views.overview.database_health", lambda _path: database_health)
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, db)
    return test.run()


def _repo(test, db_path):
    return FarmRepository(db_path, owner_id=test.session_state["_active_owner_id"])


def _rendered_markdown(test):
    return "\n".join(item.value for item in test.markdown)


def test_translations_exist_for_navigation_and_overview():
    for language in ("English", "اردو"):
        assert t(language, "nav_overview")
        assert t(language, "hero")
        assert t(language, "status_unavailable")


def test_overview_has_four_readiness_cards_and_approved_districts(monkeypatch, tmp_path):
    ollama = OllamaStatus(True, True, "available", ("qwen2.5:7b",))
    test = _run_app(monkeypatch, tmp_path, ollama=ollama)
    assert not test.exception
    rendered = _rendered_markdown(test)
    assert all(label in rendered for label in (
        "Local database", "Ollama service", "Selected model", "Python runtime"
    ))
    assert rendered.count('class="status-card"') == 4
    assert "Sheikhupura" in rendered
    assert "Faisalabad" in rendered
    assert "Bahawalpur" in rendered
    assert "2006–2025" in rendered
    obsolete_names = ("La" + "hore", "Mul" + "tan")
    assert not any(name in rendered for name in obsolete_names)


def test_district_count_and_climate_period_derive_from_config(monkeypatch, tmp_path):
    monkeypatch.setattr(app.config, "SUPPORTED_DISTRICTS", ("Sheikhupura", "Faisalabad"))
    monkeypatch.setattr(app.config, "CLIMATE_PERIOD", (2010, 2014))
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline"))
    rendered = _rendered_markdown(test)
    assert '<bdi dir="ltr">2</bdi>' in rendered
    assert "2010–2014" in rendered
    assert "Sheikhupura" in rendered and "Faisalabad" in rendered


@pytest.mark.parametrize(
    ("ollama", "database_health", "expected_detail"),
    [
        (OllamaStatus(True, True, "available", ("qwen2.5:7b",)), None, "qwen2.5:7b is installed"),
        (OllamaStatus(True, False, "model missing", ()), None, "qwen2.5:7b is not installed"),
        (OllamaStatus(False, False, "offline", ()), None, "Ollama is unavailable"),
        (OllamaStatus(True, True, "available", ("qwen2.5:7b",)), (False, "Database has not been initialized."), "database is not ready"),
    ],
)
def test_readiness_states_are_truthful(monkeypatch, tmp_path, ollama, database_health, expected_detail):
    test = _run_app(monkeypatch, tmp_path, ollama=ollama, database_health=database_health)
    assert not test.exception
    rendered = _rendered_markdown(test)
    assert expected_detail.lower() in rendered.lower()
    if ollama.available and not ollama.model_available:
        assert "Ollama is responding" in rendered
        assert "qwen2.5:7b is not installed" in rendered
    if not ollama.available:
        assert "Start Ollama to check whether qwen2.5:7b is installed" in rendered


def test_urdu_overview_has_rtl_root_translated_diagnostics_and_date(monkeypatch, tmp_path):
    ollama = OllamaStatus(True, False, "missing model", ())
    test = _run_app(monkeypatch, tmp_path, ollama=ollama)
    test.radio(key="language").set_value("اردو").run()
    rendered = _rendered_markdown(test)
    assert 'class="kisan-overview locale-urdu" lang="ur" dir="rtl"' in rendered
    assert "شیخوپورہ" in rendered and "فیصل آباد" in rendered and "بہاولپور" in rendered
    assert '<bdi class="numeric-ltr" dir="ltr">2006–2025</bdi>' in rendered
    assert "اویاما اس ڈیوائس پر جواب دے رہا ہے" in rendered
    assert "qwen2.5:7b ابھی اویاما میں انسٹال نہیں" in rendered


def test_navigation_page_persists_through_repeated_language_switches(monkeypatch, tmp_path):
    offline = OllamaStatus(False, False, "offline", ())
    test = _run_app(monkeypatch, tmp_path, ollama=offline)
    nav = test.radio(key="navigation_page")
    assert nav.value == "overview"

    nav.set_value("farm_profile").run()
    assert test.radio(key="navigation_page").value == "farm_profile"
    assert "Your farm profile" in " ".join(item.value for item in test.title)

    test.radio(key="language").set_value("اردو").run()
    assert test.radio(key="navigation_page").value == "farm_profile"
    assert "آپ کا فارم پروفائل" in " ".join(item.value for item in test.title)

    test.radio(key="navigation_page").set_value("rotation").run()
    assert test.radio(key="navigation_page").value == "rotation"
    assert "اگلی فصل کا منصوبہ" in " ".join(item.value for item in test.title)

    test.radio(key="language").set_value("English").run()
    assert test.radio(key="navigation_page").value == "rotation"
    assert "Plan your next crop" in " ".join(item.value for item in test.title)

    test.radio(key="language").set_value("اردو").run()
    assert test.radio(key="navigation_page").value == "rotation"
    assert "اگلی فصل کا منصوبہ" in " ".join(item.value for item in test.title)

    test.radio(key="navigation_page").set_value("overview").run()
    assert test.radio(key="navigation_page").value == "overview"
    assert "بہتر فصلیں۔" in _rendered_markdown(test)
    assert not test.exception


@pytest.mark.parametrize("page_id", (
    "farm_profile", "climate", "rotation", "economics", "assistant", "dashboard", "report"
))
def test_overview_quick_navigation_opens_each_implemented_page(monkeypatch, tmp_path, page_id):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.button(key=f"overview_go_{page_id}").click().run()
    assert not test.exception
    assert test.radio(key="navigation_page").value == page_id


def test_rotation_has_no_fabricated_farm_and_keeps_library_available(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("rotation").run()
    assert not test.exception
    assert "No active farm is selected" in " ".join(item.value for item in test.info)
    assert "Open Farm Profile" in " ".join(item.label for item in test.button)
    assert "This library does not rank crops." in " ".join(item.value for item in test.caption)
    assert test.radio(key="navigation_page").value == "rotation"


def test_rotation_default_evidence_mode_uses_active_farm_and_never_scores_catalog(monkeypatch, tmp_path):
    db = tmp_path / "rotation.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    from tests.auth_helpers import provision_and_authenticate_apptest
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, app.config.DATABASE_PATH)
    test.run()
    repository = _repo(test, db)
    saved = repository.create_profile(validate_profile_input({"farm_name": "Context farm", "district_id": "sheikhupura",
        "acreage": "3", "previous_crop": "rice", "next_season": "rabi", "irrigation_access": "limited",
        "soil_texture": "loamy", "seasonal_budget_pkr": "50000"}))
    test.run()
    test.radio(key="navigation_page").set_value("rotation").run()
    assert not test.exception
    assert test.radio(key="rotation_mode_choice_widget_en").value == "evidence_first"
    assert "Context farm" in " ".join(item.value for item in test.markdown)
    assert "wheat" in " ".join(item.value for item in test.markdown)
    assert not test.button(key="rotation_compare_button").disabled
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    assert "no numerical suitability ranking" in " ".join(item.value for item in test.info)
    assert all(assessment.get("score") is None
               for candidate in test.session_state.rotation_result["candidate_results"]
               for assessment in candidate["factor_assessments"].values())
    assert repository.get_active_profile().id == saved.id
    assert len(repository.list_profiles()) == 1


def test_rotation_scenario_mode_requires_explicit_demo_and_acknowledgement(monkeypatch, tmp_path):
    db = tmp_path / "rotation-scenario.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    from tests.auth_helpers import provision_and_authenticate_apptest
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, app.config.DATABASE_PATH)
    test.run()
    _repo(test, db).create_profile(validate_profile_input({"farm_name": "Context farm", "district_id": "sheikhupura",
        "acreage": "3", "previous_crop": "rice", "next_season": "rabi", "irrigation_access": "limited",
        "soil_texture": "loamy", "seasonal_budget_pkr": "50000"}))
    test.run(); test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    assert not test.exception
    assert test.session_state.rotation_demo_enabled_state is False
    assert "Enable the demonstration assumptions" in " ".join(item.value for item in test.info)
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    assert not test.exception
    assert test.session_state.rotation_acknowledged_state is False
    test.button(key="rotation_compare_button").click().run()
    assert "ASSUMPTION_NOT_ACKNOWLEDGED" in test.session_state.rotation_result["blocking_reason_codes"]
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    result = test.session_state.rotation_result
    assert result["analysis_mode"] == "hypothetical_scenario"
    assert "profitability" not in result["comparable_factor_ids"]
    assert result["ranking_status"] in {"conditional_scenario_leader", "sensitive_scenario", "no_clear_scenario_leader"}
    fingerprint = result["input_fingerprint"]
    test.radio(key="language").set_value("اردو").run()
    assert test.radio(key="rotation_mode_choice_widget_ur").value == "hypothetical_scenario"
    assert test.checkbox(key="rotation_acknowledged_widget_ur").value is True
    assert test.session_state.rotation_acknowledged_state is True
    assert test.session_state.rotation_result["input_fingerprint"] == fingerprint
    assert "نتیجہ پرانا" not in " ".join(item.value for item in test.warning)
    test.radio(key="language").set_value("پنجابی").run()
    assert test.radio(key="rotation_mode_choice_widget_pa").value == "hypothetical_scenario"


def test_language_change_preserves_comparison(monkeypatch, tmp_path):
    test=_run_app(monkeypatch,tmp_path,ollama=OllamaStatus(False,False,"offline",()))
    db=_repo(test, tmp_path/"app.sqlite3")
    db.create_profile(validate_profile_input({"farm_name":"Synthetic","district_id":"sheikhupura","acreage":"2","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited","soil_texture":"loamy","seasonal_budget_pkr":"1000"}))
    test.run(); test.radio(key="navigation_page").set_value("rotation").run()
    test.button(key="rotation_compare_button").click().run()
    fp=test.session_state.rotation_result["input_fingerprint"]
    for lang in ("اردو","پنجابی","English"):
        test.radio(key="language").set_value(lang).run()
        assert test.session_state.rotation_result["input_fingerprint"]==fp
        assert not any("نتیجہ پرانا" in getattr(w,"value","") for w in test.warning)


def test_climate_cache_change_invalidates_comparison(monkeypatch, tmp_path):
    from copy import deepcopy
    from services.climate import (
        get_historical_dataset, historical_key, load_curated_snapshot,
        resolve_climate_location,
    )
    from services.climate_cache import save_cache

    cache_dir = tmp_path / "climate-cache"
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(cache_dir))
    location = resolve_climate_location("sheikhupura")
    source = load_curated_snapshot(location)
    assert source is not None
    records = deepcopy(source["records"])
    manifest = {**source["manifest"], "date_start": "2006-01-01",
                "date_end": "2025-12-31"}
    key = historical_key(location)
    initial = save_cache(cache_dir, key, records, manifest)
    assert get_historical_dataset(location, offline=True)["cache_status"] == "cached_historical_data"

    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    _repo(test, tmp_path / "app.sqlite3").create_profile(validate_profile_input({
        "farm_name": "Synthetic cache farm", "district_id": "sheikhupura",
        "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy",
        "seasonal_budget_pkr": "1000",
    }))
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    # Deliberately separated synthetic scores create a stable conditional leader.
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    result = test.session_state.rotation_result
    old_fingerprint = result["input_fingerprint"]
    assert result["climate_context"]["cache_status"] == "cached_historical_data"
    assert result["climate_context"]["dataset_checksum"] == initial["normalized_sha256"]
    assert result["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Update the temporary cache through the real integrity-checked writer.
    # These modified records are synthetic test data, not genuine observations.
    records[0]["precipitation_mm"] += 1.0
    changed = save_cache(cache_dir, key, records, manifest)
    assert changed["normalized_sha256"] != initial["normalized_sha256"]
    reread = get_historical_dataset(location, offline=True)
    assert reread["cache_status"] == "cached_historical_data"
    assert reread["manifest"]["normalized_sha256"] == changed["normalized_sha256"]

    test.run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)
    # Explicit recalculation must consume the changed dataset.
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["input_fingerprint"] != old_fingerprint
    assert refreshed["climate_context"]["dataset_checksum"] == changed["normalized_sha256"]
    # Warning is rendered before the button handler in the existing view;
    # check the subsequent normal rerun for a clean current comparison.
    test.run()
    assert not test.exception
    assert warning not in [w.value for w in test.warning]



def test_policy_change_invalidates_comparison(monkeypatch, tmp_path):
    import json
    from functools import partial
    from engine.rotation import POLICY_PATH, load_comparison_policy
    from services import rotation_service

    # Redirect only the policy file path; the real loader, engine, fingerprint
    # and Streamlit view still execute. Never edit the repository policy.
    policy_file = tmp_path / "rotation_policy.json"
    policy = json.loads(Path(POLICY_PATH).read_text(encoding="utf-8"))
    assert policy["minimum_evaluated_weight_coverage_pct"] == 60
    policy_file.write_text(json.dumps(policy), encoding="utf-8")
    monkeypatch.setattr(rotation_service, "load_comparison_policy",
                        partial(load_comparison_policy, policy_file))
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))

    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    _repo(test, tmp_path / "app.sqlite3").create_profile(validate_profile_input({
        "farm_name": "Synthetic policy farm", "district_id": "sheikhupura",
        "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy",
        "seasonal_budget_pkr": "1000",
    }))
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    old_fingerprint = original["input_fingerprint"]
    assert original["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Change an effective threshold without changing the policy version.
    # M05 has at most 85% evaluated coverage, so 90% must block ranking.
    policy["minimum_evaluated_weight_coverage_pct"] = 90
    policy_file.write_text(json.dumps(policy), encoding="utf-8")
    assert load_comparison_policy(policy_file)["minimum_evaluated_weight_coverage_pct"] == 90
    test.run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)

    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["input_fingerprint"] != old_fingerprint
    assert refreshed["climate_context"]["dataset_checksum"] == original["climate_context"]["dataset_checksum"]
    assert "INSUFFICIENT_WEIGHT_COVERAGE" in refreshed["blocking_reason_codes"]
    assert refreshed["scenario_leader"] is None
    test.run()
    assert not test.exception
    assert warning not in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)


def test_knowledge_change_invalidates_comparison(monkeypatch, tmp_path):
    import json
    from functools import partial
    import shutil
    from services.knowledge_base import DEFAULT_ROOT, load_knowledge_base
    from views import rotation, knowledge_library
    from services import rotation_service

    # Redirect only the catalog path; preserve the real loader and UI.
    root = tmp_path / "knowledge"
    shutil.copytree(DEFAULT_ROOT, root)
    loader = partial(load_knowledge_base, root)
    monkeypatch.setattr(rotation_service, "load_knowledge_base", loader)
    monkeypatch.setattr(rotation, "load_knowledge_base", loader)
    monkeypatch.setattr(knowledge_library, "load_knowledge_base", loader)
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))

    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    _repo(test, tmp_path / "app.sqlite3").create_profile(validate_profile_input({
        "farm_name": "Synthetic knowledge farm", "district_id": "sheikhupura",
        "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy",
        "seasonal_budget_pkr": "1000",
    }))
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    old_fingerprint = original["input_fingerprint"]
    assert original["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Change descriptive metadata in an isolated catalog, not agronomic scores.
    catalog_file = root / "crops.json"
    catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    wheat = next(c for c in catalog["crops"] if c["crop_id"] == "wheat")
    wheat["cultivation_notes"]["en"] += " Synthetic regression fixture marker."
    catalog_file.write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    assert "Synthetic regression fixture marker." in loader().get_crop("wheat")["cultivation_notes"]["en"]
    test.run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)

    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["input_fingerprint"] != old_fingerprint
    assert refreshed["climate_context"]["dataset_checksum"] == original["climate_context"]["dataset_checksum"]
    assert refreshed["knowledge_catalog_version"] != original["knowledge_catalog_version"]
    assert refreshed["scenario_leader"] == "wheat"
    test.run()
    assert not test.exception
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)


def test_active_farm_change_invalidates_comparison(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))
    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    repository = _repo(test, tmp_path / "app.sqlite3")
    inputs = {"farm_name": "Synthetic farm A", "district_id": "sheikhupura",
              "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
              "irrigation_access": "limited", "soil_texture": "loamy",
              "seasonal_budget_pkr": "1000"}
    first = repository.create_profile(validate_profile_input(inputs))
    second = repository.create_profile(validate_profile_input({**inputs, "farm_name": "Synthetic farm B"}))
    assert first.id != second.id
    assert repository.set_active_profile(first.id)
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    old_fingerprint = original["input_fingerprint"]
    assert original["farm_context"]["profile_id"] == first.id
    assert original["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Change only the active farm through the real repository. Both farms
    # have the same agronomic inputs and district, but distinct identities.
    assert repository.set_active_profile(second.id)
    assert repository.get_active_profile().id == second.id
    test.run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)

    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["farm_context"]["profile_id"] == second.id
    assert refreshed["input_fingerprint"] != old_fingerprint
    assert refreshed["climate_context"]["dataset_checksum"] == original["climate_context"]["dataset_checksum"]
    assert refreshed["scenario_leader"] == "wheat"
    test.run()
    assert not test.exception
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)
    assert repository.get_active_profile().id == second.id
    assert len(repository.list_profiles()) == 2


def test_scenario_change_invalidates_comparison(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))
    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    repository = _repo(test, tmp_path / "app.sqlite3")
    inputs = {"farm_name": "Synthetic scenario farm", "district_id": "sheikhupura",
              "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
              "irrigation_access": "limited", "soil_texture": "loamy",
              "seasonal_budget_pkr": "1000"}
    first = repository.create_profile(validate_profile_input(inputs))
    assert repository.set_active_profile(first.id)
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    old_fingerprint = original["input_fingerprint"]
    assert original["farm_context"]["profile_id"] == first.id
    assert original["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Change an actual scenario control without requesting a new comparison.
    # Climate weight is 30 and the common denominator is 85.
    test.slider(key="rotation_score_wheat_climate_en").set_value(70).run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)

    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["input_fingerprint"] != old_fingerprint
    assert refreshed["farm_context"]["profile_id"] == first.id
    assert refreshed["climate_context"]["dataset_checksum"] == original["climate_context"]["dataset_checksum"]
    before = {c["crop_id"]: c for c in original["candidate_results"]}
    after = {c["crop_id"]: c for c in refreshed["candidate_results"]}
    assert before["wheat"]["scenario_index"] == pytest.approx(90)
    assert after["wheat"]["scenario_index"] == pytest.approx((30 * 70 + 55 * 90) / 85)
    for crop in ("chickpea", "mustard"):
        assert after[crop]["scenario_index"] == before[crop]["scenario_index"]
    assert refreshed["scenario_leader"] == "wheat"
    test.run()
    assert not test.exception
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)


def test_engine_ui_dependency_fingerprint_consistency(monkeypatch, tmp_path):
    from copy import deepcopy
    from engine.rotation import analyze_rotation, load_comparison_policy
    from services.knowledge_base import load_knowledge_base
    from services.rotation_service import compare_farm_rotation, get_validated_active_farm
    import views.rotation as rotation_view

    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))
    calls = []

    def observe_comparison(farm, **kwargs):
        # Observe the real service, without replacing the engine or its fingerprint.
        result = compare_farm_rotation(farm, **kwargs)
        if kwargs["analysis_mode"] == "hypothetical_scenario":
            calls.append((farm, deepcopy(kwargs), deepcopy(result)))
        return result

    monkeypatch.setattr(rotation_view, "compare_farm_rotation", observe_comparison)
    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    repository = _repo(test, tmp_path / "app.sqlite3")
    saved = repository.create_profile(validate_profile_input({
        "farm_name": "Synthetic fingerprint farm", "district_id": "sheikhupura",
        "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy",
        "seasonal_budget_pkr": "1000"}))
    assert repository.set_active_profile(saved.id)
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    stored = deepcopy(test.session_state.rotation_result)
    assert stored["scenario_leader"] == "wheat"
    assert stored["farm_context"]["profile_id"] == saved.id
    assert stored["climate_context"]["available"] is True
    assert len(stored["input_fingerprint"]) == 64
    assert calls
    farm, kwargs, service_result = calls[-1]
    assert farm == get_validated_active_farm(tmp_path / "app.sqlite3", owner_id=test.session_state["_active_owner_id"])
    assert kwargs["assumptions_acknowledged"] is True
    assert len(kwargs["scenario_assumptions"]) == 12
    # Invoke the pure engine directly with the actual effective UI inputs.
    direct = analyze_rotation(
        farm, intended_crop_id=kwargs["intended_crop_id"],
        knowledge_base=load_knowledge_base(), climate_context=kwargs["climate_context"],
        analysis_mode=kwargs["analysis_mode"], scenario_id=kwargs["scenario"]["scenario_id"],
        scenario_version=kwargs["scenario"]["scenario_version"],
        scenario_assumptions=kwargs["scenario_assumptions"],
        assumptions_acknowledged=kwargs["assumptions_acknowledged"],
        policy=load_comparison_policy())
    fingerprint = stored["input_fingerprint"]
    assert direct["input_fingerprint"] == service_result["input_fingerprint"] == fingerprint
    assert direct["candidate_results"] == stored["candidate_results"]
    assert test.session_state.rotation_result_control_fingerprint == fingerprint

    # A subsequent ordinary rerun must really invoke freshness computation.
    calls.clear()
    test.run()
    assert not test.exception
    assert calls, "The UI did not recompute the current comparison dependencies"
    assert all(result["input_fingerprint"] == fingerprint for _, _, result in calls)
    assert test.session_state.rotation_result["input_fingerprint"] == fingerprint
    assert t("English", "rotation_result_stale") not in [w.value for w in test.warning]
    leader_label = t("English", "rotation_status_leader") + ":"
    assert any(i.value.startswith(leader_label) for i in test.info)


def test_stale_comparison_does_not_expose_leader(monkeypatch, tmp_path):
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))
    test = _run_app(monkeypatch, tmp_path,
                    ollama=OllamaStatus(False, False, "offline", ()))
    repository = _repo(test, tmp_path / "app.sqlite3")
    inputs = {"farm_name": "Synthetic scenario farm", "district_id": "sheikhupura",
              "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
              "irrigation_access": "limited", "soil_texture": "loamy",
              "seasonal_budget_pkr": "1000"}
    first = repository.create_profile(validate_profile_input(inputs))
    assert repository.set_active_profile(first.id)
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    for crop in ("wheat", "chickpea", "mustard"):
        for factor in ("climate", "water", "soil", "rotation"):
            test.slider(key=f"rotation_score_{crop}_{factor}_en").set_value(
                90 if crop == "wheat" else 20)
    test.run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    old_fingerprint = original["input_fingerprint"]
    assert original["farm_context"]["profile_id"] == first.id
    assert original["scenario_leader"] == "wheat"
    warning = t("English", "rotation_result_stale")
    leader_label = t("English", "rotation_status_leader") + ":"
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)

    # Invalidate using the actual widget. The stored result must not expose
    # an accepted leader to another consumer, even when the UI hides it.
    test.slider(key="rotation_score_wheat_climate_en").set_value(70).run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert not any(i.value.startswith(leader_label) for i in test.info)
    stale = test.session_state.rotation_result
    assert stale["scenario_leader"] is None
    assert stale["ranking_status"] == "ranking_unavailable"
    assert "STALE_COMPARISON" in stale["blocking_reason_codes"]
    assert test.session_state.rotation_result_control_fingerprint is None

    # Restoring the original input must not resurrect guidance without a
    # fresh explicit comparison, even though its fingerprint matches again.
    test.slider(key="rotation_score_wheat_climate_en").set_value(90).run()
    assert not test.exception
    assert warning in [w.value for w in test.warning]
    assert test.session_state.rotation_result["scenario_leader"] is None
    assert not any(i.value.startswith(leader_label) for i in test.info)
    test.button(key="rotation_compare_button").click().run()
    test.run()
    assert not test.exception
    refreshed = test.session_state.rotation_result
    assert refreshed["input_fingerprint"] == old_fingerprint
    assert refreshed["scenario_leader"] == "wheat"
    assert "STALE_COMPARISON" not in refreshed["blocking_reason_codes"]
    assert warning not in [w.value for w in test.warning]
    assert any(i.value.startswith(leader_label) for i in test.info)


def test_all_navigation_destinations_are_available(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    for page_id in ("farm_profile", "climate", "rotation", "assistant", "dashboard"):
        test.radio(key="navigation_page").set_value(page_id).run()
        assert test.radio(key="navigation_page").value == page_id
        assert not test.exception

def test_assistant_page_renders_safe_no_farm_state_in_all_languages(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("assistant").run()
    assert not test.exception
    assert any("No active farm" in item.value for item in test.info)
    test.radio(key="language").set_value("اردو").run()
    assert not test.exception
    test.radio(key="language").set_value("پنجابی").run()
    assert not test.exception


def test_farm_empty_state_and_urdu_page_render(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("farm_profile").run()
    assert not test.exception
    assert "No farm profiles yet" in " ".join(x.value for x in test.info)
    test.radio(key="language").set_value("اردو").run()
    assert not test.exception
    assert "آپ کا فارم پروفائل" in " ".join(x.value for x in test.title)
    assert test.radio(key="navigation_page").value == "farm_profile"


def test_farm_profile_create_invalid_submit_and_active_persistence(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("farm_profile").run()
    test.text_input(key="farm_form_farm_name").set_value("AppTest Farm")
    test.text_input(key="farm_form_acreage").set_value("3.5")
    test.text_input(key="farm_form_seasonal_budget_pkr").set_value("150000")
    test.selectbox(key="farm_form_district_id").set_value("sheikhupura")
    test.selectbox(key="farm_form_next_season").set_value("rabi")
    test.button(key="farm_submit").click().run()
    assert not test.exception
    assert "AppTest Farm" in _rendered_markdown(test)
    from storage.farm_repository import FarmRepository
    saved = _repo(test, tmp_path / "app.sqlite3").list_profiles()
    assert len(saved) == 1
    assert saved[0].acreage == 3.5
    assert _repo(test, tmp_path / "app.sqlite3").get_active_profile().id == saved[0].id
    test.radio(key="navigation_page").set_value("overview").run()
    assert "Active farm" in _rendered_markdown(test)
    assert "AppTest Farm" in _rendered_markdown(test)


def test_invalid_farm_submission_does_not_create_profile(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("farm_profile").run()
    test.text_input(key="farm_form_farm_name").set_value(" ")
    test.text_input(key="farm_form_acreage").set_value("0")
    test.button(key="farm_submit").click().run()
    assert not test.exception
    from storage.farm_repository import FarmRepository
    assert _repo(test, tmp_path / "app.sqlite3").list_profiles() == []
    assert test.error


def test_language_switch_preserves_unsaved_farm_draft_and_edit_identity(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("farm_profile").run()
    test.text_input(key="farm_form_farm_name").set_value("Draft Test Farm")
    test.text_input(key="farm_form_acreage").set_value("5")
    test.text_input(key="farm_form_seasonal_budget_pkr").set_value("100000")
    test.selectbox(key="farm_form_district_id").set_value("faisalabad")
    test.selectbox(key="farm_form_next_season").set_value("kharif")
    test.button(key="farm_submit").click().run()
    from storage.farm_repository import FarmRepository
    repository = _repo(test, tmp_path / "app.sqlite3")
    before = repository.list_profiles()[0]
    assert repository.get_active_profile().id == before.id
    test.text_input(key="farm_form_acreage").set_value("7.25").run()
    test.radio(key="language").set_value("اردو").run()
    assert test.radio(key="navigation_page").value == "farm_profile"
    assert test.text_input(key="farm_form_acreage").value == "7.25"
    assert test.session_state["farm_selected_id"] == before.id
    test.radio(key="language").set_value("English").run()
    assert test.text_input(key="farm_form_acreage").value == "7.25"
    test.button(key="farm_submit").click().run()
    after = repository.get_profile(before.id)
    assert after.acreage == 7.25
    assert after.created_at == before.created_at
    assert repository.get_active_profile().id == before.id
    assert len(repository.list_profiles()) == 1


def test_farm_delete_requires_confirmation_and_cancel_keeps_profile(monkeypatch, tmp_path):
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    test.radio(key="navigation_page").set_value("farm_profile").run()
    test.text_input(key="farm_form_farm_name").set_value("Delete Test Farm")
    test.text_input(key="farm_form_acreage").set_value("2")
    test.text_input(key="farm_form_seasonal_budget_pkr").set_value("0")
    test.selectbox(key="farm_form_district_id").set_value("bahawalpur")
    test.selectbox(key="farm_form_next_season").set_value("rabi")
    test.button(key="farm_submit").click().run()
    from storage.farm_repository import FarmRepository
    repository = _repo(test, tmp_path / "app.sqlite3")
    profile_id = repository.list_profiles()[0].id
    test.button(key="farm_delete").click().run()
    assert repository.get_profile(profile_id) is not None
    test.button(key="farm_cancel_delete").click().run()
    assert repository.get_profile(profile_id) is not None
    test.button(key="farm_delete").click().run()
    test.button(key="farm_confirm_delete").click().run()
    assert repository.get_profile(profile_id) is None
    assert repository.get_active_profile() is None


def test_farm_page_reports_database_failure_without_crashing(monkeypatch, tmp_path):
    monkeypatch.setattr(app.config, "DATABASE_PATH", tmp_path)
    test = AppTest.from_file(str(Path(app.__file__))).run()
    assert not test.exception
    assert any("database" in item.value.lower() for item in test.error)


def test_malformed_database_is_reported_without_crashing(monkeypatch, tmp_path):
    import sqlite3
    path = tmp_path / "malformed.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE unrelated (id INTEGER)")
    monkeypatch.setattr(app.config, "DATABASE_PATH", path)
    test = AppTest.from_file(str(Path(app.__file__))).run()
    assert not test.exception
    assert "database could not be read" in " ".join(item.value for item in test.error).lower()


def test_corrupt_database_is_reported_as_corrupt(monkeypatch, tmp_path):
    path = tmp_path / "corrupt.sqlite3"
    path.write_bytes(b"not a valid sqlite database")
    monkeypatch.setattr(app.config, "DATABASE_PATH", path)
    test = AppTest.from_file(str(Path(app.__file__))).run()
    assert not test.exception
    assert "database could not be read" in " ".join(item.value for item in test.error).lower()


def test_real_ollama_unavailable_does_not_crash_app(monkeypatch, tmp_path):
    monkeypatch.setattr(app.config, "DATABASE_PATH", tmp_path / "app.sqlite3")
    monkeypatch.setattr(app.config, "OLLAMA_BASE_URL", "http://127.0.0.1:1")
    from tests.auth_helpers import provision_and_authenticate_apptest
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, app.config.DATABASE_PATH)
    test.run()
    assert not test.exception
    assert "Ollama is unavailable" in _rendered_markdown(test)


def test_unsupported_runtime_database_is_reported_not_marked_healthy(monkeypatch, tmp_path):
    import sqlite3

    path = tmp_path / "future.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE app_metadata (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        connection.execute(
            "INSERT INTO app_metadata(key, value) VALUES (?, ?)", ("schema_version", "99")
        )
    monkeypatch.setattr(app.config, "DATABASE_PATH", path)
    monkeypatch.setattr(
        "views.overview.check_ollama",
        lambda: OllamaStatus(False, False, "offline", ()),
    )
    test = AppTest.from_file(str(Path(app.__file__))).run()
    errors = " ".join(item.value for item in test.error)
    assert not test.exception
    assert "Database schema 99 is not supported" in errors


def test_completed_evidence_first_shows_candidate_facts_and_next_actions(monkeypatch, tmp_path):
    db = tmp_path / "evidence.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    from tests.auth_helpers import provision_and_authenticate_apptest
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, app.config.DATABASE_PATH)
    test.run()
    _repo(test, db).create_profile(validate_profile_input({"farm_name": "Evidence fixture",
        "district_id": "sheikhupura", "acreage": "3", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy", "seasonal_budget_pkr": "50000"}))
    test.run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    panel = next(e for e in test.expander if e.label == t("English", "rotation_source_facts") + " — Wheat")
    text = " ".join(m.value for m in panel.markdown)
    assert "450–650" in text
    assert "not rainfall or irrigation estimate" in text
    assert "01 Nov – 20 Nov" in text
    assert "http" in text
    assert t("English", "rotation_next_variety") in _rendered_markdown(test)
    assert t("English", "rotation_next_soil") in _rendered_markdown(test)
    result = test.session_state.rotation_result
    assert result["scenario_leader"] is None
    assert all(a["score"] is None for c in result["candidate_results"] for a in c["factor_assessments"].values())


def test_m05_localized_evidence_and_location_labels(monkeypatch, tmp_path):
    db = tmp_path / "localized.sqlite3"
    monkeypatch.setattr(app.config, "DATABASE_PATH", db)
    from tests.auth_helpers import provision_and_authenticate_apptest
    test = AppTest.from_file(str(Path(app.__file__)))
    provision_and_authenticate_apptest(test, app.config.DATABASE_PATH)
    test.run()
    _repo(test, db).create_profile(validate_profile_input({"farm_name": "Localization fixture",
        "district_id": "sheikhupura", "acreage": "3", "previous_crop": "wheat", "next_season": "kharif",
        "irrigation_access": "limited", "soil_texture": "loamy", "seasonal_budget_pkr": "50000"}))
    test.run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.button(key="rotation_compare_button").click().run()
    fingerprint = test.session_state.rotation_result["input_fingerprint"]
    for language in ("اردو", "پنجابی"):
        test.radio(key="language").set_value(language).run()
        assert not test.exception
        assert test.session_state.rotation_result["input_fingerprint"] == fingerprint
        assert test.session_state.rotation_result["scenario_leader"] is None
        assert t(language, "rotation_next_variety") in _rendered_markdown(test)
        assert t(language, "rotation_soil_maize_detail") in _rendered_markdown(test)
        assert any(t(language, "rotation_location_district_reference") in c.value for c in test.caption)


def test_m05_assumption_provenance_tracks_individual_edits(monkeypatch, tmp_path):
    from services.rotation_service import export_rotation_result, load_demo_scenario

    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate-cache"))
    test = _run_app(monkeypatch, tmp_path, ollama=OllamaStatus(False, False, "offline", ()))
    repository = _repo(test, tmp_path / "app.sqlite3")
    farm = repository.create_profile(validate_profile_input({"farm_name": "Synthetic provenance fixture",
        "district_id": "sheikhupura", "acreage": "2", "previous_crop": "rice", "next_season": "rabi",
        "irrigation_access": "limited", "soil_texture": "loamy", "seasonal_budget_pkr": "1000"}))
    assert repository.set_active_profile(farm.id)
    test.run()
    test.radio(key="language").set_value("English").run()
    test.radio(key="navigation_page").set_value("rotation").run()
    test.radio(key="rotation_mode_choice_widget_en").set_value("hypothetical_scenario").run()
    test.checkbox(key="rotation_demo_enabled_widget_en").check().run()
    test.checkbox(key="rotation_acknowledged_widget_en").check().run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    original = test.session_state.rotation_result
    def provenance(payload):
        return {(c["crop_id"], factor): a["provenance_type"]
                for c in payload["candidate_results"] for factor, a in c["factor_assessments"].items()
                if factor != "profitability"}
    expected = provenance(original)
    assert len(expected) == 12 and set(expected.values()) == {"synthetic_demo"}
    original_score = next(a["score"] for a in load_demo_scenario()["assumptions"]
                          if a["crop_id"] == "wheat" and a["factor_id"] == "climate")
    test.slider(key="rotation_score_wheat_climate_en").set_value(original_score + 1).run()
    assert t("English", "rotation_result_stale") in [w.value for w in test.warning]
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    edited = test.session_state.rotation_result
    expected[("wheat", "climate")] = "user_supplied"
    assert provenance(edited) == expected
    assert provenance(export_rotation_result(edited)) == expected
    assert edited["evaluated_weight_coverage"] == 85
    assert edited["input_fingerprint"] != original["input_fingerprint"]
    for language in ("اردو", "پنجابی", "English"):
        test.radio(key="language").set_value(language).run()
        assert not test.exception
        current = test.session_state.rotation_result
        assert current["input_fingerprint"] == edited["input_fingerprint"]
        assert provenance(current) == expected
        assert t(language, "rotation_result_stale") not in [w.value for w in test.warning]
    test.slider(key="rotation_score_wheat_climate_en").set_value(original_score).run()
    test.button(key="rotation_compare_button").click().run()
    assert not test.exception
    assert set(provenance(test.session_state.rotation_result).values()) == {"synthetic_demo"}
