"""Worker metrics endpoint tests (Sprint 5, PRD section 57).

The scan worker is a plain asyncio loop, so it serves its own Prometheus
metrics on port 8000. These tests verify the minimal HTTP endpoint responds
with valid Prometheus exposition text.
"""

from __future__ import annotations

import urllib.error
import urllib.request

from app.services.metrics import set_queue_latency
from app.workers.scan_worker import _start_metrics_server


def test_worker_metrics_endpoint_serves_prometheus():
    set_queue_latency(0.5)
    server = _start_metrics_server(port=0)
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/v1/metrics", timeout=5
        ) as resp:
            body = resp.read().decode("utf-8")
            assert resp.status == 200
            assert "text/plain" in resp.headers["Content-Type"]
            assert "aegisscan_" in body
    finally:
        server.shutdown()
        server.server_close()


def test_worker_health_endpoint():
    server = _start_metrics_server(port=0)
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=5) as resp:
            assert resp.status == 200
            assert "aegisscan-worker" in resp.read().decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()


def test_worker_unknown_path_returns_404():
    server = _start_metrics_server(port=0)
    try:
        port = server.server_address[1]
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/nope", timeout=5)
            raise AssertionError("expected HTTPError")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
    finally:
        server.shutdown()
        server.server_close()
