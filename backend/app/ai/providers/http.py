"""Shared HTTP plumbing for cloud/local providers.

Every provider maps transport + HTTP status failures onto the typed ProviderError
hierarchy so the AIManager fallback chain can decide whether to retry or move on.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from app.ai.base import (
    AuthError,
    ProviderConnection,
    ProviderError,
    ProviderTimeout,
    RateLimitError,
    ServerError,
)

logger = logging.getLogger("aegisscan.ai.http")

# Status codes the chain treats as terminal (no point retrying the same provider).
RATE_LIMIT_STATUSES = frozenset({429})
AUTH_STATUSES = frozenset({401, 403})


def classify_status(provider: str, status_code: int, detail: str = "") -> ProviderError:
    if status_code in RATE_LIMIT_STATUSES:
        return RateLimitError(f"{provider} rate limited (HTTP {status_code}). {detail}".strip())
    if status_code in AUTH_STATUSES:
        return AuthError(f"{provider} rejected credentials (HTTP {status_code}). {detail}".strip())
    if status_code >= 500:
        return ServerError(f"{provider} server error (HTTP {status_code}). {detail}".strip())
    return ProviderError(f"{provider} request failed (HTTP {status_code}). {detail}".strip())


def map_http_error(provider: str, exc: Exception) -> ProviderError:
    if isinstance(exc, httpx.TimeoutException):
        return ProviderTimeout(f"{provider} timed out: {exc}")
    if isinstance(exc, (httpx.ConnectError, httpx.ConnectTimeout)):
        return ProviderConnection(f"{provider} connection failed: {exc}")
    if isinstance(exc, httpx.TransportError):
        return ProviderConnection(f"{provider} transport error: {exc}")
    if isinstance(exc, ProviderError):
        return exc
    return ProviderError(f"{provider} request error: {exc}")


async def post_json(
    provider: str,
    client: httpx.AsyncClient,
    url: str,
    *,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> dict[str, Any]:
    """POST JSON, map failures to typed errors, return parsed JSON body."""
    try:
        response = await client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        raise map_http_error(provider, exc) from exc

    if response.status_code >= 400:
        snippet = response.text[:300]
        raise classify_status(provider, response.status_code, snippet)

    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError(f"{provider} returned non-JSON response: {exc}") from exc
