"""Deterministic security score (PRD section 21).

The score is a 0-100 integer derived only from deterministic signals, so two
runs over identical findings always produce identical scores. The AI layer can
annotate the report but cannot alter this number.

Formula (documented so it is auditable):
    score = 100
        - 25 per critical finding
        - 10 per high finding
        -  4 per medium finding
        -  1 per low finding
        (informational findings never penalize)
    each deduction is weighted by confidence: high 1.0, medium 0.75, low 0.5
    score = clamp(round(score), 0, 100)

Bands: 90-100 Excellent, 75-89 Good, 60-74 Fair, 40-59 Poor, 0-39 Critical.
"""

from __future__ import annotations

from typing import Any

from app.rules.severity import normalize_severity

SEVERITY_DEDUCTION: dict[str, float] = {
    "info": 0.0,
    "low": 1.0,
    "medium": 4.0,
    "high": 10.0,
    "critical": 25.0,
}

CONFIDENCE_WEIGHT: dict[str, float] = {"low": 0.5, "medium": 0.75, "high": 1.0}

SCORE_BANDS: tuple[tuple[int, int, str], ...] = (
    (90, 100, "Excellent"),
    (75, 89, "Good"),
    (60, 74, "Fair"),
    (40, 59, "Poor"),
    (0, 39, "Critical"),
)


def _confidence_weight(confidence: str | None) -> float:
    normalized = (confidence or "medium").strip().lower()
    return CONFIDENCE_WEIGHT.get(normalized, 0.75)


def _severity_of(finding: Any) -> str:
    if isinstance(finding, dict):
        return normalize_severity(finding.get("severity")) or "info"
    value = getattr(finding, "severity", None)
    if isinstance(value, str):
        return normalize_severity(value) or "info"
    return normalize_severity(value.value) if value is not None and hasattr(value, "value") else "info"


def _confidence_of(finding: Any) -> str | None:
    if isinstance(finding, dict):
        return finding.get("confidence")
    value = getattr(finding, "confidence", None)
    return value.value if value is not None and hasattr(value, "value") else value


def compute_security_score(findings: list[Any]) -> int:
    """Compute the deterministic security score for a set of findings."""
    score = 100.0
    for finding in findings:
        severity = _severity_of(finding)
        deduction = SEVERITY_DEDUCTION.get(severity, 0.0)
        if deduction == 0.0:
            continue
        score -= deduction * _confidence_weight(_confidence_of(finding))
    return int(round(max(0.0, min(100.0, score))))


def score_band(score: int | None) -> str:
    """Map a 0-100 score to its qualitative band."""
    if score is None:
        return "Unknown"
    for lo, hi, band in SCORE_BANDS:
        if lo <= score <= hi:
            return band
    return "Unknown"
