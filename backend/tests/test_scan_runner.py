"""Integration tests for the scan runner lifecycle against a local HTTP server."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import pytest_asyncio
from sqlalchemy import select

from app.models import Finding, Project, Scan, ScanApiKey, ScanStatus, Target, User, UserRole
from app.scanners.normalization import FindingData
from app.services.byok import encrypt_api_key
from app.services.scan_runner import ScanRunError, _enrich_findings, run_scan
from app.services.target_validation import validate_target


class Handler(BaseHTTPRequestHandler):
    server_version = "nginx"
    sys_version = "1.24.0"

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Set-Cookie", "session=abc123; Path=/")
        self.end_headers()
        self.wfile.write(b"<html><head><title>Scan Test</title></head></html>")

    def log_message(self, *args):
        pass


@pytest_asyncio.fixture
async def local_target():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    yield validate_target(f"http://127.0.0.1:{port}/")
    server.shutdown()
    thread.join()


async def _make_authorized_target(db_session, local_target) -> Target:
    user = User(email="scan@test.dev", password_hash="x", role=UserRole.USER)
    db_session.add(user)
    await db_session.flush()
    project = Project(user_id=user.id, name="scan-project")
    db_session.add(project)
    await db_session.flush()
    target = Target(
        project_id=project.id,
        url=local_target.url,
        hostname=local_target.hostname,
        authorization_confirmed=True,
    )
    db_session.add(target)
    await db_session.flush()
    return target


class TestRunScan:
    async def test_full_scan_persists_deduped_findings(self, db_session, local_target):
        target = await _make_authorized_target(db_session, local_target)
        scan = Scan(target_id=target.id, user_id=None, anonymous_session_id="anon-1")
        db_session.add(scan)
        await db_session.flush()

        summary = await run_scan(db_session, scan.id)

        assert summary["status"] in {"COMPLETED", "COMPLETED_WITH_WARNINGS"}
        assert summary["findings_count"] > 0

        reloaded = (
            await db_session.execute(select(Scan).where(Scan.id == scan.id))
        ).scalar_one()
        assert reloaded.status in (ScanStatus.COMPLETED, ScanStatus.COMPLETED_WITH_WARNINGS)
        assert reloaded.recon is not None
        assert reloaded.recon["dns"].get("error")
        assert reloaded.started_at is not None
        assert reloaded.completed_at is not None
        assert reloaded.security_score is not None
        assert 0 <= reloaded.security_score <= 100

        findings = (
            await db_session.execute(select(Finding).where(Finding.scan_id == scan.id))
        ).scalars().all()
        # Headers + cookies + http + technology + cors findings, deduplicated.
        assert len(findings) == summary["findings_count"]
        assert len(findings) >= 4

    async def test_scan_supports_anonymous_and_user_ownership(self, db_session, local_target):
        target = await _make_authorized_target(db_session, local_target)

        anon = Scan(target_id=target.id, user_id=None, anonymous_session_id="session-token-xyz")
        db_session.add(anon)
        await db_session.flush()
        assert anon.user_id is None
        assert anon.anonymous_session_id == "session-token-xyz"

        owned = Scan(target_id=target.id, user_id=1, anonymous_session_id=None)
        db_session.add(owned)
        await db_session.flush()
        assert owned.user_id == 1
        assert owned.anonymous_session_id is None

    async def test_run_scan_requires_authorization(self, db_session, local_target):
        target = await _make_authorized_target(db_session, local_target)
        target.authorization_confirmed = False
        await db_session.flush()
        scan = Scan(target_id=target.id)
        db_session.add(scan)
        await db_session.flush()

        try:
            await run_scan(db_session, scan.id)
            raise AssertionError("expected AuthorizationRequiredError")
        except PermissionError:
            pass


class TestEnrichFindings:
    def test_cvss_vector_raises_severity_to_band(self):
        f = FindingData(
            title="Log4j RCE",
            category="rce",
            severity="medium",
            confidence="high",
            source="nuclei",
            target="https://example.com",
            cvss_vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
        )
        _enrich_findings([f])
        assert f.cvss_score == 10.0
        assert f.severity == "critical"

    def test_precomputed_cvss_score_kept(self):
        f = FindingData(
            title="XSS",
            category="xss",
            severity="low",
            confidence="high",
            source="nuclei",
            target="https://example.com",
            cvss_score=6.5,
            cvss_vector="CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N",
        )
        _enrich_findings([f])
        assert f.cvss_score == 6.5
        assert f.severity == "medium"

    def test_malformed_vector_leaves_severity_unchanged(self):
        f = FindingData(
            title="Thing",
            category="other",
            severity="low",
            confidence="medium",
            source="nuclei",
            target="https://example.com",
            cvss_vector="not-a-vector",
        )
        _enrich_findings([f])
        assert f.cvss_score is None
        assert f.severity == "low"

    def test_high_severity_never_lowered_by_cvss(self):
        f = FindingData(
            title="Thing",
            category="other",
            severity="high",
            confidence="high",
            source="nuclei",
            target="https://example.com",
            cvss_score=2.0,
        )
        _enrich_findings([f])
        assert f.severity == "high"


class TestByokKeyCleanupOnFailure:
    async def test_failed_scan_discards_ephemeral_api_key(self, db_session):
        user = User(email="failkey@test.dev", password_hash="x", role=UserRole.USER)
        db_session.add(user)
        await db_session.flush()
        project = Project(user_id=user.id, name="key-fail")
        db_session.add(project)
        await db_session.flush()
        target = Target(
            project_id=project.id,
            url="ftp://example.com/",
            hostname="example.com",
            authorization_confirmed=True,
        )
        db_session.add(target)
        await db_session.flush()
        scan = Scan(target_id=target.id, anonymous_session_id="key-fail")
        db_session.add(scan)
        await db_session.flush()
        db_session.add(
            ScanApiKey(scan_id=scan.id, api_key_encrypted=encrypt_api_key("sk-secret"))
        )
        await db_session.commit()

        with pytest.raises(ScanRunError):
            await run_scan(db_session, scan.id)

        row = (
            await db_session.execute(
                select(ScanApiKey).where(ScanApiKey.scan_id == scan.id)
            )
        ).scalar_one_or_none()
        assert row is None
