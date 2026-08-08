"""API endpoint tests using an in-memory SQLite session overriding get_db."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes import router
from app.core.database import Base, get_db
from app.main import app
from app.models import (
    AiProviderUsage,
    Confidence,
    Finding,
    Project,
    Scan,
    Severity,
    Target,
    User,
    UserRole,
)

app.include_router(router)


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


async def _seed_scan_with_findings(factory) -> int:
    """Insert a scan + findings owned by anonymous session 'anon-secret'."""
    async with factory() as session:
        user = User(email="owner@test.dev", password_hash="x", role=UserRole.USER)
        session.add(user)
        await session.flush()
        project = Project(user_id=user.id, name="p")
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
            anonymous_session_id="anon-secret",
            security_score=85,
            recon={
                "http": {
                    "url": "https://example.com/",
                    "status_code": 200,
                    "server": "nginx",
                    "title": "Example",
                },
                "technology": {"technologies": {"Nginx": {}, "Next.js": {}}},
            },
        )
        session.add(scan)
        await session.flush()
        session.add(
            Finding(
                scan_id=scan.id,
                fingerprint="abc123",
                title="API key in page source",
                category="secrets",
                severity=Severity.CRITICAL,
                confidence=Confidence.HIGH,
                source="nuclei",
                description="An AWS key was found.",
                impact="Full account compromise.",
                evidence={"matched_at": "https://example.com/", "key": "AKIA..."},
                remediation="Rotate the key and remove it from source.",
                cvss_score=9.8,
                cvss_vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
            )
        )
        await session.commit()
        return scan.id


class TestHealth:
    async def test_health(self, client):
        response = await client.get("/api/v1/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"


class TestTargetEndpoints:
    async def test_create_target_requires_authorization(self, client):
        response = await client.post(
            "/api/v1/targets",
            json={"project_id": 1, "url": "https://example.com", "authorization_confirmed": False},
        )
        assert response.status_code == 403
        assert "Authorization confirmation" in response.json()["detail"]

    async def test_create_target_rejects_invalid_url(self, client):
        response = await client.post(
            "/api/v1/targets",
            json={"project_id": 1, "url": "ftp://example.com", "authorization_confirmed": True},
        )
        assert response.status_code == 422
        assert "Unsupported scheme" in response.json()["detail"]

    async def test_create_target_validates_and_normalizes(self, client):
        response = await client.post(
            "/api/v1/targets",
            json={"project_id": 1, "url": "HTTPS://Example.COM", "authorization_confirmed": True},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["url"] == "https://example.com/"
        assert body["hostname"] == "example.com"
        assert body["authorization_confirmed"] is True


class TestScanEndpoints:
    async def test_create_scan_requires_authorized_target(self, client):
        response = await client.post(
            "/api/v1/scans",
            json={"target_id": 999, "profile": "quick"},
        )
        assert response.status_code == 404

    async def test_create_scan_against_authorized_target(self, client):
        target_response = await client.post(
            "/api/v1/targets",
            json={"project_id": 1, "url": "http://example.invalid/", "authorization_confirmed": True},
        )
        target_id = target_response.json()["id"]

        response = await client.post(
            "/api/v1/scans",
            json={"target_id": target_id, "profile": "quick", "anonymous_session_id": "anon-1"},
        )
        assert response.status_code == 201
        body = response.json()
        assert body["anonymous_session_id"] == "anon-1"
        assert body["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS", "FAILED"}


class TestScanViews:
    async def test_list_scans_returns_previews(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)
        response = await client.get("/api/v1/scans?limit=10")
        assert response.status_code == 200
        items = response.json()
        assert any(item["id"] == scan_id for item in items)
        item = next(item for item in items if item["id"] == scan_id)
        assert "recon" not in item
        assert item["recon_teaser"]["server"] == "nginx"
        assert "Next.js" in item["recon_teaser"]["technologies"]

    async def test_list_scans_owner_me_filters_by_session(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)

        mine = await client.get(
            "/api/v1/scans?limit=100&owner=me",
            headers={"X-Session-Id": "anon-secret"},
        )
        assert mine.status_code == 200
        ids = [item["id"] for item in mine.json()]
        assert scan_id in ids

        others = await client.get(
            "/api/v1/scans?limit=100&owner=me",
            headers={"X-Session-Id": "another-session"},
        )
        assert scan_id not in [item["id"] for item in others.json()]

        anonymous = await client.get("/api/v1/scans?limit=100&owner=me")
        assert anonymous.status_code == 200
        assert anonymous.json() == []

    async def test_scan_preview_omits_raw_recon_and_ownership(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)
        response = await client.get(f"/api/v1/scans/{scan_id}?view=preview")
        assert response.status_code == 200
        body = response.json()
        assert "recon" not in body
        assert "anonymous_session_id" not in body
        assert body["recon_teaser"]["server"] == "nginx"

    async def test_scan_full_requires_ownership(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)
        denied = await client.get(f"/api/v1/scans/{scan_id}")
        assert denied.status_code == 403
        wrong = await client.get(f"/api/v1/scans/{scan_id}", headers={"X-Session-Id": "other"})
        assert wrong.status_code == 403
        allowed = await client.get(f"/api/v1/scans/{scan_id}", headers={"X-Session-Id": "anon-secret"})
        assert allowed.status_code == 200
        assert allowed.json()["recon"]["http"]["server"] == "nginx"

    async def test_findings_preview_truncates_sensitive_fields(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)
        response = await client.get(f"/api/v1/scans/{scan_id}/findings?view=preview")
        assert response.status_code == 200
        findings = response.json()
        assert len(findings) == 1
        item = findings[0]
        assert item["title"] == "API key in page source"
        assert item["severity"] == "critical"
        assert item["cvss_score"] == 9.8
        for field in ("evidence", "remediation", "description", "impact"):
            assert field not in item

    async def test_findings_full_requires_ownership_and_includes_sensitive_fields(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)
        denied = await client.get(f"/api/v1/scans/{scan_id}/findings")
        assert denied.status_code == 403

        allowed = await client.get(
            f"/api/v1/scans/{scan_id}/findings", headers={"X-Session-Id": "anon-secret"}
        )
        assert allowed.status_code == 200
        item = allowed.json()[0]
        assert item["evidence"]["key"] == "AKIA..."
        assert item["remediation"] is not None
        assert item["description"] is not None
        assert item["cvss_vector"].startswith("CVSS:3.1")

    async def test_report_preview_and_full(self, client):
        scan_id = await _seed_scan_with_findings(client._db_factory)

        preview = await client.get(f"/api/v1/scans/{scan_id}/report?view=preview")
        assert preview.status_code == 200
        assert "recon" not in preview.json()["scan"]
        assert "evidence" not in preview.json()["findings"][0]

        denied = await client.get(f"/api/v1/scans/{scan_id}/report")
        assert denied.status_code == 403

        full = await client.get(
            f"/api/v1/scans/{scan_id}/report", headers={"X-Session-Id": "anon-secret"}
        )
        assert full.status_code == 200
        body = full.json()
        assert body["recon"]["http"]["server"] == "nginx"
        assert body["findings"][0]["evidence"]["key"] == "AKIA..."
        assert body["security_score"] is not None


class TestAiUsageOwnerScoping:
    async def test_ai_usage_scoped_to_session(self, client):
        async with client._db_factory() as session:
            session.add(
                AiProviderUsage(
                    provider="openai",
                    model="gpt-4o",
                    anonymous_session_id="anon-secret",
                    requests=10,
                    successes=10,
                    failures=0,
                    rate_limit_hits=0,
                    tokens_used=500,
                )
            )
            session.add(
                AiProviderUsage(
                    provider="openai",
                    model="gpt-4o",
                    anonymous_session_id="another-session",
                    requests=3,
                    successes=2,
                    failures=1,
                    rate_limit_hits=0,
                    tokens_used=100,
                )
            )
            await session.commit()

        mine = await client.get(
            "/api/v1/ai/usage", headers={"X-Session-Id": "anon-secret"}
        )
        assert mine.status_code == 200
        items = mine.json()
        assert len(items) == 1
        assert items[0]["requests"] == 10
        assert items[0]["successes"] == 10

        others = await client.get(
            "/api/v1/ai/usage", headers={"X-Session-Id": "another-session"}
        )
        assert others.status_code == 200
        assert others.json()[0]["requests"] == 3

        anonymous = await client.get("/api/v1/ai/usage")
        assert anonymous.status_code == 200
        assert anonymous.json() == []
