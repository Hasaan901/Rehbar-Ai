"""Administrator CLI for managing Kisan AI user accounts and legacy quarantined farms."""
from __future__ import annotations

import argparse
import getpass
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from services.auth import (
    AuthError,
    claim_legacy_profiles,
    create_user,
    list_legacy_unowned_profiles,
    list_users,
    reset_user_password,
    set_user_active,
)
from services.rbac import assign_user_role, get_effective_role, get_user_role_assignment
from storage.database import initialize_database
from storage.nextgen_tables import NEXTGEN_ROLES


def main() -> int:
    parser = argparse.ArgumentParser(description="Manage Kisan AI user accounts and legacy farm ownership.")
    parser.add_argument("--db", default=str(config.DATABASE_PATH), help="Path to SQLite database.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_create = sub.add_parser("create-user", help="Provision a new user account.")
    p_create.add_argument("username")
    p_create.add_argument("--display-name", required=True)
    p_create.add_argument("--role", choices=("farmer", "admin"), default="farmer")

    sub.add_parser("list-users", help="List provisioned accounts (never displays password hashes).")

    p_role = sub.add_parser("assign-role", help="Verify and set an existing active account's workspace role.")
    p_role.add_argument("username")
    p_role.add_argument("role", choices=NEXTGEN_ROLES)
    p_role.add_argument("--district", choices=tuple(config.PILOT_DISTRICTS))

    p_disable = sub.add_parser("disable-user", help="Disable a user and revoke active sessions.")
    p_disable.add_argument("username")

    p_enable = sub.add_parser("enable-user", help="Re-enable a disabled user account.")
    p_enable.add_argument("username")

    p_reset = sub.add_parser("reset-password", help="Reset a user password and revoke active sessions.")
    p_reset.add_argument("username")

    sub.add_parser("list-legacy-farms", help="List quarantined legacy farms with owner_id IS NULL.")

    p_claim = sub.add_parser("claim-legacy-farms", help="Assign quarantined legacy farms to an active user.")
    p_claim.add_argument("username")
    p_claim.add_argument("--profile-id", action="append", default=None, help="Specific legacy profile UUID(s) to assign.")

    args = parser.parse_args()
    initialize_database(args.db)

    try:
        if args.command == "create-user":
            pw = getpass.getpass("Password (min 8 chars): ")
            confirm = getpass.getpass("Confirm password: ")
            if pw != confirm:
                print("Error: passwords do not match.", file=sys.stderr)
                return 1
            user = create_user(args.username, pw, args.display_name, role=args.role, path=args.db)
            print(f"Created user '{user.username}' (id={user.id}, role={user.role}).")
            return 0
        if args.command == "list-users":
            users = list_users(path=args.db)
            if not users:
                print("No users provisioned.")
                return 0
            for u in users:
                assignment = get_user_role_assignment(u.id, db_path=args.db) or {}
                effective = get_effective_role(u, db_path=args.db)
                print(f"{u.username}\trole={u.role}\tworkspace={effective}\t"
                      f"stored_assignment={assignment.get('role', '-')}\t"
                      f"assignment_source={assignment.get('assigned_by') or '-'}\t"
                      f"active={u.is_active}\tid={u.id}\tname={u.display_name}")
            return 0
        if args.command == "assign-role":
            user = next(
                (u for u in list_users(path=args.db) if u.username.casefold() == args.username.strip().casefold()),
                None,
            )
            if user is None:
                raise AuthError("User not found.")
            if user.role == "admin":
                raise AuthError("Base administrators retain officer access. Disable the account to remove access.")
            assign_user_role(
                user_id=user.id, role=args.role, assigned_district=args.district, db_path=args.db,
            )
            print(f"Workspace role for '{user.username}' set to {args.role}.")
            return 0
        if args.command == "disable-user":
            ok = set_user_active(args.username, False, path=args.db)
            print("User disabled and sessions revoked." if ok else "User not found.")
            return 0 if ok else 1
        if args.command == "enable-user":
            ok = set_user_active(args.username, True, path=args.db)
            print("User enabled." if ok else "User not found.")
            return 0 if ok else 1
        if args.command == "reset-password":
            pw = getpass.getpass("New password (min 8 chars): ")
            confirm = getpass.getpass("Confirm new password: ")
            if pw != confirm:
                print("Error: passwords do not match.", file=sys.stderr)
                return 1
            ok = reset_user_password(args.username, pw, path=args.db)
            print("Password reset and sessions revoked." if ok else "User not found.")
            return 0 if ok else 1
        if args.command == "list-legacy-farms":
            rows = list_legacy_unowned_profiles(path=args.db)
            if not rows:
                print("No quarantined legacy farms.")
                return 0
            for pid, name, district in rows:
                print(f"{pid}\t{district}\t{name}")
            return 0
        if args.command == "claim-legacy-farms":
            count = claim_legacy_profiles(args.username, args.profile_id, path=args.db)
            print(f"Assigned {count} legacy farm profile(s) to '{args.username}'.")
            return 0
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
