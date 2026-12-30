"""Scan runner — orchestrates the full lifecycle of a single scan.

The scan runs inline (synchronously within the API request) and walks the
statuses INITIALIZING → RECON → SCANNING → ANALYZING → COMPLETED /
COMPLETED_WITH_WARNINGS / FAILED. The ANALYZING phase runs the deterministic
rules engine: CVSS scoring, severity resolution, and the security score.
Background queueing arrives with worker scaling in a later sprint.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.models import Finding, Scan, ScanStatus, Target
from app.rules.cvss import score_cvss_vector
from app.rules.security_score import compute_security_score
from app.rules.severity import resolve_severity
from app.scanners.normalization import FindingData
from app.scanners.registry import scanners_for_profile
from app.services.ai_pipeline import run_ai_analysis
from app.services.authorization import require_authorization
from app.services.byok import discard_api_key
from app.services.errors import error_summary
from app.services.metrics import record_scan_completed, record_scan_started, record_scanner_error
from app.services.orchestration import run_scanners_parallel
from app.services.rate_limit import acquire_concurrent_scan_slot, release_concurrent_scan_slot
from app.services.scan_job import update_job
from app.services.target_validation import validate_target

logger = logging.getLogger("aegisscan.scan_runner")


class ScanRunError(RuntimeError):
    pass


async def _set_status(session: AsyncSession, scan: Scan, status: ScanStatus) -> None:
    scan.status = status
    await session.commit()


async def _is_cancelled(session: AsyncSession, scan_id: int) -> bool:
    """Cooperative cancel check: read the authoritative status from the DB."""
    status = (
        await session.execute(select(Scan.status).where(Scan.id == scan_id))
    ).scalar_one_or_none()
    return status == ScanStatus.CANCELLED


async def _abort_if_cancelled(
    session: AsyncSession, scan: Scan, *, findings_count: int = 0
) -> dict | None:
    """Stop the scan when an admin cancelled it between phases (FR-032)."""
    if not await _is_cancelled(session, scan.id):
        return None
    scan.status = ScanStatus.CANCELLED
    await discard_api_key(session, scan.id)
    await update_job(
        session,
        scan.id,
        status=ScanStatus.CANCELLED.value,
        message="Scan cancelled.",
        completed=True,
    )
    await session.commit()
    logger.info("scan_cancelled scan_id=%s", scan.id)
    return {
        "scan_id": scan.id,
        "status": ScanStatus.CANCELLED.value,
        "findings_count": findings_count,
        "failed_scanners": [],
        "recon": scan.recon or {},
        "security_score": scan.security_score,
    }


def _stage_for_status(status: ScanStatus) -> str | None:
    mapping = {
        ScanStatus.INITIALIZING: "target_validation",
        ScanStatus.RECON: "recon",
        ScanStatus.SCANNING: "scanning",
        ScanStatus.ANALYZING: "analyzing",
        ScanStatus.GENERATING_REPORT: "report_generation",
    }
    return mapping.get(status)


async def run_scan(session: AsyncSession, scan_id: int) -> dict:
    """Execute a scan synchronously and persist its findings and recon."""
    started_at = __import__("time").monotonic()
    acquire_concurrent_scan_slot()
    record_scan_started()
    try:
        return await _run_scan_impl(session, scan_id, started_at)
    except Exception:
        # Never leave an ephemeral BYOK key behind when a scan fails early.
        try:
            await discard_api_key(session, scan_id)
            await session.commit()
        except Exception:  # noqa: BLE001 - cleanup must not mask the failure
            await session.rollback()
        raise
    finally:
        release_concurrent_scan_slot()


async def _run_scan_impl(session: AsyncSession, scan_id: int, started_at: float) -> dict:
    settings = get_settings()

    result = await session.execute(select(Scan).where(Scan.id == scan_id))
    scan = result.scalar_one_or_none()
    if scan is None:
        raise ScanRunError(f"Scan {scan_id} does not exist.")

    result = await session.execute(select(Target).where(Target.id == scan.target_id))
    target = result.scalar_one_or_none()
    if target is None:
        raise ScanRunError(f"Target {scan.target_id} does not exist.")

    await require_authorization(target)

    try:
        validated = validate_target(target.url)
    except ValueError as exc:
        scan.status = ScanStatus.FAILED
        await update_job(
            session, scan.id, status=scan.status.value, message=f"Invalid target: {exc}",
            completed=True,
        )
        await session.commit()
        logger.info(
            "scan_failed scan_id=%s kind=%s error=%s",
            scan.id,
            error_summary(exc)["kind"],
            exc,
        )
        raise ScanRunError(f"Invalid target: {exc}") from exc

    # Cancel observed while still queued: stop before overwriting CANCELLED.
    aborted = await _abort_if_cancelled(session, scan)
    if aborted is not None:
        return aborted

    await _set_status(session, scan, ScanStatus.INITIALIZING)
    await update_job(
        session, scan.id, status=scan.status.value, stage=_stage_for_status(scan.status),
        message="Validating target and preparing scan.",
    )
    scan.started_at = datetime.now(timezone.utc)
    await session.commit()

    aborted = await _abort_if_cancelled(session, scan)
    if aborted is not None:
        return aborted

    await _set_status(session, scan, ScanStatus.RECON)
    await update_job(session, scan.id, status=scan.status.value, stage=_stage_for_status(scan.status))
    await _set_status(session, scan, ScanStatus.SCANNING)
    await update_job(session, scan.id, status=scan.status.value, stage=_stage_for_status(scan.status))

    options: dict = {
        "profile": scan.profile,
        "target": validated,
    }

    aborted = await _abort_if_cancelled(session, scan)
    if aborted is not None:
        return aborted

    findings, recon_by_scanner = await run_scanners_parallel(
        scanners_for_profile(scan.profile),
        validated,
        options,
        max_concurrency=settings.scan_max_concurrency,
    )

    # Cancellation observed while scanners were running: stop before persisting
    # findings / running the (potentially slow) AI analysis.
    aborted = await _abort_if_cancelled(session, scan)
    if aborted is not None:
        return aborted

    await _set_status(session, scan, ScanStatus.ANALYZING)
    await update_job(
        session, scan.id, status=scan.status.value, stage=_stage_for_status(scan.status),
        message=f"Analyzing {len(findings)} findings.",
    )

    _enrich_findings(findings)

    await _persist_findings(session, scan, findings)
    scan.recon = recon_by_scanner
    scan.completed_at = datetime.now(timezone.utc)

    score = compute_security_score(findings)
    scan.security_score = score

    # AI layer (Sprint 3). Never fails the scan: failures are contained by the
    # fallback chain and any unexpected pipeline error is swallowed below.
    try:
        await run_ai_analysis(session, scan, target_url=validated.url)
    except Exception as exc:  # noqa: BLE001 - AI must never fail the scan
        logger.exception("ai_pipeline_unexpected scan_id=%s error=%s", scan.id, exc)
        scan.ai_mode = "AI UNAVAILABLE"

    # A cancel that arrived during the AI phase wins over marking the scan done.
    if await _is_cancelled(session, scan.id):
        scan.status = ScanStatus.CANCELLED
        await update_job(
            session,
            scan.id,
            status=ScanStatus.CANCELLED.value,
            message="Scan cancelled.",
            completed=True,
        )
        await session.commit()
        logger.info("scan_cancelled scan_id=%s", scan.id)
        return {
            "scan_id": scan.id,
            "status": ScanStatus.CANCELLED.value,
            "findings_count": len(findings),
            "failed_scanners": [],
            "recon": recon_by_scanner,
            "security_score": score,
        }

    failed = [name for name, data in recon_by_scanner.items() if data.get("error")]
    for name in failed:
        record_scanner_error(name)
    scan.status = (
        ScanStatus.COMPLETED_WITH_WARNINGS if failed else ScanStatus.COMPLETED
    )
    await update_job(
        session,
        scan.id,
        status=scan.status.value,
        stage="report_generation",
        message=(
            "Scan completed with warnings on some scanners."
            if failed
            else "Scan completed."
        ),
        completed=True,
    )
    await session.commit()

    elapsed = __import__("time").monotonic() - started_at
    record_scan_completed(
        status=scan.status.value,
        findings_count=len(findings),
        duration_seconds=elapsed,
    )

    logger.info(
        "scan_completed scan_id=%s status=%s findings=%d failed_scanners=%s security_score=%s",
        scan.id,
        scan.status.value,
        len(findings),
        failed or "none",
        score,
    )

    return {
        "scan_id": scan.id,
        "status": scan.status.value,
        "findings_count": len(findings),
        "failed_scanners": failed,
        "recon": recon_by_scanner,
        "security_score": score,
    }


def _enrich_findings(findings: list[FindingData]) -> None:
    """Resolve CVSS scores and authoritative severity deterministically.

    A finding that carries a CVSS vector but no pre-computed score gets its
    score calculated here. Severity is then resolved (raised to the CVSS band
    when the base score is higher; never lowered).
    """
    for finding in findings:
        if finding.cvss_score is None and finding.cvss_vector:
            parsed = score_cvss_vector(finding.cvss_vector)
            if parsed is not None:
                finding.cvss_score = parsed.score
        finding.severity = resolve_severity(finding.severity, finding.cvss_score)


async def _persist_findings(
    session: AsyncSession, scan: Scan, findings: list[FindingData]
) -> None:
    for data in findings:
        session.add(
            Finding(
                scan_id=scan.id,
                fingerprint=data.fingerprint,
                title=data.title,
                category=data.category,
                severity=data.severity,
                confidence=data.confidence,
                source=data.source,
                description=data.description,
                impact=data.impact,
                evidence=data.evidence,
                remediation=data.remediation,
                cvss_score=data.cvss_score,
                cvss_vector=data.cvss_vector,
            )
        )
    await session.flush()
