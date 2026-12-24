"""Read-only adapter from current M02-M06 state into approved M07-A-R5."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from typing import Any, Mapping

from models.assistant_evidence import (EvidenceError, authoritative_fingerprint,
    build_evidence, farm_fingerprint)
from engine.rotation import (build_dependency_payload, canonical_dependency_fingerprint,
    load_comparison_policy, _stable_hash)
from services.knowledge_base import load_knowledge_base
from services.rotation_service import (get_validated_active_farm, load_offline_climate_context,
    load_demo_scenario)
from services.economics_service import dependency_fingerprint
from storage.farm_repository import get_active_farm_context


class AssistantReadinessError(ValueError):
    """Current producer state is missing or cannot be authoritatively rebound."""


def build_current_evidence(state: Mapping[str, Any], *, database_path: str | None = None,
                           owner_id: str | None = None):
    """Re-read authoritative farm/catalog/climate inputs and bind current M05/M06 results.

    This function performs no climate network request and runs no M05/M06
    scoring or calculations. M05 freshness is checked by rebuilding its
    authoritative input payload and comparing the saved result fingerprint.
    """
    try:
        profile = get_active_farm_context(database_path, owner_id=owner_id)
        if profile is None: raise AssistantReadinessError("no_active_farm")
        farm = asdict(profile); farm["farm_fingerprint"] = farm_fingerprint(farm)
        snapshot = get_validated_active_farm(database_path, owner_id=owner_id)
        if snapshot is None or snapshot.profile_id != farm["id"]: raise AssistantReadinessError("farm_changed")

        kb = load_knowledge_base()
        climate = load_offline_climate_context(snapshot)
        if not climate.get("available"): raise AssistantReadinessError("climate_unavailable")
        climate_deps={field:climate[field] for field in (
            "dataset_identity","dataset_checksum","district_id","season_id","period_start","period_end")}
        climate_deps.update(location_mode=farm["location_mode"],latitude=farm["latitude"],longitude=farm["longitude"])

        retained_rotation = state.get("rotation_result")
        mode=state.get("rotation_mode_choice_state", "evidence_first")
        rotation_generated_at=state.get("rotation_generated_at")
        if (not isinstance(retained_rotation, Mapping) or retained_rotation.get("analysis_mode") != mode
                or not isinstance(rotation_generated_at,str)):
            raise AssistantReadinessError("current_rotation_required")
        intended=retained_rotation.get("baseline_crop_id")
        scenario=None; assumptions=[]; acknowledged=False
        if mode=="hypothetical_scenario":
            scenario=load_demo_scenario()
            acknowledged=bool(state.get("rotation_acknowledged_state",False))
            enabled=bool(state.get("rotation_demo_enabled_state",False))
            if enabled:
                for base in scenario.get("assumptions",[]):
                    crop_id=base.get("crop_id"); factor=base.get("factor_id")
                    if crop_id not in {row.get("crop_id") for row in retained_rotation.get("candidate_results",[]) if isinstance(row,Mapping)}:
                        continue
                    if not state.get(f"rotation_include_{crop_id}_{factor}_state",True): continue
                    score=state.get(f"rotation_score_{crop_id}_{factor}_state",base.get("score"))
                    edited=score != base.get("score")
                    provenance="user_supplied" if edited else base.get("provenance_type",scenario.get("provenance_type"))
                    assumptions.append({**base,"score":score,"scenario_id":scenario["scenario_id"],
                        "scenario_version":scenario["scenario_version"],"provenance_type":provenance,
                        "rationale":"User-edited hypothetical preference; not agricultural evidence." if edited
                            else base.get("rationale",scenario.get("rationale")),
                        "limitations":base.get("limitations",scenario.get("limitations",[]))})
        policy=load_comparison_policy()
        payload=build_dependency_payload(farm=snapshot.to_dict(),intended_crop_id=intended,
            analysis_mode=mode,climate_context=climate,knowledge_base=kb,policy=policy,
            scenario_id=scenario.get("scenario_id") if scenario else None,
            scenario_version=scenario.get("scenario_version") if scenario else None,
            scenario_assumptions=assumptions,assumptions_acknowledged=acknowledged)
        current_rotation_fingerprint=canonical_dependency_fingerprint(payload)
        if current_rotation_fingerprint != retained_rotation.get("input_fingerprint"):
            raise AssistantReadinessError("stale_rotation")
        current_rotation=retained_rotation
        knowledge_digest=_stable_hash(payload["knowledge"])
        catalog_identity="kisan-local-ag-catalog"
        catalog_version=authoritative_fingerprint({"crops":kb.crops,"sources":kb.sources,"rotation":kb.rotation})
        rotation_deps={"input_fingerprint":canonical_dependency_fingerprint(payload),
            "dataset_identity":climate["dataset_identity"],"dataset_checksum":climate["dataset_checksum"],
            "catalog_identity":catalog_identity,"catalog_version":catalog_version,
            "knowledge_catalog_version":knowledge_digest,
            "comparison_policy_version":current_rotation["comparison_policy_version"],
            "analysis_mode":mode,"baseline_crop_id":intended,
            "candidate_crop_ids":[row["crop_id"] for row in current_rotation["candidate_results"]]}
        if scenario:
            rotation_deps.update(scenario_id=scenario.get("scenario_id"),scenario_version=scenario.get("scenario_version"))

        econ=state.get("economics_result")
        econ_snapshot=state.get("assistant_economics_snapshot")
        generated_at=state.get("economics_generated_at")
        if (not isinstance(econ,Mapping) or econ.get("status")!="valid" or not isinstance(econ_snapshot,Mapping)
                or not isinstance(generated_at,str) or econ_snapshot.get("farm_id") != farm["id"]):
            raise AssistantReadinessError("current_farm_economics_required")
        if econ_snapshot.get("rotation_identity") != current_rotation.get("input_fingerprint"):
            raise AssistantReadinessError("stale_economics")
        farm_context={"profile_id":str(profile.id),"acreage":str(profile.acreage),
            "seasonal_budget_pkr":int(profile.seasonal_budget_pkr),"district_id":str(profile.district_id),
            "previous_crop":str(profile.previous_crop),"previous_crop_other":profile.previous_crop_other,
            "location_mode":str(profile.location_mode),"latitude":None if profile.latitude is None else str(profile.latitude),
            "longitude":None if profile.longitude is None else str(profile.longitude),"next_season":str(profile.next_season),
            "irrigation_access":str(profile.irrigation_access),"soil_texture":str(profile.soil_texture),
            "soil_ph":None if profile.soil_ph is None else str(profile.soil_ph),"updated_at":str(profile.updated_at),
            "area_source":econ_snapshot["area_source"],"budget_source":econ_snapshot["budget_source"]}
        econ_fp=dependency_fingerprint(inputs=econ_snapshot["inputs"],farm_id=farm["id"],
            farm_acreage=Decimal(str(profile.acreage)),scenarios=econ_snapshot["scenarios"],
            sensitivity=econ_snapshot["sensitivity"],rotation_identity=current_rotation["input_fingerprint"],
            comparison_crops=econ_snapshot["comparison_crops"],comparison_inputs=econ_snapshot["comparison_inputs"],
            farm_context=farm_context)
        if econ_fp != econ_snapshot.get("fingerprint") or econ_fp != econ.get("dependency_fingerprint"):
            raise AssistantReadinessError("stale_economics")

        crop_id=intended or farm["previous_crop"]
        crop=kb.get_crop(crop_id)
        if crop is None: raise AssistantReadinessError("catalog_evidence_unavailable")
        source_ids=sorted({sid for block in crop["evidence"].values() for sid in block.get("source_ids",[])})
        knowledge={**crop,"catalog_identity":catalog_identity,"catalog_version":catalog_version,"source_ids":source_ids}
        climate_stamp=climate.get("retrieved_at")
        if not isinstance(climate_stamp,str): raise AssistantReadinessError("climate_provenance_missing")
        now=datetime.now(timezone.utc)
        envelope={"status":"valid","farm_id":farm["id"],"farm_fingerprint":farm["farm_fingerprint"]}
        climate_result={**climate,**envelope,"generated_at":climate_stamp,
            "source_ids":["NASA_POWER"],"dependency_fingerprint":authoritative_fingerprint(climate_deps)}
        rotation_result={**current_rotation,**envelope,"generated_at":rotation_generated_at,
            "dependency_fingerprint":authoritative_fingerprint(rotation_deps)}
        ebase=econ.get("base",{}); metrics=ebase.get("metrics",{}) if isinstance(ebase,Mapping) else {}
        total_profit=metrics.get("total_net_profit",{}).get("value") if isinstance(metrics,Mapping) else None
        econ_data={**econ,**envelope,"generated_at":generated_at,"farm_context":{"farm_id":farm["id"],
            "farm_acreage":str(profile.acreage)},"result_fingerprint":econ_fp,
            "synthetic":bool(ebase.get("provenance",{}).get("calculation_classification")=="synthetic_demo"),
            "calculation_classification":ebase.get("provenance",{}).get("calculation_classification"),
            "crop_id":ebase.get("crop_id"),"acreage":str(ebase.get("acreage")),"currency":ebase.get("currency"),
            "yield_unit":ebase.get("yield_unit"),"profit_pkr":total_profit,"unit":"PKR",
            "source_ids":[],"assumption_ids":econ.get("assumptions",[])}
        econ_deps={"result_fingerprint":econ_fp,"base_crop_id":econ_data["crop_id"],
            "cultivated_acreage":econ_data["acreage"],"scenario_ids":sorted(econ.get("scenarios",{}).get("scenarios",{})),
            "sensitivity_adjustment_pct":str(econ.get("sensitivity",{}).get("adjustment_pct")),
            "comparison_crop_ids":sorted((econ.get("crop_comparison") or {}).get("results",{})),
            "rotation_identity":current_rotation_fingerprint,"farm_acreage":str(profile.acreage)}
        econ_data["dependency_fingerprint"]=authoritative_fingerprint(econ_deps)
        knowledge_deps={"catalog_identity":catalog_identity,"catalog_version":catalog_version,
            "knowledge_catalog_version":knowledge_digest}
        dependencies={"climate":climate_deps,"knowledge_base":knowledge_deps,
            "rotation":rotation_deps,"economics":econ_deps}
        return build_evidence(farm=farm,knowledge=knowledge,climate=climate_result,
            rotation=rotation_result,economics=econ_data,authoritative_dependencies=dependencies,now=now)
    except AssistantReadinessError:
        raise
    except (EvidenceError, OSError, ValueError, TypeError, KeyError, AttributeError, ArithmeticError) as exc:
        raise AssistantReadinessError(f"evidence_unavailable_or_stale:{type(exc).__name__}:{exc}") from exc


def private_values_for_profile(profile: Any) -> tuple[str, ...]:
    return tuple(str(value) for value in (getattr(profile,"id",None),getattr(profile,"farm_name",None),
        getattr(profile,"latitude",None),getattr(profile,"longitude",None)) if value not in (None,""))


__all__=["AssistantReadinessError","build_current_evidence","private_values_for_profile"]
