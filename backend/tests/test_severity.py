"""Unit tests for deterministic severity resolution (PRD section 20)."""

from __future__ import annotations

from app.rules.severity import (
    max_severity,
    normalize_severity,
    resolve_severity,
    severity_order,
)


class TestNormalizeSeverity:
    def test_canonical_values_pass_through(self):
        assert normalize_severity("info") == "info"
        assert normalize_severity("low") == "low"
        assert normalize_severity("medium") == "medium"
        assert normalize_severity("high") == "high"
        assert normalize_severity("critical") == "critical"

    def test_case_and_whitespace_insensitive(self):
        assert normalize_severity("  MEDIUM ") == "medium"

    def test_aliases_map_to_canonical(self):
        assert normalize_severity("informational") == "info"
        assert normalize_severity("moderate") == "medium"
        assert normalize_severity("important") == "high"

    def test_unknown_returns_none(self):
        assert normalize_severity("severe") is None
        assert normalize_severity(None) is None


class TestMaxSeverity:
    def test_returns_highest(self):
        assert max_severity("low", "critical", "medium") == "critical"
        assert max_severity("info", "high") == "high"

    def test_ignores_none(self):
        assert max_severity(None, "medium") == "medium"
        assert max_severity(None, None) == "info"


class TestResolveSeverity:
    def test_without_cvss_keeps_source(self):
        assert resolve_severity("low") == "low"

    def test_cvss_can_raise_severity(self):
        # Medium source + CVSS 9.0 (critical) -> critical.
        assert resolve_severity("medium", 9.0) == "critical"
        # Low source + CVSS 6.5 (medium) -> medium.
        assert resolve_severity("low", 6.5) == "medium"

    def test_cvss_never_lowers_severity(self):
        # High source + low CVSS -> stays high.
        assert resolve_severity("high", 2.0) == "high"
        assert resolve_severity("critical", 0.0) == "critical"

    def test_invalid_source_defaults_to_info(self):
        assert resolve_severity(None) == "info"
        assert resolve_severity("garbage") == "info"


class TestOrder:
    def test_severity_order_is_low_to_high(self):
        assert severity_order() == ("info", "low", "medium", "high", "critical")
