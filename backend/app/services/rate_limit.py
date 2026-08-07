"""Rate limiting (PRD section 53).

In-memory sliding-window counters keyed by (bucket, key). Limits:

- API requests per client key (IP / user / anonymous session).
- Scan creations per user, per anonymous session, and per target.
- Concurrent in-flight scans (global).
- AI provider requests per window.

The limiter is process-local by design: in single-worker production runs this
is a hard enforcement point; in multi-worker deployments a shared store
(Redis) can be swapped in behind the same interface. The concurrent-scan limit
additionally consults the database so it is correct across workers.

All limits read from :class:`Settings` at call time, so tests can tune them by
setting environment variables before ``get_settings`` is first cached.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field

from app.core.config import get_settings


class RateLimitExceededError(Exception):
    """Raised when a rate limit is exceeded.

    ``retry_after_seconds`` tells the caller how long to wait before retrying.
    """

    def __init__(self, bucket: str, limit: int, retry_after_seconds: float) -> None:
        self.bucket = bucket
        self.limit = limit
        self.retry_after_seconds = retry_after_seconds
        super().__init__(
            f"Rate limit exceeded for {bucket}: max {limit} per window. "
            f"Retry after {retry_after_seconds:.0f}s."
        )


@dataclass(slots=True)
class _BucketState:
    hits: deque[float] = field(default_factory=deque)
    lock: threading.Lock = field(default_factory=threading.Lock)


class SlidingWindowLimiter:
    """Thread-safe sliding-window counter per (bucket, key)."""

    def __init__(self) -> None:
        self._buckets: dict[tuple[str, str], _BucketState] = defaultdict(_BucketState)

    def reset(self) -> None:
        self._buckets.clear()

    def allow(self, bucket: str, key: str, *, limit: int, window_seconds: int) -> float:
        """Register a hit and return 0.0 when allowed, else retry-after seconds.

        A limit <= 0 means "unlimited" and always allows.
        """
        if limit <= 0 or window_seconds <= 0:
            return 0.0
        if not key:
            key = "unknown"
        state = self._buckets[(bucket, key)]
        now = time.monotonic()
        with state.lock:
            dq = state.hits
            cutoff = now - window_seconds
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(0.0, dq[0] + window_seconds - now)
                dq.append(now)  # count the rejected hit too so retries keep failing
                return retry_after
            dq.append(now)
            return 0.0

    def counts(self, bucket: str, key: str) -> int:
        state = self._buckets.get((bucket, key))
        if state is None:
            return 0
        with state.lock:
            return len(state.hits)


_limiter = SlidingWindowLimiter()

# Global in-flight scan guard shared across workers *within this process*.
_concurrent_scans = 0
_concurrent_scans_lock = threading.Lock()


def reset_rate_limiter() -> None:
    """Clear all counters (used by tests and by the API on request)."""
    _limiter.reset()
    global _concurrent_scans
    with _concurrent_scans_lock:
        _concurrent_scans = 0


def client_key_for_request(request, *, user_id: int | None = None) -> str:
    """A stable client identity: authenticated user, else anonymous session,
    else remote IP."""
    if user_id is not None:
        return f"user:{user_id}"
    session_id = request.headers.get("X-Session-Id")
    if session_id:
        return f"anon:{session_id}"
    return f"ip:{request.client.host if request.client else 'unknown'}"


def _check(limiter: SlidingWindowLimiter, bucket: str, key: str, limit: int, window: int) -> None:
    retry_after = limiter.allow(bucket, key, limit=limit, window_seconds=window)
    if retry_after > 0:
        raise RateLimitExceededError(bucket, limit, retry_after)


def check_api_rate_limit(request) -> None:
    """General API request limit per client key."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    key = client_key_for_request(request)
    _check(
        _limiter,
        "api",
        key,
        settings.api_rate_limit,
        settings.api_rate_window_seconds,
    )


def check_scan_creation_rate(request, *, user_id: int | None, anonymous_session_id: str | None, target_id: int | None = None) -> None:
    """Enforce per-user, per-anonymous-session, and per-target scan limits."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return

    if user_id is not None:
        _check(
            _limiter,
            "scans_per_user",
            str(user_id),
            settings.scans_per_user_limit,
            settings.scans_per_user_window_seconds,
        )
    if anonymous_session_id:
        _check(
            _limiter,
            "scans_per_anonymous",
            anonymous_session_id,
            settings.scans_per_anonymous_session_limit,
            settings.scans_per_anonymous_session_window_seconds,
        )
    if target_id is not None:
        _check(
            _limiter,
            "scans_per_target",
            str(target_id),
            settings.scans_per_target_limit,
            settings.scans_per_target_window_seconds,
        )


async def check_concurrent_scan_capacity(session) -> None:
    """Refuse to start a scan when the global in-flight limit is reached.

    Combines a process-local counter with a database count of running scans so
    the limit is honoured across workers.
    """
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    if settings.max_concurrent_scans <= 0:
        return

    from sqlalchemy import func, select

    from app.models import Scan, ScanStatus

    active = (
        await session.execute(
            select(func.count(Scan.id)).where(
                Scan.status.in_(
                    [
                        ScanStatus.QUEUED,
                        ScanStatus.INITIALIZING,
                        ScanStatus.RECON,
                        ScanStatus.SCANNING,
                        ScanStatus.ANALYZING,
                        ScanStatus.GENERATING_REPORT,
                    ]
                )
            )
        )
    ).scalar_one()

    with _concurrent_scans_lock:
        in_process = _concurrent_scans

    if active + in_process >= settings.max_concurrent_scans:
        raise RateLimitExceededError(
            "concurrent_scans", settings.max_concurrent_scans, retry_after_seconds=5
        )


def acquire_concurrent_scan_slot() -> None:
    with _concurrent_scans_lock:
        global _concurrent_scans
        _concurrent_scans += 1


def release_concurrent_scan_slot() -> None:
    with _concurrent_scans_lock:
        global _concurrent_scans
        _concurrent_scans = max(0, _concurrent_scans - 1)


def check_ai_rate_limit(provider_name: str) -> None:
    """AI provider request limit per window (global across providers)."""
    settings = get_settings()
    if not settings.rate_limit_enabled:
        return
    _check(
        _limiter,
        "ai_requests",
        provider_name,
        settings.ai_requests_per_window,
        settings.ai_requests_window_seconds,
    )
