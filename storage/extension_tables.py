"""Additive SQLite tables for agentic upgrades (keeps SCHEMA_VERSION = 3).

All tables are created idempotently with CREATE TABLE IF NOT EXISTS so existing
databases and M01-M11 schema v3 tests remain 100% compatible.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

import config


@contextmanager
def connect_extensions(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    target = Path(db_path or config.DATABASE_PATH).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        ensure_extension_tables(conn)
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_extension_tables(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS farm_tenure (
            farm_id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            tenure_type TEXT NOT NULL DEFAULT 'owner' CHECK(tenure_type IN ('owner','lease','batai_50_50')),
            lease_rent REAL NOT NULL DEFAULT 0.0 CHECK(lease_rent >= 0),
            tenant_cost_share_pct REAL NOT NULL DEFAULT 50.0 CHECK(tenant_cost_share_pct BETWEEN 0 AND 100),
            opt_in_govt_bridge INTEGER NOT NULL DEFAULT 0 CHECK(opt_in_govt_bridge IN (0, 1)),
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS outbound_alerts (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            region_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL CHECK(severity IN ('red','amber','info')),
            metric_value REAL,
            threshold_value REAL,
            message_en TEXT NOT NULL,
            message_ur TEXT NOT NULL,
            message_pa TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','acknowledged','escalated')),
            channel TEXT NOT NULL DEFAULT 'simulated_voice_call',
            created_at TEXT NOT NULL,
            responded_at TEXT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS crisis_tickets (
            id TEXT PRIMARY KEY,
            reporter_owner_id TEXT NOT NULL,
            region_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            markaz_bucket TEXT NOT NULL,
            crisis_type TEXT NOT NULL,
            summary_scrubbed TEXT NOT NULL,
            weather_plausibility TEXT NOT NULL,
            severity TEXT NOT NULL CHECK(severity IN ('high','medium','low')),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','approved_relief','resolved')),
            officer_note TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS demand_signals (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            region_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            crop_id TEXT NOT NULL,
            urea_bags_needed REAL NOT NULL DEFAULT 0 CHECK(urea_bags_needed >= 0),
            dap_bags_needed REAL NOT NULL DEFAULT 0 CHECK(dap_bags_needed >= 0),
            legume_interest INTEGER NOT NULL DEFAULT 0 CHECK(legume_interest IN (0, 1)),
            stress_flag TEXT NOT NULL DEFAULT 'none',
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS relief_dispatches (
            id TEXT PRIMARY KEY,
            ticket_id TEXT NULL,
            region_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            relief_type TEXT NOT NULL,
            message_en TEXT NOT NULL,
            message_ur TEXT NOT NULL,
            message_pa TEXT NOT NULL,
            approved_by TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_outbound_alerts_owner ON outbound_alerts(owner_id, created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_crisis_tickets_region ON crisis_tickets(region_id, district_id, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_demand_signals_region ON demand_signals(region_id, district_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_relief_dispatches_district ON relief_dispatches(region_id, district_id)")


def set_farm_tenure(
    *,
    farm_id: str,
    owner_id: str,
    tenure_type: str,
    lease_rent: float = 0.0,
    tenant_cost_share_pct: float = 50.0,
    opt_in_govt_bridge: bool = False,
    updated_at: str,
    db_path: str | Path | None = None,
) -> None:
    with connect_extensions(db_path) as conn:
        conn.execute(
            """
            INSERT INTO farm_tenure(farm_id, owner_id, tenure_type, lease_rent, tenant_cost_share_pct, opt_in_govt_bridge, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(farm_id) DO UPDATE SET
                tenure_type = excluded.tenure_type,
                lease_rent = excluded.lease_rent,
                tenant_cost_share_pct = excluded.tenant_cost_share_pct,
                opt_in_govt_bridge = excluded.opt_in_govt_bridge,
                updated_at = excluded.updated_at
            WHERE farm_tenure.owner_id = excluded.owner_id
            """,
            (farm_id, owner_id, tenure_type, float(lease_rent), float(tenant_cost_share_pct), int(bool(opt_in_govt_bridge)), updated_at),
        )


def get_farm_tenure(farm_id: str, owner_id: str, db_path: str | Path | None = None) -> dict | None:
    with connect_extensions(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM farm_tenure WHERE farm_id = ? AND owner_id = ?",
            (farm_id, owner_id),
        ).fetchone()
        return dict(row) if row else None
