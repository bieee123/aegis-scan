"""Unit tests for the nuclei JSONL parser (PRD section 16)."""

from __future__ import annotations

import json

from app.nuclei.parser import entry_to_finding, parse_nuclei_jsonl

CRITICAL_ENTRY = {
    "template-id": "CVE-2021-44228",
    "info": {
        "name": "Apache Log4j Remote Code Execution",
        "tags": ["cve", "rce", "log4j"],
        "description": "Log4j JNDI lookup RCE.",
        "severity": "critical",
        "reference": ["https://nvd.nist.gov/vuln/detail/CVE-2021-44228"],
        "classification": {
            "cve-id": "CVE-2021-44228",
            "cvss-metrics": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
            "cvss-score": 10.0,
        },
    },
    "matched-at": "https://example.com/login",
    "host": "example.com",
    "ip": "93.184.216.34",
    "type": "http",
    "request": "GET /login HTTP/1.1",
    "response": ["HTTP/1.1 200 OK", "X-Powered-By: log4j"],
    "matcher-name": "log4j-header",
    "extractor": ["JndiLookup.main()"],
}

INFO_ENTRY = {
    "template-id": "tech-detect-nginx",
    "info": {"name": "Nginx Detection", "tags": ["tech", "nginx"], "severity": "info"},
    "matched-at": "https://example.com/",
    "type": "http",
}


class TestParseNucleiJsonl:
    def test_parses_critical_finding_with_cvss(self):
        findings = parse_nuclei_jsonl([json.dumps(CRITICAL_ENTRY)])
        assert len(findings) == 1
        f = findings[0]
        assert f.title == "Apache Log4j Remote Code Execution"
        assert f.severity == "critical"
        assert f.confidence == "high"
        assert f.source == "nuclei"
        assert f.target == "https://example.com/login"
        assert f.endpoint == "/login"
        assert f.cvss_vector == "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H"
        assert f.cvss_score == 10.0
        assert "CVE-2021-44228" in f.evidence["template_id"]
        assert "log4j-header" == f.evidence["matcher_name"]
        assert "log4j" in f.evidence["response_snippet"]

    def test_info_detection_gets_medium_confidence(self):
        findings = parse_nuclei_jsonl([json.dumps(INFO_ENTRY)])
        assert len(findings) == 1
        assert findings[0].severity == "info"
        assert findings[0].confidence == "medium"
        assert findings[0].category == "tech"

    def test_endpoint_includes_query(self):
        entry = json.loads(json.dumps(CRITICAL_ENTRY))
        entry["matched-at"] = "https://example.com/search?q=1"
        f = parse_nuclei_jsonl([json.dumps(entry)])[0]
        assert f.endpoint == "/search?q=1"

    def test_malformed_and_empty_lines_skipped(self):
        findings = parse_nuclei_jsonl(["not-json", "", "{broken", json.dumps(CRITICAL_ENTRY)])
        assert len(findings) == 1

    def test_entry_without_name_falls_back_to_template_id(self):
        entry = {"template-id": "missing-name", "info": {"severity": "medium"}, "matched-at": "https://x/" }
        f = parse_nuclei_jsonl([json.dumps(entry)])
        assert len(f) == 1
        assert f[0].title == "missing-name"

    def test_empty_input(self):
        assert parse_nuclei_jsonl([]) == []


class TestEntryToFinding:
    def test_unusable_entry_returns_none(self):
        assert entry_to_finding({}) is None
        assert entry_to_finding({"info": {"name": ""}}) is None
