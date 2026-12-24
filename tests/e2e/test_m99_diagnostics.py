"""Verify that the configured Playwright screenshot/trace artifact path is usable."""
from playwright.sync_api import expect

from tests.e2e.conftest import capture_failure_artifacts
from tests.e2e.helpers import ensure_signed_in


def test_browser_diagnostic_capture_probe(page, application, request):
    ensure_signed_in(page, application)
    expect(page.get_by_role("heading", name="Plan with evidence.", exact=False)).to_be_visible()
    image, trace = capture_failure_artifacts(
        page, request.node._kisan_context, "diagnostic_probe", request=request
    )
    assert image.is_file() and image.stat().st_size > 0
    assert trace.is_file() and trace.stat().st_size > 0
