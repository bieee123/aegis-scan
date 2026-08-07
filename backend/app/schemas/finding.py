"""Pydantic schemas for findings.

Two views (PRD section 3, Sprint 2):
- FindingOut: the full finding, including evidence and remediation. Only
  returned for scans the caller owns.
- FindingPreview: a truncated finding for public teasers — no evidence,
  description, impact, or remediation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    fingerprint: str
    title: str
    category: str
    severity: str
    confidence: str
    source: str
    description: str | None
    impact: str | None
    evidence: dict[str, Any] | None
    remediation: str | None
    cvss_score: float | None
    cvss_vector: str | None
    created_at: datetime


class FindingPreview(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    fingerprint: str
    title: str
    category: str
    severity: str
    confidence: str
    source: str
    cvss_score: float | None
    cvss_vector: str | None
    created_at: datetime
