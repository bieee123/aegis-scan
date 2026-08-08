"""Pydantic schemas for authentication (Sprint 4)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str | None = Field(default=None, max_length=255)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str | None
    role: str
    theme: str
    locale: str
    created_at: datetime


class UserPreferencesUpdate(BaseModel):
    theme: Literal["light", "dark", "system"] | None = None
    locale: Literal["en", "id", "zh"] | None = None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ClaimRequest(BaseModel):
    """Claim anonymous scans belonging to an anonymous session for the current user."""

    anonymous_session_id: str = Field(min_length=1, max_length=128)


class ClaimResult(BaseModel):
    claimed_scan_ids: list[int]
    remaining_anonymous: int
