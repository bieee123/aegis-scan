"""Ephemeral encrypted storage for bring-your-own-key (BYOK) API keys.

A user may paste their own AI provider key when starting a scan. The key is
encrypted at rest (Fernet, keyed off the app ``secret_key``) in a dedicated
row keyed by ``scan_id`` so it survives both inline and queued execution. It
is deleted as soon as the scan's AI analysis has run and is never stored in
plaintext, never serialized in scan responses, and never logged.
"""

from __future__ import annotations

import base64
import hashlib
import logging
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import Scan, ScanApiKey, UserApiKey

logger = logging.getLogger("aegisscan.byok")

_KEY_SOURCE_FREE = "free"
_KEY_SOURCE_BYOK = "byok"


def _fernet() -> Fernet:
    key = hashlib.sha256(get_settings().secret_key.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def encrypt_api_key(api_key: str) -> str:
    return _fernet().encrypt(api_key.encode("utf-8")).decode("ascii")


def decrypt_api_key(token: str) -> str:
    return _fernet().decrypt(token.encode("ascii")).decode("utf-8")


async def store_api_key(
    session: AsyncSession, scan_id: int, api_key: str
) -> None:
    """Persist an encrypted key for a scan (caller commits)."""
    session.add(
        ScanApiKey(
            scan_id=scan_id,
            api_key_encrypted=encrypt_api_key(api_key),
        )
    )


async def retrieve_api_key(session: AsyncSession, scan_id: int) -> str | None:
    """Return the decrypted key for a scan, or None if missing/undecryptable."""
    row = await session.execute(
        select(ScanApiKey).where(ScanApiKey.scan_id == scan_id)
    )
    stored = row.scalar_one_or_none()
    if stored is None:
        return None
    try:
        return decrypt_api_key(stored.api_key_encrypted)
    except (InvalidToken, ValueError) as exc:
        logger.warning("byok_decrypt_failed scan_id=%s error=%s", scan_id, exc)
        return None


async def discard_api_key(session: AsyncSession, scan_id: int) -> None:
    """Delete the stored key for a scan after analysis (caller commits)."""
    row = await session.execute(
        select(ScanApiKey).where(ScanApiKey.scan_id == scan_id)
    )
    stored = row.scalar_one_or_none()
    if stored is not None:
        await session.delete(stored)


async def save_user_api_key(
    session: AsyncSession, user_id: int, provider: str, api_key: str
) -> None:
    """Upsert the user's saved key for a provider (caller commits)."""
    row = await session.execute(
        select(UserApiKey).where(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == provider,
        )
    )
    stored = row.scalar_one_or_none()
    if stored is not None:
        stored.api_key_encrypted = encrypt_api_key(api_key.strip())
    else:
        session.add(
            UserApiKey(
                user_id=user_id,
                provider=provider,
                api_key_encrypted=encrypt_api_key(api_key.strip()),
            )
        )


async def get_user_api_key(
    session: AsyncSession, user_id: int | None, provider: str
) -> str | None:
    """Return the user's saved (decrypted) key for a provider, or None."""
    if user_id is None:
        return None
    row = await session.execute(
        select(UserApiKey).where(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == provider,
        )
    )
    stored = row.scalar_one_or_none()
    if stored is None:
        return None
    try:
        return decrypt_api_key(stored.api_key_encrypted)
    except (InvalidToken, ValueError) as exc:
        logger.warning(
            "user_api_key_decrypt_failed user_id=%s provider=%s error=%s",
            user_id,
            provider,
            exc,
        )
        return None


async def list_user_api_key_providers(
    session: AsyncSession, user_id: int | None
) -> list[str]:
    """Providers for which the user has saved a key (never the keys)."""
    if user_id is None:
        return []
    rows = await session.execute(
        select(UserApiKey.provider)
        .where(UserApiKey.user_id == user_id)
        .order_by(UserApiKey.provider)
    )
    return list(rows.scalars())


async def delete_user_api_key(
    session: AsyncSession, user_id: int, provider: str
) -> bool:
    """Delete the user's saved key for a provider; True if one was removed."""
    row = await session.execute(
        select(UserApiKey).where(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == provider,
        )
    )
    stored = row.scalar_one_or_none()
    if stored is None:
        return False
    await session.delete(stored)
    return True


async def count_free_scans_today(
    session: AsyncSession,
    *,
    user_id: int | None,
    anonymous_session_id: str | None,
    exclude_scan_id: int | None = None,
) -> int:
    """Number of free-tier scans started today by this owner.

    Free-tier scans are marked with ``ai_key_source == 'free'`` at creation
    time; this DB-backed counter works across workers. ``exclude_scan_id``
    skips the scan being created so the quota check doesn't count the pending
    row that the current request just flushed.
    """
    if user_id is None and not anonymous_session_id:
        return 0
    start = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    stmt = select(Scan.id).where(
        Scan.ai_key_source == _KEY_SOURCE_FREE,
        Scan.created_at >= start,
    )
    if exclude_scan_id is not None:
        stmt = stmt.where(Scan.id != exclude_scan_id)
    if user_id is not None:
        stmt = stmt.where(Scan.user_id == user_id)
    else:
        stmt = stmt.where(Scan.anonymous_session_id == anonymous_session_id)
    rows = await session.execute(stmt)
    return len(rows.all())
