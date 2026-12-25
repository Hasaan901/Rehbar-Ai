"""Punjab Government Agricultural Schemes & Support Catalog.

Provides structured scheme information, eligibility matching against the farmer's
saved profile, required documents, and application instructions.

IMPORTANT: No live official government submission API is connected in this deployment.
Bookmarks track local preparation status only and never claim official submission or approval.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import uuid
from typing import Any

from storage.nextgen_tables import connect_nextgen

SCHEME_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "id": "punjab_kissan_card",
        "title": "Chief Minister Punjab Kissan Card (Reference Profile)",
        "category": "Input Credit & Subsidy",
        "source_label": "Agriculture Department Punjab — public programme reference (verify current cycle terms)",
        "summary": "Interest-free seasonal crop input credit facility designed for small-to-medium landholders in Punjab to purchase registered seeds, fertilizers, and pesticides.",
        "eligibility": {
            "max_acres": 12.5,
            "ownership": ["owner", "mixed"],
            "description": "Small/medium Punjab landholders (typically up to 12.5 acres) with verified land record and CNIC.",
        },
        "required_documents": [
            "Valid CNIC (registered in farmer's name)",
            "Land ownership verification (PLRA / Arazi Record Center)",
            "Registered mobile SIM matching CNIC",
        ],
        "how_to_apply": "Verify current enrollment dates and SMS/portal instructions directly through the Agriculture Department Punjab or your nearest Tehsil Agriculture Office / Arazi Record Center.",
        "integration_status": "No official API integrated — informational reference only.",
    },
    {
        "id": "punjab_solar_tubewell",
        "title": "Punjab Tube-well Solarization Programme (Reference Profile)",
        "category": "Water & Energy",
        "source_label": "Agriculture Department Punjab — public programme reference (verify current phase)",
        "summary": "Subsidy support for converting diesel or grid-powered agricultural tubewells to solar energy to reduce irrigation energy costs.",
        "eligibility": {
            "water_sources": ["tubewell", "canal_and_tubewell", "shared_tubewell"],
            "description": "Farmers operating an eligible agricultural tubewell in Punjab who meet published landholding and phase criteria.",
        },
        "required_documents": [
            "CNIC copy",
            "Land record / Fard",
            "Tubewell ownership or electricity bill (if grid-connected)",
        ],
        "how_to_apply": "Confirm active balloting phases and official portal URLs with your District Agriculture (Extension) Office before submitting documents.",
        "integration_status": "No official API integrated — informational reference only.",
    },
    {
        "id": "certified_seed_subsidy",
        "title": "Certified Seed & Legume Diversification Support",
        "category": "Seeds & Soil Health",
        "source_label": "Punjab Seed Corporation / Agriculture Extension reference (seasonal availability varies)",
        "summary": "Seasonal subsidies or voucher programmes supporting certified wheat, cotton, oilseed, and pulse/legume seed adoption to improve yield and soil nitrogen.",
        "eligibility": {
            "description": "Registered Punjab farmers growing targeted seasonal crops (check current Rabi/Kharif circular for district quotas).",
        },
        "required_documents": [
            "Valid CNIC",
            "Crop sowing record / Agri Extension verification",
        ],
        "how_to_apply": "Visit your local Markaz Agriculture Extension Office or authorized seed dealer during the active sowing window to verify voucher availability.",
        "integration_status": "No official API integrated — informational reference only.",
    },
    {
        "id": "green_tractor_support",
        "title": "Mechanization & Green Tractor Support (Reference Profile)",
        "category": "Machinery",
        "source_label": "Agriculture Department Punjab — public programme reference (verify current quota)",
        "summary": "Capital subsidy schemes aimed at improving access to modern farm tractors and precision implements for timely land preparation and harvesting.",
        "eligibility": {
            "min_acres": 1.0,
            "description": "Eligible Punjab farmers meeting minimum/maximum acreage rules defined in the active official phase notification.",
        },
        "required_documents": [
            "Valid CNIC",
            "Verified landholding document (PLRA)",
            "Bank account / financial compliance details as specified by active phase",
        ],
        "how_to_apply": "Check the official Punjab Agriculture Department announcements for open application windows and balloting criteria.",
        "integration_status": "No official API integrated — informational reference only.",
    },
    {
        "id": "soil_testing_lab",
        "title": "District Soil & Water Testing Laboratory Service",
        "category": "Soil & Advisory",
        "source_label": "Soil Fertility Research Institute Punjab — extension service",
        "summary": "Laboratory analysis of soil pH, electrical conductivity (EC), organic matter, N/P/K, and irrigation water quality for evidence-based fertilizer planning.",
        "eligibility": {
            "description": "Open to all farmers in Punjab districts through local Agriculture Extension offices and soil testing labs.",
        },
        "required_documents": [
            "Composite soil/water sample (label field name and depth)",
            "Farmer name, tehsil, and mobile contact",
        ],
        "how_to_apply": "Collect a representative composite soil sample and submit it to your District Soil & Water Testing Laboratory or request guidance from your Extension Worker.",
        "integration_status": "No official API integrated — informational reference only.",
    },
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def evaluate_scheme_relevance(scheme: dict[str, Any], profile: dict[str, Any] | None) -> tuple[str, str]:
    """Return (match_level, explanation) based strictly on saved farm profile fields."""
    if not profile:
        return "Profile Needed", "Complete onboarding to check basic eligibility alignment."
    elig = scheme.get("eligibility", {})
    acres = profile.get("total_land_acres")
    ownership = str(profile.get("land_ownership") or "").lower()
    water_src = str(profile.get("water_source") or "").lower()

    reasons: list[str] = []
    if "max_acres" in elig:
        if acres is None:
            return "Verify Acreage", "Add total land size in acres to compare against typical limits."
        if float(acres) <= float(elig["max_acres"]):
            reasons.append(f"Land size ({acres} ac) within typical {elig['max_acres']} ac threshold")
        else:
            return "Verify Official Criteria", f"Recorded land ({acres} ac) exceeds typical {elig['max_acres']} ac reference."
    if "min_acres" in elig and acres is not None and float(acres) >= float(elig["min_acres"]):
        reasons.append(f"Meets baseline acreage ({acres} ac)")
    if "ownership" in elig and ownership:
        if ownership in elig["ownership"]:
            reasons.append(f"Ownership ({ownership}) aligns with typical rules")
        else:
            return "Verify Ownership Rule", f"Recorded tenancy ({ownership}) may require additional landlord verification."
    if "water_sources" in elig:
        if water_src in elig["water_sources"]:
            reasons.append(f"Water source ({water_src.replace('_', ' ')}) aligns")
        elif not water_src or water_src == "unknown":
            return "Verify Water Source", "Update water source in your profile to check relevance."
        else:
            return "Low Relevance", f"Recorded water source ({water_src}) may not require tubewell solarization."

    if reasons:
        return "Potentially Relevant", "; ".join(reasons) + ". Confirm final rules with official dept."
    return "Generally Available", "Open to Punjab farmers subject to active seasonal circular."


def list_schemes_for_farmer(owner_id: str, profile: dict[str, Any] | None, *, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    bookmarks = get_scheme_bookmarks(owner_id, db_path=db_path)
    out: list[dict[str, Any]] = []
    for scheme in SCHEME_CATALOG:
        match_level, match_note = evaluate_scheme_relevance(scheme, profile)
        bm = bookmarks.get(scheme["id"])
        out.append({
            **scheme,
            "match_level": match_level,
            "match_note": match_note,
            "local_status": bm["local_status"] if bm else None,
            "bookmark_notes": bm["notes"] if bm else "",
        })
    return out


def get_scheme_bookmarks(owner_id: str, *, db_path: str | Path | None = None) -> dict[str, dict[str, Any]]:
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM scheme_bookmarks WHERE owner_id = ?",
            (owner_id,),
        ).fetchall()
    return {str(r["scheme_id"]): dict(r) for r in rows}


def save_scheme_bookmark(
    owner_id: str,
    scheme_id: str,
    *,
    local_status: str = "saved_for_review",
    notes: str = "",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    if local_status not in {"saved_for_review", "preparing_documents", "external_application_planned"}:
        raise ValueError("Invalid local bookmark status.")
    now = _utc_now()
    rec_id = str(uuid.uuid4())
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO scheme_bookmarks(id, owner_id, scheme_id, local_status, notes, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(owner_id, scheme_id) DO UPDATE SET
                local_status = excluded.local_status,
                notes = excluded.notes,
                updated_at = excluded.updated_at
            """,
            (rec_id, owner_id, scheme_id, local_status, notes[:300], now),
        )
    return {"scheme_id": scheme_id, "local_status": local_status, "notes": notes[:300], "updated_at": now}
