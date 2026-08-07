"""Finding normalization and deduplication fingerprinting (PRD sections 17, 18).

Every scanner returns raw observations; the normalizer maps them onto the
canonical finding shape. Deduplication fingerprints are computed as:

    sha256(normalized_title + category + target + endpoint + relevant_parameter)

so multiple scanners reporting the same issue collapse to one finding.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from typing import Any, Literal

Severity = Literal["info", "low", "medium", "high", "critical"]
Confidence = Literal["low", "medium", "high"]


@dataclass(slots=True)
class FindingData:
    """Normalized, deduplication-ready finding (pre-persistence)."""

    title: str
    category: str
    severity: Severity
    confidence: Confidence
    source: str
    target: str
    endpoint: str = "/"
    relevant_parameter: str | None = None
    evidence: dict[str, Any] = field(default_factory=dict)
    description: str | None = None
    impact: str | None = None
    remediation: str | None = None
    references: list[str] = field(default_factory=list)
    cvss_vector: str | None = None
    cvss_score: float | None = None

    @property
    def fingerprint(self) -> str:
        return compute_fingerprint(
            normalized_title=self.title.strip().lower(),
            category=self.category.strip().lower(),
            target=self.target.strip().lower(),
            endpoint=(self.endpoint or "/").strip().lower(),
            relevant_parameter=(self.relevant_parameter or "").strip().lower(),
        )

    def to_payload(self) -> dict[str, Any]:
        return {
            "id": str(uuid.uuid4()),
            "fingerprint": self.fingerprint,
            "title": self.title,
            "category": self.category,
            "severity": self.severity,
            "confidence": self.confidence,
            "source": self.source,
            "target": self.target,
            "endpoint": self.endpoint,
            "relevant_parameter": self.relevant_parameter,
            "evidence": self.evidence,
            "description": self.description,
            "impact": self.impact,
            "remediation": self.remediation,
            "references": list(self.references),
            "cvss_vector": self.cvss_vector,
            "cvss_score": self.cvss_score,
        }


def compute_fingerprint(
    *,
    normalized_title: str,
    category: str,
    target: str,
    endpoint: str,
    relevant_parameter: str = "",
) -> str:
    material = "|".join(
        [
            normalized_title,
            category,
            target,
            endpoint,
            relevant_parameter,
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def deduplicate(findings: list[FindingData]) -> list[FindingData]:
    """Drop findings with an identical fingerprint, keeping the first occurrence.

    Duplicate scanners often disagree slightly in severity/confidence; the first
    (highest-priority) source wins and is stored.
    """
    seen: set[str] = set()
    unique: list[FindingData] = []
    for finding in findings:
        if finding.fingerprint in seen:
            continue
        seen.add(finding.fingerprint)
        unique.append(finding)
    return unique
