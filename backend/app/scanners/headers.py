"""HeaderScanner — security header analysis (PRD section 12).

Checks for presence and basic quality of the core security headers.
"""

from __future__ import annotations

from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.http_client import fetch_page
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget

SECURITY_HEADERS: dict[str, dict[str, Any]] = {
    "content-security-policy": {
        "title": "Missing Content-Security-Policy",
        "severity": "medium",
        "impact": "The browser has no guidance on which content sources are allowed, increasing the risk of XSS and injection attacks.",
        "remediation": "Configure a Content-Security-Policy header that restricts script and object sources.",
    },
    "strict-transport-security": {
        "title": "Missing Strict-Transport-Security",
        "severity": "medium",
        "impact": "The browser may not be instructed to enforce HTTPS-only connections, allowing downgrade attacks.",
        "remediation": "Configure Strict-Transport-Security after confirming HTTPS is correctly deployed.",
    },
    "x-frame-options": {
        "title": "Missing X-Frame-Options",
        "severity": "low",
        "impact": "The page may be embedded in third-party frames, enabling clickjacking attacks.",
        "remediation": "Configure X-Frame-Options (DENY or SAMEORIGIN) or a CSP frame-ancestors directive.",
    },
    "x-content-type-options": {
        "title": "Missing X-Content-Type-Options",
        "severity": "low",
        "impact": "The browser may MIME-sniff resources and misinterpret file types.",
        "remediation": "Configure X-Content-Type-Options: nosniff.",
    },
    "referrer-policy": {
        "title": "Missing Referrer-Policy",
        "severity": "info",
        "impact": "Referrer information may leak sensitive URLs to third-party destinations.",
        "remediation": "Configure a Referrer-Policy such as strict-origin-when-cross-origin.",
    },
    "permissions-policy": {
        "title": "Missing Permissions-Policy",
        "severity": "info",
        "impact": "Browser features such as camera, microphone, or geolocation are available to the page by default.",
        "remediation": "Configure a Permissions-Policy header restricting sensitive browser features.",
    },
    "cross-origin-opener-policy": {
        "title": "Missing Cross-Origin-Opener-Policy",
        "severity": "info",
        "impact": "The page may share its browsing context group with cross-origin windows, weakening isolation.",
        "remediation": "Configure Cross-Origin-Opener-Policy: same-origin where compatible.",
    },
    "cross-origin-resource-policy": {
        "title": "Missing Cross-Origin-Resource-Policy",
        "severity": "info",
        "impact": "Responses may be readable cross-origin, which can aid in data exfiltration scenarios.",
        "remediation": "Configure Cross-Origin-Resource-Policy: same-origin where compatible.",
    },
}


class HeaderScanner(Scanner):
    name = "headers"
    version = "0.1.0"

    async def scan(self, target: ValidatedTarget, options: dict[str, Any] | None = None) -> ScanResult:
        options = options or {}
        result = ScanResult(scanner_name=self.name)

        snapshot = options.get("http_snapshot", {}).get(target.url)
        if snapshot is None:
            snapshot = await fetch_page(target.url)

        if snapshot.error:
            result.error = snapshot.error
            return result

        headers = snapshot.headers
        present: dict[str, str] = {}
        for name in SECURITY_HEADERS:
            value = headers.get(name)
            if value is not None:
                present[name] = value
            else:
                meta = SECURITY_HEADERS[name]
                result.findings.append(
                    FindingData(
                        title=meta["title"],
                        category="security_headers",
                        severity=meta["severity"],
                        confidence="high",
                        source=self.name,
                        target=target.url,
                        endpoint=snapshot.final_url,
                        evidence={"header": name, "status_code": snapshot.status_code},
                        description=f"{name} header not found in the response.",
                        impact=meta["impact"],
                        remediation=meta["remediation"],
                        references=["https://owasp.org/www-project-secure-headers/"],
                    )
                )

        result.recon = {"headers": present, "security_headers_found": sorted(present)}

        # Value-level checks on headers that are present.
        csp = headers.get("content-security-policy", "")
        if csp and ("unsafe-inline" in csp or "unsafe-eval" in csp):
            result.findings.append(
                FindingData(
                    title="Content-Security-Policy uses unsafe directives",
                    category="security_headers",
                    severity="low",
                    confidence="medium",
                    source=self.name,
                    target=target.url,
                    endpoint=snapshot.final_url,
                    evidence={"content-security-policy": csp},
                    description=(
                        "The Content-Security-Policy allows unsafe-inline or unsafe-eval, "
                        "weakening its XSS protections."
                    ),
                    impact="The CSP provides weaker protection against script injection.",
                    remediation=(
                        "Remove unsafe-inline/unsafe-eval where possible and use nonces or "
                        "hashes for scripts."
                    ),
                    references=["https://owasp.org/www-project-secure-headers/"],
                )
            )

        hsts = headers.get("strict-transport-security", "")
        if hsts and "max-age=0" in hsts.replace(" ", ""):
            result.findings.append(
                FindingData(
                    title="Strict-Transport-Security max-age disabled",
                    category="security_headers",
                    severity="low",
                    confidence="medium",
                    source=self.name,
                    target=target.url,
                    endpoint=snapshot.final_url,
                    evidence={"strict-transport-security": hsts},
                    description="Strict-Transport-Security is set with max-age=0, disabling the policy.",
                    impact="Browsers will not enforce HTTPS-only connections.",
                    remediation="Set a positive max-age after confirming HTTPS is fully deployed.",
                )
            )

        return result
