"""Tests for auth endpoints (Sprint 4): register, login, JWT, claim flow."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models import AiProviderUsage, Project, Scan, Target, User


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


async def _seed_anonymous_scan(factory, anon_session: str = "anon-token-123") -> int:
    async with factory() as session:
        project = Project(name="__anonymous__", user_id=None)
        session.add(project)
        await session.flush()
        target = Target(
            project_id=project.id,
            url="https://example.com/",
            hostname="example.com",
            authorization_confirmed=True,
        )
        session.add(target)
        await session.flush()
        scan = Scan(
            target_id=target.id,
            user_id=None,
            anonymous_session_id=anon_session,
            security_score=80,
        )
        session.add(scan)
        await session.commit()
        return scan.id


class TestRegister:
    async def test_register_creates_user_and_returns_token(self, client):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "new@example.com", "password": "secure-pass-123", "name": "Ada"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["token_type"] == "bearer"
        assert body["access_token"]
        assert body["user"]["email"] == "new@example.com"
        assert body["user"]["name"] == "Ada"
        assert body["user"]["role"] == "USER"

    async def test_register_rejects_duplicate_email(self, client):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "secure-pass-123"},
        )
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "dup@example.com", "password": "other-pass-456"},
        )
        assert response.status_code == 409

    async def test_register_rejects_short_password(self, client):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "short@example.com", "password": "short"},
        )
        assert response.status_code == 422

    async def test_register_rejects_invalid_email(self, client):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "not-an-email", "password": "secure-pass-123"},
        )
        assert response.status_code == 422

    async def test_password_stored_hashed_not_plaintext(self, client):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "hash@example.com", "password": "secure-pass-123"},
        )
        async with client._db_factory() as session:
            user = (
                await session.execute(select(User).where(User.email == "hash@example.com"))
            ).scalar_one()
            assert user.password_hash != "secure-pass-123"
            assert user.password_hash.startswith("pbkdf2_sha256$")


class TestLogin:
    async def test_login_returns_token_for_valid_credentials(self, client):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "login@example.com", "password": "secure-pass-123"},
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "login@example.com", "password": "secure-pass-123"},
        )
        assert response.status_code == 200
        assert response.json()["access_token"]

    async def test_login_rejects_wrong_password(self, client):
        await client.post(
            "/api/v1/auth/register",
            json={"email": "wrong@example.com", "password": "secure-pass-123"},
        )
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "wrong@example.com", "password": "wrong-pass-999"},
        )
        assert response.status_code == 401

    async def test_login_rejects_unknown_user(self, client):
        response = await client.post(
            "/api/v1/auth/login",
            json={"email": "ghost@example.com", "password": "whatever-123"},
        )
        assert response.status_code == 401


class TestMe:
    async def test_me_requires_token(self, client):
        response = await client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_me_returns_current_user(self, client):
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "me@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        response = await client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert response.json()["email"] == "me@example.com"

    async def test_me_rejects_garbage_token(self, client):
        response = await client.get(
            "/api/v1/auth/me", headers={"Authorization": "Bearer not.a.real.token"}
        )
        assert response.status_code == 401


class TestClaim:
    async def test_claim_requires_auth(self, client):
        response = await client.post(
            "/api/v1/auth/claim", json={"anonymous_session_id": "anon-token-123"}
        )
        assert response.status_code == 401

    async def test_claim_moves_anonymous_scans_to_user(self, client):
        scan_id = await _seed_anonymous_scan(client._db_factory, "claim-session-1")
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "claimer@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        user_id = reg.json()["user"]["id"]

        response = await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "claim-session-1"},
        )
        assert response.status_code == 200
        assert response.json()["claimed_scan_ids"] == [scan_id]
        assert response.json()["remaining_anonymous"] == 0

        async with client._db_factory() as session:
            scan = (await session.get(Scan, scan_id))
            assert scan.user_id == user_id
            assert scan.anonymous_session_id is None

    async def test_claimed_scan_accessible_by_new_user_not_by_session(self, client):
        scan_id = await _seed_anonymous_scan(client._db_factory, "claim-session-2")
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "owner2@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "claim-session-2"},
        )

        # Old anonymous session no longer grants access.
        denied = await client.get(
            f"/api/v1/scans/{scan_id}", headers={"X-Session-Id": "claim-session-2"}
        )
        assert denied.status_code == 403

        # The authenticated owner can read full details via JWT.
        allowed = await client.get(
            f"/api/v1/scans/{scan_id}", headers={"Authorization": f"Bearer {token}"}
        )
        assert allowed.status_code == 200

    async def test_claim_ignores_sessions_without_matching_scans(self, client):
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "nobody@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        response = await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "no-such-session"},
        )
        assert response.status_code == 200
        assert response.json()["claimed_scan_ids"] == []

    async def test_claim_moves_anonymous_ai_usage_to_user(self, client):
        async with client._db_factory() as session:
            session.add(
                AiProviderUsage(
                    provider="openai",
                    model="gpt-4o",
                    anonymous_session_id="claim-usage-1",
                    requests=10,
                    successes=10,
                    failures=0,
                    rate_limit_hits=0,
                    tokens_used=500,
                )
            )
            await session.commit()

        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "usage-claimer@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        user_id = reg.json()["user"]["id"]

        response = await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "claim-usage-1"},
        )
        assert response.status_code == 200

        async with client._db_factory() as session:
            rows = (
                await session.execute(select(AiProviderUsage))
            ).scalars().all()
        assert len(rows) == 1
        assert rows[0].user_id == user_id
        assert rows[0].anonymous_session_id is None
        assert rows[0].requests == 10

    async def test_claim_merges_ai_usage_into_existing_user_rows(self, client):
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "merge-claimer@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        user_id = reg.json()["user"]["id"]

        async with client._db_factory() as session:
            session.add(
                AiProviderUsage(
                    provider="openai",
                    model="gpt-4o",
                    user_id=user_id,
                    anonymous_session_id=None,
                    requests=5,
                    successes=5,
                    failures=0,
                    rate_limit_hits=0,
                    tokens_used=250,
                )
            )
            session.add(
                AiProviderUsage(
                    provider="openai",
                    model="gpt-4o",
                    user_id=None,
                    anonymous_session_id="claim-usage-2",
                    requests=7,
                    successes=6,
                    failures=1,
                    rate_limit_hits=0,
                    tokens_used=100,
                )
            )
            await session.commit()

        response = await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "claim-usage-2"},
        )
        assert response.status_code == 200

        async with client._db_factory() as session:
            rows = (
                await session.execute(
                    select(AiProviderUsage).where(AiProviderUsage.user_id == user_id)
                )
            ).scalars().all()
        assert len(rows) == 1
        assert rows[0].requests == 12
        assert rows[0].successes == 11
        assert rows[0].failures == 1
        assert rows[0].tokens_used == 350


class TestChatMessages:
    """Persisted chat history scoped per owner, moved on claim."""

    async def test_anonymous_chat_isolated_per_session(self, client):
        resp = await client.post(
            "/api/v1/chat/messages",
            headers={"X-Session-Id": "chat-anon-a"},
            json={"role": "user", "text": "https://example.com"},
        )
        assert resp.status_code == 201, resp.text
        msg = resp.json()
        assert msg["role"] == "user"
        assert msg["text"] == "https://example.com"

        resp = await client.post(
            "/api/v1/chat/messages",
            headers={"X-Session-Id": "chat-anon-a"},
            json={"role": "assistant", "text": "Scan #1 started", "status": "running"},
        )
        assert resp.status_code == 201

        # A different anonymous session sees nothing.
        other = await client.get(
            "/api/v1/chat/messages", headers={"X-Session-Id": "chat-anon-b"}
        )
        assert other.json() == []

        mine = await client.get(
            "/api/v1/chat/messages", headers={"X-Session-Id": "chat-anon-a"}
        )
        assert len(mine.json()) == 2
        assert mine.json()[0]["text"] == "https://example.com"

    async def test_claim_moves_chat_to_user(self, client):
        await client.post(
            "/api/v1/chat/messages",
            headers={"X-Session-Id": "chat-claim-session"},
            json={"role": "user", "text": "https://example.org"},
        )

        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "chat-owner@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        await client.post(
            "/api/v1/auth/claim",
            headers={"Authorization": f"Bearer {token}"},
            json={"anonymous_session_id": "chat-claim-session"},
        )

        # Anonymous session no longer owns the messages.
        anon = await client.get(
            "/api/v1/chat/messages", headers={"X-Session-Id": "chat-claim-session"}
        )
        assert anon.json() == []

        # The authenticated user now sees them.
        owned = await client.get(
            "/api/v1/chat/messages", headers={"Authorization": f"Bearer {token}"}
        )
        assert len(owned.json()) == 1
        assert owned.json()[0]["text"] == "https://example.org"


class TestPreferences:
    async def test_register_defaults_preferences(self, client):
        response = await client.post(
            "/api/v1/auth/register",
            json={"email": "pref@example.com", "password": "secure-pass-123"},
        )
        body = response.json()
        assert body["user"]["theme"] == "light"
        assert body["user"]["locale"] == "en"

    async def test_patch_me_updates_preferences(self, client):
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "pref-update@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        response = await client.patch(
            "/api/v1/auth/me",
            headers=headers,
            json={"theme": "dark", "locale": "id"},
        )
        assert response.status_code == 200
        body = response.json()
        assert body["theme"] == "dark"
        assert body["locale"] == "id"

        # Partial update keeps the other field.
        partial = await client.patch(
            "/api/v1/auth/me",
            headers=headers,
            json={"theme": "system"},
        )
        assert partial.json()["theme"] == "system"
        assert partial.json()["locale"] == "id"

    async def test_patch_me_rejects_invalid_values(self, client):
        reg = await client.post(
            "/api/v1/auth/register",
            json={"email": "pref-invalid@example.com", "password": "secure-pass-123"},
        )
        token = reg.json()["access_token"]
        response = await client.patch(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            json={"theme": "neon", "locale": "fr"},
        )
        assert response.status_code == 422

    async def test_patch_me_requires_auth(self, client):
        response = await client.patch(
            "/api/v1/auth/me",
            json={"theme": "dark"},
        )
        assert response.status_code == 401
