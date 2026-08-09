"""BYOK + free-tier model selection tests (catalog, key storage, quota)."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes import router
from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.models import ScanApiKey
from app.services.byok import decrypt_api_key

app.include_router(router)

_HEADERS = {"X-Session-Id": "byok-test-session"}


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        c._db_factory = factory
        yield c
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def _restore_settings_cache():
    """Clear the cached Settings after each test so env changes never leak
    into other test files (get_settings is process-cached)."""
    yield
    get_settings.cache_clear()


def _set(monkeypatch, **env: str) -> None:
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()


async def test_ai_model_catalog(client, monkeypatch):
    _set(monkeypatch, AI_GROQ_API_KEY="grok-free-key", AI_FREE_DAILY_QUOTA="3")
    resp = await client.get("/api/v1/ai/models", headers=_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    providers = {item["provider"] for item in data["free"]}
    assert "groq" in providers
    assert data["free_quota"] == {"used": 0, "limit": 3}
    byok_providers = {item["provider"] for item in data["byok"]}
    assert byok_providers >= {"openai", "anthropic", "openrouter", "groq"}


async def test_ai_model_catalog_without_keys(client, monkeypatch):
    _set(monkeypatch, AI_OPENAI_API_KEY="", AI_ANTHROPIC_API_KEY="", AI_OPENROUTER_API_KEY="")
    resp = await client.get("/api/v1/ai/models", headers=_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data["free"] == []
    assert data["byok"]  # BYOK catalog is always available


async def test_create_anonymous_scan_byok_stores_encrypted_key(client, monkeypatch):
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    payload = {
        "url": "https://byok.example.com",
        "profile": "quick",
        "anonymous_session_id": "byok-test-session",
        "provider": "openai",
        "model": "gpt-4o",
        "api_key": "sk-byok-secret-123",
    }
    resp = await client.post("/api/v1/scans/anonymous", json=payload)
    assert resp.status_code == 201
    scan = resp.json()
    assert scan["ai_key_source"] == "byok"
    assert scan["ai_provider_requested"] == "openai"
    assert scan["ai_model_requested"] == "gpt-4o"
    assert "api_key" not in scan

    async with client._db_factory() as session:
        row = (
            await session.execute(select(ScanApiKey).where(ScanApiKey.scan_id == scan["id"]))
        ).scalar_one()
        assert decrypt_api_key(row.api_key_encrypted) == "sk-byok-secret-123"


async def test_create_anonymous_scan_byok_invalid_model(client, monkeypatch):
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    payload = {
        "url": "https://byok.example.com",
        "profile": "quick",
        "anonymous_session_id": "byok-test-session",
        "provider": "openai",
        "model": "gpt-999",
        "api_key": "sk-byok-secret-123",
    }
    resp = await client.post("/api/v1/scans/anonymous", json=payload)
    assert resp.status_code == 422


async def test_free_quota_enforced_per_session(client, monkeypatch):
    _set(
        monkeypatch,
        SCAN_EXECUTION_MODE="queued",
        AI_GROQ_API_KEY="grok-free-key",
        AI_FREE_DAILY_QUOTA="1",
    )
    first = {
        "url": "https://quota.example.com",
        "profile": "quick",
        "anonymous_session_id": "byok-test-session",
        "provider": "groq",
    }
    resp = await client.post("/api/v1/scans/anonymous", json=first)
    assert resp.status_code == 201
    assert resp.json()["ai_key_source"] == "free"

    second = await client.post("/api/v1/scans/anonymous", json=first)
    assert second.status_code == 429

    other_session = await client.post(
        "/api/v1/scans/anonymous",
        json={**first, "anonymous_session_id": "different-session"},
    )
    assert other_session.status_code == 201


async def test_free_scan_without_provider_uses_default_chain(client, monkeypatch):
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    payload = {
        "url": "https://auto.example.com",
        "profile": "quick",
        "anonymous_session_id": "byok-test-session",
    }
    resp = await client.post("/api/v1/scans/anonymous", json=payload)
    assert resp.status_code == 201
    scan = resp.json()
    assert scan["ai_key_source"] is None
    assert scan["ai_provider_requested"] is None


async def _register_and_token(client) -> tuple[str, int]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": "byok-user@example.com", "password": "secure-pass-123"},
    )
    assert resp.status_code == 201
    body = resp.json()
    return body["access_token"], body["user"]["id"]


async def test_my_api_keys_save_list_delete(client, monkeypatch):
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    token, _ = await _register_and_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    resp = await client.get("/api/v1/ai/my-keys", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []

    resp = await client.put(
        "/api/v1/ai/my-keys",
        json={"provider": "openai", "api_key": "sk-saved-123"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json() == [{"provider": "openai"}]

    resp = await client.get("/api/v1/ai/my-keys", headers=headers)
    assert resp.json() == [{"provider": "openai"}]

    catalog = await client.get("/api/v1/ai/models", headers=headers)
    assert catalog.status_code == 200
    assert "openai" in catalog.json()["my_keys"]

    resp = await client.delete("/api/v1/ai/my-keys/openai", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []


async def test_my_api_keys_rejects_unknown_provider(client, monkeypatch):
    _set(monkeypatch)
    token, _ = await _register_and_token(client)
    resp = await client.put(
        "/api/v1/ai/my-keys",
        json={"provider": "not-a-provider", "api_key": "x"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


async def test_anonymous_scan_uses_saved_key_when_logged_in(client, monkeypatch):
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    token, _ = await _register_and_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    await client.put(
        "/api/v1/ai/my-keys",
        json={"provider": "openai", "api_key": "sk-saved-456"},
        headers=headers,
    )

    payload = {
        "url": "https://saved-key.example.com",
        "profile": "quick",
        "anonymous_session_id": "saved-key-session",
        "provider": "openai",
        "model": "gpt-4o",
    }
    resp = await client.post("/api/v1/scans/anonymous", json=payload, headers=headers)
    assert resp.status_code == 201
    scan = resp.json()
    assert scan["ai_key_source"] == "byok"
    assert scan["ai_provider_requested"] == "openai"
    assert scan["ai_model_requested"] == "gpt-4o"

    async with client._db_factory() as session:
        row = (
            await session.execute(select(ScanApiKey).where(ScanApiKey.scan_id == scan["id"]))
        ).scalar_one()
        assert decrypt_api_key(row.api_key_encrypted) == "sk-saved-456"


async def test_create_scan_cannot_use_another_users_saved_key(client, monkeypatch):
    """Spoofing payload.user_id must not grant access to that user's key."""
    _set(monkeypatch, SCAN_EXECUTION_MODE="queued")
    token, user_id = await _register_and_token(client)
    headers = {"Authorization": f"Bearer {token}"}

    await client.put(
        "/api/v1/ai/my-keys",
        json={"provider": "openai", "api_key": "sk-saved-789"},
        headers=headers,
    )

    target_resp = await client.post(
        "/api/v1/targets",
        json={
            "project_id": 1,
            "url": "https://spoof.example.com/",
            "authorization_confirmed": True,
        },
    )
    assert target_resp.status_code == 201
    target_id = target_resp.json()["id"]

    # No Authorization header, but payload claims user_id == the key owner.
    payload = {
        "target_id": target_id,
        "profile": "quick",
        "user_id": user_id,
        "provider": "openai",
        "model": "gpt-4o",
    }
    resp = await client.post("/api/v1/scans", json=payload)
    assert resp.status_code == 422
