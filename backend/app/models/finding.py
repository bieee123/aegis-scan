"""Finding model (PRD section 38).

Evidence is stored as a JSONB column; severity/confidence as enums so the
deterministic severity engine can rely on a fixed vocabulary.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.scan import Scan


class Severity(str, enum.Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Confidence(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(
        ForeignKey("scans.id", ondelete="CASCADE"), index=True
    )
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)
    title: Mapped[str] = mapped_column(String(512))
    category: Mapped[str] = mapped_column(String(128), index=True)
    severity: Mapped[Severity] = mapped_column(Enum(Severity, name="severity"), nullable=False)
    confidence: Mapped[Confidence] = mapped_column(
        Enum(Confidence, name="confidence"), nullable=False
    )
    source: Mapped[str] = mapped_column(String(128))
    description: Mapped[str | None] = mapped_column(Text)
    impact: Mapped[str | None] = mapped_column(Text)
    evidence: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    remediation: Mapped[str | None] = mapped_column(Text)
    cvss_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    cvss_vector: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    scan: Mapped["Scan"] = relationship(back_populates="findings")

    # Index used to enforce deduplication per scan in the DB as a backstop.
    __table_args__ = (UniqueConstraint("scan_id", "fingerprint", name="uq_finding_scan_fingerprint"),)

    def __repr__(self) -> str:
        return f"<Finding id={self.id} title={self.title!r} severity={self.severity.value}>"
