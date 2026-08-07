"""Logging redaction tests (PRD section 56).

Verifies that sensitive patterns — API keys, passwords, JWT secrets, Bearer
tokens, session tokens, authorization headers — are scrubbed from log records.
"""

from __future__ import annotations

import logging

from app.core.logging import SensitiveDataFilter, redact_sensitive

_SAMPLES = [
    ("Bearer eyJhbGciOiJIUzI1NiJ9.abc.def-123", "[REDACTED]"),
    ("Authorization: Bearer xyz", "Authorization=[REDACTED]"),
    ("authorization=Bearer abc123", "authorization=[REDACTED]"),
    ("api_key=sk-proj-1234567890abcdef", "api_key=[REDACTED]"),
    ("API_KEY: secret-value", "API_KEY=[REDACTED]"),
    ("password=hunter2", "password=[REDACTED]"),
    ("pwd: s3cr3t", "pwd=[REDACTED]"),
    ("secret_key=change-me-please", "secret_key=[REDACTED]"),
    ("session_token=abc-def-123", "session_token=[REDACTED]"),
    ("token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.sig", "token=[REDACTED]"),
]


class TestRedactSensitive:
    def test_known_patterns(self):
        for raw, expected in _SAMPLES:
            assert redact_sensitive(raw) == expected, (raw, redact_sensitive(raw))

    def test_plain_log_messages_unchanged(self):
        msg = "scan_completed scan_id=3 findings=4"
        assert redact_sensitive(msg) == msg

    def test_multiple_secrets_in_one_line(self):
        text = "api_key=sk-proj-1234567890 password=abc token=eyJhbGciOiJIUzI1NiJ9.x.y"
        out = redact_sensitive(text)
        assert "sk-proj-1234567890" not in out
        assert "password=[REDACTED]" in out
        assert "x.y" not in out or "token=[REDACTED]" in out


class TestSensitiveDataFilter:
    def test_filter_scrubs_message(self):
        record = logging.LogRecord(
            "aegisscan.test", logging.INFO, "test", 1,
            "login attempted password=hunter2", (), None,
        )
        SensitiveDataFilter().filter(record)
        assert "hunter2" not in record.msg
        assert "password=[REDACTED]" in record.msg

    def test_filter_scrubs_args(self):
        record = logging.LogRecord(
            "aegisscan.test", logging.INFO, "test", 1,
            "token=%s", ("Bearer abc",), None,
        )
        SensitiveDataFilter().filter(record)
        assert record.args[0] == "[REDACTED]"
