"""Tests for the super admin dashboard API (FR-028..FR-037)."""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app
from app.models import (
    AdminAuditLog,
    AiProviderUsage,
    Finding,
    Project,
    Scan,
    ScanJob,
    ScanStatus,
    Target,
    User,
    UserRole,
)
from app.services.scan_runner import run_scan
from app.services.security import hash_password

ADMIN_PASSWORD = "admin-pass-123"
USER_PASSWORD = "user-pass-123"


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


async def _seed_user(
    factory, email: str, *, role: UserRole = UserRole.USER, password: str = USER_PASSWORD
) -> int:
    async with factory() as session:
        user = User(
            email=email,
            password_hash=hash_password(password),
            name=email.split("@")[0],
            role=role,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user.id


async def _login(client, email: str, password: str) -> dict:
    response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def _seed_scan(
    factory,
    *,
    owner_id: int | None = None,
    status: ScanStatus = ScanStatus.ANALYZING,
    anon_session: str | None = None,
) -> int:
    async with factory() as session:
        project = Project(user_id=owner_id, name="proj")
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
            user_id=owner_id,
            anonymous_session_id=anon_session,
            status=status,
            security_score=77,
            ai_mode="RULE-BASED",
        )
        session.add(scan)
        await session.flush()
        session.add(ScanJob(scan_id=scan.id, status=status.value, progress=60))
        session.add(
            Finding(
                scan_id=scan.id,
                fingerprint="fp-1",
                title="Missing CSP",
                category="security_headers",
                severity="medium",
                confidence="high",
                source="headers",
            )
        )
        await session.commit()
        return scan.id


async def _superadmin_token(client) -> str:
    await _seed_user(
        client._db_factory, "admin@test.dev", role=UserRole.SUPER_ADMIN, password=ADMIN_PASSWORD
    )
    return (await _login(client, "admin@test.dev", ADMIN_PASSWORD))["access_token"]


class TestAdminAccessControl:
    async def test_requires_auth(self, client):
        response = await client.get("/api/v1/admin/overview")
        assert response.status_code == 401

    async def test_non_admin_forbidden(self, client):
        await _seed_user(client._db_factory, "plain@test.dev")
        token = (await _login(client, "plain@test.dev", USER_PASSWORD))["access_token"]
        response = await client.get("/api/v1/admin/overview", headers=_auth(token))
        assert response.status_code == 403

    async def test_super_admin_allowed(self, client):
        token = await _superadmin_token(client)
        response = await client.get("/api/v1/admin/overview", headers=_auth(token))
        assert response.status_code == 200


class TestAdminOverview:
    async def test_overview_aggregates(self, client):
        token = await _superadmin_token(client)
        user_id = await _seed_user(client._db_factory, "u1@test.dev")
        await _seed_scan(client._db_factory, owner_id=user_id, status=ScanStatus.COMPLETED)
        await _seed_scan(client._db_factory, owner_id=user_id, status=ScanStatus.ANALYZING)
        response = await client.get("/api/v1/admin/overview", headers=_auth(token))
        assert response.status_code == 200
        body = response.json()
        assert body["totals"]["users"] == 2
        assert body["totals"]["scans"] == 2
        assert body["running_scans"] == 1
        assert body["status_distribution"]["COMPLETED"] == 1
        assert body["status_distribution"]["ANALYZING"] == 1
        assert len(body["traffic"]) == 14
        assert sum(item["count"] for item in body["traffic"]) == 2


class TestAdminUsers:
    async def test_list_and_suspend_reactivate(self, client):
        token = await _superadmin_token(client)
        user_id = await _seed_user(client._db_factory, "target@test.dev")
        user_login = await _login(client, "target@test.dev", USER_PASSWORD)
        user_token = user_login["access_token"]

        listing = await client.get("/api/v1/admin/users", headers=_auth(token))
        assert listing.status_code == 200
        assert listing.json()["total"] == 2
        assert any(u["email"] == "target@test.dev" for u in listing.json()["items"])

        suspend = await client.patch(
            f"/api/v1/admin/users/{user_id}",
            headers=_auth(token),
            json={"status": "suspended"},
        )
        assert suspend.status_code == 200
        assert suspend.json()["status"] == "suspended"

        # Existing token revoked + login blocked while suspended.
        me = await client.get("/api/v1/auth/me", headers=_auth(user_token))
        assert me.status_code == 401
        relogin = await client.post(
            "/api/v1/auth/login",
            json={"email": "target@test.dev", "password": USER_PASSWORD},
        )
        assert relogin.status_code == 403

        reactivate = await client.patch(
            f"/api/v1/admin/users/{user_id}",
            headers=_auth(token),
            json={"status": "active"},
        )
        assert reactivate.status_code == 200
        assert reactivate.json()["status"] == "active"
        relogin = await client.post(
            "/api/v1/auth/login",
            json={"email": "target@test.dev", "password": USER_PASSWORD},
        )
        assert relogin.status_code == 200

    async def test_role_change_and_self_protection(self, client):
        token = await _superadmin_token(client)
        admin = (
            await client.get("/api/v1/auth/me", headers=_auth(token))
        ).json()
        user_id = await _seed_user(client._db_factory, "promote@test.dev")

        updated = await client.patch(
            f"/api/v1/admin/users/{user_id}",
            headers=_auth(token),
            json={"role": "ADMIN"},
        )
        assert updated.status_code == 200
        assert updated.json()["role"] == "ADMIN"

        self_suspend = await client.patch(
            f"/api/v1/admin/users/{admin['id']}",
            headers=_auth(token),
            json={"status": "suspended"},
        )
        assert self_suspend.status_code == 400
        self_demote = await client.patch(
            f"/api/v1/admin/users/{admin['id']}",
            headers=_auth(token),
            json={"role": "USER"},
        )
        assert self_demote.status_code == 400

    async def test_force_logout_revokes_token(self, client):
        token = await _superadmin_token(client)
        user_id = await _seed_user(client._db_factory, "revoke@test.dev")
        user_token = (await _login(client, "revoke@test.dev", USER_PASSWORD))[
            "access_token"
        ]
        assert (
            await client.get("/api/v1/auth/me", headers=_auth(user_token))
        ).status_code == 200

        response = await client.post(
            f"/api/v1/admin/users/{user_id}/force-logout", headers=_auth(token)
        )
        assert response.status_code == 200
        assert response.json()["token_version"] == 1
        assert (
            await client.get("/api/v1/auth/me", headers=_auth(user_token))
        ).status_code == 401


class TestAdminScansProjectsAndProviders:
    async def test_scan_list_detail_cancel(self, client):
        token = await _superadmin_token(client)
        owner_id = await _seed_user(client._db_factory, "owner@test.dev")
        scan_id = await _seed_scan(client._db_factory, owner_id=owner_id)

        listing = await client.get("/api/v1/admin/scans", headers=_auth(token))
        assert listing.status_code == 200
        assert listing.json()["total"] == 1
        assert listing.json()["items"][0]["id"] == scan_id

        detail = await client.get(f"/api/v1/admin/scans/{scan_id}", headers=_auth(token))
        assert detail.status_code == 200
        body = detail.json()
        assert body["scan"]["id"] == scan_id
        assert body["job"]["status"] == "ANALYZING"
        assert len(body["findings"]) == 1

        cancel = await client.post(
            f"/api/v1/admin/scans/{scan_id}/cancel", headers=_auth(token)
        )
        assert cancel.status_code == 200
        async with client._db_factory() as session:
            scan = await session.get(Scan, scan_id)
            job = (
                await session.execute(select(ScanJob).where(ScanJob.scan_id == scan_id))
            ).scalar_one()
            assert scan.status == ScanStatus.CANCELLED
            assert job.status == "CANCELLED"
            assert job.completed_at is not None

        again = await client.post(
            f"/api/v1/admin/scans/{scan_id}/cancel", headers=_auth(token)
        )
        assert again.status_code == 400

    async def test_projects_list_and_detail(self, client):
        token = await _superadmin_token(client)
        owner_id = await _seed_user(client._db_factory, "powner@test.dev")
        await _seed_scan(client._db_factory, owner_id=owner_id)

        listing = await client.get("/api/v1/admin/projects", headers=_auth(token))
        assert listing.status_code == 200
        items = listing.json()["items"]
        assert any(p["owner_email"] == "powner@test.dev" for p in items)
        item = items[0]
        detail = await client.get(
            f"/api/v1/admin/projects/{item['id']}", headers=_auth(token)
        )
        assert detail.status_code == 200
        assert len(detail.json()["targets"]) == 1
        assert len(detail.json()["scans"]) == 1

    async def test_ai_providers_placeholders_and_system(self, client):
        token = await _superadmin_token(client)
        async with client._db_factory() as session:
            session.add(
                AiProviderUsage(
                    provider="groq",
                    model="llama-3.3-70b-versatile",
                    date=__import__("datetime").date.today(),
                    requests=4,
                    successes=3,
                    failures=1,
                    tokens_used=1200,
                )
            )
            session.add(
                AiProviderUsage(
                    provider="rule_based",
                    model=None,
                    date=__import__("datetime").date.today(),
                    requests=1,
                    successes=1,
                )
            )
            await session.commit()

        providers = await client.get("/api/v1/admin/ai-providers", headers=_auth(token))
        assert providers.status_code == 200
        data = providers.json()
        groq = next(p for p in data["providers"] if p["provider"] == "groq")
        assert groq["requests"] == 4
        assert groq["success_rate"] == 75.0
        assert data["fallback_rate"] == 20.0

        for path in ("/api/v1/admin/schedules", "/api/v1/admin/notifications"):
            resp = await client.get(path, headers=_auth(token))
            assert resp.status_code == 200
            assert resp.json()["available"] is False
        abuse = await client.get("/api/v1/admin/security/abuse", headers=_auth(token))
        assert abuse.status_code == 200
        assert abuse.json()["available"] is False

        system = await client.get("/api/v1/admin/system", headers=_auth(token))
        assert system.status_code == 200
        assert "queue_length" in system.json()
        assert "worker" in system.json()

    async def test_audit_logs_recorded_and_filterable(self, client):
        token = await _superadmin_token(client)
        user_id = await _seed_user(client._db_factory, "audit@test.dev")
        await client.patch(
            f"/api/v1/admin/users/{user_id}",
            headers=_auth(token),
            json={"role": "ADMIN"},
        )
        logs = await client.get(
            "/api/v1/admin/audit-logs", headers=_auth(token), params={"action": "user.update"}
        )
        assert logs.status_code == 200
        body = logs.json()
        assert body["total"] == 1
        entry = body["items"][0]
        assert entry["action"] == "user.update"
        assert entry["target_type"] == "user"
        assert entry["target_id"] == user_id
        assert entry["metadata"] == {"role": "ADMIN"}

        async with client._db_factory() as session:
            rows = list((await session.execute(select(AdminAuditLog))).scalars())
            assert len(rows) == 1


class TestScanRunnerCooperativeCancel:
    async def test_run_scan_aborts_when_already_cancelled(self, db_session):
        project = Project(user_id=None, name="cancel-proj")
        db_session.add(project)
        await db_session.flush()
        target = Target(
            project_id=project.id,
            url="http://127.0.0.1:9/",
            hostname="127.0.0.1",
            authorization_confirmed=True,
        )
        db_session.add(target)
        await db_session.flush()
        scan = Scan(
            target_id=target.id,
            anonymous_session_id="cancel-test",
            status=ScanStatus.CANCELLED,
        )
        db_session.add(scan)
        await db_session.flush()

        summary = await run_scan(db_session, scan.id)

        assert summary["status"] == "CANCELLED"
        assert summary["findings_count"] == 0
        assert (
            await db_session.execute(select(Scan.status).where(Scan.id == scan.id))
        ).scalar_one() == ScanStatus.CANCELLED

    async def test_run_scan_stops_midway_when_cancelled(self, db_session, monkeypatch):
        from app.services import scan_runner

        project = Project(user_id=None, name="cancel-mid")
        db_session.add(project)
        await db_session.flush()
        target = Target(
            project_id=project.id,
            url="http://127.0.0.1:9/",
            hostname="127.0.0.1",
            authorization_confirmed=True,
        )
        db_session.add(target)
        await db_session.flush()
        scan = Scan(target_id=target.id, anonymous_session_id="cancel-mid", status=ScanStatus.QUEUED)
        db_session.add(scan)
        await db_session.flush()

        async def _fake_run_scanners(*args, **kwargs):
            # Simulate an admin cancelling the scan while scanners run.
            await db_session.execute(
                update(Scan).where(Scan.id == scan.id).values(status=ScanStatus.CANCELLED)
            )
            await db_session.commit()
            return [], {}

        monkeypatch.setattr(scan_runner, "run_scanners_parallel", _fake_run_scanners)

        summary = await run_scan(db_session, scan.id)

        assert summary["status"] == "CANCELLED"
        job = (
            await db_session.execute(select(ScanJob).where(ScanJob.scan_id == scan.id))
        ).scalar_one()
        assert job.status == "CANCELLED"
        findings = list(
            (
                await db_session.execute(select(Finding).where(Finding.scan_id == scan.id))
            ).scalars()
        )
        assert findings == []
