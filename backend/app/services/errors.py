"""Error handling and classification (PRD section 58).

Distinguishes Scanner / AI / Network / Target / Configuration / System errors
so the platform can degrade gracefully. A failed scanner must never fail the
whole scan; errors are classified and surfaced as warnings/partial results
rather than a hard scan failure.
"""

from __future__ import annotations

import enum
from typing import Any

from app.nuclei.worker import (
    NucleiRunError,
    NucleiTimeoutError,
    NucleiUnavailableError,
)


class ErrorKind(str, enum.Enum):
    SCANNER = "scanner"
    AI = "ai"
    NETWORK = "network"
    TARGET = "target"
    CONFIGURATION = "configuration"
    SYSTEM = "system"


_SCANNER_ERRORS = (
    NucleiUnavailableError,
    NucleiRunError,
    NucleiTimeoutError,
)
_NETWORK_ERRORS = ("ConnectionError", "TimeoutError", "socket.gaierror", "httpx.ConnectError")
_TARGET_ERRORS = ("TargetValidationError", "SSRFBlockedError", "AuthorizationRequiredError")


def classify_error(exc: BaseException) -> ErrorKind:
    """Classify an exception into a coarse error kind (PRD section 58).

    Classification is intentionally conservative — unknown errors default to
    SYSTEM so operators are alerted rather than silently absorbed.
    """
    name = type(exc).__name__
    module = type(exc).__module__
    full = f"{module}.{name}"

    if isinstance(exc, _SCANNER_ERRORS):
        return ErrorKind.SCANNER
    if isinstance(exc, (ValueError, PermissionError)):
        if any(marker in full for marker in ("target", "ssrf", "authorization")):
            return ErrorKind.TARGET
        return ErrorKind.SYSTEM
    if any(marker in full for marker in _NETWORK_ERRORS):
        return ErrorKind.NETWORK
    if "ConfigurationError" in name or "ConfigError" in name or "config" in module:
        return ErrorKind.CONFIGURATION
    if any(marker in name for marker in ("AI", "Provider", "RateLimit")):
        return ErrorKind.AI
    return ErrorKind.SYSTEM


def error_summary(exc: BaseException) -> dict[str, Any]:
    """A structured, loggable summary of an exception."""
    return {
        "kind": classify_error(exc).value,
        "type": type(exc).__name__,
        "message": str(exc)[:500],
    }
