import json
from pathlib import Path

import pytest

from config import CROP_OPTIONS
from models.crop_identity import RECOMMENDATION_CROP_IDS
from services.knowledge_base import KnowledgeBase, KnowledgeBaseError, load_knowledge_base


def test_catalog_has_exact_persisted_candidate_ids_and_context_values():
    kb = load_knowledge_base()
    assert tuple(c["crop_id"] for c in kb.crops) == RECOMMENDATION_CROP_IDS
    assert set(RECOMMENDATION_CROP_IDS) == {"wheat", "chickpea", "mustard", "rice", "maize", "mung_bean"}
    assert all(CROP_OPTIONS[crop_id] for crop_id in RECOMMENDATION_CROP_IDS)
    assert {"fallow", "other", "unknown"} <= set(CROP_OPTIONS)
    assert len({crop["crop_id"] for crop in kb.crops}) == 6


def test_source_references_and_claim_metadata_resolve():
    kb = load_knowledge_base()
    for crop in kb.crops:
        assert crop["evidence"]
        for claim in crop["evidence"].values():
            assert claim["status"] in {"sourced", "derived", "prototype_assumption", "unavailable"}
            assert all(source_id in {s["source_id"] for s in kb.sources} for source_id in claim["source_ids"])
            if claim["status"] == "derived":
                assert claim.get("transformation")
            if claim["status"] == "unavailable":
                for key, value in crop.items():
                    if key in {"temperature", "water", "soil"}:
                        assert value["value"] is None or value["value"]


def test_season_scope_does_not_hide_other_documented_seasons():
    kb = load_knowledge_base()
    assert [c["crop_id"] for c in kb.list_supported_crops("rabi")] == ["wheat", "chickpea", "mustard"]
    assert [c["crop_id"] for c in kb.list_supported_crops("kharif")] == ["rice", "maize", "mung_bean"]
    maize = kb.get_crop("maize")
    assert any(w["season"] == "spring" and not w["mvp_eligible"] for w in maize["growing_windows"])
    mung = kb.get_growing_windows("mung_bean")
    assert any(w["regional_zone"] == "Central Punjab" and w["season"] == "kharif" for w in mung)
    assert any(w["season"] == "spring" and not w["mvp_eligible"] for w in mung)


def test_unknown_water_soil_values_are_null_and_not_rainfall_claims():
    kb = load_knowledge_base()
    for crop in kb.crops:
        water = crop["water"]["value"]
        assert water["effective_rainfall_mm"] is None
        assert water["irrigation_requirement_mm"] is None
        assert crop["soil"]["value"].get("ph_range") is None or crop["crop_id"] == "maize"
    assert kb.get_crop("maize")["temperature"]["value"]["germination_optimum_c"] == [18, 20]
    assert kb.get_crop("wheat")["water"]["value"]["measured_central_punjab_et_mm"]["value"] == 421
    assert kb.get_crop("mung_bean")["water"]["value"]["seasonal_crop_water_need_mm"] is None


def test_rotation_knowledge_is_non_scoring_and_ids_are_valid():
    kb = load_knowledge_base()
    assert kb.rotation_knowledge("unknown")[0]["rule_type"] == "insufficient_evidence"
    assert kb.rotation_knowledge("rice")[0]["candidate_crop_id"] == "mung_bean"


def test_deterministic_offline_catalog_load():
    first = load_knowledge_base()
    second = load_knowledge_base()
    assert first.crops == second.crops
    assert first.sources == second.sources


@pytest.mark.parametrize("bad", ["{", '{"schema_version": 99}'])
def test_invalid_or_unsupported_catalog_file_fails_clearly(tmp_path, bad):
    root = Path(tmp_path)
    for filename in ("sources.json", "crops.json", "rotation_rules.json"):
        (root / filename).write_text('{"schema_version": 1, "sources": [], "crops": [], "rules": []}', encoding="utf-8")
    (root / "crops.json").write_text(bad, encoding="utf-8")
    with pytest.raises(KnowledgeBaseError):
        KnowledgeBase(root)


def test_missing_catalog_file_fails_clearly(tmp_path):
    with pytest.raises(KnowledgeBaseError, match="not found"):
        KnowledgeBase(tmp_path)


def _copy_catalog(tmp_path):
    root = Path(tmp_path)
    for filename in ("sources.json", "crops.json", "rotation_rules.json"):
        source = Path(__file__).resolve().parents[1] / "data" / "knowledge" / filename
        (root / filename).write_text(source.read_text(encoding="utf-8"), encoding="utf-8")
    return root


def test_duplicate_crop_id_invalid_source_reference_and_calendar_are_rejected(tmp_path):
    root = _copy_catalog(tmp_path)
    path = root / "crops.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["crops"][1]["crop_id"] = payload["crops"][0]["crop_id"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="Duplicate crop"):
        KnowledgeBase(root)

    payload = json.loads((Path(__file__).resolve().parents[1] / "data/knowledge/crops.json").read_text(encoding="utf-8"))
    payload["crops"][0]["evidence"]["growing_windows"]["source_ids"] = ["missing-source"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="source reference"):
        KnowledgeBase(root)

    payload["crops"][0]["growing_windows"] = [{"window_id":"bad","season":"rabi","mvp_eligible":True,"sowing":{"start":[2,30],"end":[3,1]},"cross_calendar_year":False}]
    payload["crops"][0]["evidence"]["growing_windows"]["source_ids"] = ["punjab_wheat_aari"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="invalid sowing calendar"):
        KnowledgeBase(root)


@pytest.mark.parametrize("mutate, message", [
    (lambda p: p["crops"][0]["evidence"]["temperature"].update(status="sourced", source_ids=[]), "sourced claim must reference"),
    (lambda p: p["crops"][0]["growing_windows"].append(dict(p["crops"][0]["growing_windows"][0])), "identifiers must be nonempty and unique"),
    (lambda p: p["crops"][0]["water"]["value"].update(bad=float("nan")), "finite"),
    (lambda p: p["crops"][0]["computational_use"]["soil"].update(allowed="yes"), "permission must be explicit"),
])
def test_negative_claim_structure_and_numeric_validation(tmp_path, mutate, message):
    root = _copy_catalog(tmp_path)
    path = root / "crops.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    mutate(payload)
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match=message):
        KnowledgeBase(root)


def test_effective_rainfall_future_value_requires_semantics_and_provenance(tmp_path):
    root = _copy_catalog(tmp_path)
    path = root / "crops.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    wheat = payload["crops"][0]
    wheat["water"]["value"]["effective_rainfall_mm"] = {"value": 120, "unit": "mm", "measure": "FAO-56 effective rainfall estimate"}
    wheat["evidence"]["water"]["source_ids"].append("fao56_et_method")
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert KnowledgeBase(root).get_crop("wheat")["water"]["value"]["effective_rainfall_mm"]["value"] == 120

    wheat["water"]["value"]["effective_rainfall_mm"] = 120
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="effective rainfall needs distinct semantics"):
        KnowledgeBase(root)


def test_source_registry_requires_unique_ids_and_complete_metadata(tmp_path):
    root = _copy_catalog(tmp_path)
    path = root / "sources.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["sources"][0]["source_id"] = " "
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="nonempty strings"):
        KnowledgeBase(root)

    payload = json.loads((Path(__file__).resolve().parents[1] / "data/knowledge/sources.json").read_text(encoding="utf-8"))
    payload["sources"][0]["title"] = "  "
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="requires nonempty title"):
        KnowledgeBase(root)


def test_rotation_source_references_and_ranges_are_validated(tmp_path):
    root = _copy_catalog(tmp_path)
    path = root / "rotation_rules.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    payload["rules"][0]["source_ids"] = ["not-registered"]
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="Rotation rule has invalid source reference"):
        KnowledgeBase(root)

    crop_path = root / "crops.json"
    crops = json.loads(crop_path.read_text(encoding="utf-8"))
    crops["crops"][0]["water"]["value"]["seasonal_crop_water_need_mm"].update(min=700, max=450)
    crop_path.write_text(json.dumps(crops), encoding="utf-8")
    with pytest.raises(KnowledgeBaseError, match="invalid crop-water range"):
        KnowledgeBase(root)

