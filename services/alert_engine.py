"""Automated Outbound Flood & Heatwave Voice-Call Engine (Addition 3).

Checks weather metrics against regional thresholds (>42°C Punjab / >48°C UAE,
heavy rain/flood thresholds) and creates owner-scoped outbound alert records
with localized EN/UR/PA voice scripts and a strict Human Oversight Gate:
- Press/Click 1: Acknowledge Alert
- Press/Click 2: Escalate Emergency Report to Govt Bridge
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import uuid

from services.regions import get_region_pack
from storage.extension_tables import connect_extensions


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def evaluate_weather_alert(
    *,
    region_id: str,
    district_id: str,
    forecast_max_temp_c: float | None = None,
    forecast_rain_24h_mm: float | None = None,
) -> dict | None:
    """Return alert payload if regional danger threshold is crossed, else None."""
    pack = get_region_pack(region_id)
    heat_limit = pack.thresholds.get("heatwave_c", 42.0)
    severe_heat = pack.thresholds.get("severe_heatwave_c", heat_limit + 3.0)
    flood_limit = pack.thresholds.get("flood_rain_mm_24h", 65.0)
    dist_en = pack.district_name(district_id, "en")
    dist_ur = pack.district_name(district_id, "ur")
    dist_pa = pack.district_name(district_id, "pa")

    if forecast_rain_24h_mm is not None and forecast_rain_24h_mm >= flood_limit:
        return {
            "alert_type": "flood_warning",
            "severity": "red",
            "metric_value": float(forecast_rain_24h_mm),
            "threshold_value": float(flood_limit),
            "message_en": (
                f"URGENT FLOOD ALERT ({dist_en}): {forecast_rain_24h_mm:.1f} mm rain forecast "
                f"(limit {flood_limit:.0f} mm). Clear drainage channels. Press 1 to acknowledge or 2 to report flood emergency."
            ),
            "message_ur": (
                f"ہنگامی سیلاب الرٹ ({dist_ur}): اگلے 24 گھنٹوں میں {forecast_rain_24h_mm:.1f} ملی میٹر بارش کا امکان ہے "
                f"(حد {flood_limit:.0f} ملی میٹر)۔ نالیاں صاف کریں۔ تصدیق کے لیے 1 دبائیں یا ہنگامی رپورٹ کے لیے 2 دبائیں۔"
            ),
            "message_pa": (
                f"فوری ہڑھ الرٹ ({dist_pa}): اگلے 24 گھنٹیاں وچ {forecast_rain_24h_mm:.1f} ملی میٹر مینہ دی امید اے۔ "
                "پانی دے نکاس دا بندوبست کرو۔ منن لئی 1 دباؤ یا ہنگامی شکایت لئی 2 دباؤ۔"
            ),
        }

    if forecast_max_temp_c is not None and forecast_max_temp_c >= heat_limit:
        severity = "red" if forecast_max_temp_c >= severe_heat else "amber"
        return {
            "alert_type": "heatwave_warning",
            "severity": severity,
            "metric_value": float(forecast_max_temp_c),
            "threshold_value": float(heat_limit),
            "message_en": (
                f"HEATWAVE ALERT ({dist_en}): Peak {forecast_max_temp_c:.1f}°C exceeds {heat_limit:.0f}°C limit. "
                "Shift irrigation to dawn/dusk to save water and diesel. Press 1 to acknowledge or 2 to request emergency support."
            ),
            "message_ur": (
                f"شدید گرمی کا الرٹ ({dist_ur}): درجہ حرارت {forecast_max_temp_c:.1f}°C تک پہنچنے کا امکان ہے "
                f"(حد {heat_limit:.0f}°C)۔ پانی صبح یا شام کو لگائیں۔ تصدیق کے لیے 1 دبائیں یا مدد کے لیے 2 دبائیں۔"
            ),
            "message_pa": (
                f"سخت گرمی دا الرٹ ({dist_pa}): درجہ حرارت {forecast_max_temp_c:.1f}°C تک جا سکدا اے۔ "
                "پانی سویرے یا شام نوں لاؤ۔ منن لئی 1 دباؤ یا مدد لئی 2 دباؤ۔"
            ),
        }

    return None


def trigger_outbound_alert(
    *,
    owner_id: str,
    region_id: str,
    district_id: str,
    forecast_max_temp_c: float | None = None,
    forecast_rain_24h_mm: float | None = None,
    channel: str = "simulated_voice_call",
    db_path: str | Path | None = None,
) -> dict | None:
    """Create a persisted outbound alert if threshold is crossed (dry/simulated safe)."""
    evaluated = evaluate_weather_alert(
        region_id=region_id,
        district_id=district_id,
        forecast_max_temp_c=forecast_max_temp_c,
        forecast_rain_24h_mm=forecast_rain_24h_mm,
    )
    if not evaluated:
        return None
    record = {
        "id": str(uuid.uuid4()),
        "owner_id": owner_id,
        "region_id": region_id,
        "district_id": district_id,
        "status": "pending",
        "channel": channel,
        "created_at": _utc_now(),
        "responded_at": None,
        **evaluated,
    }
    with connect_extensions(db_path) as conn:
        conn.execute(
            """
            INSERT INTO outbound_alerts(
                id, owner_id, region_id, district_id, alert_type, severity,
                metric_value, threshold_value, message_en, message_ur, message_pa,
                status, channel, created_at, responded_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                record["id"], record["owner_id"], record["region_id"], record["district_id"],
                record["alert_type"], record["severity"], record["metric_value"], record["threshold_value"],
                record["message_en"], record["message_ur"], record["message_pa"],
                record["status"], record["channel"], record["created_at"], record["responded_at"],
            ),
        )
    return record


def list_owner_alerts(owner_id: str, limit: int = 20, db_path: str | Path | None = None) -> list[dict]:
    with connect_extensions(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM outbound_alerts WHERE owner_id = ? ORDER BY created_at DESC LIMIT ?",
            (owner_id, int(limit)),
        ).fetchall()
        return [dict(r) for r in rows]


def respond_to_alert(
    *,
    alert_id: str,
    owner_id: str,
    action: str,  # "acknowledge" (key 1) or "escalate" (key 2)
    db_path: str | Path | None = None,
) -> dict | None:
    if action not in {"acknowledge", "escalate"}:
        raise ValueError("action must be 'acknowledge' or 'escalate'")
    new_status = "acknowledged" if action == "acknowledge" else "escalated"
    now = _utc_now()
    with connect_extensions(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM outbound_alerts WHERE id = ? AND owner_id = ?",
            (alert_id, owner_id),
        ).fetchone()
        if not row:
            return None
        conn.execute(
            "UPDATE outbound_alerts SET status = ?, responded_at = ? WHERE id = ? AND owner_id = ?",
            (new_status, now, alert_id, owner_id),
        )
        updated = dict(row)
        updated["status"] = new_status
        updated["responded_at"] = now
        return updated
