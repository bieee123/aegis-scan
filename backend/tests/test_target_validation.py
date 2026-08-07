"""Unit tests for target validation (FR-001)."""

from __future__ import annotations

import pytest

from app.services.target_validation import (
    TargetValidationError,
    is_private_or_reserved,
    validate_target,
)


class TestValidateTarget:
    def test_canonicalizes_hostname_lowercase(self):
        target = validate_target("https://Example.COM")
        assert target.url == "https://example.com/"
        assert target.hostname == "example.com"
        assert target.scheme == "https"

    def test_keeps_path_and_port(self):
        target = validate_target("https://example.com:8443/app/login")
        assert target.url == "https://example.com:8443/app/login"
        assert target.port == 8443

    def test_strips_trailing_dot_and_normalizes_slash(self):
        target = validate_target("http://example.com.")
        assert target.hostname == "example.com"
        assert target.url == "http://example.com/"

    def test_defaults_scheme_to_https(self):
        target = validate_target("example.com")
        assert target.scheme == "https"
        assert target.port == 443

    def test_defaults_port_by_scheme(self):
        assert validate_target("http://example.com").port == 80
        assert validate_target("https://example.com").port == 443

    def test_preserves_query_string(self):
        target = validate_target("https://example.com/?a=1&b=2")
        assert target.url.endswith("?a=1&b=2")

    def test_rejects_unsupported_scheme(self):
        with pytest.raises(TargetValidationError, match="Unsupported scheme"):
            validate_target("ftp://example.com")

    def test_rejects_empty_input(self):
        with pytest.raises(TargetValidationError):
            validate_target("   ")

    def test_rejects_malformed_url(self):
        with pytest.raises(TargetValidationError):
            validate_target("https://")

    def test_rejects_invalid_hostname_characters(self):
        with pytest.raises(TargetValidationError, match="invalid characters"):
            validate_target("https://exa mple.com")

    def test_rejects_empty_label(self):
        with pytest.raises(TargetValidationError, match="empty label"):
            validate_target("https://example..com")

    def test_rejects_invalid_port(self):
        with pytest.raises(TargetValidationError, match="Invalid port"):
            validate_target("https://example.com:99999")


class TestPrivateAddressDetection:
    @pytest.mark.parametrize(
        "host",
        ["127.0.0.1", "10.0.0.5", "192.168.1.1", "172.16.0.1", "169.254.0.1", "::1", "0.0.0.0"],
    )
    def test_private_or_reserved_addresses_blocked(self, host):
        assert is_private_or_reserved(host) is True

    def test_public_ipv4_allowed(self):
        assert is_private_or_reserved("8.8.8.8") is False

    def test_public_hostname_resolves_allowed(self):
        assert is_private_or_reserved("example.com") is False
