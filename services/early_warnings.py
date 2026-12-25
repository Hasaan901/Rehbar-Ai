"""Location-aware early warnings & SMS-ready notification queue.

Combines farmer profile context, climate baselines/thresholds, anonymized pest
reports, and regional water-stress flags. Every warning explicitly states its
source, issue date, and limitations.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import uuid
from typing import Any

import config
from services.regions import get_region_pack
from storage.nextgen_tables import connect_nextgen


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _today_str() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def generate_location_warnings(
    *,
    owner_id: str | None,
    district_id: str,
    profile: dict[str, Any] | None = None,
    recent_pest_reports: list[dict[str, Any]] | None = None,
    region_id: str = "pk_punjab",
) -> list[dict[str, Any]]:
    """Build transparent, evidence-backed early warnings for a district/farmer."""
    pack = get_region_pack(region_id)
    dist_name = config.PILOT_DISTRICTS.get(district_id, district_id.title())
    issued = _today_str()
    heat_thr = pack.thresholds.get("heatwave_c", 42.0)
    rain_thr = pack.thresholds.get("flood_rain_mm_24h", 65.0)
    warnings: list[dict[str, Any]] = []

    # 1. Heatwave threshold advisory
    warnings.append({
        "warning_type": "heatwave_threshold",
        "severity": "amber",
        "title": f"Heatwave Monitoring Threshold — {dist_name}",
        "message": (
            f"Regional heatwave threshold is ≥ {heat_thr:.0f}°C. Shift irrigation to dawn or dusk "
            "during peak afternoon temperatures to reduce evaporation loss and protect flowering/grain filling."
        ),
        "source_label": f"Rehbar AI Region Pack ({pack.id}) & NASA POWER historical baseline (2006–2025)",
        "limitations": "Threshold reminder — live real-time hourly forecast requires active internet fetch in Weather & Climate module.",
        "issued_date": issued,
    })

    # 2. Heavy rainfall & flood drainage advisory
    warnings.append({
        "warning_type": "heavy_rain_flood",
        "severity": "info",
        "title": f"Heavy Rainfall & Drainage Threshold — {dist_name}",
        "message": (
            f"Flood-risk rain threshold is ≥ {rain_thr:.0f} mm in 24 hours. Keep field drainage channels clear "
            "before monsoon or western disturbance systems."
        ),
        "source_label": f"Rehbar AI Region Pack ({pack.id}) threshold configuration",
        "limitations": "Advisory threshold only; verify official PMD / PDMA warnings before emergency evacuation or major spending.",
        "issued_date": issued,
    })

    # 3. Farmer-specific water shortage alert
    if profile:
        water_av = str(profile.get("water_availability") or "").lower()
        water_probs = str(profile.get("water_problems") or "").strip()
        if water_av in {"limited", "rainfed"} or water_probs:
            warnings.append({
                "warning_type": "water_shortage",
                "severity": "amber",
                "title": f"Water Stress Watch — {dist_name}",
                "message": (
                    f"Your saved profile indicates '{water_av or 'reported'}' water availability"
                    f"{f' ({water_probs})' if water_probs else ''}. Prioritize critical crop stages for irrigation "
                    "and consider raised-bed/furrow efficiency practices."
                ),
                "source_label": "Farmer's saved onboarding profile",
                "limitations": "Does not include live canal rotation schedules (warabandi API not integrated).",
                "issued_date": issued,
            })

    # 4. Anonymized district pest/disease outbreak reports
    if recent_pest_reports:
        high_reports = [r for r in recent_pest_reports if r.get("district_id") == district_id]
        if high_reports:
            crops = sorted({str(r.get("crop_id") or "crop") for r in high_reports})
            sev = "red" if any(r.get("severity") in {"high", "critical"} for r in high_reports) else "amber"
            warnings.append({
                "warning_type": "pest_outbreak",
                "severity": sev,
                "title": f"Local Pest / Disease Reports ({len(high_reports)}) — {dist_name}",
                "message": (
                    f"{len(high_reports)} anonymized pest/disease report(s) recorded in {dist_name} "
                    f"affecting {', '.join(crops)}. Inspect leaf undersides and consult your Extension Worker before spraying."
                ),
                "source_label": "Anonymized Rehbar AI community & extension worker reports",
                "limitations": "Report counts depend on active local submissions and may not represent full district incidence.",
                "issued_date": issued,
            })

    return warnings


def persist_warning_notification(
    *,
    owner_id: str | None,
    district_id: str,
    warning_type: str,
    severity: str,
    title: str,
    message: str,
    source_label: str,
    limitations: str,
    sms_ready_payload: str | None = None,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Save an in-app early warning notification and prepare SMS payload (no paid SMS sent)."""
    rec_id = str(uuid.uuid4())
    now = _utc_now()
    issued = _today_str()
    sev = severity if severity in {"info", "amber", "red"} else "info"
    with connect_nextgen(db_path) as conn:
        conn.execute(
            """
            INSERT INTO early_warning_notifications(
                id, owner_id, district_id, warning_type, severity, title, message,
                source_label, limitations, sms_ready_payload, sms_status, is_read, issued_date, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'not_configured_local_only', 0, ?, ?)
            """,
            (
                rec_id, owner_id, district_id, warning_type, sev, title[:160], message[:600],
                source_label[:200], limitations[:300], (sms_ready_payload or message)[:160], issued, now,
            ),
        )
    return {
        "id": rec_id,
        "district_id": district_id,
        "warning_type": warning_type,
        "severity": sev,
        "title": title,
        "issued_date": issued,
        "sms_status": "not_configured_local_only",
    }


def list_notifications(
    *,
    owner_id: str | None = None,
    district_id: str | None = None,
    limit: int = 30,
    db_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    with connect_nextgen(db_path) as conn:
        clauses = ["1=1"]
        params: list[Any] = []
        if owner_id and district_id:
            clauses.append("(owner_id = ? OR (owner_id IS NULL AND district_id = ?))")
            params.extend([owner_id, district_id])
        elif owner_id:
            clauses.append("owner_id = ?")
            params.append(owner_id)
        elif district_id:
            clauses.append("district_id = ?")
            params.append(district_id)
        params.append(int(limit))
        rows = conn.execute(
            f"SELECT * FROM early_warning_notifications WHERE {' AND '.join(clauses)} ORDER BY created_at DESC LIMIT ?",
            tuple(params),
        ).fetchall()
    return [dict(r) for r in rows]
