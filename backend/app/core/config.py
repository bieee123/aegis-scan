"""Application configuration loaded from environment variables.

Supports Docker secrets: for every field, a mounted secret file at
``/run/secrets/<FIELD_NAME.lower()>`` takes precedence over the environment
variable. This lets production deployments inject secrets without committing
them to the repository (PRD section 55).
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRETS_DIR = Path(os.environ.get("SECRETS_DIR", "/run/secrets"))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AegisScan"
    app_env: str = "development"
    debug: bool = True
    api_port: int = 8000

    secret_key: str = Field(default="change-me")
    cors_origins: str = "http://localhost:3000"

    # Scan execution mode (Sprint 5). "inline" runs scans inside the API
    # request; "queued" persists the scan as QUEUED and lets the dedicated
    # scanner worker pick it up (PRD section 54: FastAPI -> Queue -> Worker).
    scan_execution_mode: str = "inline"
    scan_worker_poll_interval: float = 2.0
    scan_worker_batch_size: int = 5

    # Auth / JWT (PRD section 42.1, Sprint 4). `jwt_secret` defaults to the
    # app secret key when unset; override with a dedicated JWT_SECRET in prod.
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    auth_token_expire_minutes: int = 60 * 24 * 7

    # Database
    postgres_user: str = "aegisscan"
    postgres_password: str = "aegisscan"
    postgres_db: str = "aegisscan"
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    # Scanner behaviour
    scan_request_timeout: float = 15.0
    scan_max_redirects: int = 5
    scan_max_concurrency: int = 4

    # ── Rate limiting (PRD section 53) ────────────────────────────────────
    # 0 disables the corresponding limit.
    rate_limit_enabled: bool = False
    # Sliding-window API request limit per client key.
    api_rate_limit: int = 0
    api_rate_window_seconds: int = 60
    # Per-user scan creations in the window.
    scans_per_user_limit: int = 10
    scans_per_user_window_seconds: int = 3600
    # Per-anonymous-session scan creations in the window (landing-page abuse).
    scans_per_anonymous_session_limit: int = 3
    scans_per_anonymous_session_window_seconds: int = 3600
    # Per-target scan creations in the window.
    scans_per_target_limit: int = 5
    scans_per_target_window_seconds: int = 3600
    # Concurrent scans allowed globally.
    max_concurrent_scans: int = 4
    # AI provider requests in the window.
    ai_requests_per_window: int = 100
    ai_requests_window_seconds: int = 60

    # Nuclei integration (PRD section 16, Standard profile).
    # Bare binary names are resolved via PATH; paths with a separator are used
    # as-is. Template settings point at a template file or directory of
    # scoped, authorized templates.
    nuclei_binary: str = "nuclei"
    nuclei_timeout: float = 180.0
    nuclei_rate_limit: int = 150
    nuclei_concurrency: int = 10
    nuclei_request_timeout: int = 10
    nuclei_quick_templates: str = ""
    nuclei_standard_templates: str = ""

    # Set true ONLY for local development/testing against 127.0.0.1 targets.
    scan_allow_private: bool = False

    # SSRF protection — space or comma separated CIDRs that are always blocked.
    ssrf_blocked_cidrs: str = (
        "127.0.0.0/8,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16,"
        "169.254.0.0/16,::1/128,fc00::/7,fe80::/10"
    )

    # ── AI layer (PRD sections 22-30) ──────────────────────────────────────
    # ai_enabled=False turns the whole layer off -> scans report
    # "AI UNAVAILABLE" and no ai_analyses rows are written.
    ai_enabled: bool = True
    ai_max_retries: int = 1
    ai_timeout: float = 30.0
    ai_max_tokens: int = 800
    # Concurrent finding-group analyses per scan (cuts sequential LLM latency).
    ai_max_concurrency: int = 3
    # Ordered fallback chain. rule_based is always appended last if missing.
    ai_provider_order: str = "openai,anthropic,openrouter,groq,ollama,rule_based"

    # Daily free-tier quota for AI analyses per owner (user / anonymous
    # session). 0 disables the cap. Applies only to scans using the server
    # free keys, never to BYOK scans (those cost the user, not us).
    ai_free_daily_quota: int = 3

    # Cloud A — OpenAI (and any OpenAI-compatible endpoint).
    ai_openai_api_key: str = ""
    ai_openai_base_url: str = "https://api.openai.com/v1"
    ai_openai_model: str = "gpt-4o-mini"

    # Cloud B — Anthropic.
    ai_anthropic_api_key: str = ""
    ai_anthropic_base_url: str = "https://api.anthropic.com/v1"
    ai_anthropic_model: str = "claude-3-5-haiku-latest"

    # Cloud C — OpenRouter (OpenAI-compatible aggregation API).
    ai_openrouter_api_key: str = ""
    ai_openrouter_base_url: str = "https://openrouter.ai/api/v1"
    ai_openrouter_model: str = "openai/gpt-4o-mini"

    # Cloud D — Groq (OpenAI-compatible, free tier).
    ai_groq_api_key: str = ""
    ai_groq_base_url: str = "https://api.groq.com/openai/v1"
    ai_groq_model: str = "llama-3.3-70b-versatile"

    # Local AI — Ollama (opt-in, no API key).
    ai_ollama_enabled: bool = False
    ai_ollama_url: str = "http://localhost:11434"
    ai_ollama_model: str = "llama3"

    # Prompt versions used for the ai_analyses.prompt_version column.
    ai_prompt_versions: str = "finding-analysis-v1,remediation-v1,correlation-v1,executive-summary-v1"

    @property
    def jwt_signing_key(self) -> str:
        return self.jwt_secret or self.secret_key

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def blocked_cidrs(self) -> list[str]:
        return [c.strip() for c in self.ssrf_blocked_cidrs.replace(" ", ",").split(",") if c.strip()]

    @property
    def database_url(self) -> str:
        """SQLAlchemy async URL.

        ``DATABASE_URL`` overrides the default Postgres connection string. This
        is the escape hatch for local development without Docker/Postgres —
        set it to e.g. ``sqlite+aiosqlite:///./aegisscan_dev.db`` (see run.ps1).
        """
        override = os.environ.get("DATABASE_URL", "").strip()
        if override:
            return override
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def ai_api_keys(self) -> list[str]:
        """All configured AI provider keys (used by the logging redactor)."""
        return [
            key
            for key in (
                self.ai_openai_api_key,
                self.ai_anthropic_api_key,
                self.ai_openrouter_api_key,
                self.ai_groq_api_key,
            )
            if key
        ]


def _secret_values() -> dict[str, str]:
    """Read Docker secrets from the secrets directory.

    Each file is named after the environment variable it overrides
    (e.g. ``POSTGRES_PASSWORD`` -> ``/run/secrets/POSTGRES_PASSWORD``).
    Returns a mapping of env var name -> secret value. Docker mounts secrets
    as read-only files, so this is a safe source for deployment (PRD 55).
    """
    values: dict[str, str] = {}
    if not SECRETS_DIR.is_dir():
        return values
    for path in SECRETS_DIR.iterdir():
        if path.is_file():
            try:
                values[path.name.upper()] = path.read_text(encoding="utf-8").strip()
            except OSError:
                continue
    return values


@lru_cache
def get_settings() -> Settings:
    # Apply mounted Docker secrets as if they were environment variables so
    # pydantic-settings picks them up without code changes.
    for name, value in _secret_values().items():
        os.environ.setdefault(name, value)
    return Settings()
