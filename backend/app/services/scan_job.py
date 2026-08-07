"""Scan job progress tracking (PRD sections 31-32).

The scan runner calls these helpers as it walks through its phases; the job row
is what the frontend polls while a scan runs. `run_scan` runs inline today, so
job rows progress from the initial state straight to the terminal state — but
the schema and helpers are the stable contract the streaming UI will consume.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ScanJob

# Canonical stage ordering for the streaming progress UI (PRD section 32).
STAGE_ORDER = [
    "target_validation",
    "recon",
    "scanning",
    "analyzing",
    "report_generation",
]

PROGRESS_BY_STAGE: dict[str, int] = {
    "target_validation": 5,
    "recon": 25,
    "scanning": 60,
    "analyzing": 85,
    "report_generation": 95,
}


async def get_job(session: AsyncSession, scan_id: int) -> ScanJob | None:
    result = await session.execute(select(ScanJob).where(ScanJob.scan_id == scan_id))
    return result.scalar_one_or_none()


async def create_job(
    session: AsyncSession,
    scan_id: int,
    *,
    status: str,
    stage: str | None = None,
    message: str | None = None,
) -> ScanJob:
    job = ScanJob(
        scan_id=scan_id,
        status=status,
        progress=PROGRESS_BY_STAGE.get(stage or "", 0),
        current_stage=stage,
        stages=_stages_through(stage),
        message=message,
        started_at=datetime.now(timezone.utc),
    )
    session.add(job)
    await session.flush()
    return job


async def update_job(
    session: AsyncSession,
    scan_id: int,
    *,
    status: str,
    stage: str | None = None,
    message: str | None = None,
    completed: bool = False,
) -> None:
    """Upsert the job row with the latest status/progress/stage."""
    job = await get_job(session, scan_id)
    now = datetime.now(timezone.utc)
    if job is None:
        await create_job(
            session, scan_id, status=status, stage=stage, message=message
        )
        return
    job.status = status
    if stage is not None:
        job.current_stage = stage
        job.progress = PROGRESS_BY_STAGE.get(stage, job.progress)
        job.stages = _stages_through(stage)
    if message is not None:
        job.message = message
    if completed:
        job.progress = 100
        job.completed_at = now
    job.updated_at = now
    await session.flush()


def _stages_through(stage: str | None) -> list[dict[str, Any]] | None:
    if stage is None:
        return None
    index = STAGE_ORDER.index(stage) if stage in STAGE_ORDER else len(STAGE_ORDER)
    return [
        {"stage": name, "status": "done" if i < index else ("running" if i == index else "pending")}
        for i, name in enumerate(STAGE_ORDER)
    ]
