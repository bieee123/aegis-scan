"""Authentication endpoints (Sprint 4, PRD sections 42.1).

- POST /auth/register — create an account.
- POST /auth/login — exchange credentials for a JWT access token.
- POST /auth/claim — attach anonymous scans (by anonymous_session_id) to the
  authenticated user, clearing the anonymous session (PRD section 37).
- GET /auth/me — current user profile.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models import AiProviderUsage, ChatMessage, Scan, User, UserRole
from app.schemas.auth import (
    ClaimRequest,
    ClaimResult,
    TokenOut,
    UserLogin,
    UserOut,
    UserPreferencesUpdate,
    UserRegister,
)
from app.services.security import (
    create_access_token,
    decode_access_token_claims,
    hash_password,
    token_from_authorization,
    verify_password,
)

logger = logging.getLogger("aegisscan.auth")

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


async def get_current_user(
    session: AsyncSession = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> User:
    """Resolve the authenticated user from the Authorization Bearer token."""
    token = token_from_authorization(authorization)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header.",
        )
    claims = decode_access_token_claims(token)
    if claims is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
    user = await session.get(User, claims["user_id"])
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account no longer exists.",
        )
    if int(claims.get("tv", 0)) != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been revoked. Please sign in again.",
        )
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account suspended.",
        )
    return user


async def _authenticate_user(session: AsyncSession, email: str, password: str) -> User | None:
    result = await session.execute(select(User).where(User.email == email.lower()))
    user = result.scalar_one_or_none()
    if user is None or not verify_password(password, user.password_hash):
        return None
    return user


async def _claim_scans(
    session: AsyncSession, user_id: int, anonymous_session_id: str | None
) -> list[int]:
    """Move all scans of an anonymous session to the user (PRD sections 37, 42.1)."""
    if not anonymous_session_id:
        return []
    result = await session.execute(
        select(Scan).where(
            Scan.anonymous_session_id == anonymous_session_id,
            Scan.user_id.is_(None),
        )
    )
    claimed: list[int] = []
    for scan in result.scalars():
        scan.user_id = user_id
        scan.anonymous_session_id = None
        claimed.append(scan.id)
    if claimed:
        await session.flush()
        logger.info(
            "auth_claim user_id=%s anonymous_session_id=%s claimed_scans=%s",
            user_id,
            anonymous_session_id,
            claimed,
        )
    return claimed


async def _claim_chat_messages(
    session: AsyncSession, user_id: int, anonymous_session_id: str | None
) -> int:
    """Move anonymous-session chat messages to the user (PRD section 37)."""
    if not anonymous_session_id:
        return 0
    result = await session.execute(
        select(ChatMessage).where(
            ChatMessage.anonymous_session_id == anonymous_session_id,
            ChatMessage.user_id.is_(None),
        )
    )
    messages = list(result.scalars())
    for message in messages:
        message.user_id = user_id
        message.anonymous_session_id = None
    if messages:
        await session.flush()
        logger.info(
            "auth_claim user_id=%s anonymous_session_id=%s claimed_chat_messages=%s",
            user_id,
            anonymous_session_id,
            len(messages),
        )
    return len(messages)


async def _claim_provider_usage(
    session: AsyncSession, user_id: int, anonymous_session_id: str | None
) -> int:
    """Move anonymous-session AI usage counters to the user, merging any existing rows."""
    if not anonymous_session_id:
        return 0
    result = await session.execute(
        select(AiProviderUsage).where(
            AiProviderUsage.anonymous_session_id == anonymous_session_id,
            AiProviderUsage.user_id.is_(None),
        )
    )
    rows = list(result.scalars())
    for row in rows:
        existing = (
            await session.execute(
                select(AiProviderUsage).where(
                    AiProviderUsage.user_id == user_id,
                    AiProviderUsage.anonymous_session_id.is_(None),
                    AiProviderUsage.provider == row.provider,
                    AiProviderUsage.model == row.model,
                    AiProviderUsage.date == row.date,
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            row.user_id = user_id
            row.anonymous_session_id = None
        else:
            existing.requests += row.requests
            existing.successes += row.successes
            existing.failures += row.failures
            existing.rate_limit_hits += row.rate_limit_hits
            existing.tokens_used += row.tokens_used
            await session.delete(row)
    if rows:
        await session.flush()
        logger.info(
            "auth_claim user_id=%s anonymous_session_id=%s claimed_provider_usage_rows=%s",
            user_id,
            anonymous_session_id,
            len(rows),
        )
    return len(rows)


def _token_response(user: User) -> TokenOut:
    return TokenOut(
        access_token=create_access_token(user.id, user.token_version),
        token_type="bearer",
        user=UserOut.model_validate(user),
    )


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    payload: UserRegister,
    session: AsyncSession = Depends(get_db),
) -> TokenOut:
    result = await session.execute(
        select(User).where(User.email == payload.email.lower())
    )
    if result.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        email=payload.email.lower(),
        password_hash=hash_password(payload.password),
        name=payload.name,
        role=UserRole.USER,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    logger.info("auth_register user_id=%s", user.id)
    return _token_response(user)


@router.post("/login", response_model=TokenOut)
async def login(
    payload: UserLogin,
    session: AsyncSession = Depends(get_db),
) -> TokenOut:
    user = await _authenticate_user(session, payload.email, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    if user.status == "suspended":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account suspended.",
        )
    logger.info("auth_login user_id=%s", user.id)
    return _token_response(user)


@router.post("/claim", response_model=ClaimResult)
async def claim_anonymous_scans(
    payload: ClaimRequest,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ClaimResult:
    claimed = await _claim_scans(session, user.id, payload.anonymous_session_id)
    await _claim_chat_messages(session, user.id, payload.anonymous_session_id)
    await _claim_provider_usage(session, user.id, payload.anonymous_session_id)
    await session.commit()
    remaining = await session.execute(
        select(Scan).where(Scan.anonymous_session_id == payload.anonymous_session_id)
    )
    return ClaimResult(
        claimed_scan_ids=claimed,
        remaining_anonymous=len(list(remaining.scalars())),
    )


@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
async def update_me(
    payload: UserPreferencesUpdate,
    session: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
) -> UserOut:
    if payload.theme is not None:
        user.theme = payload.theme
    if payload.locale is not None:
        user.locale = payload.locale
    await session.commit()
    await session.refresh(user)
    logger.info("auth_update user_id=%s theme=%s locale=%s", user.id, user.theme, user.locale)
    return UserOut.model_validate(user)
