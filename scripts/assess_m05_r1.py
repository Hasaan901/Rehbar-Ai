"""Evidence-based corrective acceptance checks; missing evidence never passes."""
from pathlib import Path
import xml.etree.ElementTree as ET

LABELS = (
    'Zero complete periods block ranking.', 'Climate sufficiency policy enforced.',
    'Reporting-window mismatches rejected.', 'Location identity and explicit substitution validated.',
    'Joint valid observation coverage calculated.', 'Changed climate invalidates results.',
    'Changed knowledge and policy invalidate results.', 'Effective policy parameters included in fingerprint.',
    'Sensitive, tied, near-tied and stale results have no accepted leader.',
    'Invalid assumptions and policies rejected.', 'Evidence-first facts and next actions shown.',
    'Corrective warnings localized.', 'Public export protects private information.',
    'Required browser captures demonstrate tested states.', 'Original weights and arithmetic preserved.',
    'Nine historical files unchanged.', 'Complete target-device regression passes.',
    'No external climate or Ollama requests during comparison.', 'No later module introduced.',
)


def test_status(path: Path, names: tuple[str, ...]) -> str:
    """Require each named test (including every parameterized case) to pass."""
    try:
        cases = list(ET.parse(path).iter('testcase'))
    except (OSError, ET.ParseError):
        return 'NOT TESTED'
    statuses = []
    for name in names:
        module, function = name.rsplit('::', 1)
        classname = module.removesuffix('.py').replace('/', '.')
        matches = [case for case in cases if case.get('classname') == classname
                   and case.get('name', '').split('[', 1)[0] == function]
        if not matches:
            statuses.append('NOT TESTED')
        elif any(case.find('failure') is not None or case.find('error') is not None for case in matches):
            statuses.append('FAIL')
        elif any(case.find('skipped') is not None for case in matches):
            statuses.append('NOT TESTED')
        else:
            statuses.append('PASS')
    return 'FAIL' if 'FAIL' in statuses else 'NOT TESTED' if not statuses or 'NOT TESTED' in statuses else 'PASS'


def assess(evidence_dir: Path, *, backend_ok: bool, browser_ok: bool,
           math_ok: bool, snapshot_ok: bool, target_ok: bool,
           screenshot_checks: dict[str, bool]) -> list[dict]:
    engine = 'tests/test_rotation_engine.py::'
    service = 'tests/test_rotation_service.py::'
    app = 'tests/test_app.py::'
    translation = 'tests/test_translation_completeness.py::'
    r2 = 'tests/test_m05_r2_verification.py::'
    checks = {
        1: (engine + 'test_engine_rejects_insufficient_climate_context',),
        2: (engine + 'test_engine_rejects_insufficient_climate_context', service + 'test_climate_validator_blocks_insufficient_wrong_season_and_identity'),
        3: (engine + 'test_engine_rejects_insufficient_climate_context', r2 + 'test_valid_control_ranks', r2 + 'test_wrong_reporting_dates_block_ranking', r2 + 'test_nonhex_checksum_blocks_ranking'),
        4: (engine + "test_direct_engine_custom_location_identity", service + "test_custom_coordinates_never_silently_substitute_district_and_opt_in_is_explicit"),
        18: (service + "test_comparison_offline_network_and_ollama_audit",),
        19: ("tests/test_m05_runtime_scope.py::test_m05_runtime_scope_against_m04",),
        5: (service + 'test_joint_coverage_value_not_individual_minimum',),
        6: (app + 'test_climate_cache_change_invalidates_comparison',),
        7: (app + 'test_knowledge_change_invalidates_comparison', app + 'test_policy_change_invalidates_comparison'),
        8: (app + 'test_engine_ui_dependency_fingerprint_consistency', app + 'test_policy_change_invalidates_comparison'),
        9: (engine + 'test_near_tie_is_not_presented_as_a_clear_winner', engine + 'test_sensitivity_clears_accepted_leader', app + 'test_stale_comparison_does_not_expose_leader'),
        10: (engine + 'test_invalid_policy_rejected_at_file_and_engine_boundaries', engine + 'test_invalid_scenario_scores_are_rejected', engine + 'test_malformed_assumption_metadata_rejected', engine + 'test_duplicate_assignment_outside_season_rejected', engine + 'test_zero_weight_denominator_abstains_even_with_zero_minimum'),
        11: (app + 'test_completed_evidence_first_shows_candidate_facts_and_next_actions',),
        12: (translation + 'test_m05_localized_decision_messages_are_distinct_and_complete', app + 'test_m05_localized_evidence_and_location_labels'),
        13: (service + 'test_public_export_rejects_nested_and_free_text_identity', service + 'test_public_export_rejects_invalid_numeric_values', service + 'test_public_export_does_not_revive_stale_leader', r2 + 'test_legacy_public_export_cannot_leak'),
        15: (engine + 'test_central_weights_are_exact_and_policy_limits_are_explicit', engine + 'test_mixed_hypothetical_provenance_preserves_common_denominator_and_export'),
    }
    rows = []
    for number, label in enumerate(LABELS, 1):
        names = checks.get(number, ())
        result = test_status(evidence_dir / 'backend_junit.xml', names)
        evidence = 'backend_junit.xml: ' + '; '.join(names) if names else 'Evidence not yet available.'
        if number == 14:
            required = {'rotation_climate_insufficiency.png', 'rotation_stale_comparison.png', 'rotation_evidence_next_actions.png'}
            if not required <= set(screenshot_checks):
                evidence = 'Three corrective browser scenarios have not yet been wired into the runner.'
            else:
                result = test_status(evidence_dir / 'browser_junit.xml', (
                    'tests/e2e/test_m05_rotation.py::test_m05_rotation_evidence_first_scenario_locales_and_privacy',
                    'tests/e2e/test_m05_rotation.py::test_m05_corrective_browser_states',
                ))
                if not browser_ok or not all(screenshot_checks.values()):
                    result = 'FAIL'
                evidence = 'browser_junit.xml: both M05 browser tests; required screenshot inventory; independent visual review remains necessary.'
        elif number == 15 and not math_ok:
            result = 'FAIL'
            evidence += '; numerical_cross_check.txt failed'
        elif number == 16:
            result = 'PASS' if snapshot_ok else 'FAIL'
            evidence = 'snapshot_preservation_hashes.json (nine pinned hashes)'
        elif number == 17:
            result = 'PASS' if backend_ok and browser_ok and target_ok else 'FAIL'
            evidence = 'pytest_results.txt, browser_test_results.txt, environment.json'
        rows.append({'id': f'R1-AC{number:02d}', 'criterion': label, 'result': result, 'evidence': evidence})
    return rows
