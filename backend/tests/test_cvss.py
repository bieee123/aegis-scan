"""Unit tests for the CVSS wrapper (PRD sections 20, 21)."""

from __future__ import annotations

import pytest

from app.rules.cvss import rating_from_score, score_cvss_vector


class TestScoreCvssVector:
    def test_cvss31_known_vector(self):
        # Log4Shell (CVE-2021-44228) published CVSS 3.1 = 10.0.
        result = score_cvss_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H")
        assert result is not None
        assert result.score == 10.0
        assert result.version == "3.1"
        assert result.rating == "critical"

    def test_cvss31_medium_vector(self):
        result = score_cvss_vector("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:N/A:N")
        assert result is not None
        assert result.score == 6.5
        assert result.rating == "medium"

    def test_cvss40_faq_vector(self):
        # Example from the CVSS v4.0 user guide -> 8.7.
        result = score_cvss_vector(
            "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:H/SC:N/SI:N/SA:N"
        )
        assert result is not None
        assert result.score == 8.7
        assert result.version == "4.0"
        assert result.rating == "high"

    def test_cvss30_prefix(self):
        result = score_cvss_vector("CVSS:3.0/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N")
        assert result is not None
        assert result.version == "3.0"
        assert result.score == 7.5

    def test_none_and_empty_returns_none(self):
        assert score_cvss_vector(None) is None
        assert score_cvss_vector("") is None
        assert score_cvss_vector("   ") is None

    def test_malformed_vector_returns_none(self):
        assert score_cvss_vector("not-a-cvss-vector") is None
        assert score_cvss_vector("CVSS:3.1/garbage") is None

    def test_unknown_version_returns_none(self):
        assert score_cvss_vector("CVSS:9.9/AV:N") is None

    @pytest.mark.parametrize(
        "score, expected",
        [
            (0.0, "none"),
            (3.9, "low"),
            (4.0, "medium"),
            (6.9, "medium"),
            (7.0, "high"),
            (8.9, "high"),
            (9.0, "critical"),
            (10.0, "critical"),
            (None, "none"),
        ],
    )
    def test_rating_from_score_bands(self, score, expected):
        assert rating_from_score(score) == expected
