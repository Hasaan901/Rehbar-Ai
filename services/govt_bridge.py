"""Two-Way Privacy-Scrubbed Govt & Cooperative Bridge (Upgrade C / Addition 4).

Farmer -> Govt:
- Reuses M09 privacy-reduction principles: strips emails, phone numbers, CNIC-like
  numeric IDs, GPS coordinates, and explicit names before persisting crisis tickets
  or aggregating district demand signals.
- Verifies weather plausibility against regional thresholds.

Govt -> Farmer:
- Officers view anonymized district aggregates & clustered crisis tickets.
- Officer sign-off dispatches relief/subsidy/canal-water/legume-seed confirmations
  straight back to affected farmers' home screens.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
import uuid

from services.regions import get_region_pack
from storage.extension_tables import connect_extensions

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_CNIC_RE = re.compile(r"\b\d{5}[-\s]?\d{7}[-\s]?\d\b")
_COORD_LABELED_RE = re.compile(r"(?i)\blat(?:itude)?\s*[:=]?\s*-?\d{1,2}\.\d+\s*[,;\s]+\s*lon(?:gitude)?\s*[:=]?\s*-?\d{1,3}\.\d+")
_COORD_RE = re.compile(r"(?<!\d)-?\d{1,2}\.\d{2,}\s*,\s*-?\d{1,3}\.\d{2,}(?!\d)")
_PHONE_RE = re.compile(
    r"(?:\(\s*\+?\d{1,3}\s*\)[-\s]*)?"  # optional (+92)
    r"(?:\+\d{1,3}[-\s]*)?"            # optional +92 / +971
    r"(?:\d[-\s]?){9,13}\d"            # 10-14 digits with optional spaces/dashes
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def scrub_pii(text: str, strip_names: tuple[str, ...] = ()) -> str:
    """Scrub PII (emails, CNICs, phones, exact GPS coordinates, known names) from text."""
    cleaned = " ".join(str(text or "").split())
    cleaned = _EMAIL_RE.sub("[EMAIL_REDACTED]", cleaned)
    cleaned = _CNIC_RE.sub("[ID_REDACTED]", cleaned)
    cleaned = _COORD_LABELED_RE.sub("[COORDS_REDACTED]", cleaned)
    cleaned = _COORD_RE.sub("[COORDS_REDACTED]", cleaned)
    cleaned = _PHONE_RE.sub("[PHONE_REDACTED]", cleaned)
    for name in strip_names:
        token = str(name or "").strip()
        if len(token) >= 3:
            cleaned = re.sub(re.escape(token), "[NAME_REDACTED]", cleaned, flags=re.IGNORECASE)
    return cleaned[:400]


def _check_weather_plausibility(
    region_id: str,
    crisis_type: str,
    forecast_temp_c: float | None,
    forecast_rain_mm: float | None,
) -> str:
    pack = get_region_pack(region_id)
    if crisis_type == "flood" and forecast_rain_mm is not None:
        return "corroborated_by_weather" if forecast_rain_mm >= pack.thresholds.get("flood_rain_mm_24h", 65.0) * 0.5 else "uncorroborated_by_rain"
    if crisis_type == "heatwave" and forecast_temp_c is not None:
        return "corroborated_by_weather" if forecast_temp_c >= pack.thresholds.get("heatwave_c", 42.0) - 2.0 else "uncorroborated_by_temp"
    return "manual_review_needed"


def submit_crisis_ticket(
    *,
    owner_id: str,
    region_id: str,
    district_id: str,
    crisis_type: str,
    description: str,
    severity: str = "high",
    strip_names: tuple[str, ...] = (),
    forecast_temp_c: float | None = None,
    forecast_rain_mm: float | None = None,
    db_path: str | Path | None = None,
) -> dict:
    pack = get_region_pack(region_id)
    safe_district = district_id if district_id in pack.districts else pack.district_options()[0]
    markaz = str(pack.districts[safe_district].get("markaz", safe_district))
    scrubbed = scrub_pii(description, strip_names=strip_names) or f"Reported {crisis_type} emergency."
    plausibility = _check_weather_plausibility(pack.id, crisis_type, forecast_temp_c, forecast_rain_mm)
    sev = severity if severity in {"high", "medium", "low"} else "medium"
    now = _utc_now()
    ticket = {
        "id": str(uuid.uuid4()),
        "reporter_owner_id": owner_id,
        "region_id": pack.id,
        "district_id": safe_district,
        "markaz_bucket": markaz,
        "crisis_type": crisis_type,
        "summary_scrubbed": scrubbed,
        "weather_plausibility": plausibility,
        "severity": sev,
        "status": "open",
        "officer_note": None,
        "created_at": now,
        "updated_at": now,
    }
    with connect_extensions(db_path) as conn:
        conn.execute(
            """
            INSERT INTO crisis_tickets(
                id, reporter_owner_id, region_id, district_id, markaz_bucket,
                crisis_type, summary_scrubbed, weather_plausibility, severity,
                status, officer_note, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ticket["id"], ticket["reporter_owner_id"], ticket["region_id"], ticket["district_id"],
                ticket["markaz_bucket"], ticket["crisis_type"], ticket["summary_scrubbed"],
                ticket["weather_plausibility"], ticket["severity"], ticket["status"],
                ticket["officer_note"], ticket["created_at"], ticket["updated_at"],
            ),
        )
    # Never return reporter_owner_id in officer-facing copies; return scrubbed view.
    return {k: v for k, v in ticket.items() if k != "reporter_owner_id"}


def submit_demand_signal(
    *,
    owner_id: str,
    region_id: str,
    district_id: str,
    crop_id: str,
    urea_bags_needed: float,
    dap_bags_needed: float = 0.0,
    legume_interest: bool = False,
    stress_flag: str = "none",
    db_path: str | Path | None = None,
) -> dict:
    pack = get_region_pack(region_id)
    safe_district = district_id if district_id in pack.districts else pack.district_options()[0]
    record_id = str(uuid.uuid4())
    now = _utc_now()
    with connect_extensions(db_path) as conn:
        conn.execute(
            """
            INSERT INTO demand_signals(
                id, owner_id, region_id, district_id, crop_id,
                urea_bags_needed, dap_bags_needed, legume_interest, stress_flag, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record_id, owner_id, pack.id, safe_district, crop_id,
                max(0.0, float(urea_bags_needed)), max(0.0, float(dap_bags_needed)),
                int(bool(legume_interest)), str(stress_flag)[:40], now,
            ),
        )
    return {"id": record_id, "district_id": safe_district, "crop_id": crop_id, "created_at": now}


def list_anonymized_tickets(region_id: str | None = None, db_path: str | Path | None = None) -> list[dict]:
    """Return privacy-scrubbed crisis tickets WITHOUT reporter_owner_id."""
    with connect_extensions(db_path) as conn:
        if region_id:
            rows = conn.execute(
                """
                SELECT id, region_id, district_id, markaz_bucket, crisis_type,
                       summary_scrubbed, weather_plausibility, severity, status,
                       officer_note, created_at, updated_at
                FROM crisis_tickets WHERE region_id = ? ORDER BY created_at DESC
                """,
                (region_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, region_id, district_id, markaz_bucket, crisis_type,
                       summary_scrubbed, weather_plausibility, severity, status,
                       officer_note, created_at, updated_at
                FROM crisis_tickets ORDER BY created_at DESC
                """
            ).fetchall()
        return [dict(r) for r in rows]


def get_district_demand_summary(region_id: str, db_path: str | Path | None = None) -> list[dict]:
    """Return anonymized district-level demand & legume adoption aggregates."""
    with connect_extensions(db_path) as conn:
        rows = conn.execute(
            """
            SELECT district_id,
                   COUNT(*) AS signal_count,
                   ROUND(SUM(urea_bags_needed), 1) AS total_urea_bags,
                   ROUND(SUM(dap_bags_needed), 1) AS total_dap_bags,
                   SUM(legume_interest) AS legume_requests
            FROM demand_signals
            WHERE region_id = ?
            GROUP BY district_id
            ORDER BY total_urea_bags DESC
            """,
            (region_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def approve_relief_dispatch(
    *,
    region_id: str,
    district_id: str,
    relief_type: str,
    approved_by: str,
    ticket_id: str | None = None,
    officer_note: str = "",
    db_path: str | Path | None = None,
) -> dict:
    pack = get_region_pack(region_id)
    safe_district = district_id if district_id in pack.districts else pack.district_options()[0]
    dist_en = pack.district_name(safe_district, "en")
    dist_ur = pack.district_name(safe_district, "ur")
    dist_pa = pack.district_name(safe_district, "pa")
    note_clean = scrub_pii(officer_note)
    now = _utc_now()
    dispatch_id = str(uuid.uuid4())
    msg_en = f"APPROVED by {pack.emergency_agency}: {relief_type} dispatched for {dist_en}. {note_clean}".strip()
    msg_ur = f"{pack.emergency_agency_ur} کی منظوری: {dist_ur} کے لیے {relief_type} جاری کر دیا گیا۔"
    msg_pa = f"{pack.emergency_agency_pa} دی منظوری: {dist_pa} لئی {relief_type} جاری کر دتا گیا اے۔"

    with connect_extensions(db_path) as conn:
        conn.execute(
            """
            INSERT INTO relief_dispatches(
                id, ticket_id, region_id, district_id, relief_type,
                message_en, message_ur, message_pa, approved_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (dispatch_id, ticket_id, pack.id, safe_district, relief_type, msg_en, msg_ur, msg_pa, approved_by[:80], now),
        )
        if ticket_id:
            conn.execute(
                "UPDATE crisis_tickets SET status = 'approved_relief', officer_note = ?, updated_at = ? WHERE id = ?",
                (note_clean or f"Relief approved: {relief_type}", now, ticket_id),
            )
    return {
        "id": dispatch_id,
        "region_id": pack.id,
        "district_id": safe_district,
        "relief_type": relief_type,
        "message_en": msg_en,
        "message_ur": msg_ur,
        "message_pa": msg_pa,
        "approved_by": approved_by[:80],
        "created_at": now,
    }


def list_relief_dispatches(region_id: str | None = None, district_id: str | None = None, db_path: str | Path | None = None) -> list[dict]:
    with connect_extensions(db_path) as conn:
        query = "SELECT * FROM relief_dispatches WHERE 1=1"
        params: list[str] = []
        if region_id:
            query += " AND region_id = ?"
            params.append(region_id)
        if district_id:
            query += " AND district_id = ?"
            params.append(district_id)
        query += " ORDER BY created_at DESC LIMIT 50"
        rows = conn.execute(query, tuple(params)).fetchall()
        return [dict(r) for r in rows]
