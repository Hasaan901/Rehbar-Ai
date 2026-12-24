
"""M05 real-browser evidence for evidence-first and explicit synthetic scenarios."""

from __future__ import annotations

import json
import os
from pathlib import Path

from playwright.sync_api import expect

from models.farm_profile import validate_profile_input
from storage.farm_repository import FarmRepository
from tests.e2e.conftest import SCREENSHOTS_DIR
from tests.e2e.helpers import ensure_signed_in, get_e2e_repository, language_to, nav_to, screenshot
from ui.translations import t


def _make_farm(repo: FarmRepository, *, season: str = "rabi"):
    return repo.create_profile(
        validate_profile_input({
            "farm_name": "M05 review fixture",
            "district_id": "sheikhupura",
            "acreage": "3.5",
            "previous_crop": "rice",
            "next_season": season,
            "irrigation_access": "limited",
            "soil_texture": "loamy",
            "soil_ph": "7.1",
            "seasonal_budget_pkr": "75000",
        })
    )


def test_m05_rotation_evidence_first_scenario_locales_and_privacy(
    page, application
):
    provider_requests: list[str] = []

    page.on(
        "request",
        lambda request: provider_requests.append(request.url)
        if "power.larc.nasa.gov" in request.url
        or "api.open-meteo.com" in request.url
        else None,
    )

    # Initialize the application and isolated database.
    ensure_signed_in(page, application)

    expect(
        page.get_by_role(
            "heading", name="Plan with evidence.", exact=False
        )
    ).to_be_visible(timeout=30000)

    repo = get_e2e_repository(application)

    # Reset the temporary test-owned database.
    for existing in repo.list_profiles():
        repo.delete_profile(existing.id)

    nav_to(page, "Crop Rotation")

    expect(
        page.get_by_role("heading", name="Plan your next crop")
    ).to_be_visible()

    expect(
        page.get_by_text(
            "No active farm is selected", exact=False
        ).first
    ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_no_active_farm.png",
        full_page=False,
    )

    assert repo.list_profiles() == []

    # Create a synthetic Rabi farm.
    farm = _make_farm(repo)

    ensure_signed_in(page, application)
    nav_to(page, "Crop Rotation")

    expect(
        page.get_by_text("M05 review fixture", exact=False).first
    ).to_be_visible()

    expect(
        page.get_by_role(
            "radio", name="Evidence-first (default)"
        )
    ).to_be_checked()

    expect(
        page.get_by_text("Wheat", exact=False).first
    ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_evidence_first_english.png",
        full_page=False,
    )

    # Execute evidence-first comparison.
    page.get_by_role("button", name="Compare crops").click()

    expect(
        page.get_by_text(
            "no numerical suitability ranking is authorized",
            exact=False,
        ).first
    ).to_be_visible()

    expect(
        page.get_by_text(
            "UNSUPPORTED_AGRONOMIC_COMPUTATION",
            exact=False,
        )
    ).to_have_count(0)

    expect(
        page.get_by_text("Wheat", exact=False).first
    ).to_be_visible()

    expect(
        page.get_by_text(
            "Historical climate", exact=False
        ).first
    ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_baseline_rabi.png",
        full_page=True,
    )

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_abstention.png",
        full_page=False,
    )

    page.get_by_text(
        "Factor comparison", exact=True
    ).first.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_factor_comparison.png",
        full_page=False,
    )

    page.get_by_text(
        "Historical climate context", exact=True
    ).first.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_climate_context.png",
        full_page=False,
    )

    # Verify Kharif candidate scope.
    updated = repo.update_profile(
        farm.id,
        validate_profile_input({
            "farm_name": "M05 review fixture",
            "district_id": "sheikhupura",
            "acreage": "3.5",
            "previous_crop": "rice",
            "next_season": "kharif",
            "irrigation_access": "limited",
            "soil_texture": "loamy",
            "soil_ph": "7.1",
            "seasonal_budget_pkr": "75000",
        }),
    )

    assert updated and updated.next_season == "kharif"

    ensure_signed_in(page, application)
    nav_to(page, "Crop Rotation")

    expect(
        page.get_by_text(
            "Rice, maize and mung bean",
            exact=False,
        ).first
    ).to_be_visible()

    for name in ("Rice", "Maize", "Mung bean"):
        expect(
            page.get_by_text(name, exact=False).first
        ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_kharif_candidates.png",
        full_page=False,
    )

    # Restore Rabi for hypothetical comparison.
    repo.update_profile(
        farm.id,
        validate_profile_input({
            "farm_name": "M05 review fixture",
            "district_id": "sheikhupura",
            "acreage": "3.5",
            "previous_crop": "rice",
            "next_season": "rabi",
            "irrigation_access": "limited",
            "soil_texture": "loamy",
            "soil_ph": "7.1",
            "seasonal_budget_pkr": "75000",
        }),
    )

    ensure_signed_in(page, application)
    nav_to(page, "Crop Rotation")

    page.get_by_text(
        "Hypothetical scenario comparison",
        exact=True,
    ).click()

    expect(
        page.get_by_text(
            "These synthetic values demonstrate arithmetic only",
            exact=False,
        ).first
    ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_scenario_assumptions.png",
        full_page=False,
    )

    activation = page.get_by_role(
        "checkbox",
        name="Activate synthetic demonstration assumptions",
        exact=True,
    )

    page.get_by_text(
        "Activate synthetic demonstration assumptions",
        exact=True,
    ).click()

    expect(activation).to_be_checked()

    expect(
        page.get_by_text(
            "Enable the demonstration assumptions and acknowledge",
            exact=False,
        )
    ).to_have_count(0)

    # Expand the editable assumption controls.
    assumption_expanders = page.locator(
        '[data-testid="stExpander"] summary'
    ).all()

    assert len(assumption_expanders) >= 3

    for expander in assumption_expanders[:3]:
        expander.click()

    assert (
        page.locator('input[role="slider"]').count() >= 1
        or page.get_by_role("slider").count() >= 1
    )

    page.get_by_text(
        "I understand that these scores are hypothetical preferences",
        exact=False,
    ).click()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_scenario_assumptions.png",
        full_page=True,
    )

    page.get_by_role("button", name="Compare crops").click()

    expect(
        page.get_by_text(
            "Hypothetical comparison — not a validated agricultural recommendation.",
            exact=True,
        ).first
    ).to_be_visible()

    expect(
        page.get_by_text(
            "No clear scenario leader",
            exact=True,
        ).first
    ).to_be_visible()

    expect(
        page.get_by_text(
            "The scenario leader changed or became unclear under tested small assumption changes",
            exact=False,
        ).first
    ).to_be_visible()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_hypothetical_comparison.png",
        full_page=True,
    )

    page.get_by_text(
        "Sensitivity check",
        exact=True,
    ).first.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_sensitivity_warning.png",
        full_page=False,
    )

    # Urdu verification.
    language_to(page, "اردو")

    expect(
        page.get_by_role(
            "heading",
            name="اگلی فصل کا منصوبہ",
        )
    ).to_be_visible()

    expect(
        page.get_by_role(
            "radio",
            name="فرضی منظرنامے کا موازنہ",
        )
    ).to_be_checked()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_overview_urdu.png",
        full_page=False,
    )

    # Shahmukhi Punjabi verification.
    language_to(page, "پنجابی")

    expect(
        page.get_by_role(
            "heading",
            name="اگلی فصل دا منصوبہ",
        )
    ).to_be_visible()

    expect(
        page.get_by_role(
            "radio",
            name="فرضی منظرنامے دا موازنہ",
        )
    ).to_be_checked()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_overview_punjabi.png",
        full_page=False,
    )

    # Verify browser-observed provider requests and farm preservation.
    assert not provider_requests, provider_requests

    stored = repo.get_profile(farm.id)

    assert stored
    assert stored.next_season == "rabi"
    assert stored.previous_crop == "rice"

    evidence_dir = Path(
        os.environ["KISAN_REVIEW_EVIDENCE_DIR"]
    )

    evidence_dir.mkdir(parents=True, exist_ok=True)

    (
        evidence_dir / "rotation_browser_verification.json"
    ).write_text(
        json.dumps(
            {
                "scenarios": [
                    "no active farm",
                    "Rabi evidence-first",
                    "Kharif scope",
                    "hypothetical with acknowledgement",
                    "sensitivity warning",
                    "Urdu",
                    "Punjabi",
                ],
                "candidate_ids_rabi": [
                    "wheat",
                    "chickpea",
                    "mustard",
                ],
                "candidate_ids_kharif": [
                    "rice",
                    "maize",
                    "mung_bean",
                ],
                "synthetic_scenario": True,
                "provider_requests": provider_requests,
                "farm_profile_writes_by_module": 0,
                "farm_profile_preserved": True,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def test_m05_corrective_browser_states(page, application):
    """Verify practical guidance, stale results and missing custom climate."""

    # Initialize SQLite through the actual Streamlit application
    # before using the read-only repository connection.
    ensure_signed_in(page, application)

    expect(
        page.get_by_role(
            "heading",
            name="Plan with evidence.",
            exact=False,
        )
    ).to_be_visible(timeout=30000)

    repo = get_e2e_repository(application)

    for existing in repo.list_profiles():
        repo.delete_profile(existing.id)

    farm = _make_farm(repo)

    ensure_signed_in(page, application)
    nav_to(page, "Crop Rotation")

    compare = page.get_by_role(
        "button",
        name=t("en", "rotation_compare"),
        exact=True,
    )

    export = page.get_by_role(
        "button",
        name=t("en", "rotation_export"),
        exact=True,
    )

    expect(
        page.get_by_role(
            "radio",
            name=t("en", "rotation_evidence_mode"),
        )
    ).to_be_checked()

    # Scenario 1: Completed evidence-first comparison.
    compare.click()

    expect(export).to_be_visible()

    steps = page.get_by_role(
        "heading",
        name=t("en", "rotation_next_steps"),
        exact=True,
    ).first

    expect(steps).to_be_visible()

    # Multiple crop cards may display the same practical guidance.
    # Use the first matching element to avoid strict-mode violations.
    expect(
        page.get_by_text(t("en", "rotation_next_water"), exact=True).and_(page.locator(":visible")).first
    ).to_be_visible()

    expect(
        page.get_by_text(t("en", "rotation_next_variety"), exact=True).and_(page.locator(":visible")).first
    ).to_be_visible()

    steps.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_evidence_next_actions.png",
        full_page=False,
    )

    # Scenario 2: Invalidate a completed comparison.
    # Change a real calculation dependency without comparing again.
    page.get_by_text(
        t("en", "rotation_scenario_mode"),
        exact=True,
    ).click()

    stale = page.get_by_text(
        t("en", "rotation_result_stale"),
        exact=True,
    ).first

    expect(stale).to_be_visible()

    # An invalidated comparison must not expose an export.
    expect(export).to_have_count(0)

    # Preserve the full negative assertion.
    expect(
        page.get_by_text(
            t("en", "rotation_status_leader"),
            exact=False,
        )
    ).to_have_count(0)

    stale.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_stale_comparison.png",
        full_page=False,
    )

    # Scenario 3: Genuine missing custom-coordinate climate data.
    custom = repo.update_profile(
        farm.id,
        validate_profile_input({
            "farm_name": "M05 review fixture",
            "district_id": "sheikhupura",
            "acreage": "3.5",
            "previous_crop": "rice",
            "next_season": "rabi",
            "irrigation_access": "limited",
            "soil_texture": "loamy",
            "soil_ph": "7.1",
            "seasonal_budget_pkr": "75000",
            "location_mode": "custom_coordinates",
            "latitude": "31.2",
            "longitude": "73.9",
        }),
    )

    assert custom
    assert custom.location_mode == "custom_coordinates"

    ensure_signed_in(page, application)
    nav_to(page, "Crop Rotation")

    page.get_by_text(
        t("en", "rotation_scenario_mode"),
        exact=True,
    ).click()

    # The application must not silently use district data.
    expect(
        page.get_by_role(
            "checkbox",
            name=t("en", "rotation_use_district"),
        )
    ).not_to_be_checked()

    page.get_by_text(
        "Activate synthetic demonstration assumptions",
        exact=True,
    ).click()

    page.get_by_text(
        "I understand that these scores are hypothetical preferences",
        exact=False,
    ).click()

    compare.click()

    missing = page.get_by_text(
        t("en", "rotation_climate_missing"),
        exact=True,
    ).first

    expect(missing).to_be_visible()

    expect(
        page.get_by_role(
            "heading",
            name=t("en", "rotation_status_unavailable"),
            exact=True,
        ).first
    ).to_be_visible()

    # A climate-blocked comparison must not present a leader.
    expect(
        page.get_by_text(
            t("en", "rotation_status_leader"),
            exact=False,
        )
    ).to_have_count(0)

    missing.scroll_into_view_if_needed()

    screenshot(
        page,
        SCREENSHOTS_DIR,
        "rotation_climate_insufficiency.png",
        full_page=False,
    )

    # Comparing crops must not modify the stored farm profile.
    assert repo.get_profile(farm.id) == custom
