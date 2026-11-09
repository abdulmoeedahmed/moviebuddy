"""Create an administrator account, or promote an existing user to admin.

Usage (from the backend folder):
    python -m app.scripts.create_admin --email admin@example.com --name "MovieBuddy Admin"
    python -m app.scripts.create_admin --email admin@example.com --show   # visible typing
    python -m app.scripts.create_admin --email admin@example.com --neon   # the Neon cloud database

--neon reads DATABASE_URL_UNPOOLED from the project's .env.local (written by
`neon deploy`), so the connection string never has to be typed or displayed.

The password is asked for BEFORE any database connection is opened, so a prompt
left waiting never holds a transaction (and never blocks schema changes).
"""

import argparse
import getpass
import os
import sys
from pathlib import Path

ENV_LOCAL = Path(__file__).resolve().parents[3] / ".env.local"


def _neon_url() -> str:
    """DATABASE_URL_UNPOOLED from .env.local (direct connection: right for admin writes)."""
    if not ENV_LOCAL.is_file():
        sys.exit(f"{ENV_LOCAL} not found - run `neon deploy` in the project folder first.")
    for line in ENV_LOCAL.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == "DATABASE_URL_UNPOOLED":
            return value.strip().strip('"').strip("'")
    sys.exit("DATABASE_URL_UNPOOLED is missing from .env.local - run `neon deploy` again.")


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
    parser.add_argument("--neon", action="store_true", help="Use the Neon database from .env.local")
    args = parser.parse_args()

    if args.neon:
        os.environ["DATABASE_URL"] = _neon_url()
        print("Using the Neon cloud database.")

    # Imported here so DATABASE_URL is set before the engine is created.
    from pydantic import ValidationError

    from app.db.session import SessionLocal
    from app.schemas.user import UserRegister
    from app.services import auth_service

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
