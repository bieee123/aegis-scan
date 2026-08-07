"""Ollama local provider (PRD section 26).

Talks to a local Ollama server's /api/generate endpoint. `format: "json"`
tells Ollama to emit valid JSON, which keeps the structured-output contract
enforceable. Model-not-found comes back as HTTP 200 with an `error` field,
which we map to a typed ProviderError.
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
from app.ai.providers.http import map_http_error

OLLAMA_SYSTEM = (
    "You are AegisScan's security analyst. Always respond with valid JSON only, "
    "no markdown fences and no commentary."
)


class OllamaProvider(AIProvider):
    name = "ollama"
    kind = "local"

    def __init__(
        self,
        *,
        url: str,
        model: str,
        timeout: float,
        max_tokens: int,
    ) -> None:
        self.model = model
        self._url = url.rstrip("/")
        self._timeout = timeout
        self._max_tokens = max_tokens

    @property
    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, kind=self.kind, model=self.model)

    async def _generate(self, prompt: str, system: str) -> ProviderResponse:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2, "num_predict": self._max_tokens},
        }
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            try:
                response = await client.post(f"{self._url}/api/generate", json=payload)
            except httpx.HTTPError as exc:
                raise map_http_error(self.name, exc) from exc
            if response.status_code >= 400:
                from app.ai.providers.http import classify_status

                raise classify_status(self.name, response.status_code, response.text[:300])
            try:
                data = response.json()
            except ValueError as exc:
                raise ProviderError(f"{self.name} returned non-JSON response: {exc}") from exc

        if data.get("error"):
            raise ProviderError(f"{self.name} error: {data['error']}")
        content = data.get("response")
        if not isinstance(content, str):
            raise ProviderError(f"{self.name} returned an unexpected response shape.")
        tokens = int(data.get("eval_count") or 0)
        return ProviderResponse(content=content, tokens_used=tokens)

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._generate(prompt, OLLAMA_SYSTEM)

    async def generate_summary(self, prompt: str, context: SummaryContext) -> ProviderResponse:
        return await self._generate(
            prompt, "You are AegisScan's executive summarizer. Always respond with valid JSON only."
        )

    async def generate_remediation(self, prompt: str, context: FindingContext) -> ProviderResponse:
        return await self._generate(prompt, "You are AegisScan's remediation expert.")

    async def healthcheck(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(f"{self._url}/api/tags")
            return response.status_code == 200
        except httpx.HTTPError:
            return False
