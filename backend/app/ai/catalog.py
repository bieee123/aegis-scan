"""Model catalog for the landing-page model dropdown (BYOK + free tier).

Two kinds of options feed the dropdown:

- **Free tier**: one option per provider that has a server-side key configured
  in ``Settings``. The model shown is the configured ``ai_<provider>_model``.
  Free options are subject to the daily quota (``ai_free_daily_quota``).
- **BYOK**: a static catalog of provider -> model ids. The user supplies their
  own API key for the chosen provider, which unlocks these models (their cost,
  not ours). The catalog is deliberately curated so arbitrary model ids cannot
  be injected through the request.
"""

from __future__ import annotations

from app.core.config import Settings

PROVIDER_LABELS: dict[str, str] = {
    "openai": "OpenAI",
    "anthropic": "Anthropic",
    "openrouter": "OpenRouter",
    "groq": "Groq",
    "google": "Google Gemini",
    "mistral": "Mistral",
    "deepseek": "DeepSeek",
    "xai": "xAI (Grok)",
    "together": "Together AI",
    "cerebras": "Cerebras",
    "fireworks": "Fireworks",
    "perplexity": "Perplexity",
    "qwen": "Qwen (Alibaba)",
    "moonshot": "Moonshot (Kimi)",
    "nvidia": "NVIDIA NIM",
}

# BYOK provider -> curated model ids the user may select with their own key.
# Models are real provider ids; the list is deliberately curated so arbitrary
# model ids cannot be injected through the request.
BYOK_MODELS: dict[str, list[str]] = {
    "openai": ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini", "gpt-4.1", "o3-mini"],
    "anthropic": [
        "claude-3-5-haiku-latest",
        "claude-3-5-sonnet-latest",
        "claude-3-7-sonnet-latest",
    ],
    "openrouter": [
        "openai/gpt-4o-mini",
        "meta-llama/llama-3.3-70b-instruct:free",
        "anthropic/claude-3.5-sonnet",
    ],
    "groq": [
        "llama-3.3-70b-versatile",
        "llama-3.1-8b-instant",
        "deepseek-r1-distill-llama-70b",
    ],
    "google": ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-pro"],
    "mistral": [
        "mistral-small-latest",
        "mistral-medium-latest",
        "mistral-large-latest",
        "codestral-latest",
    ],
    "deepseek": ["deepseek-chat", "deepseek-reasoner"],
    "xai": ["grok-2-latest", "grok-3-mini-fast", "grok-3-fast-beta"],
    "together": [
        "meta-llama/Llama-3.3-70B-Instruct-Turbo",
        "deepseek-ai/DeepSeek-V3",
        "mistralai/Mixtral-8x22B-Instruct-v0.1",
    ],
    "cerebras": ["llama-3.3-70b", "llama-3.1-8b"],
    "fireworks": [
        "accounts/fireworks/models/llama-v3p3-70b-instruct",
        "accounts/fireworks/models/deepseek-v3",
    ],
    "perplexity": ["sonar", "sonar-pro"],
    "qwen": ["qwen-plus", "qwen-turbo", "qwen-max"],
    "moonshot": ["moonshot-v1-8k", "moonshot-v1-32k", "moonshot-v1-128k"],
    "nvidia": [
        "meta/llama-3.1-405b-instruct",
        "deepseek-ai/deepseek-r1",
        "qwen/qwen3-235b-a22b",
    ],
}

# Default OpenAI-compatible base URLs for BYOK providers. A configured server
# base URL (``ai_<provider>_base_url``) overrides these when present.
PROVIDER_BASE_URLS: dict[str, str] = {
    "openai": "https://api.openai.com/v1",
    "anthropic": "https://api.anthropic.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "groq": "https://api.groq.com/openai/v1",
    "google": "https://generativelanguage.googleapis.com/v1beta/openai",
    "mistral": "https://api.mistral.ai/v1",
    "deepseek": "https://api.deepseek.com/v1",
    "xai": "https://api.x.ai/v1",
    "together": "https://api.together.xyz/v1",
    "cerebras": "https://api.cerebras.ai/v1",
    "fireworks": "https://api.fireworks.ai/inference/v1",
    "perplexity": "https://api.perplexity.ai",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "moonshot": "https://api.moonshot.cn/v1",
    "nvidia": "https://integrate.api.nvidia.com/v1",
}

# provider -> (api_key field, base_url field, model field) on Settings.
_PROVIDER_CONFIG_FIELDS: dict[str, tuple[str, str, str]] = {
    "openai": ("ai_openai_api_key", "ai_openai_base_url", "ai_openai_model"),
    "anthropic": (
        "ai_anthropic_api_key",
        "ai_anthropic_base_url",
        "ai_anthropic_model",
    ),
    "openrouter": (
        "ai_openrouter_api_key",
        "ai_openrouter_base_url",
        "ai_openrouter_model",
    ),
    "groq": ("ai_groq_api_key", "ai_groq_base_url", "ai_groq_model"),
}

# Providers the API accepts for BYOK.
BYOK_PROVIDERS: tuple[str, ...] = tuple(BYOK_MODELS)


def provider_label(provider: str) -> str:
    return PROVIDER_LABELS.get(provider, provider.title())


def provider_base_url(settings: Settings, provider: str) -> str | None:
    """Return the base URL to use for a BYOK provider.

    Uses a configured server ``ai_<provider>_base_url`` when set, otherwise the
    provider's well-known OpenAI-compatible endpoint. Returns None for unknown
    providers.
    """
    if provider not in PROVIDER_BASE_URLS:
        return None
    fields = _PROVIDER_CONFIG_FIELDS.get(provider)
    if fields is not None:
        override = getattr(settings, fields[1])
        if override:
            return override
    return PROVIDER_BASE_URLS[provider]


def provider_config(
    settings: Settings, provider: str
) -> dict[str, str] | None:
    """Return {api_key, base_url, model} for a provider from settings, or None
    if the provider is unknown."""
    fields = _PROVIDER_CONFIG_FIELDS.get(provider)
    if fields is None:
        return None
    key_field, url_field, model_field = fields
    api_key = getattr(settings, key_field)
    if not api_key:
        return None
    return {
        "api_key": api_key,
        "base_url": getattr(settings, url_field),
        "model": getattr(settings, model_field),
    }


def free_model_options(settings: Settings) -> list[dict[str, str]]:
    """Free-tier dropdown options: providers with a configured server key."""
    options: list[dict[str, str]] = []
    for provider in _PROVIDER_CONFIG_FIELDS:
        config = provider_config(settings, provider)
        if config is None:
            continue
        options.append(
            {
                "provider": provider,
                "model": config["model"],
            }
        )
    return options


def byok_model_options() -> list[dict[str, object]]:
    """BYOK dropdown options: static curated catalog per provider."""
    return [
        {"provider": provider, "models": list(models)}
        for provider, models in BYOK_MODELS.items()
    ]


class ModelSelectionError(ValueError):
    """Raised when a requested model/provider combination is invalid."""


def validate_model_selection(
    settings: Settings,
    *,
    provider: str | None,
    model: str | None,
    api_key: str | None,
) -> tuple[str | None, str | None, str | None]:
    """Validate a model dropdown selection and return (provider, model, key_source).

    ``key_source`` is ``"byok"`` when a user key is supplied, ``"free"`` when a
    configured free key backs the choice, and ``None`` for the legacy default
    chain (no explicit selection). Raises :class:`ModelSelectionError` for
    unknown providers, uncatalogued BYOK models, or missing keys.
    """
    provider = (provider or "").strip().lower() or None
    model = (model or "").strip() or None

    if api_key:
        api_key = api_key.strip()
        if not provider:
            raise ModelSelectionError("Provider is required when supplying an API key.")
        if provider not in BYOK_PROVIDERS:
            raise ModelSelectionError(f"Provider '{provider}' does not support BYOK keys.")
        if model not in BYOK_MODELS[provider]:
            raise ModelSelectionError(
                f"Model '{model}' is not available for BYOK provider '{provider}'."
            )
        return provider, model, "byok"

    if provider is not None or model is not None:
        if provider is None:
            raise ModelSelectionError("Provider is required when a model is selected.")
        config = provider_config(settings, provider)
        if config is None:
            raise ModelSelectionError(
                f"Provider '{provider}' is not available on the free tier "
                "(no server key configured)."
            )
        if model is not None and model != config["model"]:
            raise ModelSelectionError(
                f"Model '{model}' is not the configured free model for '{provider}'."
            )
        return provider, config["model"], "free"

    return None, None, None
