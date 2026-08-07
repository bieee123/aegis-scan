"""Unit tests for the deterministic security score (PRD section 21)."""

from __future__ import annotations

from app.rules.security_score import compute_security_score, score_band
from app.scanners.normalization import FindingData


def _finding(severity: str, confidence: str = "high") -> FindingData:
    return FindingData(
        title=f"{severity} finding",
        category="test",
        severity=severity,
        confidence=confidence,
        source="headers",
        target="https://example.com",
    )


class TestComputeSecurityScore:
    def test_clean_system_scores_100(self):
        assert compute_security_score([]) == 100

    def test_info_findings_do_not_penalize(self):
        assert compute_security_score([_finding("info"), _finding("info")]) == 100

    def test_single_high_deducts_10(self):
        assert compute_security_score([_finding("high")]) == 90

    def test_single_critical_deducts_25(self):
        assert compute_security_score([_finding("critical")]) == 75

    def test_medium_and_low(self):
        assert compute_security_score([_finding("medium"), _finding("low")]) == 95

    def test_confidence_weights_deduction(self):
        # High confidence critical deducts 25; low confidence critical deducts 12.5.
        assert compute_security_score([_finding("critical", "high")]) == 75
        assert compute_security_score([_finding("critical", "low")]) == 88
        assert compute_security_score([_finding("critical", "medium")]) == 81

    def test_score_never_negative(self):
        many = [_finding("critical")] * 10
        assert compute_security_score(many) == 0

    def test_accepts_dicts_and_orm_objects(self):
        as_dict = [{"severity": "high", "confidence": "high"}]
        assert compute_security_score(as_dict) == 90

        class Row:
            severity = "high"
            confidence = "high"

        assert compute_security_score([Row()]) == 90

    def test_deterministic(self):
        findings = [_finding("critical"), _finding("high"), _finding("medium")]
        assert compute_security_score(findings) == compute_security_score(findings)


class TestScoreBand:
    def test_bands(self):
        assert score_band(100) == "Excellent"
        assert score_band(90) == "Excellent"
        assert score_band(89) == "Good"
        assert score_band(75) == "Good"
        assert score_band(74) == "Fair"
        assert score_band(60) == "Fair"
        assert score_band(59) == "Poor"
        assert score_band(40) == "Poor"
        assert score_band(39) == "Critical"
        assert score_band(0) == "Critical"

    def test_none_band(self):
        assert score_band(None) == "Unknown"
