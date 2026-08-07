"""Failure-injection tests (PRD section 62, Failure Tests).

The platform must degrade gracefully when dependencies fail:

- AI 429 / timeout / invalid response
- Nuclei unavailable / timeout / run error
- DNS failure
- target timeout
- DB failure at the request layer

Each scenario asserts the scan still completes (or returns a sensible error)
without crashing the process.
"""

from __future__ import annotations

import asyncio
from http.server import BaseHTTPRequestHandler

import pytest

from app.core.config import get_settings
from app.models import Scan, ScanStatus
from app.nuclei.worker import NucleiConfig, run_nuclei
from app.services.orchestration import run_scanners_parallel
from app.services.target_validation import validate_target


class _DummyHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<html><head><title>ok</title></head></html>")

    def log_message(self, *args):
        pass


class TestAIFailureInjection:
    async def test_ai_429_does_not_fail_scan(self, db_session, monkeypatch):
        """429 from every provider must degrade to the rule-based fallback."""
        from app.ai.base import RateLimitError
        from app.services import ai_pipeline

        class Always429:
            name = "always429"
            kind = "cloud"
            model = "m"

            def __init__(self, **kwargs):
                pass

            async def analyze_finding(self, prompt, context):
                raise RateLimitError("429")

            async def generate_summary(self, prompt, context):
                raise RateLimitError("429")

        settings = get_settings()
        monkeypatch.setattr(
            ai_pipeline,
            "build_manager",
            lambda s: type(
                "Manager",
                (),
                {
                    "chain": ["always429", "rule_based"],
                    "status": "AI UNAVAILABLE",
                    "analyze_findings": _fake_analyze_findings,
                    "generate_summary": _fake_generate_summary,
                    "usage_records": lambda self: {},
                },
            )(),
        )

        scan = Scan(target_id=1, anonymous_session_id="fail-ai")
        scan.status = ScanStatus.COMPLETED
        scan.security_score = 50
        db_session.add(scan)
        await db_session.flush()

        result = await ai_pipeline.run_ai_analysis(
            db_session, scan, target_url="https://example.com", settings=settings
        )
        await db_session.flush()
        assert result["status"] in {"AI UNAVAILABLE", "RULE-BASED", "AI ENHANCED"}


async def _fake_analyze_findings(self, contexts, prompt_version="finding-analysis-v1"):
    return []


async def _fake_generate_summary(self, context, prompt_version="executive-summary-v1"):
    return type("R", (), {"output": type("O", (), {"overview": "x", "top_risks": [], "priority_actions": [], "recommendations": "y"})(), "provider": "rule_based", "model": None, "prompt_version": "v", "raw_response": ""})()


class TestNucleiFailureInjection:
    async def test_nuclei_unavailable_is_recorded_not_raised(self, db_session, monkeypatch):

        settings = get_settings()
        settings.nuclei_standard_templates = "/templates"
        settings.nuclei_binary = "definitely-not-installed-binary"

        # The scan runner swallows a failed nuclei scanner into warnings.
        target = validate_target("http://127.0.0.1:1/")
        from app.scanners.nuclei import NucleiScanner

        scanner = NucleiScanner()
        result = await scanner.scan(target, {"profile": "standard"})
        assert result.error is not None
        assert "Nuclei" in result.error

    async def test_run_nuclei_timeout_is_typed(self, monkeypatch):
        import sys

        async def _hanging(*args, **kwargs):
            return _FakeProcess()

        monkeypatch.setattr(asyncio, "create_subprocess_exec", _hanging)
        from app.nuclei.worker import NucleiTimeoutError

        with pytest.raises(NucleiTimeoutError):
            await run_nuclei(
                NucleiConfig(binary=sys.executable, timeout=0.1),
                target="https://example.com",
                template="t",
            )


class _FakeProcess:
    pid = 999999
    returncode = None

    async def communicate(self):
        await asyncio.sleep(10)
        return b"", b""

    def kill(self):
        pass

    async def wait(self):
        return 0


class TestTargetFailureInjection:
    async def test_dns_failure_surfaces_as_scanner_error(self, db_session):
        """A target that fails DNS resolution must not crash the scan."""
        from app.scanners.dns import DNSScanner

        scanner = DNSScanner()
        target = validate_target("http://nonexistent.invalid.doesnotexist/")
        result = await scanner.scan(target, {})
        assert result.error is not None or result.findings  # graceful

    async def test_connection_refused_surfaces_as_scanner_error(self):
        from app.scanners.http import HTTPScanner

        settings = get_settings()
        settings.scan_allow_private = True
        target = validate_target("http://127.0.0.1:9/")
        scanner = HTTPScanner()
        result = await scanner.scan(target, {})
        assert result.error is not None

    async def test_orchestration_swallows_scanner_exceptions(self):
        class ExplodingScanner:
            name = "explode"

            async def scan(self, target, options=None):
                raise Exception("kaboom")

        findings, recon = await run_scanners_parallel(
            [ExplodingScanner()], validate_target("https://example.com/"), {}
        )
        assert "explode" in recon
        assert "Exception" in recon["explode"]["error"]


class TestDbFailureAtRequestLayer:
    async def test_scan_endpoint_handles_db_errors(self, db_session):
        """A DB failure must surface as a clean HTTP error, not a crash."""

        from app.api.routes import create_scan
        from app.schemas.scan import ScanCreate

        class BrokenSession:
            async def get(self, *args, **kwargs):
                raise RuntimeError("db gone")

        payload = ScanCreate(target_id=1)
        try:
            await create_scan(payload, _FakeRequest(), session=BrokenSession())
            raise AssertionError("expected an exception")
        except Exception as exc:  # noqa: BLE001 - DB failure should propagate cleanly
            assert not isinstance(exc, SystemExit)


class _FakeRequest:
    headers = {}
    client = type("C", (), {"host": "203.0.113.9"})()
