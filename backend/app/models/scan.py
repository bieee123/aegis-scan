"""Scan model (PRD section 37).

Scans carry BOTH `user_id` (nullable) and `anonymous_session_id` (nullable):
- Scans started from the public landing page before login have user_id = NULL
  and an anonymous_session_id tracking the pre-login browser session.
- Once claimed after login, anonymous_session_id is cleared and user_id is set.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.finding import Finding
    from app.models.scan_api_key import ScanApiKey
    from app.models.scan_job import ScanJob
    from app.models.target import Target
    from app.models.user import User


class ScanProfile(str, enum.Enum):
    QUICK = "quick"
    STANDARD = "standard"


class ScanStatus(str, enum.Enum):
    QUEUED = "QUEUED"
    INITIALIZING = "INITIALIZING"
    RECON = "RECON"
    SCANNING = "SCANNING"
    ANALYZING = "ANALYZING"
    GENERATING_REPORT = "GENERATING_REPORT"
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_WARNINGS = "COMPLETED_WITH_WARNINGS"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(primary_key=True)
    target_id: Mapped[int] = mapped_column(
        ForeignKey("targets.id", ondelete="CASCADE"), index=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    anonymous_session_id: Mapped[Optional[str]] = mapped_column(
        String(128), nullable=True, index=True
    )
    profile: Mapped[ScanProfile] = mapped_column(
        Enum(ScanProfile, name="scan_profile"), default=ScanProfile.QUICK, nullable=False
    )
    status: Mapped[ScanStatus] = mapped_column(
        Enum(ScanStatus, name="scan_status"), default=ScanStatus.QUEUED, nullable=False
    )
    security_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    ai_mode: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # AI model selection audit (BYOK / free tier). These record what the user
    # asked for so reports and usage can distinguish free-tier scans from
    # bring-your-own-key scans. The key itself is never stored here.
    ai_model_requested: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    ai_provider_requested: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    ai_key_source: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    recon: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    target: Mapped["Target"] = relationship(back_populates="scans")
    owner: Mapped[Optional["User"]] = relationship(back_populates="scans")
    job: Mapped["ScanJob"] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )
    api_key: Mapped[Optional["ScanApiKey"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan", uselist=False
    )
    findings: Mapped[list["Finding"]] = relationship(
        back_populates="scan", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Scan id={self.id} target_id={self.target_id} status={self.status.value}>"
