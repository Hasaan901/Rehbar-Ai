"""Scheduled background worker for outbound Flood & Heatwave voice alerts.

Usage:
    python scripts/alert_worker.py --dry-run
    python scripts/alert_worker.py --region pk_punjab --simulate-temp 44.5
    python scripts/alert_worker.py --region ae_uae --simulate-rain 40
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config
from services.alert_engine import evaluate_weather_alert, trigger_outbound_alert
from services.regions import get_region_pack
from storage.extension_tables import connect_extensions


def run_worker(
    *,
    db_path: Path,
    region_id: str,
    dry_run: bool,
    simulate_temp: float | None,
    simulate_rain: float | None,
) -> int:
    pack = get_region_pack(region_id)
    with connect_extensions(db_path) as conn:
        rows = conn.execute(
            "SELECT DISTINCT owner_id, district_id FROM farm_profiles WHERE owner_id IS NOT NULL"
        ).fetchall() if conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='farm_profiles'"
        ).fetchone() else []

    targets = [(str(r["owner_id"]), str(r["district_id"])) for r in rows]
    if not targets:
        default_district = pack.district_options()[0]
        targets = [("demo_farmer", default_district)]

    triggered = 0
    for owner_id, district_id in targets:
        target_district = district_id if district_id in pack.districts else pack.district_options()[0]
        evaluated = evaluate_weather_alert(
            region_id=pack.id,
            district_id=target_district,
            forecast_max_temp_c=simulate_temp,
            forecast_rain_24h_mm=simulate_rain,
        )
        if not evaluated:
            continue
        triggered += 1
        if dry_run:
            print(f"[DRY-RUN] Would call owner={owner_id[:8]}*** district={target_district} type={evaluated['alert_type']}")
            print(f"          EN: {evaluated['message_en']}")
        else:
            record = trigger_outbound_alert(
                owner_id=owner_id,
                region_id=pack.id,
                district_id=target_district,
                forecast_max_temp_c=simulate_temp,
                forecast_rain_24h_mm=simulate_rain,
                channel="worker_simulated_voice_call",
                db_path=db_path,
            )
            if record:
                print(f"[CREATED] alert_id={record['id']} district={target_district} severity={record['severity']}")
    print(f"Alert worker finished. Region={pack.id} Scanned={len(targets)} Triggered={triggered} DryRun={dry_run}")
    return triggered


def main() -> None:
    parser = argparse.ArgumentParser(description="Rehbar / Kisan AI Outbound Weather Alert Worker")
    parser.add_argument("--db", type=Path, default=config.DATABASE_PATH, help="Path to SQLite database")
    parser.add_argument("--region", type=str, default="pk_punjab", help="Regional pack id (pk_punjab or ae_uae)")
    parser.add_argument("--dry-run", action="store_true", help="Evaluate thresholds without writing alerts")
    parser.add_argument("--simulate-temp", type=float, default=None, help="Override peak temp (°C) for testing/demo")
    parser.add_argument("--simulate-rain", type=float, default=None, help="Override 24h rain (mm) for testing/demo")
    args = parser.parse_args()
    run_worker(
        db_path=args.db,
        region_id=args.region,
        dry_run=args.dry_run,
        simulate_temp=args.simulate_temp,
        simulate_rain=args.simulate_rain,
    )


if __name__ == "__main__":
    main()
