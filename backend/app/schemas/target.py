"""Pydantic schemas for targets."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TargetCreate(BaseModel):
    project_id: int
    url: str = Field(..., min_length=1, max_length=2048)
    authorization_confirmed: bool = False


class TargetAuthorizationConfirm(BaseModel):
    confirmed: bool = True
    user_id: int | None = None
    anonymous_session_id: str | None = None


class TargetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    url: str
    hostname: str
    authorization_confirmed: bool
    created_at: datetime
    updated_at: datetime
