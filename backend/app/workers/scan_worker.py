"""Isolated scanner worker (PRD section 54).

When ``SCAN_EXECUTION_MODE=queued`` the API persists scans as QUEUED and this
worker process picks them up, runs the scan pipeline, and persists results.
This separates the FastAPI request path from long-running scanner work:
an API crash or restart never loses a queued scan, and scanning CPU/network
load lives in a dedicated, resource-limited container.

Run via::

    python -m app.workers.scan_worker

The loop is intentionally simple: poll for QUEUED scans in FIFO order, run a
batch, sleep ``scan_worker_poll_interval``. Concurrency is bounded by
``SCAN_MAX_CONCURRENCY`` via ``asyncio.Semaphore``.
"""

from __future__ import annotations

import asyncio
import logging
import signal
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import get_session_factory
from app.core.logging import configure_logging
from app.models import Scan, ScanStatus
from app.services.metrics import metrics_prometheus, set_queue_latency
from app.services.scan_runner import run_scan

logger = logging.getLogger("aegisscan.worker")

_stop = False


class _MetricsHandler(BaseHTTPRequestHandler):
    """Minimal Prometheus + health endpoint for the worker process.

    The worker is a plain asyncio loop, so it serves its own metrics on
    port 8000 (Prometheus scrapes ``worker:8000/api/v1/metrics`` per
    docker/prometheus.yml) without pulling in a full web framework.
    """

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path == "/api/v1/metrics":
            body = metrics_prometheus().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self.path in ("/", "/health"):
            body = b'{"status":"ok","service":"aegisscan-worker"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()

    def log_message(self, fmt, *args) -> None:  # noqa: ARG002 - keep stdout clean
        return None


def _start_metrics_server(port: int = 8000) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("0.0.0.0", port), _MetricsHandler)
    thread = Thread(target=server.serve_forever, daemon=True, name="worker-metrics")
    thread.start()
    logger.info("worker_metrics_server started port=%s", port)
    return server


def _handle_signal(signum, frame) -> None:  # noqa: ARG001
    global _stop
    logger.info("worker_shutdown requested=%s", signum)
    _stop = True


async def _run_batch() -> None:
    settings = get_settings()
    session_factory = get_session_factory()
    now = datetime.now(timezone.utc)

    async with session_factory() as session:
        result = await session.execute(
            select(Scan)
            .where(Scan.status == ScanStatus.QUEUED)
            .order_by(Scan.created_at.asc())
            .limit(settings.scan_worker_batch_size)
        )
        scans = list(result.scalars())
        if not scans:
            return

        for scan in scans:
            set_queue_latency((now - scan.created_at).total_seconds())
            try:
                await run_scan(session, scan.id)
            except Exception as exc:  # noqa: BLE001 - worker must keep going
                logger.error("worker_scan_failed scan_id=%s error=%s", scan.id, exc)
                scan.status = ScanStatus.FAILED
                await session.commit()


async def worker_loop() -> None:
    settings = get_settings()
    semaphore = asyncio.Semaphore(settings.scan_max_concurrency)

    async def _guarded() -> None:
        async with semaphore:
            await _run_batch()

    while not _stop:
        started = time.monotonic()
        try:
            await _guarded()
        except Exception as exc:  # noqa: BLE001 - never die from a bad batch
            logger.exception("worker_batch_error error=%s", exc)
        elapsed = time.monotonic() - started
        wait = max(0.0, settings.scan_worker_poll_interval - elapsed)
        if not _stop:
            await asyncio.sleep(wait)


def main() -> None:
    settings = get_settings()
    configure_logging(debug=settings.debug)
    _start_metrics_server(8000)
    logging.getLogger("aegisscan").info(
        "worker_start mode=%s poll_interval=%s batch=%s",
        settings.scan_execution_mode,
        settings.scan_worker_poll_interval,
        settings.scan_worker_batch_size,
    )
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.add_signal_handler(signal.SIGINT, _handle_signal, signal.SIGINT)
    loop.add_signal_handler(signal.SIGTERM, _handle_signal, signal.SIGTERM)
    try:
        loop.run_until_complete(worker_loop())
    finally:
        loop.close()
    logger.info("worker_stopped")


if __name__ == "__main__":
    main()
