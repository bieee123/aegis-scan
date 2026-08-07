"""Shared pytest fixtures.

DB tests use an in-memory SQLite (aiosqlite) engine so they run without Docker.
SQLAlchemy maps the model enums to VARCHAR+CHECK automatically on SQLite.
"""

from __future__ import annotations

import os

import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base

# Integration tests spin up local HTTP servers on 127.0.0.1; disable the SSRF
# guard for the test process and refresh the cached settings.
os.environ["SCAN_ALLOW_PRIVATE"] = "true"

# Use a JWT secret long enough to silence PyJWT's InsecureKeyLengthWarning and
# reflect production config.
os.environ["JWT_SECRET"] = "test-only-secret-key-that-is-longer-than-32-bytes-xyz"


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()
