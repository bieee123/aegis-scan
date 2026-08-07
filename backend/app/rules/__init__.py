"""Deterministic rules engine (PRD sections 19-21).

Pure functions only: the same inputs always produce the same outputs. This is
the part of the pipeline that must never vary between runs — AI can add
context, but it can never change authoritative severity or the score.
"""

from app.rules.cvss import CvssResult, rating_from_score, score_cvss_vector
from app.rules.security_score import (
    SEVERITY_DEDUCTION,
    compute_security_score,
    score_band,
)
from app.rules.severity import normalize_severity, resolve_severity, severity_order

__all__ = [
    "CvssResult",
    "SEVERITY_DEDUCTION",
    "compute_security_score",
    "normalize_severity",
    "rating_from_score",
    "resolve_severity",
    "score_band",
    "score_cvss_vector",
    "severity_order",
]
