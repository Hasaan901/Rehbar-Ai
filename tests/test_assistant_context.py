from datetime import datetime, timezone
from decimal import Decimal

from engine.economic_scenarios import demo_adjustments, run_scenarios, run_sensitivity
from engine.rotation import (build_dependency_payload, canonical_dependency_fingerprint,
    load_comparison_policy, _stable_hash)
from models.assistant_evidence import authoritative_fingerprint, serialize_context
from models.economic_scenarios import SensitivitySetting
from models.farm_profile import validate_profile_input
from services.assistant_context import build_current_evidence
from services.economics_service import calculate_base, compare_crop_inputs, dependency_fingerprint
from services.knowledge_base import load_knowledge_base
from services.rotation_service import (get_validated_active_farm, load_offline_climate_context,
    compare_farm_rotation)
from storage.database import initialize_database
from storage.farm_repository import FarmRepository
from tests.test_economic_scenarios import fixture as economic_input


def _farm_context(profile, area_source="farm_profile", budget_source="farm_profile"):
    return {"profile_id":str(profile.id),"acreage":str(profile.acreage),
        "seasonal_budget_pkr":int(profile.seasonal_budget_pkr),"district_id":str(profile.district_id),
        "previous_crop":str(profile.previous_crop),"previous_crop_other":profile.previous_crop_other,
        "location_mode":str(profile.location_mode),"latitude":None if profile.latitude is None else str(profile.latitude),
        "longitude":None if profile.longitude is None else str(profile.longitude),"next_season":str(profile.next_season),
        "irrigation_access":str(profile.irrigation_access),"soil_texture":str(profile.soil_texture),
        "soil_ph":None if profile.soil_ph is None else str(profile.soil_ph),"updated_at":str(profile.updated_at),
        "area_source":area_source,"budget_source":budget_source}


def test_current_adapter_uses_genuine_m02_m03_m04_m05_m06_outputs_and_serializes(tmp_path, monkeypatch):
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate"))
    db=tmp_path/"assistant-local.sqlite3"; initialize_database(db); repo=FarmRepository(db)
    saved=repo.create_profile(validate_profile_input({"farm_name":"Synthetic QA Farm","district_id":"sheikhupura",
        "acreage":"2.5","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
        "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
    profile=repo.get_profile(saved.id); snapshot=get_validated_active_farm(db)
    climate=load_offline_climate_context(snapshot,cache_dir=tmp_path/"climate")
    assert climate["available"]
    m05=compare_farm_rotation(snapshot,intended_crop_id="wheat",analysis_mode="evidence_first",climate_context=climate)
    kb=load_knowledge_base(); inp=economic_input(acreage=Decimal(str(profile.acreage)),seasonal_budget_pkr=Decimal(profile.seasonal_budget_pkr))
    adjustments=demo_adjustments(inp.provenance); sensitivity=SensitivitySetting(Decimal("10"))
    base=calculate_base(inp); scenarios=run_scenarios(inp,adjustments); sensitivity_result=run_sensitivity(inp,sensitivity)
    comparison=compare_crop_inputs({"wheat":inp},adjustments)
    farm_context=_farm_context(profile)
    econ_fp=dependency_fingerprint(inputs=inp,farm_id=profile.id,farm_acreage=Decimal(str(profile.acreage)),
        scenarios=adjustments,sensitivity=sensitivity,rotation_identity=m05["input_fingerprint"],
        comparison_crops=("wheat",),comparison_inputs={"wheat":inp},farm_context=farm_context)
    econ={"schema_version":1,"engine_version":"1.0.0","base":base["base"].to_dict(),
        "warnings":base["warnings"],"scenarios":scenarios,"sensitivity":sensitivity_result,
        "crop_comparison":{"comparable":comparison["comparable"],"leader_crop_id":comparison["leader_crop_id"],
            "tied_crop_ids":comparison["tied_crop_ids"],"results":{k:v.to_dict() for k,v in comparison["results"].items()},
            "scenario_coverage":comparison["scenario_coverage"],"limitations":comparison["limitations"]},
        "assumptions":base["assumptions"],"limitations":base["limitations"],"status":"valid",
        "dependency_fingerprint":econ_fp}
    state={"rotation_result":m05,"rotation_generated_at":datetime.now(timezone.utc).isoformat(),"economics_result":econ,
        "assistant_economics_snapshot":{"inputs":inp,"farm_id":profile.id,"scenarios":adjustments,
            "sensitivity":sensitivity,"comparison_crops":("wheat",),"comparison_inputs":{"wheat":inp},
            "area_source":"farm_profile","budget_source":"farm_profile",
            "rotation_identity":m05["input_fingerprint"],"fingerprint":econ_fp},
        "economics_generated_at":datetime.now(timezone.utc).isoformat()}
    contract=build_current_evidence(state,database_path=str(db))
    payload=serialize_context(contract,max_tokens=200_000)
    assert {item.domain for item in contract.evidence}=={"farm_profile","knowledge_base","climate","rotation","economics"}
    assert "Synthetic QA Farm" not in payload and profile.id not in payload
    assert contract.dependency_fingerprints["farm"]
    assert "ranking_status" in payload and "scenario_count" in payload


def test_current_adapter_rejects_economics_bound_to_different_rotation(tmp_path, monkeypatch):
    monkeypatch.setenv("KISAN_CLIMATE_CACHE_DIR", str(tmp_path / "climate"))
    from copy import deepcopy
    from services.assistant_context import AssistantReadinessError
    db=tmp_path/"assistant-rotation-binding.sqlite3"; initialize_database(db); repo=FarmRepository(db)
    saved=repo.create_profile(validate_profile_input({"farm_name":"Synthetic QA Farm","district_id":"sheikhupura",
        "acreage":"2.5","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
        "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
    profile=repo.get_profile(saved.id); snapshot=get_validated_active_farm(db)
    climate=load_offline_climate_context(snapshot,cache_dir=tmp_path/"climate")
    m05=compare_farm_rotation(snapshot,intended_crop_id="wheat",analysis_mode="evidence_first",climate_context=climate)
    # The complete producer test above supplies a current output. This focused
    # guard verifies that a stale M06-to-M05 binding is rejected at adaptation.
    state={"rotation_result":m05,"rotation_generated_at":datetime.now(timezone.utc).isoformat(),
        "economics_result":{"status":"valid"},"economics_generated_at":datetime.now(timezone.utc).isoformat(),
        "assistant_economics_snapshot":{"farm_id":profile.id,"rotation_identity":"different-rotation"}}
    try:
        build_current_evidence(state,database_path=str(db))
    except AssistantReadinessError as exc:
        assert "stale_economics" in str(exc)
    else:
        raise AssertionError("M06 economics bound to another M05 rotation must be rejected")


def test_current_adapter_refuses_stale_economic_dependencies(tmp_path):
    db=tmp_path/"assistant-local.sqlite3"; initialize_database(db); repo=FarmRepository(db)
    profile=repo.create_profile(validate_profile_input({"farm_name":"Synthetic QA Farm","district_id":"sheikhupura",
        "acreage":"2.5","previous_crop":"rice","next_season":"rabi","irrigation_access":"limited",
        "soil_texture":"loamy","seasonal_budget_pkr":"300000"}))
    from services.assistant_context import AssistantReadinessError
    try:
        build_current_evidence({},database_path=str(db))
    except AssistantReadinessError as exc:
        assert "economics" in str(exc) or "stale" in str(exc) or "rotation" in str(exc)
    else:
        raise AssertionError("Missing current M05/M06 inputs must abstain")
