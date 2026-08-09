"""Pydantic schemas for the AI layer.

Per PRD section 42.1, AI analysis is never exposed in public preview mode —
these schemas are only used for full/authenticated responses.
"""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class AiAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int | None
    finding_id: int | None
    analysis_type: str
    provider: str
    model: str | None
    prompt_version: str
    summary: str | None
    impact: str | None
    technical_analysis: str | None
    remediation: str | None
    priority: str | None
    created_at: datetime


class AiStatusOut(BaseModel):
    scan_id: int
    status: str | None
    findings_analyzed: int
    summary: bool
    providers: list[str]


class ProviderUsageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    model: str | None
    requests: int
    successes: int
    failures: int
    rate_limit_hits: int
    tokens_used: int
    date: date


class FreeModelOut(BaseModel):
    """One free-tier dropdown option (backed by a configured server key)."""

    provider: str
    model: str


class ByokProviderModelsOut(BaseModel):
    """BYOK dropdown option: curated models unlockable with a user key."""

    provider: str
    models: list[str]


class AiModelCatalogOut(BaseModel):
    """Catalog + free-tier quota for the landing-page model dropdown."""

    free: list[FreeModelOut]
    byok: list[ByokProviderModelsOut]
    free_quota: dict[str, int]
    my_keys: list[str] = []


class UserApiKeyOut(BaseModel):
    """A provider the current user has saved a key for (never the key)."""

    provider: str


class UserApiKeyCreate(BaseModel):
    """Body for saving/replacing a user's own API key for a provider."""

    provider: str = Field(min_length=1, max_length=64)
    api_key: str = Field(min_length=1, max_length=512)
