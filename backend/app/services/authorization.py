"""Authorization confirmation (PRD FR-002).

Before any scan may run, the target must be explicitly marked as authorized.
The confirmation record captures who (user or anonymous session), what target,
when, and that authorization was confirmed. Records are written to the audit
log and the target row is updated.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Scan, Target

logger = logging.getLogger("aegisscan.authorization")


class AuthorizationRequiredError(PermissionError):
    """Raised when a scan is attempted against a target that is not authorized."""


def scan_owned_by(
    scan: Scan,
    *,
    user_id: int | None,
    anonymous_session_id: str | None,
) -> bool:
    """True when the requester may access the full details of a scan.

    Ownership is one of:
    - a logged-in user whose id matches scan.user_id, or
    - the anonymous session (X-Session-Id) that created the scan, or
    - a scan with no recorded owner at all (created before identity wiring).
    """
    if scan.user_id is not None:
        return user_id is not None and scan.user_id == user_id
    if scan.anonymous_session_id is not None:
        return anonymous_session_id is not None and scan.anonymous_session_id == anonymous_session_id
    return True


async def confirm_authorization(
    session: AsyncSession,
    *,
    target_id: int,
    user_id: int | None,
    anonymous_session_id: str | None,
) -> Target:
    """Persist an authorization confirmation for a target.

    The caller must already have validated that the target belongs to them.
    """
    result = await session.execute(select(Target).where(Target.id == target_id))
    target = result.scalar_one_or_none()
    if target is None:
        raise ValueError(f"Target {target_id} does not exist.")

    target.authorization_confirmed = True
    await session.commit()

    logger.info(
        "authorization_confirmed target_id=%s user_id=%s anonymous_session_id=%s at=%s",
        target_id,
        user_id,
        anonymous_session_id,
        datetime.now(timezone.utc).isoformat(),
    )
    return target


async def require_authorization(target: Target) -> None:
    """Raise if the target was never authorized. Used by the scan runner."""
    if not target.authorization_confirmed:
        raise AuthorizationRequiredError(
            f"Target {target.url} has not been authorized for scanning."
        )
