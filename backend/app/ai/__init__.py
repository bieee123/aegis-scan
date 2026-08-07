"""AI layer package (PRD sections 22-30, Sprint 3).

AI must never be a single point of failure: every provider call goes through
AIManager's fallback chain, and the final fallback is the deterministic
RuleBasedProvider, so a scan always produces analysis text even when every
external AI is down.
"""

from app.ai.base import (
    AIProvider,
    AnalysisResult,
    FindingContext,
    ProviderInfo,
    ProviderKind,
    ProviderResponse,
    SummaryContext,
    SummaryResult,
)
from app.ai.manager import (
    AIManager,
    AIUnavailableError,
    build_manager,
    group_findings,
)

__all__ = [
    "AIManager",
    "AIProvider",
    "AIUnavailableError",
    "AnalysisResult",
    "FindingContext",
    "ProviderInfo",
    "ProviderKind",
    "ProviderResponse",
    "SummaryContext",
    "SummaryResult",
    "build_manager",
    "group_findings",
]
