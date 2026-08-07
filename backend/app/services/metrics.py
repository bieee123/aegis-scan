"""Observability metrics (PRD section 57).

A lightweight Prometheus-compatible metrics registry exposed at ``/api/v1/metrics``
as text/plain (Prometheus exposition format). Metrics collected:

- ``aegisscan_scans_total`` (labels: status)
- ``aegisscan_scan_duration_seconds`` (histogram)
- ``aegisscan_findings_total`` (labels: status)
- ``aegisscan_ai_provider_requests_total`` (labels: provider, result)
- ``aegisscan_ai_fallback_chain_total`` (labels: provider)
- ``aegisscan_scanner_errors_total`` (labels: scanner)
- ``aegisscan_rate_limit_rejections_total`` (labels: bucket)
- ``aegisscan_queue_latency_seconds`` (gauge)

In-memory by design; a future release can swap this for a real OpenTelemetry
exporter without changing the call sites.
"""

from __future__ import annotations

import threading
from collections import defaultdict


class _MetricRegistry:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._counters: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
        self._gauges: dict[tuple[str, tuple[tuple[str, str], ...]], float] = defaultdict(float)
        self._histograms: dict[str, list[float]] = defaultdict(list)
        self._histogram_bounds = [
            0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0,
        ]

    def reset(self) -> None:
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()

    def inc(self, name: str, value: float = 1.0, **labels: str) -> None:
        key = (name, tuple(sorted(labels.items())))
        with self._lock:
            self._counters[key] += value

    def set_gauge(self, name: str, value: float, **labels: str) -> None:
        key = (name, tuple(sorted(labels.items())))
        with self._lock:
            self._gauges[key] = value

    def observe(self, name: str, value: float, **labels: str) -> None:
        key = (name, tuple(sorted(labels.items())))
        with self._lock:
            self._histograms[key].append(value)

    def render_prometheus(self) -> str:
        lines: list[str] = []
        with self._lock:
            for (name, labels), value in sorted(self._counters.items()):
                lines.append(f"# TYPE {name} counter")
                lines.append(f"{name}{_format_labels(labels)} {value:.0f}")
            for (name, labels), value in sorted(self._gauges.items()):
                lines.append(f"# TYPE {name} gauge")
                lines.append(f"{name}{_format_labels(labels)} {value:.6f}")
            for (name, labels), samples in sorted(self._histograms.items()):
                lines.append(f"# TYPE {name} histogram")
                base = name
                count = len(samples)
                total = sum(samples)
                cumulative = 0
                for bound in self._histogram_bounds:
                    cumulative = sum(1 for v in samples if v <= bound)
                    lines.append(
                        f'{base}_bucket{_format_labels((*labels, ("le", str(bound))))} {cumulative}'
                    )
                lines.append(f'{base}_bucket{_format_labels((*labels, ("le", "+Inf")))} {count}')
                lines.append(f"{base}_sum{_format_labels(labels)} {total:.6f}")
                lines.append(f"{base}_count{_format_labels(labels)} {count}")
        return "\n".join(lines)


def _format_labels(labels: tuple[tuple[str, str], ...]) -> str:
    if not labels:
        return ""
    inner = ",".join(f'{k}="{v}"' for k, v in labels)
    return "{" + inner + "}"


registry = _MetricRegistry()


def reset_metrics() -> None:
    registry.reset()


def record_scan_completed(status: str, findings_count: int, duration_seconds: float) -> None:
    registry.inc("aegisscan_scans_total", status=status)
    registry.observe("aegisscan_scan_duration_seconds", duration_seconds)
    registry.inc("aegisscan_findings_total", status=status, value=findings_count)


def record_scan_started() -> None:
    registry.inc("aegisscan_scans_total", status="started")


def record_scanner_error(scanner_name: str) -> None:
    registry.inc("aegisscan_scanner_errors_total", scanner=scanner_name)


def record_ai_attempt(provider: str, result: str) -> None:
    registry.inc("aegisscan_ai_provider_requests_total", provider=provider, result=result)


def record_ai_fallback(provider: str) -> None:
    registry.inc("aegisscan_ai_fallback_chain_total", provider=provider)


def record_rate_limit_rejection(bucket: str) -> None:
    registry.inc("aegisscan_rate_limit_rejections_total", bucket=bucket)


def set_queue_latency(seconds: float) -> None:
    registry.set_gauge("aegisscan_queue_latency_seconds", seconds)


def metrics_prometheus() -> str:
    return registry.render_prometheus()
