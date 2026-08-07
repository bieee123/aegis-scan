"""Tests for scan jobs, anonymous scan creation, and ownership (Sprint 4)."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models import Project, Scan, ScanJob, ScanStatus, Target
from app.services.scan_job import STAGE_ORDER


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


async def _seed_scan_with_job(
    factory,
    anon_session: str = "job-anon",
    status: str = ScanStatus.COMPLETED.value,
    progress: int = 100,
) -> int:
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
            status=ScanStatus(status),
            security_score=82,
        )
        session.add(scan)
        await session.flush()
        session.add(
            ScanJob(
                scan_id=scan.id,
                status=status,
                progress=progress,
                current_stage="report_generation",
                stages=[
                    {"stage": s, "status": "done" if i < len(STAGE_ORDER) else "pending"}
                    for i, s in enumerate(STAGE_ORDER)
                ],
            )
        )
        await session.commit()
        return scan.id


class TestAnonymousScanCreation:
    async def test_create_anonymous_scan_requires_authorization(self, client):
        response = await client.post(
            "/api/v1/scans/anonymous",
            json={
                "url": "https://example.com",
                "anonymous_session_id": "anon-abc",
                "authorization_confirmed": False,
            },
        )
        assert response.status_code == 403

    async def test_create_anonymous_scan_rejects_invalid_url(self, client):
        response = await client.post(
            "/api/v1/scans/anonymous",
            json={
                "url": "ftp://example.com",
                "anonymous_session_id": "anon-abc",
                "authorization_confirmed": True,
            },
        )
        assert response.status_code == 422

    async def test_create_anonymous_scan_requires_session_id(self, client):
        response = await client.post(
            "/api/v1/scans/anonymous",
            json={"url": "https://example.com", "authorization_confirmed": True},
        )
        assert response.status_code == 422

    async def test_create_anonymous_scan_keeps_ownership_off_the_user(self, client):
        response = await client.post(
            "/api/v1/scans/anonymous",
            json={
                "url": "http://example.invalid/",
                "anonymous_session_id": "anon-scan-1",
                "profile": "quick",
            },
        )
        assert response.status_code == 201
        body = response.json()
        assert body["user_id"] is None
        assert body["anonymous_session_id"] == "anon-scan-1"
        assert body["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS", "FAILED"}

        async with client._db_factory() as session:
            scan = await session.get(Scan, body["id"])
            assert scan is not None
            assert scan.user_id is None
            assert scan.anonymous_session_id == "anon-scan-1"
            target = await session.get(Target, scan.target_id)
            assert target.authorization_confirmed is True


class TestScanJobs:
    async def test_job_accessible_only_by_owner(self, client):
        scan_id = await _seed_scan_with_job(client._db_factory, "job-owner-1")

        denied = await client.get(f"/api/v1/scans/{scan_id}/job")
        assert denied.status_code == 403
        wrong = await client.get(
            f"/api/v1/scans/{scan_id}/job", headers={"X-Session-Id": "someone-else"}
        )
        assert wrong.status_code == 403

        allowed = await client.get(
            f"/api/v1/scans/{scan_id}/job", headers={"X-Session-Id": "job-owner-1"}
        )
        assert allowed.status_code == 200
        body = allowed.json()
        assert body["scan_id"] == scan_id
        assert body["progress"] == 100
        assert body["status"] == "COMPLETED"
        assert body["current_stage"] == "report_generation"
        assert body["stages"] is not None

    async def test_job_not_found_for_missing_scan(self, client):
        response = await client.get("/api/v1/scans/99999/job")
        assert response.status_code == 404

    async def test_job_polls_progress_stage_data(self, client):
        scan_id = await _seed_scan_with_job(
            client._db_factory, "job-progress-1", status="SCANNING", progress=60
        )
        response = await client.get(
            f"/api/v1/scans/{scan_id}/job", headers={"X-Session-Id": "job-progress-1"}
        )
        assert response.status_code == 200
        body = response.json()
        assert body["progress"] == 60
        assert body["status"] == "SCANNING"
