"""Create or promote a SUPER_ADMIN account (FR-028).

Usage::

    python -m app.create_admin --email admin@example.com --password "secret123" --name "Admin"
    python -m app.create_admin --email admin@example.com   # promote existing account

Uses the same DATABASE_URL / settings as the API. Any user passed with this
command is promoted to ``SUPER_ADMIN`` and reactivated.
"""

from __future__ import annotations

import argparse
import asyncio
import sys

from sqlalchemy import select

from app.core.database import get_session_factory
from app.models import User, UserRole
from app.services.security import hash_password


async def _run(email: str, password: str | None, name: str | None) -> int:
    factory = get_session_factory()
    async with factory() as session:
        user = (
            await session.execute(select(User).where(User.email == email.lower()))
        ).scalar_one_or_none()
        if user is None:
            if not password or len(password) < 8:
                print(
                    "No account for that email; pass --password (min 8 chars) to create one.",
                    file=sys.stderr,
                )
                return 1
            user = User(
                email=email.lower(),
                password_hash=hash_password(password),
                name=name,
                role=UserRole.SUPER_ADMIN,
                status="active",
            )
            session.add(user)
            await session.commit()
            print(f"created SUPER_ADMIN account {user.email}")
            return 0
        user.role = UserRole.SUPER_ADMIN
        user.status = "active"
        if password:
            user.password_hash = hash_password(password)
        if name:
            user.name = name
        await session.commit()
        print(f"promoted existing account {user.email} to SUPER_ADMIN")
        return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create or promote an AegisScan SUPER_ADMIN account."
    )
    parser.add_argument("--email", required=True)
    parser.add_argument("--password")
    parser.add_argument("--name")
    args = parser.parse_args(argv)
    return asyncio.run(_run(args.email, args.password, args.name))


if __name__ == "__main__":
    raise SystemExit(main())
