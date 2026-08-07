"""Context builders for the AI layer (PRD section 28 — cost optimization).

Only sanitized, truncated data reaches a provider: evidence is capped, and
`SummaryContext` carries a compact projection of findings instead of raw
scanner output. This keeps prompts small (fewer tokens) and avoids leaking
verbose evidence into the prompt.
"""

from __future__ import annotations

import json
from typing import Any

from app.ai.base import FindingContext, SummaryContext
from app.rules.severity import normalize_severity, severity_order

EVIDENCE_LIMIT_CHARS = 2000


def _truncate_evidence(evidence: dict[str, Any] | None) -> dict[str, Any]:
    """Return a truncated, JSON-safe copy of the evidence dict."""
    if not evidence:
        return {}
    if not isinstance(evidence, dict):
        return {"value": str(evidence)[:EVIDENCE_LIMIT_CHARS]}
    if len(json.dumps(evidence, default=str)) <= EVIDENCE_LIMIT_CHARS:
        return dict(evidence)
    # Truncate the largest string values until the payload fits.
    safe = dict(evidence)
    while len(json.dumps(safe, default=str)) > EVIDENCE_LIMIT_CHARS:
        candidates = [
            (k, v) for k, v in safe.items() if isinstance(v, str) and len(v) > 40
        ]
        if not candidates:
            safe["_truncated"] = True
            break
        key, value = max(candidates, key=lambda kv: len(kv[1]))
        safe[key] = value[: max(40, len(value) // 2)]
    if len(json.dumps(safe, default=str)) > EVIDENCE_LIMIT_CHARS:
        safe = {k: v for k, v in safe.items() if isinstance(v, (str, int, float, bool)) or v is None}
    return safe


def _severity_value(severity: Any) -> str:
    if isinstance(severity, str):
        return normalize_severity(severity) or "info"
    return normalize_severity(severity.value) if hasattr(severity, "value") else "info"


def build_finding_context(finding: Any) -> FindingContext:
    """Build a FindingContext from a Finding ORM row or FindingData."""
    endpoint = getattr(finding, "endpoint", None) or "/"
    references = list(getattr(finding, "references", None) or [])
    return FindingContext(
        finding_id=getattr(finding, "id", None),
        title=getattr(finding, "title", ""),
        category=getattr(finding, "category", ""),
        severity=_severity_value(getattr(finding, "severity", "info")),
        confidence=_severity_value(getattr(finding, "confidence", "medium")),
        source=getattr(finding, "source", ""),
        endpoint=endpoint,
        description=getattr(finding, "description", None),
        impact=getattr(finding, "impact", None),
        remediation=getattr(finding, "remediation", None),
        references=references,
        evidence=_truncate_evidence(getattr(finding, "evidence", None)),
        cvss_score=getattr(finding, "cvss_score", None),
        cvss_vector=getattr(finding, "cvss_vector", None),
    )


def build_summary_context(
    *,
    target_url: str,
    security_score: int | None,
    status: str,
    findings: list[Any],
    max_findings: int = 40,
) -> SummaryContext:
    """Build a compact SummaryContext (high-value findings only, ordered)."""
    order = {sev: i for i, sev in enumerate(severity_order())}
    ordered = sorted(
        findings, key=lambda f: order[_severity_value(getattr(f, "severity", "info"))], reverse=True
    )
    projection = [
        {
            "title": getattr(f, "title", ""),
            "severity": _severity_value(getattr(f, "severity", "info")),
            "category": getattr(f, "category", ""),
        }
        for f in ordered[:max_findings]
    ]
    return SummaryContext(
        target_url=target_url,
        security_score=security_score,
        status=status,
        findings=projection,
    )


def context_to_prompt_dict(context: Any) -> dict[str, Any]:
    """Serialize a context dataclass to a JSON-safe dict for prompt rendering."""
    from dataclasses import asdict

    return asdict(context)
