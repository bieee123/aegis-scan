"""AI provider abstraction (PRD section 23).

A provider is a thin adapter: it receives a rendered prompt plus the
structured finding/summary context and returns RAW text (a ProviderResponse).
Structured-output validation is the AIManager's job (PRD section 30), so a
provider that returns malformed JSON is treated as a normal failure and the
manager retries / falls back.

Providers never raise generic exceptions that the manager cannot classify:
HTTP failures are mapped to typed subclasses of ProviderError below.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any, Literal

ProviderKind = Literal["cloud", "local", "rule_based"]


class ProviderError(RuntimeError):
    """Base class for any provider failure (typed for fallback logic)."""


class RateLimitError(ProviderError):
    """HTTP 429 / quota exceeded."""


class AuthError(ProviderError):
    """HTTP 401/403 — bad or missing credentials."""


class ProviderTimeout(ProviderError):
    """Request exceeded the timeout budget."""


class ProviderConnection(ProviderError):
    """Transport-level failure (DNS, connect, reset)."""


class ServerError(ProviderError):
    """HTTP 5xx from the provider."""


class ProviderUnsupported(ProviderError):
    """The provider cannot perform the requested task."""


@dataclass(frozen=True)
class ProviderInfo:
    name: str
    kind: ProviderKind
    model: str | None = None


@dataclass(frozen=True)
class ProviderResponse:
    """Raw provider output plus token usage (for ai_provider_usage)."""

    content: str
    tokens_used: int = 0


@dataclass(frozen=True)
class FindingContext:
    """Sanitized, truncated view of a finding sent to the AI layer."""

    finding_id: int | None
    title: str
    category: str
    severity: str
    confidence: str
    source: str
    endpoint: str
    description: str | None = None
    impact: str | None = None
    remediation: str | None = None
    references: list[str] = field(default_factory=list)
    evidence: dict[str, Any] = field(default_factory=dict)
    cvss_score: float | None = None
    cvss_vector: str | None = None


@dataclass(frozen=True)
class SummaryContext:
    """Scan-level context for the executive summary prompt."""

    target_url: str
    security_score: int | None
    status: str
    findings: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class AnalysisResult:
    """Validated finding-analysis output + which provider produced it."""

    finding_ids: list[int]
    output: Any  # FindingAnalysisOutput
    provider: str
    provider_kind: ProviderKind
    model: str | None
    prompt_version: str
    raw_response: str


@dataclass(frozen=True)
class SummaryResult:
    """Validated executive-summary output + provenance."""

    output: Any  # ExecutiveSummaryOutput
    provider: str
    provider_kind: ProviderKind
    model: str | None
    prompt_version: str
    raw_response: str


class AIProvider(abc.ABC):
    """Base class for all AI providers (cloud, local, rule-based)."""

    name: str = "base"
    kind: ProviderKind = "cloud"
    model: str | None = None

    @property
    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, kind=self.kind, model=self.model)

    @abc.abstractmethod
    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        """Return raw analysis text (expected to be JSON) for a finding."""
        raise NotImplementedError

    @abc.abstractmethod
    async def generate_summary(self, prompt: str, context: SummaryContext) -> ProviderResponse:
        """Return raw executive-summary text (expected to be JSON)."""
        raise NotImplementedError

    @abc.abstractmethod
    async def generate_remediation(self, prompt: str, context: FindingContext) -> ProviderResponse:
        """Return raw plain-text remediation for a finding."""
        raise NotImplementedError

    async def healthcheck(self) -> bool:
        """Cheap reachability probe; default is True (no network assumed)."""
        return True

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<{self.__class__.__name__} name={self.name!r} kind={self.kind!r} model={self.model!r}>"
