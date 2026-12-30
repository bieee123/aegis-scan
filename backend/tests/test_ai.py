"""Tests for the AI layer (Sprint 3, PRD sections 22-30).

Covers the fallback chain, structured-output validation, grouping/dedup,
status indicators, and usage counters.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from app.ai.base import (
    FindingContext,
    ProviderConnection,
    ProviderResponse,
    ProviderTimeout,
    RateLimitError,
    ServerError,
    SummaryContext,
)
from app.ai.manager import AIManager, group_findings
from app.ai.providers.rule_based import RuleBasedProvider
from app.ai.validation import (
    AIValidationError,
    extract_json,
    parse_executive_summary,
    parse_finding_analysis,
)


class StubProvider(RuleBasedProvider):
    """RuleBasedProvider subclass that can be made to fail on demand."""

    name = "stub"
    kind = "cloud"
    model = "stub-model"

    def __init__(self, *, error: Exception | None = None, payload: dict | None = None) -> None:
        self._error = error
        self._payload = payload

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        if self._error is not None:
            raise self._error
        return ProviderResponse(content=json.dumps(self._payload or {"summary": "x", "impact": "i", "technical_analysis": "t", "remediation": "r", "priority": "medium"}), tokens_used=10)


class _StubLocal(StubProvider):
    name = "stub_local"
    kind = "local"


def _context(finding_id: int = 1, category: str = "xss", severity: str = "high") -> FindingContext:
    return FindingContext(
        finding_id=finding_id,
        title="Title",
        category=category,
        severity=severity,
        confidence="high",
        source="headers",
        endpoint="https://example.com/",
    )


def _payload() -> dict:
    return {
        "summary": "s",
        "impact": "i",
        "technical_analysis": "t",
        "remediation": "r",
        "priority": "high",
    }


class TestExtractJson:
    def test_plain_object(self):
        assert extract_json('{"a": 1}') == {"a": 1}

    def test_markdown_fence(self):
        assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}

    def test_stray_prose(self):
        raw = 'Here is the analysis:\n{"a": 1}\nHope this helps.'
        assert extract_json(raw) == {"a": 1}

    def test_empty_raises(self):
        with pytest.raises(AIValidationError):
            extract_json("")

    def test_not_json_raises(self):
        with pytest.raises(AIValidationError):
            extract_json("just some words without a json object")

    def test_non_object_raises(self):
        with pytest.raises(AIValidationError):
            extract_json("[1, 2, 3]")


class TestStructuredValidation:
    def test_valid_finding_analysis(self):
        out = parse_finding_analysis(json.dumps(_payload()))
        assert out.priority == "high"
        assert out.remediation == "r"

    def test_invalid_priority_rejected(self):
        bad = dict(_payload(), priority="catastrophic")
        with pytest.raises(AIValidationError):
            parse_finding_analysis(json.dumps(bad))

    def test_missing_field_rejected(self):
        bad = {k: v for k, v in _payload().items() if k != "summary"}
        with pytest.raises(AIValidationError):
            parse_finding_analysis(json.dumps(bad))

    def test_valid_executive_summary(self):
        raw = json.dumps(
            {"overview": "o", "top_risks": ["high: x"], "priority_actions": ["a"], "recommendations": "r"}
        )
        out = parse_executive_summary(raw)
        assert out.overview == "o"
        assert out.recommendations == "r"


class TestRuleBasedProvider:
    @pytest.mark.asyncio
    async def test_analyze_finding_returns_valid_schema(self):
        provider = RuleBasedProvider()
        response = await provider.analyze_finding("prompt", _context(category="xss"))
        out = parse_finding_analysis(response.content)
        assert "Cross-site scripting" in out.summary
        assert out.priority == "high"

    @pytest.mark.asyncio
    async def test_generic_rule_fallback(self):
        provider = RuleBasedProvider()
        response = await provider.analyze_finding("prompt", _context(category="unknown_category"))
        out = parse_finding_analysis(response.content)
        assert "security-relevant" in out.summary

    @pytest.mark.asyncio
    async def test_summary_valid(self):
        provider = RuleBasedProvider()
        context = SummaryContext(
            target_url="https://example.com",
            security_score=75,
            status="completed",
            findings=[{"severity": "critical", "title": "XSS"}, {"severity": "high", "title": "CSRF"}],
        )
        response = await provider.generate_summary("prompt", context)
        out = parse_executive_summary(response.content)
        assert "75" in out.overview


class TestGroupFindings:
    def test_groups_by_category_and_severity(self):
        contexts = [
            _context(1, category="xss", severity="high"),
            _context(2, category="xss", severity="high"),
            _context(3, category="cookies", severity="medium"),
        ]
        groups = group_findings(contexts)
        assert len(groups) == 2
        assert [c.finding_id for c in groups[0]] == [1, 2]  # high first

    def test_empty(self):
        assert group_findings([]) == []


class TestAIManagerFallback:
    @pytest.mark.asyncio
    async def test_all_cloud_down_uses_rule_based(self):
        manager = AIManager(
            [
                StubProvider(error=ProviderTimeout("timeout")),
                StubProvider(error=RateLimitError("429")),
                StubProvider(error=ServerError("500")),
                _StubLocal(error=ProviderConnection("conn reset")),
                RuleBasedProvider(),
            ]
        )
        result = await manager.analyze_finding(_context(1))
        assert result.provider == "rule_based"
        assert result.output.priority == "high"
        assert manager.status == "RULE-BASED"

    @pytest.mark.asyncio
    async def test_first_cloud_success_is_enhanced(self):
        manager = AIManager([StubProvider(), RuleBasedProvider()])
        result = await manager.analyze_finding(_context(1))
        assert result.provider == "stub"
        assert manager.status == "AI ENHANCED"

    @pytest.mark.asyncio
    async def test_local_success_is_local(self):
        manager = AIManager([StubProvider(error=RateLimitError("429")), _StubLocal(), RuleBasedProvider()])
        await manager.analyze_finding(_context(1))
        assert manager.status == "LOCAL AI"

    @pytest.mark.asyncio
    async def test_invalid_output_skips_provider(self):
        bad = StubProvider(payload={"summary": "missing fields"})
        manager = AIManager([bad, RuleBasedProvider()])
        result = await manager.analyze_finding(_context(1))
        assert result.provider == "rule_based"

    @pytest.mark.asyncio
    async def test_usage_counters_accumulate(self):
        manager = AIManager(
            [StubProvider(error=RateLimitError("429")), StubProvider(), RuleBasedProvider()]
        )
        await manager.analyze_finding(_context(1))
        records = manager.usage_records()
        stub = records[("stub", "stub-model")]
        assert stub.requests == 2  # rate-limited stub + successful stub
        assert stub.rate_limit_hits == 1
        assert stub.successes == 1
        assert stub.failures == 1
        assert ("rule_based", None) not in records  # never reached


class _SlowProvider(StubProvider):
    """Counts concurrent in-flight calls to verify bounded parallelism."""

    def __init__(self) -> None:
        super().__init__()
        self.in_flight = 0
        self.max_in_flight = 0

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        self.in_flight += 1
        self.max_in_flight = max(self.max_in_flight, self.in_flight)
        try:
            await asyncio.sleep(0.02)
            return await super().analyze_finding(prompt, context)
        finally:
            self.in_flight -= 1


@pytest.mark.asyncio
async def test_analyze_findings_runs_groups_with_bounded_concurrency():
    provider = _SlowProvider()
    manager = AIManager([provider, RuleBasedProvider()], max_concurrency=2)
    contexts = [
        _context(1, category="xss", severity="high"),
        _context(5, category="xss", severity="high"),
        _context(2, category="cookies", severity="medium"),
        _context(3, category="headers", severity="low"),
        _context(4, category="tls", severity="info"),
    ]
    results = await manager.analyze_findings(contexts)
    assert {tuple(r.finding_ids) for r in results} == {(1, 5), (2,), (3,), (4,)}
    assert provider.max_in_flight == 2
