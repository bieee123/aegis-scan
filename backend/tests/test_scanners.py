"""Integration tests for scanners against a local HTTP server.

Covers HTTP, Header, Cookie, CORS, and Technology scanners. TLS and DNS
scanners are exercised on their failure paths (they need real network otherwise).
"""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest_asyncio

from app.scanners.cookies import CookieScanner
from app.scanners.cors import CORSScanner
from app.scanners.dns import DNSScanner
from app.scanners.headers import HeaderScanner
from app.scanners.http import HTTPScanner
from app.scanners.technology import TechnologyScanner
from app.scanners.tls import TLSScanner
from app.services.target_validation import validate_target


class Handler(BaseHTTPRequestHandler):
    server_version = "nginx"
    sys_version = "1.24.0"

    def _respond(self):
        origin = self.headers.get("Origin")
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Set-Cookie", "session=abc123; Path=/")
        self.send_header("Set-Cookie", "csrf=xyz; Secure; HttpOnly; SameSite=Strict")
        if origin:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Access-Control-Allow-Credentials", "true")
        self.end_headers()
        body = b"<html><head><title>Local Test</title></head><body>wp-content bootstrap jQuery</body></html>"
        self.wfile.write(body)

    def do_GET(self):
        self._respond()

    def log_message(self, *args):
        pass


@pytest_asyncio.fixture
async def local_target():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    port = server.server_address[1]
    target = validate_target(f"http://127.0.0.1:{port}/")
    yield target
    server.shutdown()
    thread.join()


class TestHTTPScanner:
    async def test_recon_and_no_error(self, local_target):
        result = await HTTPScanner().scan(local_target)
        assert result.error is None
        assert result.recon["status_code"] == 200
        assert "nginx" in result.recon["server"]
        assert result.recon["title"] == "Local Test"

    async def test_plain_http_finding(self, local_target):
        result = await HTTPScanner().scan(local_target)
        titles = [f.title for f in result.findings]
        assert "Plain HTTP service exposed" in titles


class TestHeaderScanner:
    async def test_flags_missing_security_headers(self, local_target):
        result = await HeaderScanner().scan(local_target)
        titles = {f.title for f in result.findings}
        assert "Missing Content-Security-Policy" in titles
        assert "Missing Strict-Transport-Security" in titles
        assert "Missing X-Frame-Options" in titles
        assert all(f.category == "security_headers" for f in result.findings)
        assert all(f.source == "headers" for f in result.findings)


class TestCookieScanner:
    async def test_flags_insecure_cookie(self, local_target):
        result = await CookieScanner().scan(local_target)
        titles = {f.title for f in result.findings}
        assert "Cookie missing Secure flag" in titles
        assert "Cookie missing HttpOnly flag" in titles
        secure_ok = [f for f in result.findings if f.relevant_parameter == "csrf"]
        assert secure_ok == []


class TestCORSScanner:
    async def test_detects_origin_reflection_with_credentials(self, local_target):
        result = await CORSScanner().scan(local_target)
        titles = {f.title for f in result.findings}
        assert "CORS reflects arbitrary origin with credentials" in titles


class TestTechnologyScanner:
    async def test_detects_server_and_technologies(self, local_target):
        result = await TechnologyScanner().scan(local_target)
        techs = {t: v["category"] for t, v in result.recon["technologies"].items()}
        assert "nginx" in techs or any("nginx" in t.lower() for t in techs)
        assert "WordPress" in techs
        assert "Bootstrap" in techs


class TestDNSScanner:
    async def test_unresolvable_hostname_reports_error(self):
        target = validate_target("https://definitely-not-a-real-host-ae9f2.invalid/")
        result = await DNSScanner().scan(target, {})
        assert result.error is not None
        assert result.findings == []


class TestTLSScanner:
    async def test_https_unreachable_over_plain_http(self, local_target):
        https_target = validate_target(f"https://127.0.0.1:{local_target.port}/")
        result = await TLSScanner().scan(https_target)
        titles = {f.title for f in result.findings}
        assert "HTTPS service not reachable" in titles
