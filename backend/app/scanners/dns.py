"""DNSScanner — DNS recon (PRD section 11, DNS row).

Queries A, AAAA, CNAME, MX, TXT and NS records asynchronously. Resolution
failures are reported as warnings, never as findings.
"""

from __future__ import annotations

from typing import Any

import dns.asyncresolver
import dns.exception
import dns.resolver

from app.scanners.base import Scanner, ScanResult
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget

QUERY_TYPES = ("A", "AAAA", "CNAME", "MX", "TXT", "NS")


def _records_to_str(answers) -> list[str]:
    out: list[str] = []
    for answer in answers:
        for rrset in answer:
            out.append(rrset.to_text())
    return out


class DNSScanner(Scanner):
    name = "dns"
    version = "0.1.0"

    async def scan(self, target: ValidatedTarget, options: dict[str, Any] | None = None) -> ScanResult:
        result = ScanResult(scanner_name=self.name)
        resolver = dns.asyncresolver.Resolver()
        resolver.timeout = 5.0
        resolver.lifetime = 8.0

        records: dict[str, list[str]] = {}
        for qtype in QUERY_TYPES:
            try:
                answers = await resolver.resolve(target.hostname, qtype)
                records[qtype] = _records_to_str(answers)
            except (dns.exception.DNSException, dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
                records[qtype] = []

        if not any(records.values()):
            result.error = f"DNS resolution failed for {target.hostname}"
            return result

        result.recon = {
            "hostname": target.hostname,
            "records": records,
            "ipv4": records.get("A", []),
            "ipv6": records.get("AAAA", []),
        }

        if not records.get("A") and not records.get("AAAA"):
            result.findings.append(
                FindingData(
                    title="No A/AAAA records found",
                    category="dns",
                    severity="info",
                    confidence="medium",
                    source=self.name,
                    target=target.url,
                    endpoint="/",
                    evidence={"records": records},
                    description=(
                        f"No IPv4 or IPv6 address records were found for {target.hostname}."
                    ),
                )
            )

        return result
