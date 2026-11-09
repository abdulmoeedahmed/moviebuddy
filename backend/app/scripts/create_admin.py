"""Create an administrator account, or promote an existing user to admin.

Usage (from the backend folder):
    python -m app.scripts.create_admin --email admin@example.com --name "MovieBuddy Admin"
    python -m app.scripts.create_admin --email admin@example.com --show   # visible typing

The password is asked for BEFORE any database connection is opened, so a prompt
left waiting never holds a transaction (and never blocks schema changes).
"""

import argparse
import getpass
import sys

from pydantic import ValidationError

from app.db.session import SessionLocal
from app.schemas.user import UserRegister
from app.services import auth_service


def _ask(prompt: str, show: bool) -> str:
    value = input(prompt) if show else getpass.getpass(prompt)
    # Windows PowerShell prefixes piped text with a byte-order mark; never store it.
    return value.lstrip("﻿").rstrip("\r\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or promote a MovieBuddy admin.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", default="MovieBuddy Admin")
    parser.add_argument(
        "--show",
        action="store_true",
        help="Show the password while typing (for terminals where hidden input doesn't work)",
    )
    args = parser.parse_args()

    # 1. Collect and validate input with no database connection open.
    password = _ask("Password for this admin: ", args.show)
    try:
        data = UserRegister(full_name=args.name, email=args.email, password=password)
    except ValidationError as e:
        for err in e.errors():
            print(f"Invalid {err['loc'][0]}: {err['msg']}")
        return 1

    # 2. Short database transaction.
    with SessionLocal() as db:
        existing = auth_service.get_user_by_email(db, data.email)
        if existing:
            existing.role = "admin"
            existing.is_active = True
            existing.password_hash = auth_service.hash_password(password)
            db.commit()
            print(f"Updated {existing.email}: role=admin, password reset.")
            return 0
        user = auth_service.register_user(db, data, role="admin")
        print(f"Created admin {user.email} (id {user.id}).")
        return 0


if __name__ == "__main__":
    sys.exit(main())
