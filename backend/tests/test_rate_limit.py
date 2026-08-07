"""Rate limiting tests (PRD section 53).

Covers the sliding-window limiter, per-user / per-anonymous-session /
per-target scan limits, concurrent scan capacity, AI request limits, and the
API-level client key rate limit.
"""

from __future__ import annotations

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.main import app
from app.services.rate_limit import (
    RateLimitExceededError,
    SlidingWindowLimiter,
    check_ai_rate_limit,
    check_api_rate_limit,
    check_concurrent_scan_capacity,
    check_scan_creation_rate,
    reset_rate_limiter,
)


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


class TestSlidingWindow:
    def setup_method(self):
        reset_rate_limiter()

    def test_allows_within_limit(self):
        limiter = SlidingWindowLimiter()
        for _ in range(5):
            assert limiter.allow("b", "k", limit=5, window_seconds=60) == 0.0

    def test_rejects_after_limit(self):
        limiter = SlidingWindowLimiter()
        for _ in range(5):
            limiter.allow("b", "k", limit=5, window_seconds=60)
        retry_after = limiter.allow("b", "k", limit=5, window_seconds=60)
        assert retry_after > 0

    def test_unlimited_when_limit_zero(self):
        limiter = SlidingWindowLimiter()
        for _ in range(1000):
            assert limiter.allow("b", "k", limit=0, window_seconds=60) == 0.0

    def test_window_expiry_resets_count(self, monkeypatch):
        limiter = SlidingWindowLimiter()
        for _ in range(5):
            limiter.allow("b", "k", limit=5, window_seconds=60)

        import time as _time

        real = _time.monotonic
        monkeypatch.setattr(_time, "monotonic", lambda: real() + 61)
        assert limiter.allow("b", "k", limit=5, window_seconds=60) == 0.0


class TestRateLimitDisabled:
    def setup_method(self):
        reset_rate_limiter()

    def test_no_limits_when_disabled(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", False)
        for _ in range(100):
            check_api_rate_limit(_FakeRequest())
            check_scan_creation_rate(
                _FakeRequest(),
                user_id=1,
                anonymous_session_id="session-x",
                target_id=1,
            )
            check_ai_rate_limit("openai")


class TestAPIAndScanLimits:
    def setup_method(self):
        reset_rate_limiter()

    def test_api_rate_limit_per_client(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "api_rate_limit", 2)
        monkeypatch.setattr(settings, "api_rate_window_seconds", 60)

        req = _FakeRequest(headers={"X-Session-Id": "s1"})
        check_api_rate_limit(req)
        check_api_rate_limit(req)
        try:
            check_api_rate_limit(req)
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "api"

    def test_anonymous_scan_limit_per_session(self, monkeypatch):
        """The critical landing-page abuse limit (PRD 53)."""
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_limit", 2)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_window_seconds", 60)

        req = _FakeRequest(headers={"X-Session-Id": "anon-1"})
        check_scan_creation_rate(req, user_id=None, anonymous_session_id="anon-1", target_id=None)
        check_scan_creation_rate(req, user_id=None, anonymous_session_id="anon-1", target_id=None)
        try:
            check_scan_creation_rate(req, user_id=None, anonymous_session_id="anon-1", target_id=None)
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "scans_per_anonymous"

    def test_anonymous_limits_are_per_session(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_limit", 1)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_window_seconds", 60)

        check_scan_creation_rate(
            _FakeRequest(), user_id=None, anonymous_session_id="session-a", target_id=None
        )
        # A different anonymous session is unaffected.
        check_scan_creation_rate(
            _FakeRequest(), user_id=None, anonymous_session_id="session-b", target_id=None
        )

    def test_per_user_scan_limit(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_user_limit", 1)
        monkeypatch.setattr(settings, "scans_per_user_window_seconds", 60)

        check_scan_creation_rate(_FakeRequest(), user_id=7, anonymous_session_id=None, target_id=None)
        try:
            check_scan_creation_rate(_FakeRequest(), user_id=7, anonymous_session_id=None, target_id=None)
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "scans_per_user"

    def test_per_target_scan_limit(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_target_limit", 1)
        monkeypatch.setattr(settings, "scans_per_target_window_seconds", 60)

        check_scan_creation_rate(_FakeRequest(), user_id=1, anonymous_session_id=None, target_id=42)
        try:
            check_scan_creation_rate(_FakeRequest(), user_id=1, anonymous_session_id=None, target_id=42)
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "scans_per_target"

    def test_ai_request_limit(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "ai_requests_per_window", 2)
        monkeypatch.setattr(settings, "ai_requests_window_seconds", 60)

        check_ai_rate_limit("openai")
        check_ai_rate_limit("openai")
        try:
            check_ai_rate_limit("openai")
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "ai_requests"


class TestConcurrentScanCapacity:
    def test_capacity_check_uses_db_count(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "max_concurrent_scans", 1)

        import asyncio

        async def _run():

            class _Session:
                async def execute(self, stmt):
                    class _Res:
                        def scalar_one(self):
                            return 1  # one active scan already

                    return _Res()

            await check_concurrent_scan_capacity(_Session())

        try:
            asyncio.run(_run())
            raise AssertionError("expected RateLimitExceededError")
        except RateLimitExceededError as exc:
            assert exc.bucket == "concurrent_scans"


class TestAnonymousAbuseThroughAPI:
    """The public landing page endpoint is protected per anonymous session."""

    async def test_anonymous_scan_creation_429(self, monkeypatch, client):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_limit", 1)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_window_seconds", 60)

        headers = {"X-Session-Id": "abuser-session-1"}
        payload = {
            "url": "https://example.com/",
            "profile": "quick",
            "anonymous_session_id": "abuser-session-1",
            "authorization_confirmed": True,
        }

        first = await client.post("/api/v1/scans/anonymous", json=payload, headers=headers)
        assert first.status_code == 201

        second = await client.post("/api/v1/scans/anonymous", json=payload, headers=headers)
        assert second.status_code == 429
        assert second.headers.get("Retry-After") is not None

    async def test_different_anonymous_sessions_not_blocked(self, monkeypatch, client):
        settings = get_settings()
        monkeypatch.setattr(settings, "rate_limit_enabled", True)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_limit", 1)
        monkeypatch.setattr(settings, "scans_per_anonymous_session_window_seconds", 60)

        for i in range(3):
            headers = {"X-Session-Id": f"distinct-{i}"}
            payload = {
                "url": "https://example.com/",
                "profile": "quick",
                "anonymous_session_id": f"distinct-{i}",
                "authorization_confirmed": True,
            }
            resp = await client.post("/api/v1/scans/anonymous", json=payload, headers=headers)
            assert resp.status_code == 201, resp.text


class _FakeRequest:
    def __init__(self, headers: dict | None = None):
        self.headers = headers or {}

        class _Client:
            host = "203.0.113.5"

        self.client = _Client()
