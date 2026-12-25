"""Additive SQLite schema for Rehbar AI Next-Gen features (keeps SCHEMA_VERSION = 3).

All tables are created idempotently with CREATE TABLE IF NOT EXISTS so existing
databases and M01-M11 schema v3 invariants remain 100% compatible.
"""
from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Iterator

import config

NEXTGEN_ROLES = ("farmer", "government_officer", "extension_worker")


@contextmanager
def connect_nextgen(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    target = Path(db_path or config.DATABASE_PATH).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=10)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        ensure_nextgen_tables(conn)
        yield conn
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_nextgen_tables(conn: sqlite3.Connection) -> None:
    # 1. Extended Role-Based Access Control (maps user_id -> farmer / government_officer / extension_worker)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_role_assignments (
            user_id TEXT PRIMARY KEY,
            role TEXT NOT NULL DEFAULT 'farmer' CHECK(role IN ('farmer','government_officer','extension_worker')),
            assigned_district TEXT NULL,
            assigned_tehsil TEXT NULL,
            assigned_by TEXT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 2. Comprehensive Farmer Onboarding Profile (all 9 sections + draft/resume/consent)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS farmer_onboarding_profiles (
            owner_id TEXT PRIMARY KEY,
            onboarding_status TEXT NOT NULL DEFAULT 'not_started'
                CHECK(onboarding_status IN ('not_started','in_progress','completed')),
            onboarding_mode TEXT NOT NULL DEFAULT 'manual'
                CHECK(onboarding_mode IN ('conversational','manual')),
            current_step INTEGER NOT NULL DEFAULT 0,
            consent_granted INTEGER NOT NULL DEFAULT 0 CHECK(consent_granted IN (0, 1)),
            consent_timestamp TEXT NULL,
            gps_consent INTEGER NOT NULL DEFAULT 0 CHECK(gps_consent IN (0, 1)),
            -- Personal information
            full_name TEXT NULL,
            contact_info TEXT NULL,
            preferred_language TEXT NOT NULL DEFAULT 'en',
            experience_years TEXT NULL,
            -- Location
            district_id TEXT NULL,
            tehsil TEXT NULL,
            village TEXT NULL,
            latitude REAL NULL,
            longitude REAL NULL,
            -- Land summary
            total_land_acres REAL NULL,
            land_ownership TEXT NULL,
            -- Soil (unknown values explicitly allowed)
            soil_type TEXT NULL,
            soil_ph REAL NULL,
            soil_fertility TEXT NULL,
            soil_drainage TEXT NULL,
            soil_test_results TEXT NULL,
            -- Water & irrigation
            water_source TEXT NULL,
            water_availability TEXT NULL,
            irrigation_method TEXT NULL,
            irrigation_frequency TEXT NULL,
            water_problems TEXT NULL,
            -- Crops
            current_crops_json TEXT NOT NULL DEFAULT '[]',
            previous_crops_json TEXT NOT NULL DEFAULT '[]',
            planned_crops_json TEXT NOT NULL DEFAULT '[]',
            sowing_date TEXT NULL,
            expected_harvest_date TEXT NULL,
            crop_stage TEXT NULL,
            -- Available resources
            resources_json TEXT NOT NULL DEFAULT '{}',
            -- Financial information
            farming_budget_pkr INTEGER NULL,
            input_costs_json TEXT NOT NULL DEFAULT '{}',
            financial_limitations TEXT NULL,
            financial_support_needs TEXT NULL,
            -- Challenges & goals
            challenges_json TEXT NOT NULL DEFAULT '[]',
            goals_priorities TEXT NULL,
            -- Sync reference
            linked_farm_profile_id TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 3. Individual Farm Fields
    conn.execute("""
        CREATE TABLE IF NOT EXISTS farm_fields (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            field_name TEXT NOT NULL,
            acreage REAL NOT NULL CHECK(acreage > 0),
            ownership_type TEXT NOT NULL DEFAULT 'owner',
            boundary_note TEXT NULL,
            soil_type TEXT NULL,
            soil_ph REAL NULL,
            irrigation_source TEXT NULL,
            current_crop TEXT NULL,
            previous_crop TEXT NULL,
            sowing_date TEXT NULL,
            expected_harvest_date TEXT NULL,
            crop_stage TEXT NULL,
            notes TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 4. Farmer Support Requests & Extension Worker Workflow
    conn.execute("""
        CREATE TABLE IF NOT EXISTS support_requests (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            tehsil TEXT NULL,
            category TEXT NOT NULL,
            subject TEXT NOT NULL,
            description TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'medium' CHECK(priority IN ('low','medium','high','urgent')),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','assigned','in_progress','resolved','closed')),
            assigned_worker_id TEXT NULL,
            assigned_worker_name TEXT NULL,
            resolution_note TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 5. Extension Worker Assignments
    conn.execute("""
        CREATE TABLE IF NOT EXISTS extension_assignments (
            id TEXT PRIMARY KEY,
            worker_user_id TEXT NOT NULL,
            worker_name TEXT NOT NULL,
            farmer_owner_id TEXT NOT NULL,
            district_id TEXT NOT NULL,
            tehsil TEXT NULL,
            status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active','paused','completed')),
            assigned_by TEXT NOT NULL,
            notes TEXT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    # 6. Extension Worker Field Visits
    conn.execute("""
        CREATE TABLE IF NOT EXISTS field_visits (
            id TEXT PRIMARY KEY,
            worker_user_id TEXT NOT NULL,
            worker_name TEXT NOT NULL,
            farmer_owner_id TEXT NULL,
            district_id TEXT NOT NULL,
            tehsil TEXT NULL,
            visit_date TEXT NOT NULL,
            crop_observed TEXT NULL,
            crop_stage TEXT NULL,
            observations TEXT NOT NULL,
            recommendations TEXT NOT NULL,
            follow_up_date TEXT NULL,
            follow_up_status TEXT NOT NULL DEFAULT 'pending' CHECK(follow_up_status IN ('pending','in_progress','completed','none')),
            created_at TEXT NOT NULL
        )
    """)

    # 7. Pest & Disease Reports (anonymized for regional maps)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pest_disease_reports (
            id TEXT PRIMARY KEY,
            reporter_user_id TEXT NOT NULL,
            reporter_role TEXT NOT NULL,
            district_id TEXT NOT NULL,
            tehsil TEXT NULL,
            crop_id TEXT NOT NULL,
            issue_type TEXT NOT NULL,
            symptom_summary TEXT NOT NULL,
            severity TEXT NOT NULL DEFAULT 'medium' CHECK(severity IN ('low','medium','high','critical')),
            status TEXT NOT NULL DEFAULT 'reported' CHECK(status IN ('reported','verified','contained','resolved')),
            report_date TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # 8. Farmer <-> Extension Worker Messages
    conn.execute("""
        CREATE TABLE IF NOT EXISTS support_messages (
            id TEXT PRIMARY KEY,
            support_request_id TEXT NULL,
            farmer_owner_id TEXT NOT NULL,
            sender_user_id TEXT NOT NULL,
            sender_role TEXT NOT NULL,
            sender_name TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # 9. Early Warnings & SMS-ready Notification Queue
    conn.execute("""
        CREATE TABLE IF NOT EXISTS early_warning_notifications (
            id TEXT PRIMARY KEY,
            owner_id TEXT NULL,
            district_id TEXT NOT NULL,
            warning_type TEXT NOT NULL,
            severity TEXT NOT NULL CHECK(severity IN ('info','amber','red')),
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            source_label TEXT NOT NULL,
            limitations TEXT NOT NULL,
            sms_ready_payload TEXT NULL,
            sms_status TEXT NOT NULL DEFAULT 'not_configured_local_only',
            is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0, 1)),
            issued_date TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # 10. Government Scheme Bookmarks / Interest (never falsely claims official submission)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS scheme_bookmarks (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            scheme_id TEXT NOT NULL,
            local_status TEXT NOT NULL DEFAULT 'saved_for_review'
                CHECK(local_status IN ('saved_for_review','preparing_documents','external_application_planned')),
            notes TEXT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE(owner_id, scheme_id)
        )
    """)

    # 11. Assistant Profile Update Audit Log (only written after explicit confirmation)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS profile_update_audit (
            id TEXT PRIMARY KEY,
            owner_id TEXT NOT NULL,
            source TEXT NOT NULL,
            changed_fields_json TEXT NOT NULL,
            confirmed_by_user INTEGER NOT NULL DEFAULT 1 CHECK(confirmed_by_user IN (0, 1)),
            created_at TEXT NOT NULL
        )
    """)

    # Indexes
    conn.execute("CREATE INDEX IF NOT EXISTS idx_farm_fields_owner ON farm_fields(owner_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_support_requests_owner ON support_requests(owner_id, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_support_requests_district ON support_requests(district_id, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ext_assignments_worker ON extension_assignments(worker_user_id, status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ext_assignments_farmer ON extension_assignments(farmer_owner_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_field_visits_worker ON field_visits(worker_user_id, visit_date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_pest_reports_district ON pest_disease_reports(district_id, report_date)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_support_messages_farmer ON support_messages(farmer_owner_id, created_at)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_early_warnings_district ON early_warning_notifications(district_id, issued_date)")
