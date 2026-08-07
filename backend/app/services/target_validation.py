"""Target validation and canonicalization (PRD FR-001).

Rules:
- Only http/https schemes are accepted.
- Hostname must be present and syntactically valid.
- Malformed input raises a clear error.
- The target is normalized to a canonical representation (lowercased host,
  explicit default port stripped, trailing slash preserved at root only).
- SSRF protection (PRD section 51): hostname resolution and every resolved
  address is checked against private/reserved ranges and blocked CIDRs.
"""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

from app.core.config import get_settings

ALLOWED_SCHEMES = frozenset({"http", "https"})


class TargetValidationError(ValueError):
    """Raised when a user-supplied target is invalid."""


class SSRFBlockedError(ValueError):
    """Raised when a target resolves to a private/reserved/blocked address."""


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    hostname: str
    scheme: str
    port: int
    path: str


def _normalize_hostname(hostname: str) -> str:
    """Lowercase and strip trailing dot; reject invalid hostnames/empty hosts."""
    hostname = hostname.strip().rstrip(".")
    if not hostname:
        raise TargetValidationError("Target hostname is empty.")
    if len(hostname) > 253:
        raise TargetValidationError("Target hostname is too long.")
    # Validate character set: letters, digits, hyphens, dots, IPv4, or IPv6 bracket form.
    if not (
        all(c.isalnum() or c in "-._" for c in hostname)
    ):
        raise TargetValidationError(f"Target hostname contains invalid characters: {hostname!r}")
    if any(part == "" for part in hostname.split(".")):
        raise TargetValidationError(f"Target hostname has an empty label: {hostname!r}")
    return hostname


def _hostname_is_ip(hostname: str) -> bool:
    try:
        ipaddress.ip_address(hostname)
        return True
    except ValueError:
        return False


def _ip_is_blocked(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    """True when an address is private/reserved/loopback/link-local/multicast
    or falls inside a configured blocked CIDR (PRD section 51)."""
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    ):
        return True
    if ip.is_global is False:
        return True
    for cidr in get_settings().blocked_cidrs:
        try:
            if ip in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


def resolve_host_ips(hostname: str) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    """Resolve a hostname to all its A/AAAA addresses.

    ``socket.getaddrinfo`` returns both families when the resolver is given
    AF_UNSPEC. A resolution failure raises :class:`SSRFBlockedError`.
    """
    try:
        infos = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
    except OSError as exc:
        raise SSRFBlockedError(f"Could not resolve hostname {hostname!r}: {exc}") from exc
    ips: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
    for info in infos:
        try:
            ip = ipaddress.ip_address(info[4][0])
        except ValueError:
            continue
        if ip not in ips:
            ips.append(ip)
    if not ips:
        raise SSRFBlockedError(f"Hostname {hostname!r} resolved to no usable addresses.")
    return ips


def is_private_or_reserved(hostname: str) -> bool:
    """True when the hostname resolves to a private/reserved address (SSRF guard).

    IPv4-literal hosts are checked directly. Hostnames are resolved and every
    returned address is checked — DNS answers pointing any single address at a
    private range cause the whole hostname to be treated as blocked (this is
    the re-validation performed after redirects in ``http_client``).
    """
    if _hostname_is_ip(hostname):
        try:
            ip = ipaddress.ip_address(hostname)
        except ValueError:
            return False
        return _ip_is_blocked(ip)
    try:
        ips = resolve_host_ips(hostname)
    except SSRFBlockedError:
        return True
    return any(_ip_is_blocked(ip) for ip in ips)


def assert_target_safe(hostname: str) -> None:
    """Raise :class:`SSRFBlockedError` when a hostname is blocked.

    This is the SSRF guard used by HTTP scanners both on the initial request
    and, critically, on every redirect hop (PRD section 51: re-check DNS/IP
    after redirects to prevent SSRF bypasses).
    """
    if get_settings().scan_allow_private:
        return
    if is_private_or_reserved(hostname):
        raise SSRFBlockedError(
            f"Target {hostname!r} resolves to a private/reserved address and is blocked."
        )


def validate_target(raw_target: str) -> ValidatedTarget:
    """Validate a raw target string and return its canonical representation."""
    if raw_target is None:
        raise TargetValidationError("No target provided.")
    raw_target = raw_target.strip()
    if not raw_target:
        raise TargetValidationError("Target is empty.")

    # Normalize scheme if missing (default to https, like a browser omnibox).
    if "://" not in raw_target:
        raw_target = f"https://{raw_target}"

    try:
        parsed = urlparse(raw_target)
    except ValueError as exc:
        raise TargetValidationError(f"Malformed URL: {raw_target!r}") from exc

    scheme = parsed.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise TargetValidationError(
            f"Unsupported scheme {scheme!r}; only http and https are allowed."
        )

    hostname = parsed.hostname
    if not hostname:
        raise TargetValidationError(f"URL has no hostname: {raw_target!r}")

    hostname = _normalize_hostname(hostname)

    try:
        port = parsed.port
    except ValueError as exc:
        raise TargetValidationError(f"Invalid port in URL: {raw_target!r}") from exc
    if port is not None and not (1 <= port <= 65535):
        raise TargetValidationError(f"Invalid port: {port}")

    path = parsed.path or "/"
    if parsed.query:
        path = f"{path}?{parsed.query}"

    canonical = (
        f"{scheme}://{hostname}"
        + (f":{port}" if port is not None else "")
        + (path if path != "/" else "/")
    )

    return ValidatedTarget(
        url=canonical,
        hostname=hostname,
        scheme=scheme,
        port=port if port is not None else (443 if scheme == "https" else 80),
        path=path,
    )
