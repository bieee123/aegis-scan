"""Pydantic schemas for chat messages."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ChatRole = Literal["user", "assistant", "error", "result"]


class ChatMessageCreate(BaseModel):
    role: ChatRole = "user"
    text: str | None = Field(default=None, max_length=20000)
    status: str | None = Field(default=None, max_length=64)
    scan_id: int | None = None


class ChatMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    text: str | None
    status: str | None
    scan_id: int | None
    created_at: datetime
