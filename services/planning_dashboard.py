"""Read-only, freshness-validated view model for the planning dashboard.

The dashboard deliberately consumes the same M07-A evidence contract as the
assistant. It never recalculates climate, agronomic, or economic results.
"""
from __future__ import annotations

import json
from typing import Any, Mapping

from services.assistant_context import AssistantReadinessError, build_current_evidence
from services.assistant_evidence import deterministic_summary, serialize_context
from storage.farm_repository import get_active_farm_context


_REASON_DOMAINS = {
    "no_active_farm": ("farm_profile",),
    "farm_changed": ("farm_profile",),
    "climate_unavailable": ("climate",),
    "current_rotation_required": ("rotation",),
    "stale_rotation": ("rotation", "climate", "knowledge_base"),
    "current_farm_economics_required": ("economics",),
    "stale_economics": ("economics", "rotation"),
    "catalog_evidence_unavailable": ("knowledge_base",),
    "climate_provenance_missing": ("climate",),
}


def _reason_code(error: AssistantReadinessError) -> str:
    # Readiness errors can include diagnostic details after a colon. Never pass
    # those details to the view; expose only a known status code.
    text = str(error)
    code = text.split(":", 1)[0]
    return code if code in _REASON_DOMAINS else "evidence_unavailable_or_stale"


def build_planning_dashboard(state: Mapping[str, Any], *, database_path: str | None = None,
                             max_context_bytes: int = 2048, language: str = "en",
                             owner_id: str | None = None) -> dict[str, Any]:
    """Return public dashboard facts from a current M07-A contract, if available.

    The active farm is fetched from M02 directly. Result domains are included
    only when the complete cross-module contract validates; stale session-state
    results are never displayed as current.
    """
    try:
        farm = get_active_farm_context(database_path, owner_id=owner_id)
    except Exception:
        farm = None
    if farm is None:
        return {"farm": None, "evidence": (), "omitted": (), "summary": "",
                "ready": False, "reason": "no_active_farm",
                "needs": _REASON_DOMAINS["no_active_farm"]}

    # Keep this local summary intentionally free of private identifiers and
    # exact coordinates. Farmer name is displayed only in the local UI.
    farm_view = {
        "name": str(farm.farm_name), "district_id": str(farm.district_id),
        "acreage": str(farm.acreage), "previous_crop": str(farm.previous_crop),
        "next_season": str(farm.next_season), "irrigation_access": str(farm.irrigation_access),
        "soil_texture": str(farm.soil_texture),
        "soil_ph": None if farm.soil_ph is None else str(farm.soil_ph),
        "seasonal_budget_pkr": str(farm.seasonal_budget_pkr),
    }
    try:
        contract = build_current_evidence(state, database_path=database_path, owner_id=owner_id)
        serialized = serialize_context(contract, max_tokens=max_context_bytes)
        payload = json.loads(serialized)
        evidence = tuple(payload.get("evidence", ()))
        omitted = tuple(payload.get("omitted", ()))
        return {"farm": farm_view, "evidence": evidence, "omitted": omitted,
                "summary": deterministic_summary(serialized, language), "ready": True,
                "reason": None, "needs": ()}
    except AssistantReadinessError as exc:
        reason = _reason_code(exc)
    except (ValueError, TypeError, json.JSONDecodeError):
        reason = "evidence_unavailable_or_stale"
    return {"farm": farm_view, "evidence": (), "omitted": (), "summary": "",
            "ready": False, "reason": reason,
            "needs": _REASON_DOMAINS.get(reason, ("climate", "rotation", "economics"))}


__all__ = ["build_planning_dashboard"]
