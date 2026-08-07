"""Structured output validation (PRD section 30).

The flow is: AI → raw text → extract JSON → validate schema → invalid →
retry / next provider → rule engine. This module owns extraction + validation;
the AIManager owns the retry/fallback loop.

The rule-based fallback also routes through these validators so its output is
guaranteed to satisfy the same contract as a real LLM.
"""

from __future__ import annotations

import json
import re
from typing import Any, TypeVar, cast

from pydantic import BaseModel, Field, ValidationError

T = TypeVar("T", bound=BaseModel)

PRIORITIES = ("critical", "high", "medium", "low", "info")


class AIValidationError(ValueError):
    """Raised when provider output cannot be parsed/validated."""


class FindingAnalysisOutput(BaseModel):
    """Schema for per-finding AI analysis (PRD section 30)."""

    summary: str
    impact: str
    technical_analysis: str
    remediation: str
    priority: str = Field(pattern="^(critical|high|medium|low|info)$")


class ExecutiveSummaryOutput(BaseModel):
    """Schema for the scan-level executive summary."""

    overview: str
    top_risks: list[str] = Field(default_factory=list)
    priority_actions: list[str] = Field(default_factory=list)
    recommendations: str


class CorrelationOutput(BaseModel):
    """Schema for cross-finding correlation (future use, prompt shipped now)."""

    chains: list[str] = Field(default_factory=list)
    root_causes: list[str] = Field(default_factory=list)
    priority_order: list[str] = Field(default_factory=list)


_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def extract_json(raw: str) -> dict[str, Any]:
    """Extract the first JSON object from a provider response.

    Tolerates markdown fences (```json ... ```) and stray prose around the
    object, which LLMs sometimes emit despite instructions.
    """
    if not raw:
        raise AIValidationError("Empty provider response.")
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_OBJECT_RE.search(text)
        if match is None:
            raise AIValidationError("No JSON object found in provider response.") from None
        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError as exc:
            raise AIValidationError(f"Provider response is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise AIValidationError("Provider response JSON is not an object.")
    return cast(dict[str, Any], data)


def validate_model(model: type[T], raw: str) -> T:
    """Parse+validate raw provider text against a pydantic schema."""
    data = extract_json(raw)
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        raise AIValidationError(f"Schema validation failed: {exc}") from exc


def parse_finding_analysis(raw: str) -> FindingAnalysisOutput:
    return validate_model(FindingAnalysisOutput, raw)


def parse_executive_summary(raw: str) -> ExecutiveSummaryOutput:
    return validate_model(ExecutiveSummaryOutput, raw)


def parse_correlation(raw: str) -> CorrelationOutput:
    return validate_model(CorrelationOutput, raw)
