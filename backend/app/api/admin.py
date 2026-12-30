"""Super admin dashboard API (FR-028..FR-037, docs/add_admin_dashboard.md).

All endpoints require a SUPER_ADMIN JWT. Cross-tenant reads expose metadata
only — never passwords, API keys, evidence, or chat content.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.core.database import get_db
from app.models import (
    AdminAuditLog,
    AiAnalysis,
    AiProviderUsage,
    Finding,
    Project,
    Scan,
    ScanJob,
    ScanStatus,
    Target,
    User,
    UserRole,
)
from app.schemas.admin import AdminUserUpdate
from app.services.admin_audit import log_admin_action
from app.services.scan_job import update_job

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])

ACTIVE_SCAN_STATUSES = (
    ScanStatus.QUEUED,
    ScanStatus.INITIALIZING,
    ScanStatus.RECON,
    ScanStatus.SCANNING,
    ScanStatus.ANALYZING,
    ScanStatus.GENERATING_REPORT,
)


async def require_super_admin(user: User = Depends(get_current_user)) -> User:
    """Admin guard — explicit role check on every admin request (FR-028)."""
    if user.role != UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required.",
        )
    return user


def _role_value(role: UserRole | str) -> str:
    return role.value if isinstance(role, UserRole) else str(role)


def _profile_value(profile: object) -> str:
    value = getattr(profile, "value", profile)
    return str(value)


def _user_summary(
    user: User, *, projects_count: int = 0, scans_count: int = 0
) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "name": user.name,
        "role": _role_value(user.role),
        "status": user.status,
        "created_at": user.created_at,
        "projects_count": projects_count,
        "scans_count": scans_count,
    }


def _scan_summary(scan: Scan, target: Target, owner: User | None) -> dict:
    return {
        "id": scan.id,
        "target_id": scan.target_id,
        "target_url": target.url,
        "target_hostname": target.hostname,
        "owner_id": owner.id if owner else scan.user_id,
        "owner_email": owner.email if owner else None,
        "owner_name": owner.name if owner else None,
        "anonymous": owner is None,
        "profile": _profile_value(scan.profile),
        "status": scan.status.value if isinstance(scan.status, ScanStatus) else str(scan.status),
        "security_score": scan.security_score,
        "ai_mode": scan.ai_mode,
        "ai_provider_requested": scan.ai_provider_requested,
        "ai_model_requested": scan.ai_model_requested,
        "ai_key_source": scan.ai_key_source,
        "created_at": scan.created_at,
        "started_at": scan.started_at,
        "completed_at": scan.completed_at,
    }


# ── FR-029 Admin Overview ────────────────────────────────────────────────────


@router.get("/overview")
async def admin_overview(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)

    async def _count(stmt) -> int:
        return int(await session.scalar(stmt) or 0)

    total_users = await _count(select(func.count()).select_from(User))
    total_projects = await _count(select(func.count()).select_from(Project))
    total_targets = await _count(select(func.count()).select_from(Target))
    total_scans = await _count(select(func.count()).select_from(Scan))
    new_users_week = await _count(
        select(func.count()).select_from(User).where(User.created_at >= week_ago)
    )
    new_scans_week = await _count(
        select(func.count()).select_from(Scan).where(Scan.created_at >= week_ago)
    )

    status_rows = (
        await session.execute(select(Scan.status, func.count(Scan.id)).group_by(Scan.status))
    ).all()
    status_distribution: dict[str, int] = {}
    running_scans = 0
    for scan_status, count in status_rows:
        label = (
            scan_status.value if isinstance(scan_status, ScanStatus) else str(scan_status)
        )
        status_distribution[label] = int(count)
        if scan_status in ACTIVE_SCAN_STATUSES:
            running_scans += int(count)

    ai_rows = (
        await session.execute(
            select(Scan.ai_mode, func.count(Scan.id)).group_by(Scan.ai_mode)
        )
    ).all()
    ai_mode_distribution = {
        (mode or "UNKNOWN"): int(count) for mode, count in ai_rows
    }

    traffic_map: dict[str, int] = {}
    traffic_rows = (
        await session.execute(
            select(func.date(Scan.created_at), func.count(Scan.id))
            .where(Scan.created_at >= now - timedelta(days=13))
            .group_by(func.date(Scan.created_at))
        )
    ).all()
    for day, count in traffic_rows:
        traffic_map[str(day)[:10]] = int(count)
    traffic = [
        {
            "date": (now - timedelta(days=offset)).date().isoformat(),
            "count": traffic_map.get((now - timedelta(days=offset)).date().isoformat(), 0),
        }
        for offset in range(13, -1, -1)
    ]

    return {
        "totals": {
            "users": total_users,
            "projects": total_projects,
            "targets": total_targets,
            "scans": total_scans,
            "new_users_week": new_users_week,
            "new_scans_week": new_scans_week,
        },
        "running_scans": running_scans,
        "status_distribution": status_distribution,
        "ai_mode_distribution": ai_mode_distribution,
        "traffic": traffic,
    }


# ── FR-030 Admin User Management ─────────────────────────────────────────────


@router.get("/users")
async def admin_list_users(
    search: str | None = None,
    role: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    conditions = []
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(or_(User.email.ilike(like), User.name.ilike(like)))
    if role:
        try:
            conditions.append(User.role == UserRole(role.upper()))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid role filter.") from exc
    if status_filter:
        conditions.append(User.status == status_filter)

    total_stmt = select(func.count()).select_from(User)
    stmt = select(User)
    if conditions:
        total_stmt = total_stmt.where(*conditions)
        stmt = stmt.where(*conditions)
    total = int(await session.scalar(total_stmt) or 0)

    projects_count = (
        select(func.count(Project.id))
        .where(Project.user_id == User.id)
        .correlate(User)
        .scalar_subquery()
    )
    scans_count = (
        select(func.count(Scan.id))
        .where(Scan.user_id == User.id)
        .correlate(User)
        .scalar_subquery()
    )
    rows = (
        await session.execute(
            stmt.add_columns(projects_count, scans_count)
            .order_by(User.id.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()
    items = [
        _user_summary(user, projects_count=int(pc or 0), scans_count=int(sc or 0))
        for user, pc, sc in rows
    ]
    return {"items": items, "total": total}


@router.get("/users/{user_id}")
async def admin_get_user(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    projects = list(
        (
            await session.execute(
                select(Project)
                .where(Project.user_id == user_id)
                .order_by(Project.id.desc())
                .limit(50)
            )
        ).scalars()
    )
    scan_rows = (
        await session.execute(
            select(Scan, Target)
            .join(Target, Scan.target_id == Target.id)
            .where(Scan.user_id == user_id)
            .order_by(Scan.created_at.desc())
            .limit(25)
        )
    ).all()
    scans_total = int(
        await session.scalar(
            select(func.count()).select_from(Scan).where(Scan.user_id == user_id)
        )
        or 0
    )
    return {
        **_user_summary(
            user, projects_count=len(projects), scans_count=scans_total
        ),
        "projects": [
            {"id": p.id, "name": p.name, "created_at": p.created_at}
            for p in projects
        ],
        "scans": [
            {
                "id": s.id,
                "status": s.status.value if isinstance(s.status, ScanStatus) else str(s.status),
                "profile": _profile_value(s.profile),
                "security_score": s.security_score,
                "target_url": t.url,
                "created_at": s.created_at,
            }
            for s, t in scan_rows
        ],
    }


@router.patch("/users/{user_id}")
async def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    changes: dict = {}
    if payload.status is not None and payload.status != user.status:
        if user.id == admin.id and payload.status == "suspended":
            raise HTTPException(
                status_code=400, detail="You cannot suspend your own account."
            )
        user.status = payload.status
        if payload.status == "suspended":
            # Revoke outstanding sessions immediately.
            user.token_version += 1
        changes["status"] = payload.status

    if payload.role is not None:
        new_role = UserRole(payload.role)
        if user.id == admin.id and new_role != UserRole.SUPER_ADMIN:
            raise HTTPException(
                status_code=400, detail="You cannot demote your own account."
            )
        if new_role != user.role:
            user.role = new_role
            changes["role"] = payload.role

    if changes:
        await log_admin_action(
            session,
            admin_user_id=admin.id,
            action="user.update",
            target_type="user",
            target_id=user.id,
            metadata=changes,
        )
        await session.commit()
        await session.refresh(user)
    return _user_summary(user)


@router.post("/users/{user_id}/force-logout")
async def admin_force_logout(
    user_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.token_version += 1
    await log_admin_action(
        session,
        admin_user_id=admin.id,
        action="user.force_logout",
        target_type="user",
        target_id=user.id,
        metadata={"token_version": user.token_version},
    )
    await session.commit()
    return {"ok": True, "token_version": user.token_version}


# ── FR-031 Admin Project & Target Management ─────────────────────────────────


@router.get("/projects")
async def admin_list_projects(
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    conditions = []
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(
            or_(
                Project.name.ilike(like),
                User.email.ilike(like),
                User.name.ilike(like),
            )
        )

    base_from = select(Project, User).outerjoin(User, Project.user_id == User.id)
    count_stmt = (
        select(func.count()).select_from(Project).outerjoin(User, Project.user_id == User.id)
    )
    if conditions:
        base_from = base_from.where(*conditions)
        count_stmt = count_stmt.where(*conditions)
    total = int(await session.scalar(count_stmt) or 0)

    targets_count = (
        select(func.count(Target.id))
        .where(Target.project_id == Project.id)
        .correlate(Project)
        .scalar_subquery()
    )
    scans_count = (
        select(func.count(Scan.id))
        .select_from(Scan)
        .join(Target, Scan.target_id == Target.id)
        .where(Target.project_id == Project.id)
        .correlate(Project)
        .scalar_subquery()
    )
    rows = (
        await session.execute(
            base_from.add_columns(targets_count, scans_count)
            .order_by(Project.id.desc())
            .offset(offset)
            .limit(limit)
        )
    ).all()
    items = [
        {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "owner_id": project.user_id,
            "owner_email": owner.email if owner else None,
            "owner_name": owner.name if owner else None,
            "targets_count": int(tc or 0),
            "scans_count": int(sc or 0),
            "created_at": project.created_at,
        }
        for project, owner, tc, sc in rows
    ]
    return {"items": items, "total": total}


@router.get("/projects/{project_id}")
async def admin_get_project(
    project_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    project = await session.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    owner = await session.get(User, project.user_id) if project.user_id else None
    targets = list(
        (
            await session.execute(
                select(Target)
                .where(Target.project_id == project_id)
                .order_by(Target.id)
            )
        ).scalars()
    )
    scan_rows = (
        await session.execute(
            select(Scan, Target)
            .join(Target, Scan.target_id == Target.id)
            .where(Target.project_id == project_id)
            .order_by(Scan.created_at.desc())
            .limit(50)
        )
    ).all()
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "owner_id": project.user_id,
        "owner_email": owner.email if owner else None,
        "owner_name": owner.name if owner else None,
        "created_at": project.created_at,
        "targets": [
            {
                "id": t.id,
                "url": t.url,
                "hostname": t.hostname,
                "authorization_confirmed": t.authorization_confirmed,
                "created_at": t.created_at,
            }
            for t in targets
        ],
        "scans": [
            {
                "id": s.id,
                "target_url": t.url,
                "status": s.status.value if isinstance(s.status, ScanStatus) else str(s.status),
                "profile": _profile_value(s.profile),
                "security_score": s.security_score,
                "created_at": s.created_at,
            }
            for s, t in scan_rows
        ],
    }


# ── FR-032 Admin Scan Monitoring ─────────────────────────────────────────────


@router.get("/scans")
async def admin_list_scans(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    conditions = []
    if status_filter:
        try:
            conditions.append(Scan.status == ScanStatus(status_filter.upper()))
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid status filter.") from exc
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(
            or_(
                Target.url.ilike(like),
                Target.hostname.ilike(like),
                User.email.ilike(like),
            )
        )

    base = (
        select(Scan, Target, User)
        .join(Target, Scan.target_id == Target.id)
        .outerjoin(User, Scan.user_id == User.id)
    )
    count_stmt = (
        select(func.count())
        .select_from(Scan)
        .join(Target, Scan.target_id == Target.id)
        .outerjoin(User, Scan.user_id == User.id)
    )
    if conditions:
        base = base.where(*conditions)
        count_stmt = count_stmt.where(*conditions)
    total = int(await session.scalar(count_stmt) or 0)
    rows = (
        await session.execute(
            base.order_by(Scan.created_at.desc()).offset(offset).limit(limit)
        )
    ).all()
    return {
        "items": [_scan_summary(s, t, u) for s, t, u in rows],
        "total": total,
    }


@router.get("/scans/{scan_id}")
async def admin_get_scan(
    scan_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    target = await session.get(Target, scan.target_id)
    owner = await session.get(User, scan.user_id) if scan.user_id else None
    job = (
        await session.execute(select(ScanJob).where(ScanJob.scan_id == scan_id))
    ).scalar_one_or_none()
    findings = list(
        (
            await session.execute(
                select(Finding)
                .where(Finding.scan_id == scan_id)
                .order_by(Finding.severity, Finding.title)
            )
        ).scalars()
    )
    recon = scan.recon or {}
    scanner_errors = {
        name: str(data.get("error"))[:300]
        for name, data in recon.items()
        if isinstance(data, dict) and data.get("error")
    }
    analyses_count = int(
        await session.scalar(
            select(func.count()).select_from(AiAnalysis).where(AiAnalysis.scan_id == scan_id)
        )
        or 0
    )
    summary = _scan_summary(scan, target, owner) if target else {"id": scan.id}
    return {
        "scan": summary,
        "job": (
            {
                "status": job.status,
                "progress": job.progress,
                "current_stage": job.current_stage,
                "stages": job.stages,
                "message": job.message,
                "started_at": job.started_at,
                "completed_at": job.completed_at,
            }
            if job
            else None
        ),
        "findings": [
            {
                "id": f.id,
                "title": f.title,
                "severity": f.severity,
                "category": f.category,
                "confidence": f.confidence,
                "cvss_score": f.cvss_score,
            }
            for f in findings
        ],
        "scanner_errors": scanner_errors,
        "ai_analyses_count": analyses_count,
    }


@router.post("/scans/{scan_id}/cancel")
async def admin_cancel_scan(
    scan_id: int,
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    if scan.status not in ACTIVE_SCAN_STATUSES:
        raise HTTPException(
            status_code=400, detail="Only running or queued scans can be cancelled."
        )
    previous = scan.status.value
    scan.status = ScanStatus.CANCELLED
    await update_job(
        session,
        scan.id,
        status="CANCELLED",
        message="Cancelled by admin.",
        completed=True,
    )
    await log_admin_action(
        session,
        admin_user_id=admin.id,
        action="scan.cancel",
        target_type="scan",
        target_id=scan.id,
        metadata={"previous_status": previous},
    )
    await session.commit()
    return {"ok": True, "status": "CANCELLED"}


# ── FR-033 Admin AI Provider Health ──────────────────────────────────────────


@router.get("/ai-providers")
async def admin_ai_providers(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    rows = (
        await session.execute(
            select(
                AiProviderUsage.provider,
                func.coalesce(func.sum(AiProviderUsage.requests), 0),
                func.coalesce(func.sum(AiProviderUsage.successes), 0),
                func.coalesce(func.sum(AiProviderUsage.failures), 0),
                func.coalesce(func.sum(AiProviderUsage.rate_limit_hits), 0),
                func.coalesce(func.sum(AiProviderUsage.tokens_used), 0),
            )
            .group_by(AiProviderUsage.provider)
            .order_by(AiProviderUsage.provider)
        )
    ).all()
    providers = []
    total_requests = total_successes = total_failures = 0
    for provider, requests, successes, failures, rate_limits, tokens in rows:
        requests, successes, failures = int(requests), int(successes), int(failures)
        rate_limits, tokens = int(rate_limits), int(tokens)
        total_requests += requests
        total_successes += successes
        total_failures += failures
        providers.append(
            {
                "provider": provider,
                "requests": requests,
                "successes": successes,
                "failures": failures,
                "rate_limit_hits": rate_limits,
                "tokens_used": tokens,
                "success_rate": round(successes / requests * 100, 1) if requests else 0.0,
                "alert": requests > 0 and successes == 0 and failures >= 3,
            }
        )
    rule_based_requests = sum(
        p["requests"] for p in providers if p["provider"] == "rule_based"
    )
    fallback_rate = (
        round(rule_based_requests / total_requests * 100, 1) if total_requests else 0.0
    )
    return {
        "providers": providers,
        "totals": {
            "requests": total_requests,
            "successes": total_successes,
            "failures": total_failures,
        },
        "fallback_rate": fallback_rate,
    }


# ── FR-034 Schedule & Notification Monitoring (placeholder until v1.2.0) ─────


@router.get("/schedules")
async def admin_schedules(
    admin: User = Depends(require_super_admin),
) -> dict:
    return {
        "available": False,
        "reason": "Scheduled scans are planned for v1.2.0 (Continuous Security).",
        "items": [],
    }


@router.get("/notifications")
async def admin_notifications(
    admin: User = Depends(require_super_admin),
) -> dict:
    return {
        "available": False,
        "reason": "Notification channels are planned for v1.2.0 (Continuous Security).",
        "items": [],
    }


# ── FR-035 Abuse & Rate Limit Monitoring (placeholder) ───────────────────────


@router.get("/security/abuse")
async def admin_security_abuse(
    admin: User = Depends(require_super_admin),
) -> dict:
    return {
        "available": False,
        "reason": "Abuse and SSRF event logging is not persisted yet (limiter is in-memory).",
        "rate_limited": [],
        "suspicious_targets": [],
        "ssrf_attempts": [],
    }


# ── FR-036 Admin System & Infra Health ───────────────────────────────────────


@router.get("/system")
async def admin_system(
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    status_rows = (
        await session.execute(select(Scan.status, func.count(Scan.id)).group_by(Scan.status))
    ).all()
    by_status: dict[str, int] = {}
    active_scans = 0
    for scan_status, count in status_rows:
        label = (
            scan_status.value if isinstance(scan_status, ScanStatus) else str(scan_status)
        )
        by_status[label] = int(count)
        if scan_status in ACTIVE_SCAN_STATUSES:
            active_scans += int(count)

    last_scan_at = await session.scalar(select(func.max(Scan.created_at)))
    db_size_bytes: int | None = None
    try:
        if session.bind is not None and session.bind.dialect.name == "postgresql":
            db_size_bytes = int(
                await session.scalar(text("SELECT pg_database_size(current_database())")) or 0
            )
    except Exception:  # noqa: BLE001 - size probe must never break the page
        db_size_bytes = None

    return {
        "queue_length": by_status.get("QUEUED", 0),
        "active_scans": active_scans,
        "total_scans": sum(by_status.values()),
        "scans_by_status": by_status,
        "last_scan_at": last_scan_at,
        "worker": {
            "status": "unknown",
            "note": "Worker heartbeat is not implemented yet.",
        },
        "database": {"size_bytes": db_size_bytes},
        "reports": {"storage": "generated on demand (not stored)"},
    }


# ── FR-037 Admin Audit Log ───────────────────────────────────────────────────


@router.get("/audit-logs")
async def admin_audit_logs(
    action: str | None = None,
    admin_id: int | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_db),
    admin: User = Depends(require_super_admin),
) -> dict:
    conditions = []
    if action:
        conditions.append(AdminAuditLog.action == action)
    if admin_id:
        conditions.append(AdminAuditLog.admin_user_id == admin_id)

    total_stmt = select(func.count()).select_from(AdminAuditLog)
    stmt = select(AdminAuditLog, User).outerjoin(
        User, AdminAuditLog.admin_user_id == User.id
    )
    if conditions:
        total_stmt = total_stmt.where(*conditions)
        stmt = stmt.where(*conditions)
    total = int(await session.scalar(total_stmt) or 0)
    rows = (
        await session.execute(
            stmt.order_by(AdminAuditLog.id.desc()).offset(offset).limit(limit)
        )
    ).all()
    items = [
        {
            "id": log.id,
            "admin_user_id": log.admin_user_id,
            "admin_email": admin_user.email if admin_user else None,
            "admin_name": admin_user.name if admin_user else None,
            "action": log.action,
            "target_type": log.target_type,
            "target_id": log.target_id,
            "metadata": log.meta,
            "created_at": log.created_at,
        }
        for log, admin_user in rows
    ]
    return {"items": items, "total": total}
