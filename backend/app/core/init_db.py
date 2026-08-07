"""Initialize a development database (tables only, no Alembic).

The Alembic migrations target PostgreSQL (native ``sa.Enum`` types), so the
local no-Docker dev fallback creates the schema straight from the models with
``Base.metadata.create_all`` — the same approach the test suite uses.

Usage::

    DATABASE_URL=sqlite+aiosqlite:///./aegisscan_dev.db python -m app.core.init_db
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from app import models  # noqa: F401 - register all tables on Base.metadata
from app.core.config import get_settings
from app.core.database import Base, get_engine


async def init() -> None:
    settings = get_settings()
    url = settings.database_url

    if "sqlite" in url and ":memory:" not in url:
        db_file = url.split("///", 1)[-1].split("?", 1)[0]
        if db_file:
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)

    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print(f"[init_db] schema created on {url}")


if __name__ == "__main__":
    asyncio.run(init())
