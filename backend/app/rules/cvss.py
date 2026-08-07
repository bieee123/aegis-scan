"""CVSS parsing and scoring (PRD sections 20, 21).

A thin wrapper around the official `cvss` package (FIRST methodology,
versions 2.0 / 3.0 / 3.1 / 4.0). We own the policy (rating bands, fallback
behaviour) while the library owns the arithmetic.

Why a dependency instead of a hand-rolled calculator: CVSS 4.0 scoring is
defined by the published MacroVector lookup table (~270 equivalence sets) plus
polynomial interpolation. Re-implementing that faithfully is error-prone, so we
delegate to the canonical implementation and treat "no usable CVSS data" as a
normal condition (returns None), never a crash.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from cvss import CVSS2, CVSS3, CVSS4
from cvss.exceptions import CVSSError

logger = logging.getLogger("aegisscan.rules.cvss")

RATING_NONE = "none"
RATING_LOW = "low"
RATING_MEDIUM = "medium"
RATING_HIGH = "high"
RATING_CRITICAL = "critical"

# CVSS 3.x and 4.0 share the same qualitative rating bands.
SCORE_BANDS: tuple[tuple[float, float, str], ...] = (
    (0.0, 0.0, RATING_NONE),
    (0.1, 3.9, RATING_LOW),
    (4.0, 6.9, RATING_MEDIUM),
    (7.0, 8.9, RATING_HIGH),
    (9.0, 10.0, RATING_CRITICAL),
)


@dataclass(frozen=True)
class CvssResult:
    score: float
    version: str
    vector: str
    rating: str


def rating_from_score(score: float | None) -> str:
    """Map a 0-10 CVSS base score to a qualitative rating."""
    if score is None:
        return RATING_NONE
    for lo, hi, rating in SCORE_BANDS:
        if lo <= score <= hi:
            return rating
    return RATING_NONE


def score_cvss_vector(vector: str | None) -> CvssResult | None:
    """Parse a CVSS vector string and return score, version and rating.

    Returns None when the vector is absent, uses an unknown CVSS version, or is
    malformed. Callers treat None as "no CVSS data" and fall back to the source
    severity without error.
    """
    if not vector:
        return None
    vector = vector.strip()
    try:
        if vector.startswith("CVSS:4.0"):
            score = CVSS4(vector).base_score
            version = "4.0"
        elif vector.startswith("CVSS:3.1") or vector.startswith("CVSS:3.0"):
            score = CVSS3(vector).base_score
            version = "3.1" if vector.startswith("CVSS:3.1") else "3.0"
        elif vector.startswith("CVSS:2"):
            score = CVSS2(vector).base_score
            version = "2.0"
        else:
            logger.warning("cvss_unknown_version vector=%r", vector[:64])
            return None
    except CVSSError as exc:
        logger.debug("cvss_parse_failed vector=%r error=%s", vector[:64], exc)
        return None
    except Exception as exc:  # noqa: BLE001 - library may raise on odd input
        logger.debug("cvss_unexpected_error vector=%r error=%s", vector[:64], exc)
        return None

    if score is None:
        return None
    score = round(float(score), 1)
    return CvssResult(score=score, version=version, vector=vector, rating=rating_from_score(score))
