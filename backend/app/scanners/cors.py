"""CORSScanner — CORS configuration analysis (PRD section 14).

Checks Access-Control-Allow-Origin, Allow-Credentials, and origin reflection.
Deliberately conservative: permissive CORS alone is not treated as a high
finding without additional context (confidence and evidence requirements).
"""

from __future__ import annotations

from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.http_client import build_client, fetch_page
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget

EVIL_ORIGIN = "https://aegisscan-reflector.invalid"


class CORSScanner(Scanner):
    name = "cors"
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

        base_headers = snapshot.headers
        allow_origin = base_headers.get("access-control-allow-origin")
        allow_credentials = base_headers.get("access-control-allow-credentials", "").lower() == "true"

        result.recon = {
            "access-control-allow-origin": allow_origin,
            "access-control-allow-credentials": base_headers.get("access-control-allow-credentials"),
            "access-control-allow-methods": base_headers.get("access-control-allow-methods"),
            "access-control-allow-headers": base_headers.get("access-control-allow-headers"),
        }

        if allow_origin == "*" and allow_credentials:
            result.findings.append(
                FindingData(
                    title="CORS wildcard origin with credentials",
                    category="cors",
                    severity="medium",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint=snapshot.final_url,
                    evidence={
                        "access-control-allow-origin": allow_origin,
                        "access-control-allow-credentials": allow_credentials,
                    },
                    description=(
                        "Access-Control-Allow-Origin is * while Access-Control-Allow-Credentials "
                        "is true, which browsers reject but signals a dangerously permissive setup."
                    ),
                    impact="Cross-origin scripts could read credentialed responses if the browser honors the header.",
                    remediation=(
                        "Never combine a wildcard origin with credentials; enumerate trusted origins instead."
                    ),
                    references=["https://owasp.org/www-community/attacks/CORS_OriginHeaderScrutiny"],
                )
            )

        reflected, reflected_credentials = await self._test_reflection(target)
        if reflected is not None:
            result.recon["reflects_arbitrary_origin"] = reflected
            result.recon["reflected_allow_credentials"] = reflected_credentials
            if reflected and (allow_credentials or reflected_credentials):
                result.findings.append(
                    FindingData(
                        title="CORS reflects arbitrary origin with credentials",
                        category="cors",
                        severity="medium",
                        confidence="medium",
                        source=self.name,
                        target=target.url,
                        endpoint=snapshot.final_url,
                        evidence={
                            "sent_origin": EVIL_ORIGIN,
                            "reflected_origin": reflected,
                            "access-control-allow-credentials": allow_credentials or reflected_credentials,
                        },
                        description=(
                            "The server reflects arbitrary Origin headers combined with "
                            "Access-Control-Allow-Credentials: true."
                        ),
                        impact=(
                            "Any origin could make credentialed cross-origin requests, which "
                            "is exploitable when combined with CSRF-style flows or authenticated state."
                        ),
                        remediation=(
                            "Restrict allowed origins to a trusted allowlist and never reflect "
                            "arbitrary origins together with credentials."
                        ),
                        references=["https://owasp.org/www-community/attacks/CORS_OriginHeaderScrutiny"],
                    )
                )

        return result

    async def _test_reflection(self, target: ValidatedTarget) -> tuple[str | None, bool]:
        """Send a request with an evil Origin and return (reflected ACAO, credentials)."""
        try:
            client = build_client(follow_redirects=False)
            try:
                response = await client.get(target.url, headers={"Origin": EVIL_ORIGIN})
                reflected = response.headers.get("access-control-allow-origin")
                credentials = (
                    response.headers.get("access-control-allow-credentials", "").lower() == "true"
                )
                if reflected and reflected.strip().rstrip("/") == EVIL_ORIGIN:
                    return reflected, credentials
                return None, credentials
            finally:
                await client.aclose()
        except Exception:  # noqa: BLE001
            return None, False
