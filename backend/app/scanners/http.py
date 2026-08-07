"""HTTPScanner — HTTP recon (PRD section 11, HTTP row).

Captures status code, response time, content type, server, HTTP version,
redirect chain, response headers, and page title. Produces a small set of
high-confidence HTTP findings.
"""

from __future__ import annotations

from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.http_client import fetch_page
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget


class HTTPScanner(Scanner):
    name = "http"
    version = "0.1.0"

    async def scan(self, target: ValidatedTarget, options: dict[str, Any] | None = None) -> ScanResult:
        options = options or {}
        result = ScanResult(scanner_name=self.name)
        snapshot = await fetch_page(target.url)

        result.recon = {
            "url": target.url,
            "final_url": snapshot.final_url,
            "status_code": snapshot.status_code,
            "http_version": snapshot.http_version,
            "content_type": snapshot.headers.get("content-type"),
            "server": snapshot.headers.get("server"),
            "response_time_ms": snapshot.response_time_ms,
            "title": snapshot.title,
            "redirect_chain": snapshot.redirect_chain,
            "headers": snapshot.headers,
        }

        if snapshot.error:
            result.error = snapshot.error
            return result

        # Store the snapshot for downstream scanners that opt into reuse.
        options.setdefault("http_snapshot", {})[target.url] = snapshot

        if target.scheme == "http" and snapshot.status_code == 200:
            result.findings.append(
                FindingData(
                    title="Plain HTTP service exposed",
                    category="transport_security",
                    severity="low",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint=target.path,
                    evidence={
                        "status_code": snapshot.status_code,
                        "final_url": snapshot.final_url,
                    },
                    description=(
                        "The target is served over plain HTTP. Sensitive traffic may be "
                        "intercepted or modified in transit."
                    ),
                    impact="Credential theft or content tampering when users connect over plain HTTP.",
                    remediation=(
                        "Redirect all HTTP traffic to HTTPS and enforce HTTPS-only connections."
                    ),
                )
            )

        if target.scheme == "http" and len(snapshot.redirect_chain) > 1 and any(
            str(u).startswith("https://") for u in snapshot.redirect_chain
        ):
            result.findings.append(
                FindingData(
                    title="HTTP redirects to HTTPS",
                    category="transport_security",
                    severity="info",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint=target.path,
                    evidence={"redirect_chain": snapshot.redirect_chain},
                    description="HTTP requests are redirected to HTTPS, which is good practice.",
                )
            )

        return result
