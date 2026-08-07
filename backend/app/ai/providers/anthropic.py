"""Anthropic Messages API provider (Cloud B)."""

from __future__ import annotations

import httpx

from app.ai.base import (
    AIProvider,
    FindingContext,
    ProviderError,
    ProviderInfo,
    ProviderResponse,
    SummaryContext,
)
from app.ai.providers.http import post_json

ANTHROPIC_VERSION = "2023-06-01"


class AnthropicProvider(AIProvider):
    name = "anthropic"
    kind = "cloud"

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float,
        max_tokens: int,
    ) -> None:
        self.model = model
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._max_tokens = max_tokens
        self._timeout = timeout

    @property
    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, kind=self.kind, model=self.model)

    def _headers(self) -> dict[str, str]:
        return {
            "x-api-key": self._api_key,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        }

    async def _messages(self, prompt: str, system: str) -> ProviderResponse:
        payload = {
            "model": self.model,
            "max_tokens": self._max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            data = await post_json(
                self.name,
                client,
                f"{self._base_url}/messages",
                headers=self._headers(),
                payload=payload,
            )
        try:
            content = data["content"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"{self.name} returned an unexpected response shape: {exc}") from exc
        usage = data.get("usage", {})
        tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
        return ProviderResponse(content=content, tokens_used=tokens)

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._messages(
            prompt, "You are AegisScan's security analyst. Always respond with valid JSON only."
        )

    async def generate_summary(self, prompt: str, context: SummaryContext) -> ProviderResponse:
        return await self._messages(
            prompt, "You are AegisScan's executive summarizer. Always respond with valid JSON only."
        )

    async def generate_remediation(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._messages(prompt, "You are AegisScan's remediation expert.")
