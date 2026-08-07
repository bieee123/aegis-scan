"""SSRF protection tests (PRD section 51).

Covers hostname/IP validation, private-range blocking, cloud metadata
endpoints, and — critically — re-validation of DNS/IP after redirects.

NOTE: conftest.py enables SCAN_ALLOW_PRIVATE for integration servers on
127.0.0.1. These tests explicitly override that flag to exercise the guard.
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.core.config import get_settings
from app.scanners.http_client import SSRFBlockedError as HttpSSRFBlockedError
from app.scanners.http_client import fetch_page
from app.services.target_validation import (
    SSRFBlockedError,
    assert_target_safe,
    is_private_or_reserved,
    resolve_host_ips,
    validate_target,
)


@pytest.fixture
def strict_ssrf(monkeypatch):
    """Force scan_allow_private=False so the SSRF guard is active."""
    settings = get_settings()
    monkeypatch.setattr(settings, "scan_allow_private", False)
    return settings


class TestIPClassification:
    def test_loopback_literal_blocked(self):
        assert is_private_or_reserved("127.0.0.1") is True

    def test_private_rfc1918_blocked(self):
        assert is_private_or_reserved("10.0.0.1") is True
        assert is_private_or_reserved("172.16.0.1") is True
        assert is_private_or_reserved("192.168.1.1") is True

    def test_link_local_blocked(self):
        assert is_private_or_reserved("169.254.169.254") is True

    def test_ipv6_loopback_blocked(self):
        assert is_private_or_reserved("::1") is True

    def test_public_ip_allowed(self):
        assert is_private_or_reserved("93.184.216.34") is False

    def test_custom_blocked_cidr(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "ssrf_blocked_cidrs", "203.0.113.0/24")
        assert is_private_or_reserved("203.0.113.7") is True


class TestDNSResolution:
    def test_resolve_localhost(self):
        ips = resolve_host_ips("localhost")
        assert ips
        assert any(ip.is_loopback for ip in ips)

    def test_resolve_failure_raises(self):
        with pytest.raises(SSRFBlockedError):
            resolve_host_ips("nonexistent.invalid.doesnotexist")

    def test_hostname_resolving_to_private_blocked(self):
        # localhost resolves to 127.0.0.1 / ::1 -> must be flagged.
        assert is_private_or_reserved("localhost") is True


class TestAssertTargetSafe:
    def test_private_hostname_raises(self, strict_ssrf):
        with pytest.raises(SSRFBlockedError):
            assert_target_safe("127.0.0.1")

    def test_public_hostname_passes(self, strict_ssrf):
        assert_target_safe("93.184.216.34")

    def test_scan_allow_private_opt_out(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "scan_allow_private", True)
        assert_target_safe("127.0.0.1")  # no raise


class TestAssertTargetNotPrivate:
    def test_missing_hostname_raises(self, strict_ssrf):
        from app.scanners.http_client import assert_target_not_private

        with pytest.raises(HttpSSRFBlockedError):
            assert_target_not_private("https:///path-only")

    def test_cloud_metadata_url_blocked(self, strict_ssrf):
        from app.scanners.http_client import assert_target_not_private

        with pytest.raises(HttpSSRFBlockedError):
            assert_target_not_private("http://169.254.169.254/latest/meta-data/")


class TestValidateTargetSSRF:
    def test_private_ip_target_still_validates(self):
        # validate_target is syntactic; SSRF is enforced at scan/fetch time.
        validated = validate_target("http://127.0.0.1:8080/app")
        assert validated.hostname == "127.0.0.1"
        assert validated.port == 8080
        assert validated.path == "/app"


class _PlainHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"<html><head><title>ok</title></head></html>")

    def log_message(self, *args):
        pass


class _RedirectToMetadataHandler(BaseHTTPRequestHandler):
    """A public-looking endpoint that redirects the scanner to 169.254.169.254."""

    def do_GET(self):
        self.send_response(302)
        self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
        self.end_headers()

    def log_message(self, *args):
        pass


class _RedirectToLocalhostHandler(BaseHTTPRequestHandler):
    """Redirects to 127.0.0.1 — the classic SSRF redirect bypass."""

    def do_GET(self):
        self.send_response(301)
        self.send_header("Location", "http://127.0.0.1:9/secret")
        self.end_headers()

    def log_message(self, *args):
        pass


def _start_server(handler_cls) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class TestRedirectSSRFBypass:
    """Redirect-based SSRF bypass attempts must be blocked (PRD 51 re-check)."""

    async def test_redirect_to_metadata_endpoint_blocked(self, strict_ssrf):
        server = _start_server(_RedirectToMetadataHandler)
        try:
            port = server.server_address[1]
            snapshot = await fetch_page(f"http://127.0.0.1:{port}/start")
            assert snapshot.error is not None
            assert "SSRF" in snapshot.error
        finally:
            server.shutdown()

    async def test_redirect_to_localhost_blocked(self, strict_ssrf):
        server = _start_server(_RedirectToLocalhostHandler)
        try:
            port = server.server_address[1]
            snapshot = await fetch_page(f"http://127.0.0.1:{port}/start")
            assert snapshot.error is not None
            assert "SSRF" in snapshot.error
        finally:
            server.shutdown()

    async def test_fetch_private_target_blocked(self, strict_ssrf):
        server = _start_server(_PlainHandler)
        try:
            port = server.server_address[1]
            snapshot = await fetch_page(f"http://127.0.0.1:{port}/")
            assert snapshot.error is not None
            assert "SSRF" in snapshot.error
        finally:
            server.shutdown()
