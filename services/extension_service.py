"""Extension Worker, Support Request, Pest Report & Regional Analytics Service.

Powers:
- Farmer support requests & farmer <-> extension worker messaging
- Government Officer assignment of extension workers & oversight
- Extension Worker field visits & follow-up tracking
- Anonymized pest/disease reporting feeding regional intelligence maps
- Privacy-safe regional farmer/land/crop aggregation (zero PII / zero exact GPS)
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import uuid
from typing import Any

import config
from services.govt_bridge import scrub_pii
from storage.nextgen_tables import connect_nextgen


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------------
# Farmer Support Requests
# ---------------------------------------------------------------------------
def create_support_request(
    *,
    owner_id: str,
    district_id: str,
    tehsil: str | None = None,
    category: str,
    subject: str,
    description: str,
    priority: str = "medium",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    if not str(subject or "").strip() or not str(description or "").strip():
        raise ValueError("Subject and description are required.")
    req_id = str(uuid.uuid4())
    now = _utc_now()
    prio = priority if priority in {"low", "medium", "high", "urgent"} else "medium"
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO support_requests(
                id, owner_id, district_id, tehsil, category, subject, description,
                priority, status, assigned_worker_id, assigned_worker_name, resolution_note, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', NULL, NULL, NULL, ?, ?)
            """,
            (req_id, owner_id, district_id, tehsil, category[:60], subject.strip()[:120], description.strip()[:800], prio, now, now),
        )
    return {"id": req_id, "district_id": district_id, "subject": subject.strip()[:120], "status": "open", "created_at": now}


def list_support_requests(
    *,
    owner_id: str | None = None,
    district_id: str | None = None,
    assigned_worker_id: str | None = None,
    status: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if owner_id:
        clauses.append("owner_id = ?")
        params.append(owner_id)
    if district_id:
        clauses.append("district_id = ?")
        params.append(district_id)
    if assigned_worker_id:
        clauses.append("assigned_worker_id = ?")
        params.append(assigned_worker_id)
    if status:
        clauses.append("status = ?")
        params.append(status)
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM support_requests WHERE {' AND '.join(clauses)} ORDER BY created_at DESC",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def update_support_request_status(
    *,
    request_id: str,
    status: str,
    resolution_note: str | None = None,
    assigned_worker_id: str | None = None,
    assigned_worker_name: str | None = None,
    only_if_unassigned_or_owned_by: str | None = None,
    db_path: str | Path | None = None,
) -> bool:
    if status not in {"open", "assigned", "in_progress", "resolved", "closed"}:
        raise ValueError("Invalid support request status.")
    now = _utc_now()
    with connect_nextgen(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE support_requests
            SET status = ?,
                resolution_note = COALESCE(?, resolution_note),
                assigned_worker_id = COALESCE(?, assigned_worker_id),
                assigned_worker_name = COALESCE(?, assigned_worker_name),
                updated_at = ?
            WHERE id = ? AND (? IS NULL OR assigned_worker_id IS NULL OR assigned_worker_id = ?)
            """,
            (status, resolution_note, assigned_worker_id, assigned_worker_name, now, request_id,
             only_if_unassigned_or_owned_by, only_if_unassigned_or_owned_by),
        )
    return cur.rowcount > 0


# ---------------------------------------------------------------------------
# Extension Worker Assignments & Field Visits
# ---------------------------------------------------------------------------
def create_extension_assignment(
    *,
    worker_user_id: str,
    worker_name: str,
    farmer_owner_id: str,
    district_id: str,
    tehsil: str | None = None,
    assigned_by: str,
    notes: str = "",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    aid = str(uuid.uuid4())
    now = _utc_now()
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO extension_assignments(
                id, worker_user_id, worker_name, farmer_owner_id, district_id, tehsil,
                status, assigned_by, notes, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'active', ?, ?, ?, ?)
            """,
            (aid, worker_user_id, worker_name[:80], farmer_owner_id, district_id, tehsil, assigned_by[:80], notes[:300], now, now),
        )
    return {"id": aid, "worker_name": worker_name, "district_id": district_id, "status": "active"}


def list_extension_assignments(
    *,
    worker_user_id: str | None = None,
    farmer_owner_id: str | None = None,
    district_id: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if worker_user_id:
        clauses.append("worker_user_id = ?")
        params.append(worker_user_id)
    if farmer_owner_id:
        clauses.append("farmer_owner_id = ?")
        params.append(farmer_owner_id)
    if district_id:
        clauses.append("district_id = ?")
        params.append(district_id)
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM extension_assignments WHERE {' AND '.join(clauses)} ORDER BY created_at DESC",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


def record_field_visit(
    *,
    worker_user_id: str,
    worker_name: str,
    farmer_owner_id: str | None,
    district_id: str,
    tehsil: str | None = None,
    visit_date: str | None = None,
    crop_observed: str | None = None,
    crop_stage: str | None = None,
    observations: str,
    recommendations: str,
    follow_up_date: str | None = None,
    follow_up_status: str = "pending",
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    if not str(observations or "").strip() or not str(recommendations or "").strip():
        raise ValueError("Observations and recommendations are required.")
    vid = str(uuid.uuid4())
    now = _utc_now()
    vdate = visit_date or _today()
    fstatus = follow_up_status if follow_up_status in {"pending", "in_progress", "completed", "none"} else "pending"
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO field_visits(
                id, worker_user_id, worker_name, farmer_owner_id, district_id, tehsil,
                visit_date, crop_observed, crop_stage, observations, recommendations,
                follow_up_date, follow_up_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                vid, worker_user_id, worker_name[:80], farmer_owner_id, district_id, tehsil,
                vdate, crop_observed, crop_stage, observations.strip()[:1000], recommendations.strip()[:1000],
                follow_up_date, fstatus, now,
            ),
        )
    return {"id": vid, "visit_date": vdate, "district_id": district_id, "follow_up_status": fstatus}


def list_field_visits(
    *,
    worker_user_id: str | None = None,
    district_id: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    clauses = ["1=1"]
    params: list[Any] = []
    if worker_user_id:
        clauses.append("worker_user_id = ?")
        params.append(worker_user_id)
    if district_id:
        clauses.append("district_id = ?")
        params.append(district_id)
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            f"SELECT * FROM field_visits WHERE {' AND '.join(clauses)} ORDER BY visit_date DESC, created_at DESC",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Pest & Disease Reports (Anonymized for Regional Maps)
# ---------------------------------------------------------------------------
def submit_pest_report(
    *,
    reporter_user_id: str,
    reporter_role: str,
    district_id: str,
    tehsil: str | None = None,
    crop_id: str,
    issue_type: str,
    symptom_summary: str,
    severity: str = "medium",
    report_date: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    rid = str(uuid.uuid4())
    now = _utc_now()
    rdate = report_date or _today()
    sev = severity if severity in {"low", "medium", "high", "critical"} else "medium"
    clean_summary = scrub_pii(symptom_summary)
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO pest_disease_reports(
                id, reporter_user_id, reporter_role, district_id, tehsil, crop_id,
                issue_type, symptom_summary, severity, status, report_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'reported', ?, ?)
            """,
            (rid, reporter_user_id, reporter_role, district_id, tehsil, crop_id[:40], issue_type[:80], clean_summary, sev, rdate, now),
        )
    return {"id": rid, "district_id": district_id, "crop_id": crop_id, "severity": sev, "report_date": rdate}


def list_anonymized_pest_reports(
    *,
    district_id: str | None = None,
    tehsil: str | None = None,
    crop_id: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Return pest/disease reports WITHOUT reporter_user_id (privacy-safe)."""
    clauses = ["1=1"]
    params: list[Any] = []
    if district_id:
        clauses.append("district_id = ?")
        params.append(district_id)
    if tehsil:
        clauses.append("tehsil = ?")
        params.append(tehsil)
    if crop_id:
        clauses.append("crop_id = ?")
        params.append(crop_id)
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT id, reporter_role, district_id, tehsil, crop_id, issue_type,
                   symptom_summary, severity, status, report_date, created_at
            FROM pest_disease_reports
            WHERE {' AND '.join(clauses)}
            ORDER BY report_date DESC, created_at DESC
            """,
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Farmer <-> Extension Worker Messages
# ---------------------------------------------------------------------------
def send_support_message(
    *,
    farmer_owner_id: str,
    sender_user_id: str,
    sender_role: str,
    sender_name: str,
    body: str,
    support_request_id: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    clean = str(body or "").strip()
    if not clean:
        raise ValueError("Message cannot be empty.")
    mid = str(uuid.uuid4())
    now = _utc_now()
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO support_messages(
                id, support_request_id, farmer_owner_id, sender_user_id, sender_role, sender_name, body, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (mid, support_request_id, farmer_owner_id, sender_user_id, sender_role, sender_name[:80], clean[:1000], now),
        )
    return {"id": mid, "created_at": now}


def list_support_messages(
    farmer_owner_id: str,
    *,
    support_request_id: str | None = None,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    with connect_nextgen(db_path) as conn:
        if support_request_id:
            rows = conn.execute(
                "SELECT * FROM support_messages WHERE farmer_owner_id = ? AND support_request_id = ? ORDER BY created_at ASC",
                (farmer_owner_id, support_request_id),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM support_messages WHERE farmer_owner_id = ? ORDER BY created_at ASC",
                (farmer_owner_id,),
            ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Privacy-Safe Regional Aggregation (ZERO PII, ZERO exact GPS)
# ---------------------------------------------------------------------------
def get_regional_registration_aggregates(
    *,
    district_id: str | None = None,
    tehsil: str | None = None,
    crop_id: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Return strictly anonymized regional totals of registered farmers and cultivated land."""
    clauses = ["onboarding_status = 'completed'"]
    params: list[Any] = []
    if district_id:
        clauses.append("district_id = ?")
        params.append(district_id)
    if tehsil:
        clauses.append("tehsil = ?")
        params.append(tehsil)
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            f"""
            SELECT district_id, tehsil, total_land_acres, soil_type, water_availability,
                   water_source, current_crops_json, challenges_json
            FROM farmer_onboarding_profiles
            WHERE {' AND '.join(clauses)}
            """,
            tuple(params),
        ).fetchall()

    import json
    by_district: dict[str, dict[str, Any]] = {}
    crop_counts: dict[str, int] = {}
    soil_counts: dict[str, int] = {}
    water_counts: dict[str, int] = {}
    total_farmers = 0
    total_acres = 0.0
    water_shortage_count = 0

    for r in rows:
        crops = []
        try:
            crops = json.loads(r["current_crops_json"] or "[]")
        except Exception:
            crops = []
        if crop_id and crop_id not in crops:
            continue
        did = str(r["district_id"] or "unknown")
        acres = float(r["total_land_acres"] or 0.0)
        total_farmers += 1
        total_acres += acres
        bucket = by_district.setdefault(did, {
            "district_id": did,
            "district": config.PILOT_DISTRICTS.get(did, did.title()),
            "registered_farmers": 0,
            "registered_acres": 0.0,
            "water_stress_reports": 0,
        })
        bucket["registered_farmers"] += 1
        bucket["registered_acres"] = round(bucket["registered_acres"] + acres, 2)
        wa = str(r["water_availability"] or "unknown")
        water_counts[wa] = water_counts.get(wa, 0) + 1
        if wa in {"limited", "rainfed"}:
            bucket["water_stress_reports"] += 1
            water_shortage_count += 1
        st_type = str(r["soil_type"] or "unknown")
        soil_counts[st_type] = soil_counts.get(st_type, 0) + 1
        for c in crops:
            crop_counts[str(c)] = crop_counts.get(str(c), 0) + 1

    return {
        "total_registered_farmers": total_farmers,
        "total_registered_acres": round(total_acres, 2),
        "water_shortage_farmers": water_shortage_count,
        "by_district": list(by_district.values()),
        "crop_distribution": crop_counts,
        "soil_distribution": soil_counts,
        "water_distribution": water_counts,
        "data_scope_note": (
            "Counts represent ONLY farmers registered on Rehbar AI who completed onboarding — "
            "NOT total official regional statistics from Punjab Agriculture Department."
        ),
    }
