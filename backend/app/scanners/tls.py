"""TLSScanner — TLS/certificate analysis (PRD section 15).

Checks HTTPS availability, certificate validity, expiration, hostname match,
issuer, and negotiated TLS version.
"""

from __future__ import annotations

import asyncio
import ssl
from datetime import datetime, timezone
from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget

WEAK_TLS_VERSIONS = {"TLSv1", "TLSv1.1"}


async def _probe_tls(
    hostname: str, port: int
) -> tuple[ssl.SSLContext, dict[str, Any], str | None]:
    """Open a TLS connection and return (context, cert_info, error)."""
    context = ssl.create_default_context()
    try:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(hostname, port, ssl=context),
            timeout=8.0,
        )
    except Exception as exc:  # noqa: BLE001 - surface any connect/TLS failure
        return context, {}, str(exc)

    try:
        ssl_obj = writer.get_extra_info("ssl_object")
        peercert = ssl_obj.getpeercert()
        return context, {"peercert": peercert, "version": ssl_obj.version()}, None
    finally:
        writer.close()
        await writer.wait_closed()


class TLSScanner(Scanner):
    name = "tls"
    version = "0.1.0"

    async def scan(self, target: ValidatedTarget, options: dict[str, Any] | None = None) -> ScanResult:
        result = ScanResult(scanner_name=self.name)
        port = target.port if target.scheme == "https" else 443

        context, cert_info, error = await _probe_tls(target.hostname, port)

        if error:
            result.recon = {"hostname": target.hostname, "port": port, "available": False}
            result.warnings.append(f"TLS handshake failed: {error}")
            if target.scheme == "https":
                result.findings.append(
                    FindingData(
                        title="HTTPS service not reachable",
                        category="transport_security",
                        severity="high",
                        confidence="medium",
                        source=self.name,
                        target=target.url,
                        endpoint="/",
                        evidence={"port": port, "error": error},
                        description=(
                            "The target is configured with an https scheme but the TLS "
                            "handshake failed, so the HTTPS service cannot be reached."
                        ),
                        impact="Users may not be able to reach the service over HTTPS.",
                        remediation=(
                            "Confirm the HTTPS service is running and the certificate is "
                            "correctly deployed on the expected port."
                        ),
                    )
                )
            return result

        peercert: dict[str, Any] = cert_info.get("peercert") or {}
        result.recon = {
            "hostname": target.hostname,
            "port": port,
            "available": True,
            "tls_version": cert_info.get("version"),
            "subject": peercert.get("subject"),
            "issuer": peercert.get("issuer"),
            "serial_number": peercert.get("serialNumber"),
            "not_before": peercert.get("notBefore"),
            "not_after": peercert.get("notAfter"),
        }

        now = datetime.now(timezone.utc)
        not_before = _parse_asn1_time(peercert.get("notBefore"))
        not_after = _parse_asn1_time(peercert.get("notAfter"))

        hostname_match = True
        try:
            context.check_hostname and ssl.match_hostname(peercert, target.hostname)
        except ssl.SSLCertVerificationError:
            hostname_match = False

        if not hostname_match:
            result.findings.append(
                FindingData(
                    title="TLS certificate hostname mismatch",
                    category="tls",
                    severity="high",
                    confidence="medium",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    evidence={"expected_host": target.hostname, "subject": peercert.get("subject")},
                    description="The presented certificate does not match the requested hostname.",
                    impact="Users may see certificate warnings; the identity of the server is not verified.",
                    remediation=(
                        "Issue or install a certificate valid for the requested hostname."
                    ),
                )
            )

        if not_after is not None:
            if not_after < now:
                result.findings.append(
                    FindingData(
                        title="TLS certificate expired",
                        category="tls",
                        severity="high",
                        confidence="high",
                        source=self.name,
                        target=target.url,
                        endpoint="/",
                        evidence={
                            "not_after": peercert.get("notAfter"),
                            "expired_since": not_after.isoformat(),
                        },
                        description="The TLS certificate has expired.",
                        impact="Clients will refuse to trust the connection or show a security warning.",
                        remediation="Renew and redeploy the certificate immediately.",
                    )
                )
            elif (not_after - now).days <= 30:
                result.findings.append(
                    FindingData(
                        title="TLS certificate expiring soon",
                        category="tls",
                        severity="low",
                        confidence="high",
                        source=self.name,
                        target=target.url,
                        endpoint="/",
                        evidence={
                            "not_after": peercert.get("notAfter"),
                            "days_remaining": (not_after - now).days,
                        },
                        description="The TLS certificate will expire within 30 days.",
                        impact="Service availability may be interrupted if the certificate expires.",
                        remediation="Renew the certificate before it expires.",
                    )
                )

        if not_before is not None and now < not_before:
            result.findings.append(
                FindingData(
                    title="TLS certificate not yet valid",
                    category="tls",
                    severity="medium",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    evidence={"not_before": peercert.get("notBefore")},
                    description="The certificate is not valid yet (clock skew or misconfiguration).",
                    impact="Clients may reject the connection as invalid.",
                    remediation="Verify server and certificate clocks are synchronized.",
                )
            )

        tls_version = cert_info.get("version")
        if tls_version in WEAK_TLS_VERSIONS:
            result.findings.append(
                FindingData(
                    title="Weak TLS version negotiated",
                    category="tls",
                    severity="medium",
                    confidence="high",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    evidence={"tls_version": tls_version},
                    description=(
                        f"The server negotiated {tls_version}, which is considered "
                        "outdated and insecure."
                    ),
                    impact="The connection may be vulnerable to known attacks on older TLS versions.",
                    remediation="Disable TLS 1.0/1.1 and require TLS 1.2 or later.",
                )
            )

        return result


def _parse_asn1_time(value: str | None) -> datetime | None:
    """Parse a certificate notBefore/notAfter time string to a timezone-aware datetime."""
    if not value:
        return None
    value = value.strip()
    for fmt in ("%b %d %H:%M:%S %Y %Z", "%Y%m%d%H%M%SZ"):
        try:
            return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None
