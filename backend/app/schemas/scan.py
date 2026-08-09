"""Pydantic schemas for scans."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.scan import ScanProfile


class ScanCreate(BaseModel):
    target_id: int
    profile: ScanProfile = ScanProfile.QUICK
    user_id: int | None = None
    anonymous_session_id: str | None = Field(default=None, max_length=128)
    # Optional AI model selection (see AiModelSelectionOut / landing dropdown).
    # provider + model name the requested analysis; api_key is the user's own
    # bring-your-own-key (encrypted at rest, never persisted in scans).
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=128)
    api_key: str | None = Field(default=None, max_length=512)


class AnonymousScanCreate(BaseModel):
    """Create an anonymous scan directly from a URL (public landing page)."""

    url: str = Field(min_length=1, max_length=2048)
    profile: ScanProfile = ScanProfile.QUICK
    anonymous_session_id: str = Field(min_length=1, max_length=128)
    authorization_confirmed: bool = True
    provider: str | None = Field(default=None, max_length=64)
    model: str | None = Field(default=None, max_length=128)
    api_key: str | None = Field(default=None, max_length=512)


class ScanJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    scan_id: int
    status: str
    progress: int
    current_stage: str | None
    stages: list[dict[str, Any]] | None
    message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ScanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_id: int
    user_id: int | None
    anonymous_session_id: str | None
    profile: ScanProfile
    status: str
    security_score: int | None
    ai_mode: str | None
    ai_model_requested: str | None
    ai_provider_requested: str | None
    ai_key_source: str | None
    recon: dict[str, Any] | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ScanPreview(BaseModel):
    """Public, sanitized scan summary for the landing page and teasers.

    Omits raw recon (headers, cookies, TLS details) and ownership fields.
    `recon_teaser` carries only the high-level picture: server, status code,
    page title, and detected technologies.
    """

    id: int
    target_id: int
    profile: ScanProfile
    status: str
    security_score: int | None
    ai_mode: str | None
    recon_teaser: dict[str, Any] | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
