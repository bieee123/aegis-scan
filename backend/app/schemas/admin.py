"""Pydantic schemas for the super admin dashboard (FR-028..FR-037)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class AdminUserUpdate(BaseModel):
    status: Literal["active", "suspended"] | None = None
    role: Literal["USER", "ADMIN", "SUPER_ADMIN"] | None = None
