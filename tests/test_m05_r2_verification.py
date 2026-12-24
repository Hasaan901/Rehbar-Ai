"""Independent M05-R2 verification: no production changes."""
import copy
import json
from pathlib import Path

import pytest

from engine import rotation
from services.knowledge_base import load_knowledge_base
from services.rotation_service import export_rotation_result
from tests.test_rotation_engine import FARM, CLIMATE, scenario_rows

def compare(context):
    return rotation.analyze_rotation(
        copy.deepcopy(FARM), intended_crop_id="wheat",
        knowledge_base=load_knowledge_base(), climate_context=context,
        analysis_mode="hypothetical_scenario", scenario_id="r2_verification",
        scenario_version="1", assumptions_acknowledged=True,
        scenario_assumptions=scenario_rows({
            crop: {factor: score for factor in ("climate", "water", "soil", "rotation")}
            for crop, score in (("wheat", 90), ("chickpea", 50), ("mustard", 20))
        }),
    )

def valid_context():
    context = copy.deepcopy(CLIMATE)
    windows = json.loads((Path(__file__).resolve().parents[1] /
                          "data/climate/reporting_windows.json").read_text())
    context["reporting_window"] = next(
        window for window in windows["windows"] if window["season_id"] == "rabi_reporting")
    return context

def test_valid_control_ranks():
    result = compare(valid_context())
    assert result["scenario_leader"] == "wheat", result["blocking_reason_codes"]

def test_wrong_reporting_dates_block_ranking():
    context = valid_context()
    context["reporting_window"].update(start_month=5, start_day=1,
        end_month=10, end_day=31, crosses_year=False)
    result = compare(context)
    assert result["scenario_leader"] is None, result["ranking_status"]
    assert "CLIMATE_REPORTING_WINDOW_MISMATCH" in result["blocking_reason_codes"]
    assert not result["ordered_candidates"]

def test_nonhex_checksum_blocks_ranking():
    context = valid_context()
    context["dataset_checksum"] = "!" * 64
    result = compare(context)
    assert result["scenario_leader"] is None, result["ranking_status"]
    assert "CLIMATE_DATASET_INVALID" in result["blocking_reason_codes"]
    assert not result["ordered_candidates"]

def test_legacy_public_export_cannot_leak():
    result = compare(valid_context())
    result["farm_context"]["previous_crop_other"] = "PRIVATE_TEST_MARKER"
    result["climate_context"]["requested_coordinates"] = {"latitude": 31.234567, "longitude": 73.123456}
    expected = export_rotation_result(result)
    helper = getattr(rotation, "public_result", None)
    if helper is None:
        return  # unsafe legacy entry point removed
    actual = helper(result)
    encoded = json.dumps(actual)
    assert "PRIVATE_TEST_MARKER" not in encoded, "Private free text leaked"
    assert "31.234567" not in encoded and "73.123456" not in encoded
    assert "input_fingerprint" not in actual
    assert actual == expected, "Legacy export differs from approved privacy-reduced export"
