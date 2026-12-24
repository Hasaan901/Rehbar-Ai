"""Evidence-driven M06 acceptance assessment with exact collected-test mapping."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import xml.etree.ElementTree as ET


TEST_CRITERIA = (
    ("M06-AC01", "Approved M06-A/B regression tests are collected and pass.", "backend_junit.xml", ("test_synthetic_arithmetic_control_fixture_independent_expected_values",)),
    ("M06-AC02", "Scenario arithmetic, provenance, bounds and incomplete coverage tests pass.", "backend_junit.xml", ("test_adverse_base_favorable_synthetic_arithmetic_independent_assertions", "test_missing_values_remain_missing_and_incomplete_ranges_are_unavailable")),
    ("M06-AC03", "One-factor sensitivity and numerical validation tests pass.", "backend_junit.xml", ("test_sensitivity_changes_one_factor_only_and_reports_deltas", "test_sensitivity_magnitude_must_be_positive")),
    ("M06-AC04", "Farm bounds, crop comparison and dependency invalidation tests pass.", "backend_junit.xml", ("test_farm_area_validation_and_comparable_crop_tie", "test_crop_comparison_abstains_for_incomplete_or_incompatible_inputs", "test_fingerprint_invalidation_excludes_language_and_export_allowlist")),
    ("M06-AC05", "Public export privacy and numerical validation tests pass.", "backend_junit.xml", ("test_public_export_rejects_nonfinite_numbers_and_private_nested_markers", "test_public_export_uses_fixed_schema_and_validates_nested_contract_values")),
    ("M06-AC06", "Runtime network isolation test passes.", "backend_junit.xml", ("test_scenario_service_runtime_network_isolation",)),
    ("M06-AC07", "English, Urdu and Shahmukhi Punjabi catalogs and AppTests pass.", "backend_junit.xml", ("test_economics_language_switch_translations_complete",)),
    ("M06-AC08", "Acknowledged synthetic workflow and arithmetic AppTest passes.", "backend_junit.xml", ("test_economic_page_no_farm_guidance_and_full_demo_flow",)),
    ("M06-AC09", "Chromium economic workflow is collected and passes.", "browser_junit.xml", ("test_m06_economic_workflow_and_review_screenshots",)),
    ("M06-AC10", "All 15 required genuine browser screenshots exist.", "screenshots/", ()),
    ("M06-AC11", "All nine historical climate snapshot hashes match.", "snapshot_preservation_hashes.json", ()),
    ("M06-AC12", "Protected M05 production/snapshot paths are unchanged and network isolation passes.", "scope_preservation_check.txt", ("test_scenario_service_runtime_network_isolation",)),
    ("M06-AC13", "Installed dependency integrity check passes.", "dependency_check.txt", ()),
    ("M06-AC14", "Offline scenario and sensitivity measurements are recorded.", "performance_measurement.json", ()),
    ("M06-AC15", "Review ZIP and detached SHA-256 checksum verify.", "archive", ()),
    ("M06-AC16", "Branch, commit and working-tree metadata are recorded.", "git_metadata.json", ()),
    ("M06-AC17", "Scoped Python source compilation succeeds.", "compile_check.txt", ()),
)

CORRECTIVE = (
    ("M06-R1-AC01", "Export fixes schema, nested units/values, numeric bounds and availability consistency.", "backend_junit.xml", ("test_public_export_uses_fixed_schema_and_validates_nested_contract_values", "test_public_export_filters_uncontrolled_warning_text_and_rejects_nonfinite_scenario_values")),
    ("M06-R1-AC02", "Export rejects stale, invalid and superseded result statuses regardless of caller current flag.", "backend_junit.xml", ("test_export_rejects_nonvalid_structured_status_even_if_caller_says_current",)),
    ("M06-R1-AC03", "Scenario and sensitivity outputs are isolated from external Decimal contexts.", "backend_junit.xml", ("test_exact_funding_calculation_is_independent_of_external_decimal_context", "test_complete_scenario_and_sensitivity_results_ignore_decimal_caller_context")),
    ("M06-R1-AC04", "Crop identities, minimum comparison coverage and provenance comparability are enforced.", "backend_junit.xml", ("test_crop_comparison_rejects_key_identity_and_requires_two_comparable_crops", "test_crop_comparison_does_not_mix_synthetic_and_documented_provenance")),
    ("M06-R1-AC05", "Sensitivity accepts only positive magnitudes and its directions match arithmetic.", "backend_junit.xml", ("test_sensitivity_magnitude_must_be_positive", "test_sensitivity_labels_match_actual_negative_and_positive_directions")),
    ("M06-R1-AC06", "Farm profile updates/switches invalidate results and current unranked M05 candidates remain analyzable.", "backend_junit.xml", ("test_farm_switch_and_budget_update_invalidate_and_refresh_context", "test_current_unranked_m05_candidates_are_available_for_independent_economics")),
    ("M06-R2-AC01", "Base scenario controls are fixed at zero; invalid scenario edits do not crash or retain a stale result.", "backend_junit.xml", ("test_economic_page_no_farm_guidance_and_full_demo_flow",)),
    ("M06-R2-AC02", "Farm override enable/edit/disable restores active profile values and source labels.", "backend_junit.xml", ("test_farm_overrides_restore_profile_values_when_disabled",)),
    ("M06-R2-AC03", "Complete M05 FarmContextSnapshot freshness rejects location-only profile changes.", "backend_junit.xml", ("test_location_only_farm_change_invalidates_imported_m05_candidates",)),
    ("M06-R3-AC01", "Invalid scenario construction after a valid acknowledged result clears stale data, blocks export and recovers.", "backend_junit.xml", ("test_invalid_scenario_clears_valid_result_and_blocks_export",)),
    ("M06-R3-AC02", "Canonical farm context invalidates candidates after farm name and location changes.", "backend_junit.xml", ("test_farm_name_only_change_invalidates_imported_m05_candidates", "test_location_only_farm_change_invalidates_imported_m05_candidates")),
    ("M06-R3-AC03", "Financial display formatting bounds precision without mutating economic values.", "backend_junit.xml", ("test_financial_display_formats_without_changing_machine_values",)),
    ("M06-R4-AC01", "Genuine isolated Chromium captures show the asserted no-active-farm and incomplete-input states with distinct verified image hashes.", "screenshot_state_verification.json", ()),
)

REQUIRED_SCREENSHOTS = (
    "economics_no_active_farm.png", "economics_input_form.png", "economics_incomplete_inputs.png",
    "economics_base_result.png", "economics_itemized_costs.png", "economics_scenario_comparison.png",
    "economics_adverse_loss.png", "economics_budget_deficit.png", "economics_sensitivity_analysis.png",
    "economics_multi_crop_comparison.png", "economics_provenance.png", "economics_stale_result.png",
    "economics_urdu.png", "economics_punjabi.png", "economics_public_export.png",
)


def junit_cases(path: Path) -> tuple[set[str], set[str], int] | None:
    if not path.is_file():
        return None
    root = ET.parse(path).getroot()
    cases = list(root.iter("testcase"))
    passed, failed = set(), set()
    for case in cases:
        name = case.attrib.get("name", "")
        if case.find("failure") is not None or case.find("error") is not None or case.find("skipped") is not None:
            failed.add(name)
        else:
            passed.add(name)
    return passed, failed, len(cases)


def _test_status(evidence_dir: Path, filename: str, required: tuple[str, ...]) -> tuple[str, str]:
    data = junit_cases(evidence_dir / filename)
    if data is None:
        return "NOT TESTED", f"JUnit report missing: {filename}"
    passed, failed, _ = data
    found_pass = {wanted for wanted in required if any(name == wanted or name.startswith(wanted + "[") for name in passed)}
    found_fail = {wanted for wanted in required if any(name == wanted or name.startswith(wanted + "[") for name in failed)}
    missing = set(required) - found_pass - found_fail
    bad = found_fail
    if bad:
        return "FAIL", "Required test failed or was skipped: " + ", ".join(sorted(bad))
    if missing:
        return "NOT TESTED", "Required test was not collected: " + ", ".join(sorted(missing))
    return "PASS", "Passed JUnit test identifiers: " + ", ".join(required)


def _row(identifier: str, requirement: str, status: str, evidence: str) -> dict:
    return {"id": identifier, "requirement": requirement, "evidence": evidence,
        "verification_result": status, "status": status, "blocking": status != "PASS",
        "limitations": "" if status == "PASS" else "Required evidence is missing, skipped or failed."}


def assess(evidence_dir: Path, archive: Path | None = None) -> list[dict]:
    rows = []
    backend = junit_cases(evidence_dir / "backend_junit.xml")
    browser = junit_cases(evidence_dir / "browser_junit.xml")
    for identifier, requirement, evidence, required in (*TEST_CRITERIA, *CORRECTIVE):
        if evidence.endswith(".xml"):
            status, detail = _test_status(evidence_dir, evidence, required)
            if identifier == "M06-AC01" and status == "PASS" and backend and backend[2] < 308:
                status, detail = "FAIL", f"Regression count below approved 308 baseline: {backend[2]}"
            rows.append(_row(identifier, requirement, status, detail))
            continue
        status, detail = "NOT TESTED", f"Evidence missing or invalid: {evidence}"
        try:
            if evidence == "screenshots/":
                present = [name for name in REQUIRED_SCREENSHOTS if (evidence_dir / evidence / name).is_file()]
                status = "PASS" if len(present) == len(REQUIRED_SCREENSHOTS) else "FAIL"
                detail = f"Genuine screenshot files present: {len(present)}/{len(REQUIRED_SCREENSHOTS)}"
            elif evidence == "snapshot_preservation_hashes.json":
                data = json.loads((evidence_dir / evidence).read_text())
                files = data.get("files", [])
                good = (data.get("result") == "PASS" and data.get("file_count") == 9
                        and data.get("unchanged_file_count") == 9 and len(files) == 9
                        and all(item.get("unchanged") and item.get("expected_sha256") == item.get("actual_sha256") for item in files))
                status, detail = ("PASS", "All nine snapshot hashes independently match.") if good else ("FAIL", "Snapshot evidence does not verify all nine file hashes.")
            elif evidence == "scope_preservation_check.txt":
                text = (evidence_dir / evidence).read_text()
                status = "PASS" if "Exit status: 0" in text and "none" in text.lower() else "FAIL"
                detail = "Protected path diff evidence inspected; runtime isolation test is separately mapped."
            elif evidence == "dependency_check.txt":
                text = (evidence_dir / evidence).read_text()
                status = "PASS" if "No broken requirements found" in text else "FAIL"
                detail = text.strip()[:500]
            elif evidence == "performance_measurement.json":
                data = json.loads((evidence_dir / evidence).read_text())
                good = data.get("iterations_per_operation", 0) >= 1 and all(
                    isinstance(data.get(key), (int, float)) and data[key] >= 0 for key in
                    ("scenario_total_seconds", "scenario_average_milliseconds", "sensitivity_total_seconds", "sensitivity_average_milliseconds"))
                status, detail = ("PASS", json.dumps(data, sort_keys=True)) if good else ("FAIL", "Malformed performance record.")
            elif evidence == "git_metadata.json":
                data = json.loads((evidence_dir / evidence).read_text())
                good = data.get("branch") == "m06-economic-analysis" and bool(data.get("head")) and "status_short" in data
                status, detail = ("PASS", f"Branch {data.get('branch')}; HEAD {data.get('head')}") if good else ("FAIL", "Git metadata is incomplete or branch is unexpected.")
            elif evidence == "compile_check.txt":
                text = (evidence_dir / evidence).read_text()
                status = "PASS" if "Exit status: 0" in text else "FAIL"
                detail = text.strip()[:500]
            elif evidence == "archive":
                if archive and archive.is_file():
                    sidecar = Path(str(archive) + ".sha256")
                    expected = sidecar.read_text().split()[0] if sidecar.is_file() else ""
                    actual = hashlib.sha256(archive.read_bytes()).hexdigest()
                    with zipfile.ZipFile(archive) as package:
                        zip_result = package.testzip()
                    good = bool(expected) and expected == actual and zip_result is None
                    status, detail = ("PASS", f"ZIP and detached SHA-256 verified: {actual}") if good else ("FAIL", "Archive checksum or ZIP integrity failed.")
                else:
                    status, detail = "NOT TESTED", "No archive path was supplied for independent checksum verification."
            elif evidence == "screenshot_state_verification.json":
                state = json.loads((evidence_dir / evidence).read_text())
                browser_status, browser_detail = _test_status(evidence_dir, "browser_junit.xml", (
                    "test_m06_no_active_farm_genuine_capture", "test_m06_incomplete_inputs_genuine_capture"))
                names = ("economics_no_active_farm.png", "economics_incomplete_inputs.png")
                actual = {name: hashlib.sha256((evidence_dir / "screenshots" / name).read_bytes()).hexdigest()
                          for name in names}
                no_farm = state.get("no_active_farm", {})
                incomplete = state.get("incomplete_inputs", {})
                good = (browser_status == "PASS" and no_farm.get("guidance_visible") is True
                        and no_farm.get("active_farm_displayed") is False
                        and incomplete.get("guidance_visible") is True
                        and no_farm.get("sha256") == actual[names[0]]
                        and incomplete.get("sha256") == actual[names[1]]
                        and actual[names[0]] != actual[names[1]])
                status, detail = (("PASS", f"{browser_detail}; guidance assertions verified; screenshot hashes differ: {actual[names[0]]}, {actual[names[1]]}")
                                  if good else ("FAIL", "Browser guidance assertions, screenshot files, or distinct image hashes did not verify."))
        except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
            status, detail = "FAIL", f"Evidence validation error: {type(exc).__name__}"
        rows.append(_row(identifier, requirement, status, detail))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    rows = assess(args.evidence_dir, args.archive)
    (args.evidence_dir / "m06_acceptance_assessment.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    (args.evidence_dir / "m06_acceptance_results.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    counts = {status.lower().replace(" ", "_"): sum(row["status"] == status for row in rows)
              for status in ("PASS", "FAIL", "NOT TESTED")}
    print(json.dumps({"criteria": len(rows), **counts}, indent=2))
    return 0 if all(row["status"] == "PASS" for row in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
