"""API v1 routers.

Scan read endpoints support two views (PRD section 3, Sprint 2):
- `view=preview` — public; returns sanitized, truncated data with no evidence,
  remediation, or raw recon.
- `view=full` (default) — requires ownership of the scan, resolved via the
  X-User-Id / X-Session-Id headers or a JWT Bearer token (Sprint 4). Real
  authentication lands with JWT in Sprint 4; the legacy headers are kept for
  anonymous-session access.

Sprint 5 adds rate limiting (PRD section 53) and observability (section 57).
"""

from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.ai.catalog import (
    BYOK_PROVIDERS,
    ModelSelectionError,
    byok_model_options,
    free_model_options,
    validate_model_selection,
)
from app.api.auth import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models import (
    AiAnalysis,
    AiProviderUsage,
    ChatMessage,
    Finding,
    Scan,
    ScanJob,
    Target,
    User,
)
from app.schemas import (
    AiAnalysisOut,
    AiModelCatalogOut,
    AiStatusOut,
    AnonymousScanCreate,
    ChatMessageCreate,
    ChatMessageOut,
    FindingOut,
    FindingPreview,
    ProviderUsageOut,
    ScanCreate,
    ScanJobOut,
    ScanOut,
    ScanPreview,
    TargetCreate,
    TargetOut,
    UserApiKeyCreate,
    UserApiKeyOut,
)
from app.services.authorization import confirm_authorization, scan_owned_by
from app.services.byok import (
    count_free_scans_today,
    delete_user_api_key,
    get_user_api_key,
    list_user_api_key_providers,
    save_user_api_key,
    store_api_key,
)
from app.services.metrics import metrics_prometheus, record_rate_limit_rejection
from app.services.rate_limit import (
    RateLimitExceededError,
    check_api_rate_limit,
    check_concurrent_scan_capacity,
    check_scan_creation_rate,
)
from app.services.reporting import (
    build_json_report,
    build_pdf_report,
    build_recon_teaser,
    build_report_data,
    build_web_report_html,
)
from app.services.scan_job import get_job
from app.services.scan_runner import ScanRunError, run_scan
from app.services.target_validation import TargetValidationError, validate_target

router = APIRouter(prefix="/api/v1")

ViewMode = Literal["preview", "full"]


def _user_id_from_header(value: str | None) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(value.strip())
    except ValueError:
        return None


async def _user_id_from_request(
    request: Request, session: AsyncSession | None = None
) -> int | None:
    """Resolve an authenticated user id from JWT Bearer, else the legacy header.

    When a session is provided, revoked tokens (token_version mismatch) and
    suspended accounts are treated as unauthenticated.
    """
    from app.models import User
    from app.services.security import decode_access_token_claims, token_from_authorization

    token = token_from_authorization(request.headers.get("Authorization"))
    if token is not None:
        claims = decode_access_token_claims(token)
        if claims is None:
            return None
        if session is not None:
            user = await session.get(User, claims["user_id"])
            if user is None or user.status == "suspended":
                return None
            if int(claims.get("tv", 0)) != user.token_version:
                return None
        return claims["user_id"]
    return _user_id_from_header(request.headers.get("X-User-Id"))


async def _enforce_scan_rate_limits(
    request: Request,
    *,
    user_id: int | None,
    anonymous_session_id: str | None,
    target_id: int | None,
    session: AsyncSession,
) -> None:
    """Apply scan-creation rate limits, raising 429 with Retry-After."""
    try:
        check_api_rate_limit(request)
        check_scan_creation_rate(
            request,
            user_id=user_id,
            anonymous_session_id=anonymous_session_id,
            target_id=target_id,
        )
        await check_concurrent_scan_capacity(session)
    except RateLimitExceededError as exc:
        record_rate_limit_rejection(exc.bucket)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
            headers={"Retry-After": str(int(exc.retry_after_seconds))},
        ) from exc


async def _require_full_access(
    scan: Scan, request: Request, session: AsyncSession
) -> None:
    user_id = await _user_id_from_request(request, session)
    session_id = request.headers.get("X-Session-Id")
    if not scan_owned_by(scan, user_id=user_id, anonymous_session_id=session_id):
        raise HTTPException(
            status_code=403,
            detail="Full scan details require ownership of this scan.",
        )


async def _prepare_scan_ai(
    scan: Scan,
    *,
    session: AsyncSession,
    provider: str | None,
    model: str | None,
    api_key: str | None,
    user_id: int | None,
) -> None:
    """Validate the landing-page model selection and stamp the scan.

    BYOK selections store the (encrypted) key against the scan id; free-tier
    selections are capped by the daily free quota. Raises HTTPException on
    invalid selections or when the quota is exhausted.
    """
    settings = get_settings()
    api_key = (api_key or "").strip() or None
    if (
        api_key is None
        and provider
        and provider.strip().lower() in BYOK_PROVIDERS
        and user_id is not None
    ):
        api_key = await get_user_api_key(
            session, user_id, provider.strip().lower()
        )
    try:
        sel_provider, sel_model, key_source = validate_model_selection(
            settings, provider=provider, model=model, api_key=api_key
        )
    except ModelSelectionError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    scan.ai_provider_requested = sel_provider
    scan.ai_model_requested = sel_model
    scan.ai_key_source = key_source

    if key_source == "byok":
        await store_api_key(session, scan.id, api_key.strip())
    elif key_source == "free":
        used = await count_free_scans_today(
            session,
            user_id=user_id,
            anonymous_session_id=scan.anonymous_session_id,
            exclude_scan_id=scan.id,
        )
        limit = settings.ai_free_daily_quota
        if limit and used >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    f"Free AI analysis daily quota reached ({limit}/day). "
                    "Use your own API key or try again tomorrow."
                ),
            )


def _scan_preview(scan: Scan) -> ScanPreview:
    return ScanPreview(
        id=scan.id,
        target_id=scan.target_id,
        profile=scan.profile,
        status=scan.status.value,
        security_score=scan.security_score,
        ai_mode=scan.ai_mode,
        recon_teaser=build_recon_teaser(scan.recon),
        started_at=scan.started_at,
        completed_at=scan.completed_at,
        created_at=scan.created_at,
    )


async def _scan_ai_status(session: AsyncSession, scan: Scan) -> dict:
    rows = await session.execute(
        select(AiAnalysis).where(AiAnalysis.scan_id == scan.id)
    )
    analyses = list(rows.scalars())
    finding_analyses = [a for a in analyses if a.analysis_type == "finding"]
    return {
        "scan_id": scan.id,
        "status": scan.ai_mode,
        "findings_analyzed": len(finding_analyses),
        "summary": any(a.analysis_type == "executive_summary" for a in analyses),
        "providers": sorted({a.provider for a in analyses}),
    }


@router.get("/health", tags=["system"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "aegisscan-api"}


@router.get("/metrics", response_class=PlainTextResponse, tags=["system"])
async def metrics() -> str:
    """Prometheus-format metrics (PRD section 57)."""
    return metrics_prometheus()


@router.post("/targets", response_model=TargetOut, status_code=status.HTTP_201_CREATED, tags=["targets"])
async def create_target(
    payload: TargetCreate,
    session: AsyncSession = Depends(get_db),
) -> Target:
    try:
        validated = validate_target(payload.url)
    except TargetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not payload.authorization_confirmed:
        raise HTTPException(
            status_code=403,
            detail="Authorization confirmation is required before creating a target.",
        )

    target = Target(
        project_id=payload.project_id,
        url=validated.url,
        hostname=validated.hostname,
        authorization_confirmed=True,
    )
    session.add(target)
    await session.commit()
    await session.refresh(target)
    return target


@router.get("/targets/{target_id}", response_model=TargetOut, tags=["targets"])
async def get_target(
    target_id: int,
    session: AsyncSession = Depends(get_db),
) -> Target:
    target = await session.get(Target, target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")
    return target


@router.post("/targets/{target_id}/authorize", response_model=TargetOut, tags=["targets"])
async def authorize_target(
    target_id: int,
    session: AsyncSession = Depends(get_db),
) -> Target:
    try:
        return await confirm_authorization(
            session, target_id=target_id, user_id=None, anonymous_session_id=None
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


async def _chat_owner(
    request: Request,
    session: AsyncSession,
) -> tuple[int | None, str | None]:
    """Resolve chat ownership from JWT/legacy header (user) or session header."""
    user_id = await _user_id_from_request(request, session)
    if user_id is not None:
        return user_id, None
    session_id = request.headers.get("X-Session-Id")
    return None, (session_id.strip() if session_id and session_id.strip() else None)


@router.get("/chat/messages", response_model=list[ChatMessageOut], tags=["chat"])
async def list_chat_messages(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> list[ChatMessage]:
    """Chat history for the current owner (user or anonymous session)."""
    user_id, session_id = await _chat_owner(request, session)
    if user_id is None and session_id is None:
        return []
    query = select(ChatMessage)
    if user_id is not None:
        query = query.where(ChatMessage.user_id == user_id)
    else:
        query = query.where(ChatMessage.anonymous_session_id == session_id)
    result = await session.execute(query.order_by(ChatMessage.created_at, ChatMessage.id))
    return list(result.scalars())


@router.post(
    "/chat/messages",
    response_model=ChatMessageOut,
    status_code=status.HTTP_201_CREATED,
    tags=["chat"],
)
async def create_chat_message(
    payload: ChatMessageCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> ChatMessage:
    """Append a chat message to the current owner's history."""
    user_id, session_id = await _chat_owner(request, session)
    message = ChatMessage(
        user_id=user_id,
        anonymous_session_id=None if user_id is not None else session_id,
        role=payload.role,
        text=payload.text,
        status=payload.status,
        scan_id=payload.scan_id,
    )
    session.add(message)
    await session.commit()
    await session.refresh(message)
    return message


@router.post("/scans", response_model=ScanOut, status_code=status.HTTP_201_CREATED, tags=["scans"])
async def create_scan(
    payload: ScanCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> Scan:
    target = await session.get(Target, payload.target_id)
    if target is None:
        raise HTTPException(status_code=404, detail="Target not found")

    if not target.authorization_confirmed:
        raise HTTPException(
            status_code=403,
            detail="Target has not been authorized. Confirm authorization before scanning.",
        )

    await _enforce_scan_rate_limits(
        request,
        user_id=payload.user_id,
        anonymous_session_id=payload.anonymous_session_id,
        target_id=payload.target_id,
        session=session,
    )

    scan = Scan(
        target_id=payload.target_id,
        user_id=payload.user_id,
        anonymous_session_id=payload.anonymous_session_id,
        profile=payload.profile,
    )
    session.add(scan)
    await session.flush()
    await _prepare_scan_ai(
        scan,
        session=session,
        provider=payload.provider,
        model=payload.model,
        api_key=payload.api_key,
        user_id=await _user_id_from_request(request, session),
    )
    await session.commit()
    await session.refresh(scan)

    if get_settings().scan_execution_mode == "queued":
        from app.services.scan_job import create_job

        await create_job(session, scan.id, status="QUEUED", message="Queued for the scanner worker.")
        await session.commit()
        await session.refresh(scan)
        return scan

    try:
        await run_scan(session, scan.id)
    except ScanRunError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await session.refresh(scan)
    return scan


@router.post(
    "/scans/anonymous",
    response_model=ScanOut,
    status_code=status.HTTP_201_CREATED,
    tags=["scans"],
)
async def create_anonymous_scan(
    payload: AnonymousScanCreate,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> Scan:
    """Create an anonymous scan directly from a URL (public landing page).

    The public flow (PRD 42.1) submits a URL before login. This endpoint
    creates the target + scan owned by the anonymous session so it can later be
    claimed (PRD section 37).
    """
    try:
        validated = validate_target(payload.url)
    except TargetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if not payload.authorization_confirmed:
        raise HTTPException(
            status_code=403,
            detail="Authorization confirmation is required before scanning.",
        )

    # Anonymous targets hang off a lightweight anonymous project so the FK
    # on targets.project_id is satisfied; ownership follows the scan's
    # anonymous_session_id until it is claimed by a user.
    from app.models import Project

    await _enforce_scan_rate_limits(
        request,
        user_id=None,
        anonymous_session_id=payload.anonymous_session_id,
        target_id=None,
        session=session,
    )

    anonymous_project = await session.execute(
        select(Project).where(Project.name == "__anonymous__")
    )
    project = anonymous_project.scalar_one_or_none()
    if project is None:
        project = Project(name="__anonymous__", user_id=None)
        session.add(project)
        await session.flush()

    existing = (
        await session.execute(
            select(Target).where(
                Target.project_id == project.id,
                Target.url == validated.url,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        target = existing
    else:
        target = Target(
            project_id=project.id,
            url=validated.url,
            hostname=validated.hostname,
            authorization_confirmed=True,
        )
        session.add(target)
        await session.flush()

    scan = Scan(
        target_id=target.id,
        user_id=None,
        anonymous_session_id=payload.anonymous_session_id,
        profile=payload.profile,
    )
    session.add(scan)
    await session.flush()
    await _prepare_scan_ai(
        scan,
        session=session,
        provider=payload.provider,
        model=payload.model,
        api_key=payload.api_key,
        user_id=await _user_id_from_request(request, session),
    )
    await session.commit()
    await session.refresh(scan)

    if get_settings().scan_execution_mode == "queued":
        from app.services.scan_job import create_job

        await create_job(session, scan.id, status="QUEUED", message="Queued for the scanner worker.")
        await session.commit()
        await session.refresh(scan)
        return scan

    try:
        await run_scan(session, scan.id)
    except ScanRunError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await session.refresh(scan)
    return scan

    try:
        await run_scan(session, scan.id)
    except ScanRunError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    await session.refresh(scan)
    return scan


@router.get("/scans", response_model=list[ScanPreview], tags=["scans"])
async def list_scans(
    request: Request,
    limit: int = 10,
    offset: int = 0,
    owner: Literal["me"] | None = None,
    session: AsyncSession = Depends(get_db),
) -> list[ScanPreview]:
    """Recent scan summaries (public preview mode) for the landing page.

    When `owner=me`, restrict to scans owned by the authenticated user
    (JWT / X-User-Id) or the anonymous session (X-Session-Id).
    """
    limit = max(1, min(limit, 100))
    offset = max(0, offset)
    stmt = select(Scan).order_by(Scan.created_at.desc()).offset(offset).limit(limit)
    if owner == "me":
        user_id = await _user_id_from_request(request, session)
        session_id = request.headers.get("X-Session-Id")
        if user_id is not None:
            stmt = stmt.where(Scan.user_id == user_id)
        elif session_id:
            stmt = stmt.where(Scan.anonymous_session_id == session_id)
        else:
            return []
    result = await session.execute(stmt)
    return [_scan_preview(scan) for scan in result.scalars()]


@router.get("/scans/{scan_id}", response_model=ScanOut | ScanPreview, tags=["scans"])
async def get_scan(
    scan_id: int,
    request: Request,
    view: ViewMode = "full",
    session: AsyncSession = Depends(get_db),
) -> ScanOut | ScanPreview:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    if view == "preview":
        return _scan_preview(scan)
    await _require_full_access(scan, request, session)
    return ScanOut.model_validate(scan)


@router.get(
    "/scans/{scan_id}/findings",
    response_model=list[FindingOut] | list[FindingPreview],
    tags=["findings"],
)
async def list_scan_findings(
    scan_id: int,
    request: Request,
    view: ViewMode = "full",
    session: AsyncSession = Depends(get_db),
) -> list[FindingOut] | list[FindingPreview]:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    result = await session.execute(
        select(Finding).where(Finding.scan_id == scan_id).order_by(Finding.severity)
    )
    findings = list(result.scalars())
    if view == "preview":
        return [FindingPreview.model_validate(f) for f in findings]
    await _require_full_access(scan, request, session)
    return [FindingOut.model_validate(f) for f in findings]


@router.get("/scans/{scan_id}/report", tags=["scans"])
async def get_scan_report(
    scan_id: int,
    request: Request,
    view: ViewMode = "full",
    session: AsyncSession = Depends(get_db),
) -> dict:
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    result = await session.execute(
        select(Finding).where(Finding.scan_id == scan_id).order_by(Finding.severity)
    )
    findings = list(result.scalars())
    if view == "preview":
        return {
            "scan": _scan_preview(scan).model_dump(),
            "findings": [FindingPreview.model_validate(f).model_dump() for f in findings],
        }
    await _require_full_access(scan, request, session)
    analyses = list(
        (
            await session.execute(
                select(AiAnalysis)
                .where(AiAnalysis.scan_id == scan_id)
                .order_by(AiAnalysis.created_at)
            )
        ).scalars()
    )
    return {
        "scan_id": scan.id,
        "status": scan.status.value,
        "security_score": scan.security_score,
        "recon": scan.recon,
        "ai": await _scan_ai_status(session, scan),
        "ai_analyses": [
            AiAnalysisOut.model_validate(a).model_dump() for a in analyses
        ],
        "findings": [FindingOut.model_validate(f).model_dump() for f in findings],
    }


@router.get("/scans/{scan_id}/job", response_model=ScanJobOut, tags=["scans"])
async def get_scan_job(
    scan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> ScanJob:
    """Pollable scan job status + progress for the streaming UI (PRD section 32).

    Public enough to show progress for an anonymous scan: it carries only the
    job status/progress/stages — never evidence, remediation, or AI analysis.
    Ownership is still required to distinguish a user's own anonymous session.
    """
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    job = await get_job(session, scan_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Scan job not found")
    await _require_full_access(scan, request, session)
    return job


@router.get("/scans/{scan_id}/reports/json", tags=["reports"])
async def get_json_report(
    scan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> JSONResponse:
    """Owner-only machine-readable JSON report (PRD section 47)."""
    data = await _load_owned_report_data(session, scan_id, request)
    return JSONResponse(
        content=json.loads(build_json_report(data)),
        media_type="application/json",
    )


@router.get("/scans/{scan_id}/reports/web", response_class=HTMLResponse, tags=["reports"])
async def get_web_report(
    scan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> HTMLResponse:
    """Owner-only interactive Web report (PRD section 47)."""
    data = await _load_owned_report_data(session, scan_id, request)
    return HTMLResponse(content=build_web_report_html(data))


@router.get("/scans/{scan_id}/reports/pdf", tags=["reports"])
async def get_pdf_report(
    scan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> Response:
    """Owner-only PDF report (PRD section 47)."""
    data = await _load_owned_report_data(session, scan_id, request)
    pdf_bytes = await run_in_threadpool(build_pdf_report, data)
    filename = f"aegisscan-report-{scan_id}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


async def _load_owned_report_data(
    session: AsyncSession, scan_id: int, request: Request
) -> dict:
    """Load the report payload, enforcing scan ownership (full access)."""
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    await _require_full_access(scan, request, session)
    result = await session.execute(
        select(Finding).where(Finding.scan_id == scan_id).order_by(Finding.severity)
    )
    findings = list(result.scalars())
    analyses = list(
        (
            await session.execute(
                select(AiAnalysis).where(AiAnalysis.scan_id == scan_id)
            )
        ).scalars()
    )
    target = await session.get(Target, scan.target_id)
    return build_report_data(
        scan=scan,
        findings=findings,
        analyses=analyses,
        target_url=target.url if target else "",
    )


@router.get("/ai/status", response_model=dict, tags=["ai"])
async def ai_config_status() -> dict:
    """Global AI configuration status (public, no findings exposed).

    ``provider_order`` lists only free-tier providers (those with a configured
    server key), in fallback order — BYOK providers are never listed here.
    """
    settings = get_settings()
    order = [o.strip() for o in (settings.ai_provider_order or "").split(",") if o.strip()]
    free_providers = {opt["provider"] for opt in free_model_options(settings)}
    order = [p for p in order if p in free_providers]
    return {
        "enabled": settings.ai_enabled,
        "provider_order": order,
        "max_retries": settings.ai_max_retries,
        "timeout_seconds": settings.ai_timeout,
        "max_tokens": settings.ai_max_tokens,
        "prompt_versions": settings.ai_prompt_versions,
    }


@router.get("/ai/models", response_model=AiModelCatalogOut, tags=["ai"])
async def ai_model_catalog(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Model dropdown catalog for the landing page (public, no findings).

    ``free`` lists providers whose server key is configured (quota-capped);
    ``byok`` lists curated models unlockable with the user's own key.
    ``free_quota`` reports today's free-tier scan usage for the current owner.
    """
    settings = get_settings()
    user_id = await _user_id_from_request(request, session)
    session_id = request.headers.get("X-Session-Id")
    used = await count_free_scans_today(
        session, user_id=user_id, anonymous_session_id=session_id
    )
    my_keys = await list_user_api_key_providers(session, user_id)
    return {
        "free": free_model_options(settings),
        "byok": byok_model_options(),
        "free_quota": {"used": used, "limit": settings.ai_free_daily_quota},
        "my_keys": my_keys,
    }


@router.get("/ai/my-keys", response_model=list[UserApiKeyOut], tags=["ai"])
async def list_my_api_keys(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[dict[str, str]]:
    """Providers the current user has saved a BYOK key for (keys never exposed)."""
    providers = await list_user_api_key_providers(session, user.id)
    return [{"provider": p} for p in providers]


@router.put(
    "/ai/my-keys",
    response_model=list[UserApiKeyOut],
    tags=["ai"],
)
async def save_my_api_key(
    payload: UserApiKeyCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[dict[str, str]]:
    """Save or replace the current user's BYOK key for a provider."""
    provider = payload.provider.strip().lower()
    if provider not in BYOK_PROVIDERS:
        raise HTTPException(
            status_code=422,
            detail=f"Provider '{provider}' does not support BYOK keys.",
        )
    await save_user_api_key(session, user.id, provider, payload.api_key)
    await session.commit()
    providers = await list_user_api_key_providers(session, user.id)
    return [{"provider": p} for p in providers]


@router.delete(
    "/ai/my-keys/{provider}",
    response_model=list[UserApiKeyOut],
    tags=["ai"],
)
async def delete_my_api_key(
    provider: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
) -> list[dict[str, str]]:
    """Remove the current user's saved BYOK key for a provider."""
    removed = await delete_user_api_key(session, user.id, provider.strip().lower())
    if removed:
        await session.commit()
    providers = await list_user_api_key_providers(session, user.id)
    return [{"provider": p} for p in providers]


@router.get(
    "/scans/{scan_id}/ai-status",
    response_model=AiStatusOut,
    tags=["ai"],
)
async def get_scan_ai_status(
    scan_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> dict:
    """AI analysis status for a scan (full access only)."""
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    await _require_full_access(scan, request, session)
    return await _scan_ai_status(session, scan)


@router.get(
    "/scans/{scan_id}/findings/{finding_id}/ai-analysis",
    response_model=AiAnalysisOut,
    tags=["ai"],
)
async def get_finding_ai_analysis(
    scan_id: int,
    finding_id: int,
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> AiAnalysis:
    """AI analysis for a single finding (full access only; never public)."""
    scan = await session.get(Scan, scan_id)
    if scan is None:
        raise HTTPException(status_code=404, detail="Scan not found")
    await _require_full_access(scan, request, session)
    result = await session.execute(
        select(AiAnalysis).where(
            AiAnalysis.finding_id == finding_id,
            AiAnalysis.analysis_type == "finding",
        )
    )
    analysis = result.scalar_one_or_none()
    if analysis is None or analysis.scan_id != scan_id:
        raise HTTPException(status_code=404, detail="AI analysis not found")
    return analysis


@router.get("/ai/usage", response_model=list[ProviderUsageOut], tags=["ai"])
async def list_provider_usage(
    request: Request,
    session: AsyncSession = Depends(get_db),
) -> list[AiProviderUsage]:
    """Provider usage counters scoped to the current owner (JWT or session)."""
    user_id = await _user_id_from_request(request, session)
    session_id = request.headers.get("X-Session-Id")
    stmt = select(AiProviderUsage).order_by(
        AiProviderUsage.date.desc(), AiProviderUsage.provider
    )
    if user_id is not None:
        stmt = stmt.where(AiProviderUsage.user_id == user_id)
    elif session_id:
        stmt = stmt.where(AiProviderUsage.anonymous_session_id == session_id)
    else:
        return []
    result = await session.execute(stmt)
    return list(result.scalars())
