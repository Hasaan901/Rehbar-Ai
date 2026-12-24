from scripts.assess_m05_r1 import assess, test_status as evidence_test_status


def test_corrective_gate_rejects_absent_or_skipped_test_evidence(tmp_path):
    xml = tmp_path / 'backend_junit.xml'
    name = 'tests/test_app.py::test_example'
    assert evidence_test_status(xml, (name,)) == 'NOT TESTED'
    xml.write_text('<testsuite><testcase classname="tests.test_app" name="test_example[a]"/><testcase classname="tests.test_app" name="test_example[b]"><skipped/></testcase></testsuite>')
    assert evidence_test_status(xml, (name,)) == 'NOT TESTED'
    xml.write_text('<testsuite><testcase classname="tests.test_app" name="test_example[a]"/><testcase classname="tests.test_app" name="test_example[b]"><failure/></testcase></testsuite>')
    assert evidence_test_status(xml, (name,)) == 'FAIL'
    xml.write_text('<testsuite><testcase classname="tests.test_app" name="test_example[a]"/><testcase classname="tests.test_app" name="test_example[b]"/></testsuite>')
    assert evidence_test_status(xml, (name,)) == 'PASS'
    assert evidence_test_status(xml, (name, 'tests/test_app.py::test_missing')) == 'NOT TESTED'


def test_corrective_assessment_counts_all_nineteen_and_withholds_unverified(tmp_path):
    rows = assess(tmp_path, backend_ok=True, browser_ok=True, math_ok=True,
                  snapshot_ok=True, target_ok=True, screenshot_checks={})
    assert [row['id'] for row in rows] == [f'R1-AC{i:02d}' for i in range(1, 20)]
    assert rows[0]['result'] == 'NOT TESTED'
    assert rows[13]['result'] == 'NOT TESTED'
    assert rows[15]['result'] == 'PASS'
    assert rows[17]['result'] == 'NOT TESTED'
    assert rows[18]['result'] == 'NOT TESTED'
    assert not all(row['result'] == 'PASS' for row in rows)


def test_corrective_screenshots_require_executed_browser_cases(tmp_path):
    captures = dict.fromkeys(("rotation_climate_insufficiency.png", "rotation_stale_comparison.png",
                             "rotation_evidence_next_actions.png"), True)
    def result():
        return assess(tmp_path, backend_ok=True, browser_ok=True, math_ok=True,
                      snapshot_ok=True, target_ok=True, screenshot_checks=captures)[13]["result"]
    assert result() == "NOT TESTED"
    xml = tmp_path / "browser_junit.xml"
    first = '<testcase classname="tests.e2e.test_m05_rotation" name="test_m05_rotation_evidence_first_scenario_locales_and_privacy"/>'
    second = '<testcase classname="tests.e2e.test_m05_rotation" name="test_m05_corrective_browser_states"/>'
    xml.write_text('<testsuite>' + first + second + '</testsuite>')
    assert result() == "PASS"
    captures["rotation_stale_comparison.png"] = False
    assert result() == "FAIL"
