"""Unit tests for parallel scanner orchestration (PRD section 10)."""

from __future__ import annotations

import asyncio

from app.scanners.base import Scanner, ScanResult
from app.scanners.normalization import FindingData
from app.services.orchestration import run_scanners_parallel
from app.services.target_validation import validate_target


class FakeScanner(Scanner):
    name = "fake"
    version = "test"

    def __init__(self, name: str, findings: list[FindingData], delay: float = 0.0, error: str | None = None):
        self.name = name
        self.delay = delay
        self.error = error
        self.findings = findings

    async def scan(self, target, options=None) -> ScanResult:
        await asyncio.sleep(self.delay)
        if self.error:
            return ScanResult(scanner_name=self.name, error=self.error)
        return ScanResult(scanner_name=self.name, findings=self.findings, recon={"ran": self.name})


def _finding(source: str, title: str = "Shared issue") -> FindingData:
    return FindingData(
        title=title,
        category="test",
        severity="medium",
        confidence="high",
        source=source,
        target="https://example.com",
        endpoint="/",
    )


class TestRunScannersParallel:
    def setup_method(self):
        self.target = validate_target("https://example.com")

    async def test_runs_scanners_concurrently(self):
        scanners = [
            FakeScanner("a", [_finding("a")], delay=0.2),
            FakeScanner("b", [_finding("b", "Other")], delay=0.2),
            FakeScanner("c", [_finding("c", "Another")], delay=0.2),
        ]
        start = asyncio.get_event_loop().time()
        findings, recon = await run_scanners_parallel(scanners, self.target, {}, max_concurrency=3)
        elapsed = asyncio.get_event_loop().time() - start
        assert elapsed < 0.5  # 3 * 0.2 sequential would be 0.6; parallel < 0.5
        assert len(findings) == 3
        assert set(recon) == {"a", "b", "c"}

    async def test_deduplicates_across_scanners(self):
        scanners = [
            FakeScanner("headers", [_finding("headers")]),
            FakeScanner("http", [_finding("http")]),
        ]
        findings, _ = await run_scanners_parallel(scanners, self.target, {})
        assert len(findings) == 1

    async def test_scanner_error_does_not_fail_other_scanners(self):
        scanners = [
            FakeScanner("ok", [_finding("ok", "Fine")], delay=0.1),
            FakeScanner("broken", [], error="boom"),
        ]
        findings, recon = await run_scanners_parallel(scanners, self.target, {})
        assert len(findings) == 1
        assert findings[0].source == "ok"
        assert "broken" in recon
        assert recon["broken"]["error"] == "boom"

    async def test_raised_exception_isolated(self):
        class Exploding(FakeScanner):
            async def scan(self, target, options=None):
                raise RuntimeError("kaboom")

        scanners = [Exploding("x", [])]
        findings, recon = await run_scanners_parallel(scanners, self.target, {})
        assert findings == []
        assert recon["x"]["error"].startswith("RuntimeError")
