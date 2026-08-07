"""NucleiScanner — runs the Nuclei engine (PRD section 16, Standard profile).

Part of the Standard scan profile only. The scanner degrades gracefully: any
Nuclei failure (binary missing, timeout, template misconfiguration, non-zero
exit) is recorded as a ScanResult error — never raised — so the orchestration
marks the scan COMPLETED_WITH_WARNINGS instead of failing it.
"""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import get_settings
from app.models.scan import ScanProfile
from app.nuclei.worker import (
    NucleiConfig,
    NucleiRunError,
    NucleiTimeoutError,
    NucleiUnavailableError,
    run_nuclei,
)
from app.scanners.base import Scanner, ScanResult
from app.services.target_validation import ValidatedTarget

logger = logging.getLogger("aegisscan.scanners.nuclei")


class NucleiScanner(Scanner):
    name = "nuclei"
    version = "0.1.0"

    async def scan(
        self, target: ValidatedTarget, options: dict[str, Any] | None = None
    ) -> ScanResult:
        options = options or {}
        settings = get_settings()
        profile = options.get("profile")

        template = (
            settings.nuclei_standard_templates
            if profile == ScanProfile.STANDARD
            else settings.nuclei_quick_templates
        )
        if not template:
            return ScanResult(
                scanner_name=self.name,
                error="No Nuclei templates configured (set NUCLEI_STANDARD_TEMPLATES).",
                warnings=["Nuclei is disabled because no template path is configured."],
            )

        config = NucleiConfig(
            binary=settings.nuclei_binary,
            timeout=settings.nuclei_timeout,
            rate_limit=settings.nuclei_rate_limit,
            concurrency=settings.nuclei_concurrency,
            request_timeout=settings.nuclei_request_timeout,
        )

        try:
            run = await run_nuclei(config, target=target.url, template=template)
        except NucleiUnavailableError as exc:
            logger.warning("nuclei_unavailable error=%s", exc)
            return ScanResult(scanner_name=self.name, error=str(exc))
        except (NucleiRunError, NucleiTimeoutError) as exc:
            logger.warning("nuclei_failed error=%s", exc)
            return ScanResult(scanner_name=self.name, error=str(exc))

        result = ScanResult(scanner_name=self.name, findings=run.findings)
        result.recon = {
            "binary": run.metadata["binary"],
            "template": run.metadata["template"],
            "duration_ms": run.metadata["duration_ms"],
            "matches": run.metadata["matches"],
        }
        return result
