"""AIManager — fallback chain, retry, grouping, status and usage (PRD §24, 27, 28).

The manager owns the resilience contract:

- Providers are tried in configured order (Cloud A → B → C → Ollama → rules).
- Transient failures (timeout, connection, 5xx) and schema-invalid output are
  retried on the same provider up to ``max_retries``, then the chain moves on.
- Terminal failures (429, auth, malformed request) move straight to the next
  provider.
- The deterministic RuleBasedProvider is always appended, so analysis is never
  missing when every external AI is down.
- Per-(provider, model) usage counters are accumulated so the scan pipeline can
  persist ai_provider_usage rows.
- The AI status indicator is derived from the best provider that succeeded:
  AI ENHANCED > LOCAL AI > RULE-BASED > AI UNAVAILABLE (PRD section 27).
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from typing import Any, Callable

from app.ai.base import (
    AIProvider,
    AnalysisResult,
    FindingContext,
    ProviderConnection,
    ProviderError,
    ProviderResponse,
    ProviderTimeout,
    RateLimitError,
    ServerError,
    SummaryContext,
    SummaryResult,
)
from app.ai.prompts import render_prompt
from app.ai.validation import AIValidationError, parse_executive_summary, parse_finding_analysis
from app.core.config import Settings, get_settings
from app.rules.severity import severity_order

logger = logging.getLogger("aegisscan.ai.manager")

STATUS_ENHANCED = "AI ENHANCED"
STATUS_LOCAL = "LOCAL AI"
STATUS_RULE_BASED = "RULE-BASED"
STATUS_UNAVAILABLE = "AI UNAVAILABLE"

AI_STATUSES = (STATUS_ENHANCED, STATUS_LOCAL, STATUS_RULE_BASED, STATUS_UNAVAILABLE)

# Provider errors worth retrying on the same provider.
_TRANSIENT = (ProviderTimeout, ProviderConnection, ServerError)


class AIUnavailableError(RuntimeError):
    """Raised when every provider (including the rule fallback) failed."""


@dataclass
class UsageCounters:
    requests: int = 0
    successes: int = 0
    failures: int = 0
    rate_limit_hits: int = 0
    tokens_used: int = 0


def _require_text(raw: str) -> str:
    text = raw.strip()
    if not text:
        raise AIValidationError("Empty remediation response.")
    return text


def group_findings(contexts: list[FindingContext]) -> list[list[FindingContext]]:
    """Group similar findings by (category, severity); highest severity first.

    This is the cost optimization: one provider call per group, not per finding
    (PRD section 28).
    """
    order = {sev: i for i, sev in enumerate(severity_order())}
    groups: dict[tuple[str, str], list[FindingContext]] = defaultdict(list)
    for context in contexts:
        groups[(context.category, context.severity)].append(context)
    return sorted(groups.values(), key=lambda g: -order[g[0].severity])


class AIManager:
    def __init__(self, providers: list[AIProvider], *, max_retries: int = 1) -> None:
        self.providers = list(providers)
        self.max_retries = max_retries
        self.usage: dict[tuple[str, str | None], UsageCounters] = defaultdict(UsageCounters)
        self._status = STATUS_UNAVAILABLE

    @property
    def status(self) -> str:
        return self._status

    @property
    def chain(self) -> list[str]:
        return [provider.name for provider in self.providers]

    def usage_records(self) -> dict[tuple[str, str | None], UsageCounters]:
        return dict(self.usage)

    # ── Public API ─────────────────────────────────────────────────────────

    async def analyze_finding(
        self, context: FindingContext, *, prompt_version: str = "finding-analysis-v1"
    ) -> AnalysisResult:
        prompt = _render_finding_prompt(context, prompt_version)
        output, response, provider = await self._call_with_fallback(
            call=lambda p: p.analyze_finding(prompt=prompt, context=context),
            validate=parse_finding_analysis,
        )
        self._record_status(provider)
        return AnalysisResult(
            finding_ids=[context.finding_id] if context.finding_id is not None else [],
            output=output,
            provider=provider.name,
            provider_kind=provider.kind,
            model=provider.model,
            prompt_version=prompt_version,
            raw_response=response.content,
        )

    async def analyze_findings(
        self,
        contexts: list[FindingContext],
        *,
        prompt_version: str = "finding-analysis-v1",
    ) -> list[AnalysisResult]:
        results: list[AnalysisResult] = []
        for group in group_findings(contexts):
            representative = group[0]
            result = await self.analyze_finding(representative, prompt_version=prompt_version)
            ids = [c.finding_id for c in group if c.finding_id is not None]
            results.append(replace(result, finding_ids=ids))
        return results

    async def generate_summary(
        self, context: SummaryContext, *, prompt_version: str = "executive-summary-v1"
    ) -> SummaryResult:
        prompt = _render_summary_prompt(context, prompt_version)
        output, response, provider = await self._call_with_fallback(
            call=lambda p: p.generate_summary(prompt=prompt, context=context),
            validate=parse_executive_summary,
        )
        self._record_status(provider)
        return SummaryResult(
            output=output,
            provider=provider.name,
            provider_kind=provider.kind,
            model=provider.model,
            prompt_version=prompt_version,
            raw_response=response.content,
        )

    async def generate_remediation(
        self, context: FindingContext, *, prompt_version: str = "remediation-v1"
    ) -> tuple[str, str]:
        prompt = _render_finding_prompt(context, prompt_version)
        remediation, response, provider = await self._call_with_fallback(
            call=lambda p: p.generate_remediation(prompt=prompt, context=context),
            validate=_require_text,
        )
        self._record_status(provider)
        return remediation, provider.name

    # ── Fallback chain core ────────────────────────────────────────────────

    async def _call_with_fallback(
        self,
        call: Callable[[AIProvider], Any],
        validate: Callable[[str], Any],
    ) -> tuple[Any, ProviderResponse, AIProvider]:
        attempts = self.max_retries + 1
        for provider in self.providers:
            for _ in range(attempts):
                counter = self.usage[(provider.name, provider.model)]
                counter.requests += 1
                try:
                    from app.services.rate_limit import (
                        RateLimitExceededError,
                        check_ai_rate_limit,
                    )

                    check_ai_rate_limit(provider.name)
                    response = await call(provider)
                except RateLimitExceededError as exc:
                    counter.failures += 1
                    counter.rate_limit_hits += 1
                    logger.warning(
                        "ai_rate_limited provider=%s error=%s", provider.name, exc
                    )
                    break
                except RateLimitError as exc:
                    counter.failures += 1
                    counter.rate_limit_hits += 1
                    self._log_failure(provider, exc)
                    break
                except ProviderError as exc:
                    counter.failures += 1
                    if isinstance(exc, RateLimitError):
                        counter.rate_limit_hits += 1
                        self._log_failure(provider, exc)
                        break
                    self._log_failure(provider, exc)
                    if isinstance(exc, _TRANSIENT):
                        continue  # retry same provider
                    break  # terminal (auth, other) -> next provider

                try:
                    output = validate(response.content)
                except AIValidationError as exc:
                    counter.failures += 1
                    self._log_failure(provider, exc, note="invalid output")
                    continue  # PRD §30: retry / next provider
                except Exception as exc:  # noqa: BLE001 - validator safety net
                    counter.failures += 1
                    self._log_failure(provider, exc, note="validator error")
                    continue

                counter.successes += 1
                counter.tokens_used += response.tokens_used
                self._log_success(provider)
                return output, response, provider

            logger.warning("ai_provider_exhausted provider=%s", provider.name)

        raise AIUnavailableError("All AI providers failed to produce valid output.")

    def _record_status(self, provider: AIProvider) -> None:
        if provider.kind == "cloud":
            self._status = STATUS_ENHANCED
        elif provider.kind == "local":
            if self._status != STATUS_ENHANCED:
                self._status = STATUS_LOCAL
        elif provider.kind == "rule_based":
            if self._status not in (STATUS_ENHANCED, STATUS_LOCAL):
                self._status = STATUS_RULE_BASED

    def _log_success(self, provider: AIProvider) -> None:
        logger.info("ai_provider_succeeded provider=%s model=%s", provider.name, provider.model)

    def _log_failure(self, provider: AIProvider, exc: Exception, note: str = "") -> None:
        logger.warning(
            "ai_provider_failed provider=%s error=%s%s",
            provider.name,
            type(exc).__name__,
            f" note={note}" if note else "",
        )


def _render_finding_prompt(context: FindingContext, prompt_version: str) -> str:
    return render_prompt(prompt_version, context=json.dumps(asdict(context), default=str, indent=2))


def _render_summary_prompt(context: SummaryContext, prompt_version: str) -> str:
    return render_prompt(prompt_version, context=json.dumps(asdict(context), default=str, indent=2))


def build_provider_chain(settings: Settings | None = None) -> list[AIProvider]:
    """Build the enabled fallback chain from settings (rule_based always last)."""
    settings = settings or get_settings()
    if not settings.ai_enabled:
        return []

    from app.ai.providers.anthropic import AnthropicProvider
    from app.ai.providers.ollama import OllamaProvider
    from app.ai.providers.openai import OpenAICompatibleProvider, OpenRouterProvider
    from app.ai.providers.rule_based import RuleBasedProvider

    order = [name.strip().lower() for name in settings.ai_provider_order.split(",") if name.strip()]
    chain: list[AIProvider] = []
    for name in order:
        if name == "openai" and settings.ai_openai_api_key:
            chain.append(
                OpenAICompatibleProvider(
                    api_key=settings.ai_openai_api_key,
                    base_url=settings.ai_openai_base_url,
                    model=settings.ai_openai_model,
                    timeout=settings.ai_timeout,
                    max_tokens=settings.ai_max_tokens,
                )
            )
        elif name == "anthropic" and settings.ai_anthropic_api_key:
            chain.append(
                AnthropicProvider(
                    api_key=settings.ai_anthropic_api_key,
                    base_url=settings.ai_anthropic_base_url,
                    model=settings.ai_anthropic_model,
                    timeout=settings.ai_timeout,
                    max_tokens=settings.ai_max_tokens,
                )
            )
        elif name == "openrouter" and settings.ai_openrouter_api_key:
            chain.append(
                OpenRouterProvider(
                    api_key=settings.ai_openrouter_api_key,
                    base_url=settings.ai_openrouter_base_url,
                    model=settings.ai_openrouter_model,
                    timeout=settings.ai_timeout,
                    max_tokens=settings.ai_max_tokens,
                )
            )
        elif name == "ollama" and settings.ai_ollama_enabled:
            chain.append(
                OllamaProvider(
                    url=settings.ai_ollama_url,
                    model=settings.ai_ollama_model,
                    timeout=settings.ai_timeout,
                    max_tokens=settings.ai_max_tokens,
                )
            )
        elif name == "rule_based":
            chain.append(RuleBasedProvider())

    if not any(provider.kind == "rule_based" for provider in chain):
        chain.append(RuleBasedProvider())
    return chain


def build_manager(settings: Settings | None = None) -> AIManager:
    settings = settings or get_settings()
    return AIManager(build_provider_chain(settings), max_retries=settings.ai_max_retries)
