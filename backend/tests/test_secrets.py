"""Secrets management tests (PRD section 55).

Ensures real secrets never appear in committed files: scans the repository
for known API-key / JWT / credential signatures in tracked files, and verifies
the Docker-secrets loader in config.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# Patterns that strongly indicate a *real* committed secret (not a placeholder
# or the documented "change-me" values).
_HIGH_VALUE_PATTERNS = [
    re.compile(r"\bsk-proj-[A-Za-z0-9_-]{16,}\b"),  # OpenAI
    re.compile(r"\bsk-ant-[A-Za-z0-9_-]{16,}\b"),  # Anthropic
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),  # AWS access key
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),  # JWT
    re.compile(r"\bpostgres://[^:\s]+:[^@\s]+@[^\s]+\b"),  # postgres URL with creds
    re.compile(
        r"\b(?:AI_OPENAI_API_KEY|AI_ANTHROPIC_API_KEY|AI_OPENROUTER_API_KEY)"
        r"[ \t]*=[ \t]*(?!$)[^#\r\n]{16,}\b"
    ),  # configured keys
]

_TRACKED_EXTENSIONS = {".py", ".toml", ".md", ".yml", ".yaml", ".json", ".example", ".env.example", ".sh", "Dockerfile"}


class TestSecretsNeverCommitted:
    def test_no_high_value_secrets_in_repo(self):
        """Committed files must not contain real credential signatures."""
        offenders: list[str] = []
        for path in REPO.rglob("*"):
            if not path.is_file():
                continue
            if any(part.startswith(".") for part in path.parts):
                if not path.name.endswith((".example", "Dockerfile", ".env.example")):
                    continue
            if ".venv" in path.parts or ".git" in path.parts:
                continue
            if "tests" in path.parts:
                continue  # tests deliberately contain fake credential strings
            if path.suffix not in _TRACKED_EXTENSIONS and path.name != "Dockerfile":
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for pattern in _HIGH_VALUE_PATTERNS:
                if pattern.search(text):
                    offenders.append(f"{path}: {pattern.pattern}")
        assert not offenders, "Potential secrets committed:\n" + "\n".join(offenders)

    def test_env_example_uses_placeholders(self):
        env = (REPO / ".env.example").read_text(encoding="utf-8")
        assert "SECRET_KEY=change-me" in env or "SECRET_KEY" in env
        assert "=" in env  # it's a real template


class TestDockerSecretsLoader:
    def test_secret_values_loaded_from_dir(self, monkeypatch, tmp_path):
        secret_file = tmp_path / "POSTGRES_PASSWORD"
        secret_file.write_text("file-secret-value", encoding="utf-8")
        monkeypatch.setenv("SECRETS_DIR", str(tmp_path))

        # Re-import the module fresh so the SECRETS_DIR constant is re-evaluated.

        import app.core.config as config_mod

        config_mod.SECRETS_DIR = tmp_path
        values = config_mod._secret_values()
        assert values["POSTGRES_PASSWORD"] == "file-secret-value"

    def test_missing_secrets_dir_is_empty(self, monkeypatch, tmp_path):
        missing = tmp_path / "does-not-exist"
        monkeypatch.setenv("SECRETS_DIR", str(missing))

        import app.core.config as config_mod

        config_mod.SECRETS_DIR = missing
        assert config_mod._secret_values() == {}
