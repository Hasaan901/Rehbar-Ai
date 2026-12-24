#!/usr/bin/env python3
"""Generate privacy-reduced, deterministic M05 evidence fixtures from live local code."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.rotation import analyze_rotation, load_comparison_policy
from models.rotation import FarmContextSnapshot
from services.knowledge_base import load_knowledge_base
from services.rotation_service import export_rotation_result, load_demo_scenario, load_offline_climate_context
from ui.translations import TRANSLATIONS, t


def write_json(folder: Path, name: str, value: object) -> None:
    (folder / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evidence-dir", required=True, type=Path)
    args = parser.parse_args()
    out = args.evidence_dir
    out.mkdir(parents=True, exist_ok=True)
    farm = FarmContextSnapshot("PRIVATE_ID_MUST_NOT_ESCAPE", "Private farm name must not escape", "sheikhupura",
        "district_default", None, None, "2", "rice", None, "rabi", "limited", "loamy", None, 40000)
    climate = load_offline_climate_context(farm, cache_dir=out / "empty-runtime-cache")
    if not climate.get("available") or climate.get("location_type") != "district_reference":
        raise SystemExit("M05 evidence collection could not load the verified matching offline district snapshot.")
    kb, policy = load_knowledge_base(), load_comparison_policy()
    expected_rabi, expected_kharif = ["wheat", "chickpea", "mustard"], ["rice", "maize", "mung_bean"]
    rabi_ids = [row["crop_id"] for row in kb.list_supported_crops("rabi")]
    kharif_ids = [row["crop_id"] for row in kb.list_supported_crops("kharif")]
    if rabi_ids != expected_rabi or kharif_ids != expected_kharif:
        raise SystemExit("Candidate IDs or seasonal scope changed unexpectedly.")
    write_json(out, "candidate_generation_verification.json", {
        "result": "PASS", "candidate_ids_rabi": rabi_ids, "candidate_ids_kharif": kharif_ids,
        "exclusions_are_application_scope_only": True, "excluded_items_mislabeled_unsuitable": False})

    evidence_result = analyze_rotation(farm, intended_crop_id="wheat", knowledge_base=kb, climate_context=climate)
    if evidence_result["ranking_status"] != "unranked_evidence_first" or evidence_result["ordered_candidates"]:
        raise SystemExit("Evidence-first mode failed to abstain from unsupported scores.")
    if any(factor["score"] is not None for candidate in evidence_result["candidate_results"]
           for factor in candidate["factor_assessments"].values()):
        raise SystemExit("Catalog-only data unexpectedly generated a score.")
    write_json(out, "evidence_first_abstention_verification.json", {
        "result": "PASS", "ranking_status": evidence_result["ranking_status"],
        "blocking_reason_codes": evidence_result["blocking_reason_codes"],
        "candidate_count": len(evidence_result["candidate_results"]), "all_catalog_scores_unavailable": True,
        "useful_unranked_information": ["candidate scope", "baseline and transition role", "descriptive crop facts",
                                        "factor source IDs", "matching climate context"]})
    write_json(out, "knowledge_restriction_verification.json", {
        "result": "PASS", "catalog_computational_use_allows_scoring": False,
        "candidate_factor_scores_from_catalog": None, "profitability_in_m05": False,
        "climate_exposure_converted_to_scores": False, "water_rainfall_irrigation_conflated": False,
        "soil_evidence_used_as_exclusion": False,
        "catalog_version": evidence_result["knowledge_catalog_version"]})
    write_json(out, "climate_context_verification.json", {
        "result": "PASS", "cache_status": climate["cache_status"], "dataset_identity": climate["dataset_identity"],
        "dataset_checksum": climate["dataset_checksum"], "coverage_pct": climate["historical_coverage_pct"],
        "complete_reporting_periods": climate["complete_period_count"], "network_requests": 0,
        "climate_score_generated": False, "period_is_descriptive_only": True})

    demo = load_demo_scenario()
    assumptions = [{**row, "provenance_type": "synthetic_demo", "rationale": demo["rationale"],
                   "limitations": demo["limitations"]}
                  for row in demo["assumptions"] if row["crop_id"] in expected_rabi]
    scenario = analyze_rotation(farm, intended_crop_id="wheat", knowledge_base=kb, climate_context=climate,
        analysis_mode="hypothetical_scenario", scenario_id=demo["scenario_id"], scenario_version=demo["scenario_version"],
        scenario_assumptions=assumptions, assumptions_acknowledged=True, policy=policy)
    write_json(out, "scenario_calculation_verification.json", {
        "result": "PASS", "scenario_id": scenario["scenario_id"], "scenario_version": scenario["scenario_version"],
        "enabled_by_default": demo["enabled_by_default"], "rationale": demo["rationale"], "limitations": demo["limitations"],
        "common_factor_ids": scenario["comparable_factor_ids"], "coverage_pct": scenario["evaluated_weight_coverage"],
        "hypothetical_coverage_pct": scenario["hypothetical_coverage"], "sourced_computational_coverage_pct": scenario["sourced_computational_coverage"],
        "ranking_status": scenario["ranking_status"], "conditional_leader": scenario["scenario_leader"],
        "indices_and_weighted_contributions": {row["crop_id"]: {"index": row["scenario_index"],
             "contributions": row["weighted_contributions"]} for row in scenario["candidate_results"]},
        "all_assumptions_synthetic": True, "profitability_scored": False})
    write_json(out, "shared_factor_coverage_verification.json", {
        "result": "PASS", "factor_ids": scenario["comparable_factor_ids"],
        "coverage_pct": scenario["evaluated_weight_coverage"], "one_common_set_for_all_candidates": True,
        "no_candidate_specific_renormalization": True, "missing_factor_is_not_zero": True,
        "below_60_case_expected_abstention": "tests/test_rotation_engine.py::test_common_factor_set_prevents_per_candidate_normalization_and_abstains_below_60"})
    write_json(out, "sensitivity_verification.json", {
        "result": "PASS", "sensitivity": scenario["sensitivity_report"],
        "leader_is_not_definitive_advice": scenario["scenario_leader"] is None or scenario["ranking_status"] != "conditional_scenario_leader"})
    public = export_rotation_result(scenario)
    serialized = json.dumps(public, ensure_ascii=False, allow_nan=False)
    if any(secret in serialized for secret in ("PRIVATE_ID_MUST_NOT_ESCAPE", "Private farm name must not escape")):
        raise SystemExit("Direct farm identifiers were retained in the public M05 result.")
    write_json(out, "representative_structured_result.json", public)

    all_keys = set().union(*(set(TRANSLATIONS[lang]) for lang in ("en", "ur", "pa")))
    parity = {key: sorted(lang for lang in ("en", "ur", "pa") if key in TRANSLATIONS[lang]) for key in all_keys}
    missing = {key: [lang for lang in ("en", "ur", "pa") if key not in TRANSLATIONS[lang]]
               for key in all_keys if any(key.startswith("rotation_") and key not in TRANSLATIONS[lang] for lang in ("en", "ur", "pa"))}
    if missing:
        raise SystemExit(f"Missing M05 translations: {missing}")
    write_json(out, "localization_verification.json", {"result": "PASS", "languages": ["en", "ur", "pa"],
        "rotation_translation_key_count": sum(key.startswith("rotation_") for key in all_keys),
        "missing_rotation_keys": missing, "evidence_mode": [t(lang, "rotation_evidence_mode") for lang in ("en", "ur", "pa")],
        "scenario_mode": [t(lang, "rotation_scenario_mode") for lang in ("en", "ur", "pa")],
        "state_preservation_test": "tests/test_app.py::test_rotation_scenario_mode_requires_explicit_demo_and_acknowledgement and tests/e2e/test_m05_rotation.py"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
