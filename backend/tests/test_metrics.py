"""Observability metrics tests (PRD section 57)."""

from __future__ import annotations

from app.services.metrics import (
    metrics_prometheus,
    record_ai_attempt,
    record_rate_limit_rejection,
    record_scan_completed,
    record_scanner_error,
    reset_metrics,
)


class TestMetrics:
    def setup_method(self):
        reset_metrics()

    def test_scan_completion_metrics(self):
        record_scan_completed(status="COMPLETED", findings_count=5, duration_seconds=2.5)
        text = metrics_text()
        assert "aegisscan_scans_total" in text
        assert 'aegisscan_scans_total{status="COMPLETED"} 1' in text
        assert "aegisscan_findings_total" in text
        assert "aegisscan_scan_duration_seconds" in text

    def test_scanner_error_metrics(self):
        record_scanner_error("nuclei")
        text = metrics_text()
        assert 'aegisscan_scanner_errors_total{scanner="nuclei"} 1' in text

    def test_ai_attempt_metrics(self):
        record_ai_attempt("openai", "success")
        text = metrics_text()
        assert 'aegisscan_ai_provider_requests_total{provider="openai",result="success"} 1' in text

    def test_rate_limit_rejection_metrics(self):
        record_rate_limit_rejection("scans_per_anonymous")
        text = metrics_text()
        assert 'aegisscan_rate_limit_rejections_total{bucket="scans_per_anonymous"} 1' in text


def metrics_text() -> str:
    return metrics_prometheus()
