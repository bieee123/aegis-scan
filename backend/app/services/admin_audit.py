"""Admin audit trail helper (docs/add_admin_dashboard.md §2.9, FR-037)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AdminAuditLog


async def log_admin_action(
    session: AsyncSession,
    *,
    admin_user_id: int,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
    metadata: dict[str, Any] | None = None,
) -> AdminAuditLog:
    """Append an immutable audit entry (caller commits)."""
    entry = AdminAuditLog(
        admin_user_id=admin_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        meta=metadata,
    )
    session.add(entry)
    await session.flush()
    return entry
