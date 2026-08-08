"""End-to-end tests (PRD section 62, End-to-End Scenario).

Full flow: create project -> add authorized target -> start scan -> scan
completes -> findings generated -> AI analyzes findings -> report generated.

Plus the anonymous-scan-to-account claim flow: scan started pre-login on the
public landing page is claimed after registration and shown immediately to the
new account (PRD sections 37, 42.1).
"""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models import Project, Target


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


class TestQueuedExecutionMode:
    """With SCAN_EXECUTION_MODE=queued, scans persist as QUEUED for the worker."""

    async def test_scan_created_queued_not_executed(self, monkeypatch, client):
        from app.core.config import get_settings

        settings = get_settings()
        monkeypatch.setattr(settings, "scan_execution_mode", "queued")

        project = Project(name="queued-project", user_id=None)
        async with client._db_factory() as session:
            session.add(project)
            await session.commit()
            await session.refresh(project)

        resp = await client.post(
            "/api/v1/targets",
            json={"url": "https://example.com/", "project_id": project.id, "authorization_confirmed": True},
        )
        assert resp.status_code == 201
        target_id = resp.json()["id"]

        resp = await client.post(
            "/api/v1/scans",
            json={"target_id": target_id, "profile": "quick"},
        )
        assert resp.status_code == 201
        scan = resp.json()
        assert scan["status"] == "QUEUED"

        # A job row exists so the frontend can poll progress while queued.
        resp = await client.get(f"/api/v1/scans/{scan['id']}/job")
        assert resp.status_code == 200
        assert resp.json()["status"] == "QUEUED"


class TestFullE2EScenario:
    async def test_full_scan_lifecycle(self, client):
        # 1. Create project + target (authorized)
        project = Project(name="e2e-project", user_id=None)
        async with client._db_factory() as session:
            session.add(project)
            await session.commit()
            await session.refresh(project)

        resp = await client.post(
            "/api/v1/targets",
            json={
                "url": "https://example.com/",
                "project_id": project.id,
                "authorization_confirmed": True,
            },
        )
        assert resp.status_code == 201
        target_id = resp.json()["id"]

        # 2. Start a scan
        resp = await client.post(
            "/api/v1/scans",
            json={"target_id": target_id, "profile": "quick"},
        )
        assert resp.status_code == 201
        scan = resp.json()
        assert scan["id"] is not None
        assert scan["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS"}
        scan_id = scan["id"]

        # 3. Findings generated
        resp = await client.get(f"/api/v1/scans/{scan_id}/findings?view=preview")
        assert resp.status_code == 200
        findings = resp.json()
        assert isinstance(findings, list)
        assert len(findings) >= 1

        # 4. Report generated (JSON / web / PDF)
        for fmt in ("json", "web", "pdf"):
            resp = await client.get(f"/api/v1/scans/{scan_id}/reports/{fmt}")
            assert resp.status_code == 200, f"{fmt} report failed"

        # 5. AI analysis ran (rule-based at minimum)
        resp = await client.get(f"/api/v1/scans/{scan_id}/ai-status")
        assert resp.status_code == 200
        assert resp.json()["status"] in {"AI UNAVAILABLE", "RULE-BASED", "AI ENHANCED"}


class TestAnonymousClaimFlowE2E:
    """Anonymous scan started pre-login is claimed after registration."""

    async def test_anonymous_scans_reuse_target_for_same_url(self, monkeypatch, client):
        """Two anonymous scans of the same URL share one target row."""
        from app.core.config import get_settings

        settings = get_settings()
        monkeypatch.setattr(settings, "scan_execution_mode", "queued")

        async def _scan(session_id: str) -> dict:
            resp = await client.post(
                "/api/v1/scans/anonymous",
                json={
                    "url": "https://celebestechnologies.web.id/",
                    "profile": "quick",
                    "anonymous_session_id": session_id,
                    "authorization_confirmed": True,
                },
                headers={"X-Session-Id": session_id},
            )
            assert resp.status_code == 201, resp.text
            return resp.json()

        first = await _scan("dup-session-a")
        second = await _scan("dup-session-b")

        assert first["target_id"] == second["target_id"]

        async with client._db_factory() as session:
            targets = (await session.execute(select(Target))).scalars().all()
            assert len(targets) == 1
            assert targets[0].url == "https://celebestechnologies.web.id/"

    async def test_anonymous_scan_claimed_after_register(self, client):
        # 1. Anonymous scan from the public landing page.
        resp = await client.post(
            "/api/v1/scans/anonymous",
            json={
                "url": "https://example.com/",
                "profile": "quick",
                "anonymous_session_id": "public-session-xyz",
                "authorization_confirmed": True,
            },
            headers={"X-Session-Id": "public-session-xyz"},
        )
        assert resp.status_code == 201, resp.text
        anon_scan = resp.json()
        anon_scan_id = anon_scan["id"]
        assert anon_scan["user_id"] is None
        assert anon_scan["anonymous_session_id"] == "public-session-xyz"

        # 2. Register a fresh account (user has no scans yet).
        resp = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "claim@example.dev",
                "password": "strong-password-123",
                "name": "Claimer",
            },
        )
        assert resp.status_code == 201
        token = resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Full scan details require ownership: anon session still owns it.
        resp = await client.get(
            f"/api/v1/scans/{anon_scan_id}",
            headers={"X-Session-Id": "public-session-xyz"},
        )
        assert resp.status_code == 200

        # 4. The new user alone cannot access full details yet (not claimed).
        resp = await client.get(f"/api/v1/scans/{anon_scan_id}", headers=headers)
        assert resp.status_code == 403

        # 5. Claim the anonymous scan to the account.
        resp = await client.post(
            "/api/v1/auth/claim",
            json={"anonymous_session_id": "public-session-xyz"},
            headers=headers,
        )
        assert resp.status_code == 200
        claim = resp.json()
        assert anon_scan_id in claim["claimed_scan_ids"]

        # 6. Immediately after login/claim the scan is shown to the user,
        #    not re-scanned (same id), and full details are accessible.
        resp = await client.get(f"/api/v1/scans/{anon_scan_id}", headers=headers)
        assert resp.status_code == 200
        claimed_scan = resp.json()
        assert claimed_scan["id"] == anon_scan_id
        assert claimed_scan["user_id"] is not None
        assert claimed_scan["anonymous_session_id"] is None

        # 7. The anonymous session no longer owns the claimed scan.
        resp = await client.get(
            f"/api/v1/scans/{anon_scan_id}",
            headers={"X-Session-Id": "public-session-xyz"},
        )
        assert resp.status_code == 403
