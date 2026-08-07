"""Tests for report generation (Sprint 4, PRD section 47): Web/JSON/PDF owner-only."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models import Confidence, Finding, Project, Scan, Severity, Target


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


async def _seed_scan(factory, anon_session: str = "report-anon") -> int:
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
            security_score=62,
            recon={
                "http": {
                    "url": "https://example.com/",
                    "status_code": 200,
                    "server": "nginx",
                    "headers": {"X-Powered-By": "Express"},
                },
                "technology": {"technologies": {"Nginx": {}, "Express": {}}},
            },
        )
        session.add(scan)
        await session.flush()
        session.add(
            Finding(
                scan_id=scan.id,
                fingerprint="fp-1",
                title="Missing CSP header",
                category="security_headers",
                severity=Severity.MEDIUM,
                confidence=Confidence.HIGH,
                source="headers",
                description="Content-Security-Policy is not set.",
                impact="XSS risk.",
                evidence={"header": "Content-Security-Policy"},
                remediation="Add a CSP header.",
                cvss_score=5.3,
            )
        )
        session.add(
            Finding(
                scan_id=scan.id,
                fingerprint="fp-2",
                title="Exposed API key",
                category="secrets",
                severity=Severity.CRITICAL,
                confidence=Confidence.HIGH,
                source="nuclei",
                description="A secret was found.",
                impact="Full compromise.",
                evidence={"key": "AKIA..."},
                remediation="Rotate the key.",
                cvss_score=9.8,
            )
        )
        await session.commit()
        return scan.id


class TestReportOwnership:
    async def test_reports_require_ownership(self, client):
        scan_id = await _seed_scan(client._db_factory)

        for fmt in ("json", "web", "pdf"):
            denied = await client.get(f"/api/v1/scans/{scan_id}/reports/{fmt}")
            assert denied.status_code == 403, fmt
            wrong = await client.get(
                f"/api/v1/scans/{scan_id}/reports/{fmt}",
                headers={"X-Session-Id": "intruder"},
            )
            assert wrong.status_code == 403, fmt

    async def test_reports_accessible_by_owner(self, client):
        scan_id = await _seed_scan(client._db_factory)
        headers = {"X-Session-Id": "report-anon"}
        for fmt in ("json", "web", "pdf"):
            response = await client.get(
                f"/api/v1/scans/{scan_id}/reports/{fmt}", headers=headers
            )
            assert response.status_code == 200, fmt


class TestJsonReport:
    async def test_json_report_shape(self, client):
        scan_id = await _seed_scan(client._db_factory)
        response = await client.get(
            f"/api/v1/scans/{scan_id}/reports/json",
            headers={"X-Session-Id": "report-anon"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/json")
        data = response.json()
        assert data["meta"]["scan_id"] == scan_id
        assert data["meta"]["security_score"] == 62
        assert data["meta"]["target_url"] == "https://example.com/"
        assert data["severity_counts"]["critical"] == 1
        assert data["severity_counts"]["medium"] == 1
        assert len(data["findings"]) == 2
        first = data["findings"][0]
        assert first["severity"] == "critical"
        assert first["evidence"]["key"] == "AKIA..."
        assert "recon" in data
        assert data["recon"]["technology"]["technologies"]["Nginx"] is not None

    async def test_json_report_sorts_by_severity(self, client):
        scan_id = await _seed_scan(client._db_factory)
        response = await client.get(
            f"/api/v1/scans/{scan_id}/reports/json",
            headers={"X-Session-Id": "report-anon"},
        )
        severities = [f["severity"] for f in response.json()["findings"]]
        assert severities == ["critical", "medium"]


class TestWebReport:
    async def test_web_report_is_html(self, client):
        scan_id = await _seed_scan(client._db_factory)
        response = await client.get(
            f"/api/v1/scans/{scan_id}/reports/web",
            headers={"X-Session-Id": "report-anon"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        content = response.text
        assert "<!DOCTYPE html>" in content
        assert "AegisScan Security Report" in content
        assert "Exposed API key" in content
        assert "Security Score: 62" in content


class TestPdfReport:
    async def test_pdf_report_is_pdf(self, client):
        scan_id = await _seed_scan(client._db_factory)
        response = await client.get(
            f"/api/v1/scans/{scan_id}/reports/pdf",
            headers={"X-Session-Id": "report-anon"},
        )
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/pdf")
        assert response.headers["content-disposition"].startswith("attachment")
        body = response.content
        assert body.startswith(b"%PDF")
        assert b"%%EOF" in body[-2048:]
