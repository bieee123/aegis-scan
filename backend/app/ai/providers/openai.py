"""OpenAI-compatible chat provider (Cloud A) and OpenRouter (Cloud C).

OpenRouter exposes the same OpenAI chat-completions API, so it reuses this
adapter with a different base URL / model / extra headers.
"""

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

SYSTEM_PROMPT = (
    "You are AegisScan's security analyst. Always respond with valid JSON only, "
    "no markdown fences and no commentary."
)


class OpenAICompatibleProvider(AIProvider):
    name = "openai"
    kind = "cloud"

    def __init__(
        self,
        *,
        name: str = "openai",
        api_key: str,
        base_url: str,
        model: str,
        timeout: float,
        max_tokens: int,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.name = name
        self.model = model
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._max_tokens = max_tokens
        self._extra_headers = extra_headers or {}
        self._timeout = timeout

    @property
    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, kind=self.kind, model=self.model)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }
        headers.update(self._extra_headers)
        return headers

    async def _chat(self, prompt: str, system: str | None = None) -> ProviderResponse:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system or SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": self._max_tokens,
            "response_format": {"type": "json_object"},
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            data = await post_json(
                self.name,
                client,
                f"{self._base_url}/chat/completions",
                headers=self._headers(),
                payload=payload,
            )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"{self.name} returned an unexpected response shape: {exc}") from exc
        tokens = int(data.get("usage", {}).get("total_tokens") or 0)
        return ProviderResponse(content=content, tokens_used=tokens)

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._chat(prompt)

    async def generate_summary(self, prompt: str, context: SummaryContext) -> ProviderResponse:
        return await self._chat(prompt)

    async def generate_remediation(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._chat(prompt, system="You are AegisScan's remediation expert.")


class OpenRouterProvider(OpenAICompatibleProvider):
    name = "openrouter"

    def __init__(self, **kwargs) -> None:
        kwargs.setdefault("name", "openrouter")
        headers = dict(kwargs.pop("extra_headers", {}) or {})
        headers.setdefault("HTTP-Referer", "https://aegisscan.local")
        headers.setdefault("X-Title", "AegisScan")
        super().__init__(extra_headers=headers, **kwargs)
