"""Initialize a development database (tables only, no Alembic).

The Alembic migrations target PostgreSQL (native ``sa.Enum`` types), so the
local no-Docker dev fallback creates the schema straight from the models with
``Base.metadata.create_all`` �?" the same approach the test suite uses.

``create_all`` only creates missing tables, so for an existing SQLite dev file
we additionally add any *nullable* columns that newer models define but the
file lacks (``ALTER TABLE ... ADD COLUMN``). This keeps the local dev database
forward-compatible when new columns are introduced, without destroying data.

Usage::

    DATABASE_URL=sqlite+aiosqlite:///./aegisscan_dev.db python -m app.core.init_db
"""

from __future__ import annotations

import asyncio
from pathlib import Path

from sqlalchemy import inspect, text

from app import models  # noqa: F401 - register all tables on Base.metadata
from app.core.config import get_settings
from app.core.database import Base, get_engine


def _add_missing_columns(sync_conn, metadata, dialect) -> list[str]:
    """Add nullable columns missing from existing tables (SQLite dev only)."""
    inspector = inspect(sync_conn)
    added: list[str] = []
    for table in metadata.sorted_tables:
        try:
            existing = {col["name"] for col in inspector.get_columns(table.name)}
        except Exception:
            continue
        for column in table.columns:
            if column.name in existing:
                continue
            if not column.nullable and column.server_default is None:
                continue
            col_type = column.type.compile(dialect=dialect)
            default_sql = ""
            if column.server_default is not None:
                arg = column.server_default.arg
                raw = getattr(arg, "text", None) or str(arg)
                is_literal = raw.replace(".", "").replace("-", "").isdigit() or raw.upper().startswith(
                    ("CURRENT_", "'")
                )
                if not is_literal:
                    raw = f"'{raw}'"
                default_sql = f" DEFAULT {raw}"
                if not column.nullable:
                    default_sql += " NOT NULL"
            sync_conn.execute(
                text(
                    f"ALTER TABLE {table.name} ADD COLUMN {column.name} {col_type}{default_sql}"
                )
            )
            added.append(f"{table.name}.{column.name}")
    return added


async def init() -> None:
    settings = get_settings()
    url = settings.database_url

    if "sqlite" in url and ":memory:" not in url:
        db_file = url.split("///", 1)[-1].split("?", 1)[0]
        if db_file:
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)

    async with get_engine().begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if "sqlite" in url:
            added = await conn.run_sync(
                lambda sync_conn: _add_missing_columns(
                    sync_conn, Base.metadata, get_engine().dialect
                )
            )
            if added:
                print(f"[init_db] added missing columns: {', '.join(added)}")

    print(f"[init_db] schema created on {url}")


if __name__ == "__main__":
    asyncio.run(init())
