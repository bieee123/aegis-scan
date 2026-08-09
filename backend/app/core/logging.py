"""Structured logging with sensitive-data redaction (PRD section 56).

Never log API keys, passwords, JWT secrets, session tokens, authorization
headers, or any credential. This module installs a logging filter that
redacts known-sensitive patterns from every record produced by ``aegisscan``
loggers.

Redaction is applied at the record level (message + args) so even accidental
logging of a secret through ``logger.info("token=%s", token)`` is scrubbed
before it reaches the handler.
"""

from __future__ import annotations

import logging
import re

_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]+")
_AUTHZ_RE = re.compile(r"(?i)\b(authorization)\s*[:=]\s*[^\s,;]+")
_API_KEY_RE = re.compile(r"(?i)\b(api[_-]?key|apikey)\s*[:=]\s*[^\s,;]+")
# JSON bodies, e.g. {"api_key": "sk-..."} or "provider_api_key": "..." in query.
_API_KEY_JSON_RE = re.compile(
    r'(?i)("(?:[a-z0-9_-]*api[_-]?key[a-z0-9_-]*)"\s*:\s*")[^"]{6,}(")'
)
_PASSWORD_RE = re.compile(r"(?i)\b(password|passwd|pwd)\s*[:=]\s*[^\s,;]+")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
_SESSION_RE = re.compile(r"(?i)\b(session[_-]?token|session[_-]?id)\s*[:=]\s*[^\s,;]+")
_SECRET_RE = re.compile(r"(?i)\b(secret[_-]?key|jwt[_-]?secret)\s*[:=]\s*[^\s,;]+")


def redact_sensitive(text: str) -> str:
    """Replace sensitive patterns in a string with a redaction marker."""
    if not text:
        return text
    text = _BEARER_RE.sub("[REDACTED]", text)
    text = _JWT_RE.sub("[REDACTED]", text)
    text = _AUTHZ_RE.sub(r"\1=[REDACTED]", text)
    text = _API_KEY_RE.sub(r"\1=[REDACTED]", text)
    text = _API_KEY_JSON_RE.sub(r"\1[REDACTED]\2", text)
    text = _PASSWORD_RE.sub(r"\1=[REDACTED]", text)
    text = _SESSION_RE.sub(r"\1=[REDACTED]", text)
    text = _SECRET_RE.sub(r"\1=[REDACTED]", text)
    return text


class SensitiveDataFilter(logging.Filter):
    """Scrub secrets from log records before they reach a handler."""

    def filter(self, record: logging.LogRecord) -> bool:
        if record.msg and isinstance(record.msg, str):
            record.msg = redact_sensitive(record.msg)
        if record.args:
            record.args = tuple(redact_sensitive(str(a)) for a in record.args)
        return True


class ContextFormatter(logging.Formatter):
    """Key=value structured formatter tuned for aegisscan log lines.

    Produces ``ts=... level=... logger=... message`` output that stays greppable
    in the deployment's log collector.
    """

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        timestamp = self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z")
        return (
            f"ts={timestamp} level={record.levelname} "
            f"logger={record.name} {msg}"
        )


def configure_logging(*, debug: bool = True, sensitive: bool = True) -> None:
    """Install the aegisscan logging configuration on the root logger."""
    root = logging.getLogger("aegisscan")
    if getattr(root, "_aegisscan_configured", False):
        return
    root.setLevel(logging.DEBUG if debug else logging.INFO)

    formatter = ContextFormatter()
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    if sensitive:
        handler.addFilter(SensitiveDataFilter())
    root.addHandler(handler)
    root.propagate = False
    root._aegisscan_configured = True  # type: ignore[attr-defined]
