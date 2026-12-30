"""Password hashing and JWT helpers (PRD section 42.1, Sprint 4).

Passwords are hashed with PBKDF2-HMAC-SHA256 (stdlib, constant-time compare,
no extra dependency). Access tokens are signed JWT (HS256) carrying the user id
and expiry.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import get_settings

_PBKDF2_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """Return a PBKDF2-HMAC-SHA256 hash string: pbkdf2_sha256$iterations$salt$digest."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS
    )
    return "$".join(
        (
            "pbkdf2_sha256",
            str(_PBKDF2_ITERATIONS),
            base64.b64encode(salt).decode("ascii"),
            base64.b64encode(digest).decode("ascii"),
        )
    )


def verify_password(password: str, stored: str) -> bool:
    """Constant-time verification of a password against a stored hash."""
    try:
        algorithm, iterations, salt_b64, digest_b64 = stored.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, token_version: int = 0) -> str:
    """Issue a signed JWT access token for a user."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "tv": token_version,
        "iat": now,
        "exp": now + timedelta(minutes=settings.auth_token_expire_minutes),
    }
    return jwt.encode(payload, settings.jwt_signing_key, algorithm=settings.jwt_algorithm)


def decode_access_token_claims(token: str) -> dict | None:
    """Validate a token and return its claims, or None when invalid/expired."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.jwt_signing_key, algorithms=[settings.jwt_algorithm]
        )
    except jwt.InvalidTokenError:
        return None
    sub = payload.get("sub")
    if sub is None:
        return None
    try:
        payload["user_id"] = int(sub)
    except (TypeError, ValueError):
        return None
    return payload


def decode_access_token(token: str) -> int | None:
    """Validate a token and return the user id, or None when invalid/expired."""
    payload = decode_access_token_claims(token)
    return payload["user_id"] if payload is not None else None


def token_from_authorization(header: str | None) -> str | None:
    """Extract the Bearer token from an Authorization header, if present."""
    if not header:
        return None
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "bearer" or not value.strip():
        return None
    return value.strip()


def sensitive_token_preview(token: str | None) -> str:
    """A truncated preview for logging — never log raw tokens."""
    if not token:
        return ""
    return f"{token[:6]}…{token[-4:]}"
