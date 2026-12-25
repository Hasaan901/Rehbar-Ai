"""Role-Based Access Control (RBAC) helpers layered over existing users table.

Maps existing base roles ('farmer', 'admin') and additive user_role_assignments
('farmer', 'government_officer', 'extension_worker') without breaking schema v3.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from services.auth import AuthUser, is_demo_user
from storage.nextgen_tables import NEXTGEN_ROLES, connect_nextgen

STAFF_ASSIGNMENT_SOURCE = "local_admin"

ROLE_LABELS = {
    "farmer": {"en": "Farmer", "ur": "کسان", "pa": "کسان"},
    "government_officer": {"en": "Government Officer", "ur": "سرکاری آفیسر", "pa": "سرکاری افسر"},
    "extension_worker": {"en": "Agricultural Extension Worker", "ur": "زرعی توسیعی کارکن", "pa": "زرعی توسیعی کارکن"},
}

ROLE_PERMISSIONS = {
    "farmer": frozenset({
        "view_own_farm",
        "edit_own_farm",
        "view_own_reports",
        "submit_support_request",
        "submit_crisis_ticket",
        "use_ai_assistant",
        "view_schemes",
    }),
    "extension_worker": frozenset({
        "view_assigned_farmers",
        "view_support_requests",
        "record_field_visits",
        "report_pest_outbreak",
        "message_assigned_farmers",
        "generate_visit_reports",
        "view_regional_maps",
    }),
    "government_officer": frozenset({
        "view_regional_aggregates",
        "view_regional_maps",
        "view_anonymized_tickets",
        "approve_relief_dispatch",
        "manage_extension_assignments",
        "view_pest_reports",
        "export_regional_reports",
        "broadcast_early_warning",
    }),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def get_effective_role(
    user: AuthUser | None,
    *,
    db_path: str | Path | None = None,
) -> str:
    """Return the user's authoritative Next-Gen role from SQLite."""
    if user is None or not user.is_active or is_demo_user(user):
        return "farmer"
    if user.role == "admin":
        return "government_officer"
    with connect_nextgen(db_path) as conn:
        row = conn.execute(
            "SELECT role FROM user_role_assignments WHERE user_id = ? AND assigned_by = ?",
            (user.id, STAFF_ASSIGNMENT_SOURCE),
        ).fetchone()
    if row and row["role"] in NEXTGEN_ROLES:
        return str(row["role"])
    return "farmer"


def get_user_role_assignment(user_id: str, *, db_path: str | Path | None = None) -> dict | None:
    with connect_nextgen(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM user_role_assignments WHERE user_id = ?",
            (user_id,),
        ).fetchone()
    return dict(row) if row else None


def assign_user_role(
    *,
    user_id: str,
    role: str,
    assigned_district: str | None = None,
    assigned_tehsil: str | None = None,
    assigned_by: str = STAFF_ASSIGNMENT_SOURCE,
    db_path: str | Path | None = None,
) -> str:
    """Set an assignment from a trusted local operator workflow."""
    if assigned_by != STAFF_ASSIGNMENT_SOURCE:
        raise ValueError("Role assignments must use the local administrator workflow.")
    if role not in NEXTGEN_ROLES:
        raise ValueError(f"Unsupported role: {role}")
    now = _utc_now()
    with connect_nextgen(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        user = conn.execute(
            "SELECT id, username, display_name, role, is_active FROM users WHERE id = ?", (user_id,)
        ).fetchone()
        if not user or not user["is_active"] or is_demo_user(AuthUser(**dict(user))):
            raise ValueError("Choose an active, non-demo account.")
        conn.execute(
            """
            INSERT INTO user_role_assignments(user_id, role, assigned_district, assigned_tehsil, assigned_by, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                role = excluded.role,
                assigned_district = excluded.assigned_district,
                assigned_tehsil = excluded.assigned_tehsil,
                assigned_by = excluded.assigned_by,
                updated_at = excluded.updated_at
            """,
            (user_id, role, assigned_district, assigned_tehsil, assigned_by, now),
        )
    return role


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def localized_role_label(role: str, lang_code: str = "en") -> str:
    return ROLE_LABELS.get(role, ROLE_LABELS["farmer"]).get(lang_code, ROLE_LABELS["farmer"]["en"])


def list_users_by_role(role: str, *, db_path: str | Path | None = None) -> list[dict]:
    """Return user summaries for a given Next-Gen role (used for officer assignment dropdowns)."""
    with connect_nextgen(db_path) as conn:
        rows = conn.execute(
            """
            SELECT u.id, u.username, u.display_name, a.role, a.assigned_district, a.assigned_tehsil
            FROM user_role_assignments a
            JOIN users u ON u.id = a.user_id
            WHERE a.role = ? AND a.assigned_by = ? AND u.is_active = 1
              AND (u.role != 'admin' OR a.role = 'government_officer')
            ORDER BY u.display_name COLLATE NOCASE
            """,
            (role, STAFF_ASSIGNMENT_SOURCE),
        ).fetchall()
    return [
        dict(row) for row in rows
        if not is_demo_user(AuthUser(row["id"], row["username"], row["display_name"]))
    ]
