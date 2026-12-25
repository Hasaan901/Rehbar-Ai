"""Farmer onboarding service, field management CRUD, and conversational answer parser.

Supports both AI-guided conversational onboarding and traditional manual form onboarding.
Never forces unknown soil values, respects GPS/save consent, and syncs confirmed data
to the existing FarmRepository (farm_profiles) and farm_tenure tables.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
import uuid
from typing import Any

import config
from models.farm_profile import ProfileValidationError, validate_profile_input
from storage.extension_tables import set_farm_tenure
from storage.farm_repository import FarmRepository
from storage.nextgen_tables import connect_nextgen

ONBOARDING_STEPS = (
    ("personal", "Personal Information", "ذاتی معلومات", "ذاتی جانکاری"),
    ("location", "Location & Area", "مقام اور علاقہ", "تھاں تے علاقہ"),
    ("land", "Land & Fields", "زمین اور کھیت", "زمین تے کھیت"),
    ("soil", "Soil Profile", "مٹی کی تفصیل", "مٹی دی جانکاری"),
    ("water", "Water & Irrigation", "پانی اور آبپاشی", "پانی تے آبپاشی"),
    ("crops", "Crops & Season", "فصلیں اور موسم", "فصلاں تے موسم"),
    ("resources", "Resources & Livestock", "وسائل اور مویشی", "وسائل تے ڈنگر"),
    ("financial", "Financial Profile", "مالی صورتحال", "مالی حالت"),
    ("challenges", "Challenges & Goals", "مسائل اور اہداف", "مسئلے تے مقصد"),
    ("review", "Review & Permission", "جائزہ اور اجازت", "جائزہ تے اجازت"),
)

PUNJAB_TEHSILS = {
    "sheikhupura": ["Sheikhupura", "Ferozewala", "Muridke", "Safdarabad", "Sharaqpur"],
    "faisalabad": ["Faisalabad City", "Faisalabad Sadar", "Chak Jhumra", "Jaranwala", "Samundri", "Tandlianwala"],
    "bahawalpur": ["Bahawalpur City", "Bahawalpur Sadar", "Ahmadpur East", "Hasilpur", "Khairpur Tamewali", "Yazman"],
}

SOIL_TYPE_OPTIONS = ("unknown", "loamy", "clayey", "sandy")
IRRIGATION_ACCESS_MAP = {
    "canal": "reliable",
    "tubewell": "reliable",
    "canal_and_tubewell": "reliable",
    "shared_tubewell": "limited",
    "rainfed": "rainfed",
    "limited": "limited",
    "unknown": "unknown",
}
OWNERSHIP_TO_TENURE = {
    "owner": "owner",
    "tenant": "batai_50_50",
    "leaseholder": "lease",
    "mixed": "owner",
}

KNOWN_CROPS = ("wheat", "rice", "cotton", "maize", "sugarcane", "chickpea", "mung_bean", "potato", "fodder")
SKIP_TOKENS = {"skip", "unknown", "dont know", "don't know", "not sure", "na", "n/a", "pata nahi", "nahi pata", "چھوڑ دیں", "پتا نہیں", "پتہ نہیں", "نئیں پتہ"}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _safe_json_loads(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return default


def _hydrate_profile(row: dict[str, Any]) -> dict[str, Any]:
    out = dict(row)
    out["consent_granted"] = bool(out.get("consent_granted"))
    out["gps_consent"] = bool(out.get("gps_consent"))
    out["current_crops"] = _safe_json_loads(out.pop("current_crops_json", "[]"), [])
    out["previous_crops"] = _safe_json_loads(out.pop("previous_crops_json", "[]"), [])
    out["planned_crops"] = _safe_json_loads(out.pop("planned_crops_json", "[]"), [])
    out["resources"] = _safe_json_loads(out.pop("resources_json", "{}"), {})
    out["input_costs"] = _safe_json_loads(out.pop("input_costs_json", "{}"), {})
    out["challenges"] = _safe_json_loads(out.pop("challenges_json", "[]"), [])
    return out


def get_onboarding_profile(owner_id: str, *, db_path: str | Path | None = None) -> dict[str, Any] | None:
    with connect_nextgen(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM farmer_onboarding_profiles WHERE owner_id = ?",
            (owner_id,),
        ).fetchone()
    return _hydrate_profile(dict(row)) if row else None


def save_onboarding_draft(
    owner_id: str,
    updates: dict[str, Any],
    *,
    current_step: int | None = None,
    onboarding_mode: str | None = None,
    onboarding_status: str = "in_progress",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Upsert partial onboarding progress without requiring all fields."""
    existing = get_onboarding_profile(owner_id, db_path=db_path) or {}
    now = _utc_now()
    merged = {**existing, **updates}

    # Respect GPS consent strictly: never persist coordinates without gps_consent=True.
    gps_consent = bool(merged.get("gps_consent", False))
    lat = merged.get("latitude") if gps_consent else None
    lon = merged.get("longitude") if gps_consent else None

    mode = onboarding_mode or merged.get("onboarding_mode") or "manual"
    if mode not in {"conversational", "manual"}:
        mode = "manual"
    step = int(current_step if current_step is not None else merged.get("current_step", 0))
    step = max(0, min(len(ONBOARDING_STEPS) - 1, step))
    status = onboarding_status if onboarding_status in {"not_started", "in_progress", "completed"} else "in_progress"
    if existing.get("onboarding_status") == "completed" and status == "in_progress":
        # Keep completed status intact when editing profile after completion unless explicitly reset.
        status = "completed"

    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO farmer_onboarding_profiles(
                owner_id, onboarding_status, onboarding_mode, current_step,
                consent_granted, consent_timestamp, gps_consent,
                full_name, contact_info, preferred_language, experience_years,
                district_id, tehsil, village, latitude, longitude,
                total_land_acres, land_ownership,
                soil_type, soil_ph, soil_fertility, soil_drainage, soil_test_results,
                water_source, water_availability, irrigation_method, irrigation_frequency, water_problems,
                current_crops_json, previous_crops_json, planned_crops_json,
                sowing_date, expected_harvest_date, crop_stage,
                resources_json, farming_budget_pkr, input_costs_json,
                financial_limitations, financial_support_needs,
                challenges_json, goals_priorities, linked_farm_profile_id,
                created_at, updated_at
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
            )
            ON CONFLICT(owner_id) DO UPDATE SET
                onboarding_status = excluded.onboarding_status,
                onboarding_mode = excluded.onboarding_mode,
                current_step = excluded.current_step,
                consent_granted = excluded.consent_granted,
                consent_timestamp = excluded.consent_timestamp,
                gps_consent = excluded.gps_consent,
                full_name = excluded.full_name,
                contact_info = excluded.contact_info,
                preferred_language = excluded.preferred_language,
                experience_years = excluded.experience_years,
                district_id = excluded.district_id,
                tehsil = excluded.tehsil,
                village = excluded.village,
                latitude = excluded.latitude,
                longitude = excluded.longitude,
                total_land_acres = excluded.total_land_acres,
                land_ownership = excluded.land_ownership,
                soil_type = excluded.soil_type,
                soil_ph = excluded.soil_ph,
                soil_fertility = excluded.soil_fertility,
                soil_drainage = excluded.soil_drainage,
                soil_test_results = excluded.soil_test_results,
                water_source = excluded.water_source,
                water_availability = excluded.water_availability,
                irrigation_method = excluded.irrigation_method,
                irrigation_frequency = excluded.irrigation_frequency,
                water_problems = excluded.water_problems,
                current_crops_json = excluded.current_crops_json,
                previous_crops_json = excluded.previous_crops_json,
                planned_crops_json = excluded.planned_crops_json,
                sowing_date = excluded.sowing_date,
                expected_harvest_date = excluded.expected_harvest_date,
                crop_stage = excluded.crop_stage,
                resources_json = excluded.resources_json,
                farming_budget_pkr = excluded.farming_budget_pkr,
                input_costs_json = excluded.input_costs_json,
                financial_limitations = excluded.financial_limitations,
                financial_support_needs = excluded.financial_support_needs,
                challenges_json = excluded.challenges_json,
                goals_priorities = excluded.goals_priorities,
                linked_farm_profile_id = excluded.linked_farm_profile_id,
                updated_at = excluded.updated_at
            """,
            (
                owner_id,
                status,
                mode,
                step,
                int(bool(merged.get("consent_granted", False))),
                merged.get("consent_timestamp"),
                int(gps_consent),
                merged.get("full_name"),
                merged.get("contact_info"),
                str(merged.get("preferred_language") or "en")[:8],
                merged.get("experience_years"),
                merged.get("district_id"),
                merged.get("tehsil"),
                merged.get("village"),
                float(lat) if lat is not None else None,
                float(lon) if lon is not None else None,
                float(merged["total_land_acres"]) if merged.get("total_land_acres") not in (None, "") else None,
                merged.get("land_ownership"),
                merged.get("soil_type") or "unknown",
                float(merged["soil_ph"]) if merged.get("soil_ph") not in (None, "") else None,
                merged.get("soil_fertility") or "unknown",
                merged.get("soil_drainage") or "unknown",
                merged.get("soil_test_results"),
                merged.get("water_source"),
                merged.get("water_availability"),
                merged.get("irrigation_method"),
                merged.get("irrigation_frequency"),
                merged.get("water_problems"),
                json.dumps(list(merged.get("current_crops") or [])),
                json.dumps(list(merged.get("previous_crops") or [])),
                json.dumps(list(merged.get("planned_crops") or [])),
                merged.get("sowing_date"),
                merged.get("expected_harvest_date"),
                merged.get("crop_stage"),
                json.dumps(dict(merged.get("resources") or {})),
                int(merged["farming_budget_pkr"]) if merged.get("farming_budget_pkr") not in (None, "") else None,
                json.dumps(dict(merged.get("input_costs") or {})),
                merged.get("financial_limitations"),
                merged.get("financial_support_needs"),
                json.dumps(list(merged.get("challenges") or [])),
                merged.get("goals_priorities"),
                merged.get("linked_farm_profile_id"),
                existing.get("created_at") or now,
                now,
            ),
        )
    return get_onboarding_profile(owner_id, db_path=db_path) or {}


def log_profile_update_audit(
    owner_id: str,
    source: str,
    changed_fields: dict[str, Any],
    *,
    confirmed_by_user: bool = True,
    db_path: str | Path | None = None,
) -> None:
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO profile_update_audit(id, owner_id, source, changed_fields_json, confirmed_by_user, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                owner_id,
                str(source)[:64],
                json.dumps(changed_fields, default=str),
                int(bool(confirmed_by_user)),
                _utc_now(),
            ),
        )


def sync_onboarding_to_farm_profile(
    owner_id: str,
    profile: dict[str, Any],
    *,
    db_path: str | Path | None = None,
) -> str | None:
    """Create or update the linked M02 farm_profile so all existing engines work seamlessly."""
    district_id = profile.get("district_id")
    if district_id not in config.PILOT_DISTRICTS:
        district_id = next(iter(config.PILOT_DISTRICTS))

    acreage_val = profile.get("total_land_acres")
    try:
        acreage_dec = Decimal(str(acreage_val)) if acreage_val else Decimal("1")
        if acreage_dec <= 0:
            acreage_dec = Decimal("1")
    except Exception:
        acreage_dec = Decimal("1")

    prev_crops = profile.get("previous_crops") or []
    prev_crop = str(prev_crops[0]).lower() if prev_crops else "wheat"
    if prev_crop not in config.CROP_OPTIONS:
        prev_crop = "other"
        prev_crop_other = str(prev_crops[0])[:100] if prev_crops else "Mixed"
    else:
        prev_crop_other = None

    soil_texture = str(profile.get("soil_type") or "unknown").lower()
    if soil_texture not in {"sandy", "loamy", "clayey", "unknown"}:
        soil_texture = "unknown"

    water_avail = str(profile.get("water_availability") or profile.get("water_source") or "unknown").lower()
    irrigation_access = IRRIGATION_ACCESS_MAP.get(water_avail, "limited" if "limit" in water_avail else "unknown")

    budget_raw = profile.get("farming_budget_pkr")
    budget_int = int(budget_raw) if budget_raw not in (None, "") and int(budget_raw) >= 0 else 0

    soil_ph = profile.get("soil_ph")
    gps_ok = bool(profile.get("gps_consent")) and profile.get("latitude") is not None and profile.get("longitude") is not None
    loc_mode = "custom_coordinates" if gps_ok else "district_default"
    lat_str = str(profile["latitude"]) if gps_ok else None
    lon_str = str(profile["longitude"]) if gps_ok else None

    farm_label = (profile.get("full_name") or "My Farm").strip()
    if profile.get("village"):
        farm_label = f"{farm_label} — {profile['village']}".strip()
    farm_label = farm_label[:80]

    payload = {
        "farm_name": farm_label or "My Farm",
        "district_id": district_id,
        "acreage": str(acreage_dec),
        "previous_crop": prev_crop,
        "previous_crop_other": prev_crop_other,
        "next_season": "rabi",
        "irrigation_access": irrigation_access,
        "soil_texture": soil_texture,
        "soil_ph": str(soil_ph) if soil_ph not in (None, "") else None,
        "seasonal_budget_pkr": str(budget_int),
        "location_mode": loc_mode,
        "latitude": lat_str,
        "longitude": lon_str,
    }
    try:
        validated = validate_profile_input(payload)
    except ProfileValidationError:
        # Retry with safe district_default if user GPS lies outside approximate Punjab bounds.
        payload["location_mode"] = "district_default"
        payload["latitude"] = None
        payload["longitude"] = None
        validated = validate_profile_input(payload)

    repo = FarmRepository(db_path, owner_id=owner_id)
    linked_id = profile.get("linked_farm_profile_id")
    existing = repo.get_profile(linked_id) if linked_id else None
    if existing is not None:
        saved = repo.update_profile(existing.id, validated)
    else:
        saved = repo.create_profile(validated)
    repo.set_active_profile(saved.id)

    ownership = str(profile.get("land_ownership") or "owner").lower()
    tenure_type = OWNERSHIP_TO_TENURE.get(ownership, "owner")
    set_farm_tenure(
        farm_id=saved.id,
        owner_id=owner_id,
        tenure_type=tenure_type,
        opt_in_govt_bridge=False,
        updated_at=_utc_now(),
        db_path=db_path,
    )
    return saved.id


def complete_onboarding(
    owner_id: str,
    *,
    consent_granted: bool,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Finalize onboarding strictly requiring explicit user consent."""
    if not consent_granted:
        raise ValueError("Explicit permission is required before saving and activating your farm profile.")
    current = get_onboarding_profile(owner_id, db_path=db_path) or {}
    now = _utc_now()
    current["consent_granted"] = True
    current["consent_timestamp"] = now
    linked_id = sync_onboarding_to_farm_profile(owner_id, current, db_path=db_path)
    current["linked_farm_profile_id"] = linked_id
    saved = save_onboarding_draft(
        owner_id,
        current,
        current_step=len(ONBOARDING_STEPS) - 1,
        onboarding_status="completed",
        db_path=db_path,
    )
    log_profile_update_audit(
        owner_id,
        source="onboarding_completion",
        changed_fields={"linked_farm_profile_id": linked_id, "consent_timestamp": now},
        confirmed_by_user=True,
        db_path=db_path,
    )
    return saved


def is_onboarding_completed(owner_id: str, *, db_path: str | Path | None = None) -> bool:
    profile = get_onboarding_profile(owner_id, db_path=db_path)
    return bool(profile and profile.get("onboarding_status") == "completed")


def calculate_profile_completeness(profile: dict[str, Any] | None) -> tuple[int, list[str]]:
    """Return (percent_complete, missing_section_labels)."""
    if not profile:
        return 0, [s[1] for s in ONBOARDING_STEPS[:-1]]
    checks = [
        ("Personal Information", bool(profile.get("full_name"))),
        ("Location & Area", bool(profile.get("district_id") and (profile.get("tehsil") or profile.get("village")))),
        ("Land & Fields", bool(profile.get("total_land_acres"))),
        ("Soil Profile", bool(profile.get("soil_type"))),
        ("Water & Irrigation", bool(profile.get("water_source") or profile.get("water_availability"))),
        ("Crops & Season", bool(profile.get("current_crops") or profile.get("planned_crops") or profile.get("previous_crops"))),
        ("Resources & Livestock", bool(profile.get("resources"))),
        ("Financial Profile", profile.get("farming_budget_pkr") is not None),
        ("Challenges & Goals", bool(profile.get("challenges") or profile.get("goals_priorities"))),
    ]
    done = sum(1 for _, ok in checks if ok)
    missing = [label for label, ok in checks if not ok]
    return int(round((done / len(checks)) * 100)), missing


# ---------------------------------------------------------------------------
# Individual Field Management CRUD
# ---------------------------------------------------------------------------
def list_fields(owner_id: str, *, db_path: str | Path | None = None) -> list[dict[str, Any]]:
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM farm_fields WHERE owner_id = ? ORDER BY created_at ASC",
            (owner_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def add_field(
    owner_id: str,
    *,
    field_name: str,
    acreage: float,
    ownership_type: str = "owner",
    boundary_note: str | None = None,
    soil_type: str = "unknown",
    soil_ph: float | None = None,
    irrigation_source: str | None = None,
    current_crop: str | None = None,
    previous_crop: str | None = None,
    sowing_date: str | None = None,
    expected_harvest_date: str | None = None,
    crop_stage: str | None = None,
    notes: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    clean_name = str(field_name or "").strip()
    if not clean_name:
        raise ValueError("Field name is required.")
    acres = float(acreage)
    if acres <= 0:
        raise ValueError("Field acreage must be greater than zero.")
    field_id = str(uuid.uuid4())
    now = _utc_now()
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO farm_fields(
                id, owner_id, field_name, acreage, ownership_type, boundary_note,
                soil_type, soil_ph, irrigation_source, current_crop, previous_crop,
                sowing_date, expected_harvest_date, crop_stage, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                field_id, owner_id, clean_name[:80], acres, ownership_type,
                boundary_note, soil_type or "unknown", soil_ph, irrigation_source,
                current_crop, previous_crop, sowing_date, expected_harvest_date,
                crop_stage, notes, now, now,
            ),
        )
    return {"id": field_id, "field_name": clean_name[:80], "acreage": acres, "created_at": now}


def delete_field(owner_id: str, field_id: str, *, db_path: str | Path | None = None) -> bool:
    with connect_nextgen(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM farm_fields WHERE id = ? AND owner_id = ?",
            (field_id, owner_id),
        )
    return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Free Local Conversational Onboarding Answer Parser
# ---------------------------------------------------------------------------
def parse_conversational_answer(step_key: str, text: str) -> dict[str, Any]:
    """Extract structured profile updates from a farmer's natural reply.

    Works completely offline with zero paid API dependency.
    """
    raw = str(text or "").strip()
    low = raw.lower()
    if not raw or low in SKIP_TOKENS:
        return {"_skipped": True}

    extracted: dict[str, Any] = {}
    if step_key == "personal":
        extracted["full_name"] = raw[:80]
        exp_match = re.search(r"(\d+)\s*(?:year|yr|sal|سال)", low)
        if exp_match:
            extracted["experience_years"] = f"{exp_match.group(1)} years"
        phone_match = re.search(r"(03\d{2}[-\s]?\d{7}|\+92\s?3\d{2}[-\s]?\d{7})", raw)
        if phone_match:
            extracted["contact_info"] = phone_match.group(1)
    elif step_key == "location":
        for did, dname in config.PILOT_DISTRICTS.items():
            if did in low or dname.lower() in low:
                extracted["district_id"] = did
                break
        if "district_id" not in extracted:
            if any(w in low for w in ("شیخوپورہ",)):
                extracted["district_id"] = "sheikhupura"
            elif any(w in low for w in ("فیصل آباد", "فیصل")):
                extracted["district_id"] = "faisalabad"
            elif any(w in low for w in ("بہاولپور",)):
                extracted["district_id"] = "bahawalpur"
        parts = [p.strip() for p in re.split(r"[,،]", raw) if p.strip()]
        if parts:
            extracted["village"] = parts[-1][:80]
    elif step_key == "land":
        num_match = re.search(r"(\d+(?:\.\d+)?)", low)
        if num_match:
            extracted["total_land_acres"] = float(num_match.group(1))
        if any(w in low for w in ("lease", "theka", "ٹھیکہ")):
            extracted["land_ownership"] = "leaseholder"
        elif any(w in low for w in ("tenant", "batai", "مزارع", "بٹائی")):
            extracted["land_ownership"] = "tenant"
        else:
            extracted["land_ownership"] = "owner"
    elif step_key == "soil":
        if any(w in low for w in ("loam", "میرا", "زراعتی")):
            extracted["soil_type"] = "loamy"
        elif any(w in low for w in ("clay", "چکنی", "پکی")):
            extracted["soil_type"] = "clayey"
        elif any(w in low for w in ("sand", "ریتلی")):
            extracted["soil_type"] = "sandy"
        else:
            extracted["soil_type"] = "unknown"
        ph_match = re.search(r"ph\s*[:=]?\s*(\d+(?:\.\d+)?)", low)
        if ph_match:
            ph_val = float(ph_match.group(1))
            if 0 <= ph_val <= 14:
                extracted["soil_ph"] = ph_val
    elif step_key == "water":
        if "canal" in low or "نہر" in low:
            extracted["water_source"] = "canal"
        elif "tube" in low or "ٹیوب" in low:
            extracted["water_source"] = "tubewell"
        elif "rain" in low or "باران" in low:
            extracted["water_source"] = "rainfed"
        else:
            extracted["water_source"] = raw[:60]
        if any(w in low for w in ("limit", "short", "کم", "تھوڑا")):
            extracted["water_availability"] = "limited"
        elif any(w in low for w in ("good", "reliable", "full", "پورا", "کافی")):
            extracted["water_availability"] = "reliable"
        else:
            extracted["water_availability"] = "unknown"
    elif step_key == "crops":
        found = [c for c in KNOWN_CROPS if c.replace("_", " ") in low or c in low]
        if "gandum" in low or "گندم" in low:
            found.append("wheat")
        if "chawal" in low or "چاول" in low or "dhan" in low:
            found.append("rice")
        if "kapas" in low or "کپاس" in low:
            found.append("cotton")
        if "makki" in low or "مکئی" in low:
            found.append("maize")
        extracted["current_crops"] = list(dict.fromkeys(found)) or [raw[:40]]
    elif step_key == "resources":
        extracted["resources"] = {"summary": raw[:200]}
    elif step_key == "financial":
        num_match = re.search(r"(\d[\d,]*)", low.replace(" ", ""))
        if num_match:
            val = int(num_match.group(1).replace(",", ""))
            if "lakh" in low or "لاکھ" in low:
                val *= 100_000
            extracted["farming_budget_pkr"] = val
        else:
            extracted["financial_limitations"] = raw[:200]
    elif step_key == "challenges":
        extracted["challenges"] = [c.strip() for c in re.split(r"[,،;]", raw) if c.strip()][:6]
        extracted["goals_priorities"] = raw[:200]
    return extracted
