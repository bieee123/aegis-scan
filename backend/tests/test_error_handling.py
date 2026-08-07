"""Error classification and graceful-degradation tests (PRD section 58).

Verifies that scanner / AI / network / target / configuration / system errors
are classified into coarse kinds, and that a failed scanner never fails a
whole scan (COMPLETED_WITH_WARNINGS).
"""

from __future__ import annotations

from app.nuclei.worker import NucleiRunError, NucleiTimeoutError, NucleiUnavailableError
from app.services.errors import ErrorKind, classify_error, error_summary


class TestClassifyError:
    def test_scanner_errors(self):
        assert classify_error(NucleiUnavailableError("no binary")) == ErrorKind.SCANNER
        assert classify_error(NucleiRunError("exit 1")) == ErrorKind.SCANNER
        assert classify_error(NucleiTimeoutError("timeout")) == ErrorKind.SCANNER

    def test_target_errors(self):
        from app.services.target_validation import SSRFBlockedError, TargetValidationError

        assert classify_error(TargetValidationError("bad url")) == ErrorKind.TARGET
        assert classify_error(SSRFBlockedError("blocked")) == ErrorKind.TARGET

    def test_network_errors(self):
        import socket

        assert classify_error(ConnectionError("refused")) == ErrorKind.NETWORK
        assert classify_error(TimeoutError("slow")) == ErrorKind.NETWORK
        assert classify_error(socket.gaierror("dns")) == ErrorKind.NETWORK

    def test_ai_errors(self):
        class FakeAIError(Exception):
            pass

        assert classify_error(FakeAIError("upstream")) == ErrorKind.AI

    def test_configuration_errors(self):
        class ConfigError(Exception):
            pass

        assert classify_error(ConfigError("bad config")) == ErrorKind.CONFIGURATION

    def test_system_default(self):
        assert classify_error(RuntimeError("unknown")) == ErrorKind.SYSTEM

    def test_error_summary_structure(self):
        summary = error_summary(ValueError("nope"))
        assert summary["kind"] == "system"
        assert summary["type"] == "ValueError"
        assert summary["message"] == "nope"


class TestGracefulDegradation:
    def test_orchestration_never_fails_on_scanner_error(self):
        """A single failing scanner surfaces as recon error, not a scan failure."""
        import asyncio

        from app.scanners.base import Scanner, ScanResult
        from app.services.orchestration import run_scanners_parallel
        from app.services.target_validation import validate_target

        class BoomScanner(Scanner):
            name = "boom"

            async def scan(self, target, options=None):
                raise RuntimeError("scanner crashed")

        class OkScanner(Scanner):
            name = "ok"

            async def scan(self, target, options=None):
                from app.scanners.normalization import FindingData

                return ScanResult(
                    scanner_name="ok",
                    findings=[
                        FindingData(
                            title="Found",
                            category="other",
                            severity="info",
                            confidence="medium",
                            source="ok",
                            target=target.url,
                        )
                    ],
                )

        async def _run():
            target = validate_target("https://example.com/")
            findings, recon = await run_scanners_parallel(
                [BoomScanner(), OkScanner()], target, {}, max_concurrency=2
            )
            return findings, recon

        findings, recon = asyncio.run(_run())
        assert "boom" in recon
        assert recon["boom"]["error"].startswith("RuntimeError")
        assert len(findings) == 1
