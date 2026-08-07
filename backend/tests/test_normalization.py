"""Unit tests for finding normalization and deduplication (PRD 17, 18)."""

from __future__ import annotations

from app.scanners.normalization import FindingData, compute_fingerprint, deduplicate


def _finding(**overrides) -> FindingData:
    base = {
        "title": "Missing Content-Security-Policy",
        "category": "security_headers",
        "severity": "medium",
        "confidence": "high",
        "source": "headers",
        "target": "https://example.com",
    }
    base.update(overrides)
    return FindingData(**base)


class TestFingerprint:
    def test_fingerprint_is_sha256_hex(self):
        fp = _finding().fingerprint
        assert len(fp) == 64
        assert all(c in "0123456789abcdef" for c in fp)

    def test_fingerprint_is_case_and_whitespace_insensitive(self):
        a = _finding(title="Missing CSP", target="HTTPS://Example.com", endpoint="/Login")
        b = _finding(title="missing csp", target="https://example.com", endpoint="/login")
        assert a.fingerprint == b.fingerprint

    def test_fingerprint_differs_by_endpoint(self):
        assert (
            _finding(endpoint="/").fingerprint
            != _finding(endpoint="/admin").fingerprint
        )

    def test_fingerprint_differs_by_category(self):
        assert (
            _finding(category="security_headers").fingerprint
            != _finding(category="cookies").fingerprint
        )

    def test_fingerprint_includes_relevant_parameter(self):
        assert (
            _finding(relevant_parameter="session").fingerprint
            != _finding(relevant_parameter="csrf").fingerprint
        )

    def test_compute_fingerprint_matches_finding_property(self):
        f = _finding()
        assert (
            compute_fingerprint(
                normalized_title=f.title.strip().lower(),
                category=f.category.strip().lower(),
                target=f.target.strip().lower(),
                endpoint=f.endpoint.strip().lower(),
                relevant_parameter="",
            )
            == f.fingerprint
        )


class TestDeduplicate:
    def test_removes_duplicate_fingerprints_keeps_first(self):
        findings = [
            _finding(title="Missing CSP", endpoint="/"),
            _finding(title="missing csp", endpoint="/"),
            _finding(title="Missing CSP", endpoint="/admin"),
        ]
        unique = deduplicate(findings)
        assert len(unique) == 2
        assert unique[0].endpoint == "/"
        assert unique[1].endpoint == "/admin"

    def test_cross_scanner_deduplication(self):
        from_headers = _finding(source="headers", severity="medium")
        from_http = _finding(source="http", severity="low")
        assert from_headers.fingerprint == from_http.fingerprint
        assert len(deduplicate([from_headers, from_http])) == 1

    def test_empty_input(self):
        assert deduplicate([]) == []
