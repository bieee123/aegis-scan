"""Shared async HTTP client and page snapshot for scanners.

Centralizes timeouts, redirect handling, SSRF guards, and standard headers so
all HTTP-based scanners behave alike.

SSRF (PRD section 51): redirects are followed manually rather than letting the
HTTP client auto-follow them. Every hop — including the Location header of a
3xx response — is re-validated with :func:`assert_target_safe`, which re-resolves
DNS and checks each address against private/reserved ranges. This prevents the
classic SSRF bypass where an external server redirects the scanner to an
internal address.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings
from app.services.target_validation import (
    SSRFBlockedError,
    assert_target_safe,
)

DEFAULT_USER_AGENT = (
    "AegisScan/0.1 (authorized-security-scanner; security-assessment)"
)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)

REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})


def _cookie_to_dict(cookie) -> dict[str, str]:
    """Convert a http.cookiejar.Cookie to a plain dict for scanners."""
    rest = getattr(cookie, "_rest", {}) or {}
    return {
        "name": cookie.name,
        "value": cookie.value,
        "domain": cookie.domain,
        "path": cookie.path,
        "secure": bool(cookie.secure),
        "http_only": bool(cookie.has_nonstandard_attr("HttpOnly")),
        "samesite": rest.get("SameSite"),
        "expires": cookie.expires,
        "max_age": rest.get("Max-Age"),
    }


@dataclass(slots=True)
class PageSnapshot:
    url: str
    final_url: str
    status_code: int | None
    http_version: str | None
    headers: dict[str, str]
    cookies: list[dict[str, str]]
    body: str
    text: str
    title: str | None
    response_time_ms: float
    redirect_chain: list[str] = field(default_factory=list)
    error: str | None = None


def assert_target_not_private(url: str) -> None:
    """Reject targets whose hostname resolves to a private/reserved address.

    Compatible alias around :func:`app.services.target_validation.assert_target_safe`.
    """
    if get_settings().scan_allow_private:
        return
    host = urlparse(url).hostname
    if not host:
        raise SSRFBlockedError(f"Cannot determine hostname for {url!r}")
    assert_target_safe(host)


def build_client(follow_redirects: bool = True) -> httpx.AsyncClient:
    settings = get_settings()
    return httpx.AsyncClient(
        timeout=httpx.Timeout(settings.scan_request_timeout),
        follow_redirects=follow_redirects,
        max_redirects=settings.scan_max_redirects,
        headers={"User-Agent": DEFAULT_USER_AGENT, "Accept": "*/*"},
        verify=True,
    )


def _next_hop(url: str, response: httpx.Response) -> str | None:
    """Resolve the next redirect URL from a 3xx response, or None."""
    location = response.headers.get("location")
    if not location:
        return None
    return urljoin(str(url), location)


async def fetch_page(url: str, follow_redirects: bool = True) -> PageSnapshot:
    """Fetch a page and return a normalized snapshot safe for scanners to use.

    Redirects are walked manually. Each hop's hostname is re-validated before
    the request is issued (SSRF protection after redirects, PRD section 51).
    """
    settings = get_settings()
    chain: list[str] = []
    current = url

    # Manual redirect walk with per-hop SSRF validation.
    client = build_client(follow_redirects=False)
    try:
        for _ in range(settings.scan_max_redirects + 1):
            assert_target_not_private(current)
            start = __import__("time").perf_counter()
            response = await client.get(current)
            elapsed_ms = (__import__("time").perf_counter() - start) * 1000.0

            if (
                follow_redirects
                and response.status_code in REDIRECT_STATUSES
                and len(chain) < settings.scan_max_redirects
            ):
                nxt = _next_hop(current, response)
                if nxt is None:
                    break
                chain.append(str(response.url))
                current = nxt
                continue

            chain.append(str(response.url))

            try:
                text = response.text
            except Exception:
                text = ""

            title_match = TITLE_RE.search(text[:20000])
            title = title_match.group(1).strip() if title_match else None

            return PageSnapshot(
                url=str(response.url),
                final_url=str(response.url),
                status_code=response.status_code,
                http_version=response.http_version,
                headers={k.lower(): v for k, v in response.headers.items()},
                cookies=[_cookie_to_dict(c) for c in response.cookies.jar],
                body=text,
                text=text,
                title=title,
                response_time_ms=round(elapsed_ms, 2),
                redirect_chain=chain,
            )
    except SSRFBlockedError as exc:
        return PageSnapshot(
            url=url,
            final_url=url,
            status_code=None,
            http_version=None,
            headers={},
            cookies=[],
            body="",
            text="",
            title=None,
            response_time_ms=0.0,
            redirect_chain=chain,
            error=f"SSRF blocked: {exc}",
        )
    except httpx.HTTPError as exc:
        return PageSnapshot(
            url=url,
            final_url=url,
            status_code=None,
            http_version=None,
            headers={},
            cookies=[],
            body="",
            text="",
            title=None,
            response_time_ms=0.0,
            redirect_chain=chain,
            error=str(exc),
        )
    finally:
        await client.aclose()
