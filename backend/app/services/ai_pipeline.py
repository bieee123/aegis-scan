"""AI analysis orchestration for scans (PRD sections 22-30, 67).

Runs during the ANALYZING phase. The pipeline NEVER raises: any provider
failure is contained by the AIManager fallback chain, and any unexpected
pipeline error is logged and swallowed so the scan still completes. When
everything is down the deterministic RuleBasedProvider still produces analysis
text (PRD section 67: the AI-unavailable path must still yield a complete,
useful report).

This module does not commit — the scan runner commits once at the end so the
findings, analyses, usage counters and status persist atomically.
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.context import build_finding_context, build_summary_context
from app.ai.manager import AIManager, build_manager
from app.core.config import Settings, get_settings
from app.models import AiAnalysis, AiProviderUsage, Finding, Scan
from app.models.ai import ANALYSIS_TYPE_FINDING, ANALYSIS_TYPE_SUMMARY
from app.services.byok import discard_api_key, retrieve_api_key
from app.services.metrics import record_ai_attempt, record_ai_fallback

logger = logging.getLogger("aegisscan.ai.pipeline")

FINDING_PROMPT_VERSION = "finding-analysis-v1"
SUMMARY_PROMPT_VERSION = "executive-summary-v1"


async def run_ai_analysis(
    session: AsyncSession,
    scan: Scan,
    *,
    target_url: str,
    settings: Settings | None = None,
    provider_override: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Analyze a scan's findings through the fallback chain. Never raises."""
    settings = settings or get_settings()
    result: dict[str, Any] = {
        "status": "AI UNAVAILABLE",
        "groups": 0,
        "analyses": 0,
        "summary": False,
        "providers": [],
    }

    if not settings.ai_enabled:
        scan.ai_mode = "AI UNAVAILABLE"
        return result

    if provider_override is None:
        provider_override = await _resolve_provider_override(session, scan, settings)

    manager = (
        build_manager(settings, overrides=provider_override)
        if provider_override
        else build_manager(settings)
    )
    result["providers"] = manager.chain

    try:
        findings = (
            (
                await session.execute(select(Finding).where(Finding.scan_id == scan.id))
            )
            .scalars()
            .all()
        )

        if findings:
            analyzed_ids = await _already_analyzed_ids(session, scan.id)
            contexts = [
                build_finding_context(f) for f in findings if f.id not in analyzed_ids
            ]
            for group_result in await manager.analyze_findings(
                contexts, prompt_version=FINDING_PROMPT_VERSION
            ):
                for finding_id in group_result.finding_ids:
                    session.add(
                        _analysis_row(scan.id, finding_id, ANALYSIS_TYPE_FINDING, group_result)
                    )
                result["groups"] += 1
                result["analyses"] += len(group_result.finding_ids)

        summary_context = build_summary_context(
            target_url=target_url,
            security_score=scan.security_score,
            status=scan.status.value,
            findings=findings,
        )
        summary_result = await manager.generate_summary(
            summary_context, prompt_version=SUMMARY_PROMPT_VERSION
        )
        session.add(_summary_row(scan.id, summary_result))
        result["summary"] = True
    except Exception as exc:  # noqa: BLE001 - AI must never fail the scan
        logger.exception("ai_analysis_failed scan_id=%s error=%s", scan.id, exc)

    await _persist_usage(session, manager, scan)
    scan.ai_mode = manager.status
    await discard_api_key(session, scan.id)

    for provider in manager.chain:
        record_ai_attempt(provider, manager.status.lower().replace(" ", "_"))
    if len(manager.chain) > 1:
        for provider in manager.chain[:-1]:
            record_ai_fallback(provider)

    logger.info(
        "ai_analysis_completed scan_id=%s status=%s groups=%d analyses=%d summary=%s chain=%s",
        scan.id,
        manager.status,
        result["groups"],
        result["analyses"],
        result["summary"],
        ",".join(manager.chain),
    )
    result["status"] = manager.status
    return result


async def _resolve_provider_override(
    session: AsyncSession,
    scan: Scan,
    settings: Settings,
) -> dict[str, dict[str, str]] | None:
    """Build the provider override for a scan's requested model.

    - BYOK scans use the user's stored (encrypted) key + requested model.
    - Free-tier scans pin the chosen provider's configured free key/model.
    Returns None when nothing can/should be pinned, leaving the default chain.
    """
    from app.ai.catalog import provider_base_url, provider_config

    provider = scan.ai_provider_requested
    if not provider:
        return None

    if scan.ai_key_source == "byok":
        api_key = await retrieve_api_key(session, scan.id)
        if not api_key and scan.user_id is not None:
            from app.services.byok import get_user_api_key

            api_key = await get_user_api_key(session, scan.user_id, provider)
        if not api_key or not scan.ai_model_requested:
            return None
        base_url = provider_base_url(settings, provider)
        if base_url is None:
            return None
        return {
            provider: {
                "api_key": api_key,
                "base_url": base_url,
                "model": scan.ai_model_requested,
            }
        }
    if scan.ai_key_source == "free":
        config = provider_config(settings, provider)
        if config is None:
            return None
        return {provider: config}
    return None


async def _already_analyzed_ids(session: AsyncSession, scan_id: int) -> set[int]:
    rows = await session.execute(
        select(AiAnalysis.finding_id).where(
            AiAnalysis.scan_id == scan_id,
            AiAnalysis.analysis_type == ANALYSIS_TYPE_FINDING,
            AiAnalysis.prompt_version == FINDING_PROMPT_VERSION,
        )
    )
    return {finding_id for finding_id in rows.scalars() if finding_id is not None}


def _analysis_row(scan_id: int, finding_id: int, analysis_type: str, result: Any) -> AiAnalysis:
    output = result.output
    return AiAnalysis(
        scan_id=scan_id,
        finding_id=finding_id,
        analysis_type=analysis_type,
        provider=result.provider,
        model=result.model,
        prompt_version=result.prompt_version,
        summary=output.summary,
        impact=output.impact,
        technical_analysis=output.technical_analysis,
        remediation=output.remediation,
        priority=output.priority,
        raw_response=result.raw_response,
    )


def _summary_row(scan_id: int, result: Any) -> AiAnalysis:
    output = result.output
    return AiAnalysis(
        scan_id=scan_id,
        finding_id=None,
        analysis_type=ANALYSIS_TYPE_SUMMARY,
        provider=result.provider,
        model=result.model,
        prompt_version=result.prompt_version,
        summary=output.overview,
        impact="\n".join(output.top_risks) or None,
        technical_analysis="\n".join(output.priority_actions) or None,
        remediation=output.recommendations,
        priority=None,
        raw_response=result.raw_response,
    )


async def _persist_usage(
    session: AsyncSession, manager: AIManager, scan: Scan
) -> None:
    today = date.today()
    for (provider, model), counters in manager.usage_records().items():
        row = (
            await session.execute(
                select(AiProviderUsage).where(
                    AiProviderUsage.user_id == scan.user_id,
                    AiProviderUsage.anonymous_session_id == scan.anonymous_session_id,
                    AiProviderUsage.provider == provider,
                    AiProviderUsage.model == model,
                    AiProviderUsage.date == today,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            session.add(
                AiProviderUsage(
                    user_id=scan.user_id,
                    anonymous_session_id=scan.anonymous_session_id,
                    provider=provider,
                    model=model,
                    date=today,
                    requests=counters.requests,
                    successes=counters.successes,
                    failures=counters.failures,
                    rate_limit_hits=counters.rate_limit_hits,
                    tokens_used=counters.tokens_used,
                )
            )
        else:
            row.requests += counters.requests
            row.successes += counters.successes
            row.failures += counters.failures
            row.rate_limit_hits += counters.rate_limit_hits
            row.tokens_used += counters.tokens_used
