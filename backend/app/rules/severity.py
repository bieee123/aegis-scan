"""Deterministic severity resolution (PRD section 20).

The deterministic engine owns severity:
- A scanner provides a source severity; it is normalized to the fixed
  vocabulary (info/low/medium/high/critical).
- A verified CVSS base score can only RAISE the severity (never lower it).
- AI is explicitly barred from changing authoritative severity; it may only
  add context or re-rank findings with equal severity.

The engine is a pure function so the same finding always resolves identically.
"""

from __future__ import annotations

from app.rules.cvss import rating_from_score

Severity = str

SEVERITY_ORDER: tuple[str, ...] = ("info", "low", "medium", "high", "critical")
_RANK: dict[str, int] = {sev: i for i, sev in enumerate(SEVERITY_ORDER)}

_ALIASES: dict[str, frozenset[str]] = {
    "info": frozenset({"info", "informational", "information", "none", "informatie"}),
    "low": frozenset({"low", "minor", "low severity"}),
    "medium": frozenset({"medium", "moderate", "medium severity"}),
    "high": frozenset({"high", "high severity", "important"}),
    "critical": frozenset({"critical", "critical severity"}),
}

# Map a CVSS qualitative rating onto the finding severity vocabulary.
_RATING_TO_SEVERITY: dict[str, str] = {
    "none": "info",
    "low": "low",
    "medium": "medium",
    "high": "high",
    "critical": "critical",
}


def severity_order() -> tuple[str, ...]:
    """Fixed low-to-high ordering used across the pipeline."""
    return SEVERITY_ORDER


def normalize_severity(value: str | None) -> str | None:
    """Map a raw severity label to the canonical vocabulary, or None if unknown."""
    if value is None:
        return None
    raw = str(value).strip().lower()
    if raw in _RANK:
        return raw
    for canonical, aliases in _ALIASES.items():
        if raw in aliases:
            return canonical
    return None


def severity_from_cvss_rating(rating: str) -> str:
    return _RATING_TO_SEVERITY.get(rating, "info")


def max_severity(*severities: str | None) -> str:
    """Return the highest-ranked severity among the non-null inputs."""
    best = "info"
    for sev in severities:
        canonical = normalize_severity(sev) or "info"
        if _RANK[canonical] > _RANK[best]:
            best = canonical
    return best


def resolve_severity(source_severity: str | None, cvss_score: float | None = None) -> str:
    """Resolve the authoritative severity for a finding.

    Starts from the normalized source severity and raises it to the CVSS band
    when the (verified) base score is higher. Never lowers.
    """
    base = normalize_severity(source_severity) or "info"
    if cvss_score is None:
        return base
    rating = rating_from_score(cvss_score)
    return max_severity(base, severity_from_cvss_rating(rating))
