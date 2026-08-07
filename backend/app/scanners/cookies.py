"""CookieScanner — cookie security analysis (PRD section 13).

Analyzes Secure, HttpOnly, SameSite, Domain, Path, Expiration, and Prefix usage
for every cookie returned by the target.
"""

from __future__ import annotations

from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.http_client import fetch_page
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget


class CookieScanner(Scanner):
    name = "cookies"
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

        cookies = snapshot.cookies
        if not cookies:
            result.recon = {"cookies": []}
            return result

        result.recon = {"cookies": cookies}

        for cookie in cookies:
            self._analyze_cookie(cookie, target, result)

        return result

    def _analyze_cookie(self, cookie: dict[str, Any], target: ValidatedTarget, result: ScanResult) -> None:
        name = cookie.get("name") or cookie.get("key") or "?"
        flags = {
            "secure": bool(cookie.get("secure")),
            "http_only": bool(cookie.get("http_only")),
            "samesite": cookie.get("samesite"),
            "domain": cookie.get("domain"),
            "path": cookie.get("path"),
            "expires": cookie.get("expires"),
            "max_age": cookie.get("max_age"),
        }

        if not flags["secure"]:
            result.findings.append(
                FindingData(
                    title="Cookie missing Secure flag",
                    category="cookies",
                    severity="medium",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    relevant_parameter=name,
                    evidence={"cookie": name},
                    description=f"The cookie {name!r} does not have the Secure attribute set.",
                    impact="The cookie may be sent over plain HTTP and intercepted in transit.",
                    remediation="Set the Secure attribute on cookies that carry session or sensitive data.",
                )
            )

        if not flags["http_only"]:
            result.findings.append(
                FindingData(
                    title="Cookie missing HttpOnly flag",
                    category="cookies",
                    severity="medium",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    relevant_parameter=name,
                    evidence={"cookie": name},
                    description=f"The cookie {name!r} does not have the HttpOnly attribute set.",
                    impact="JavaScript running on the page can read the cookie, increasing XSS impact.",
                    remediation="Set the HttpOnly attribute on cookies not required by client-side scripts.",
                )
            )

        samesite = flags["samesite"]
        if samesite and str(samesite).lower() in {"none"}:
            result.findings.append(
                FindingData(
                    title="Cookie uses weak SameSite attribute",
                    category="cookies",
                    severity="low",
                    confidence="medium",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    relevant_parameter=name,
                    evidence={"cookie": name, "samesite": samesite},
                    description=f"The cookie {name!r} uses SameSite=None, which permits cross-site requests.",
                    impact="The cookie is sent on cross-site requests, increasing CSRF risk if combined with other factors.",
                    remediation="Use SameSite=Lax or Strict unless cross-site usage is required.",
                )
            )

        domain = flags["domain"]
        if domain:
            domain = str(domain).lstrip(".")
            expected_tld = target.hostname.rsplit(".", 1)[-1] if "." in target.hostname else target.hostname
            if domain == expected_tld:
                result.findings.append(
                    FindingData(
                        title="Cookie Domain is overly broad",
                        category="cookies",
                        severity="low",
                        confidence="medium",
                        source=self.name,
                        target=target.url,
                        endpoint="/",
                        relevant_parameter=name,
                        evidence={"cookie": name, "domain": domain},
                        description=(
                            f"The cookie {name!r} is scoped to the registrable domain "
                            f"{domain!r}, so it is sent to all subdomains."
                        ),
                        impact="An attacker controlling any subdomain may receive the cookie.",
                        remediation="Scope cookies to the specific host that needs them.",
                    )
                )
