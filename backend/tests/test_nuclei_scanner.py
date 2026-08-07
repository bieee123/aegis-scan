"""Unit tests for the NucleiScanner graceful degradation (PRD section 16)."""

from __future__ import annotations

from app.core.config import Settings
from app.models.scan import ScanProfile
from app.nuclei.worker import NucleiRun, NucleiUnavailableError
from app.scanners.normalization import FindingData
from app.scanners.nuclei import NucleiScanner
from app.services.target_validation import validate_target

TARGET = validate_target("https://example.com/")


def _finding() -> FindingData:
    return FindingData(
        title="Reflected XSS",
        category="xss",
        severity="high",
        confidence="high",
        source="nuclei",
        target="https://example.com/",
    )


async def test_no_templates_configured_returns_error(monkeypatch):
    scanner = NucleiScanner()
    settings = Settings(nuclei_quick_templates="", nuclei_standard_templates="")
    monkeypatch.setattr("app.scanners.nuclei.get_settings", lambda: settings)

    result = await scanner.scan(TARGET, {"profile": ScanProfile.STANDARD})
    assert result.error is not None
    assert result.findings == []


async def test_missing_binary_degrades_gracefully(monkeypatch):
    scanner = NucleiScanner()
    settings = Settings(
        nuclei_standard_templates="cves.yaml",
        nuclei_binary="nuclei-not-installed-xyz",
    )
    monkeypatch.setattr("app.scanners.nuclei.get_settings", lambda: settings)

    async def _raise_unavailable(*args, **kwargs):
        raise NucleiUnavailableError("Nuclei binary not found.")

    monkeypatch.setattr("app.scanners.nuclei.run_nuclei", _raise_unavailable)

    result = await scanner.scan(TARGET, {"profile": ScanProfile.STANDARD})
    assert result.error is not None
    assert "Nuclei" in result.error
    assert result.findings == []


async def test_success_populates_findings_and_recon(monkeypatch):
    scanner = NucleiScanner()
    settings = Settings(nuclei_standard_templates="cves.yaml")
    monkeypatch.setattr("app.scanners.nuclei.get_settings", lambda: settings)

    async def _fake_run_nuclei(*args, **kwargs):
        return NucleiRun(
            findings=[_finding()],
            metadata={
                "binary": "nuclei",
                "template": "cves.yaml",
                "duration_ms": 123,
                "matches": 1,
            },
        )

    monkeypatch.setattr("app.scanners.nuclei.run_nuclei", _fake_run_nuclei)

    result = await scanner.scan(TARGET, {"profile": ScanProfile.STANDARD})
    assert result.success
    assert len(result.findings) == 1
    assert result.recon["matches"] == 1
    assert result.recon["template"] == "cves.yaml"
