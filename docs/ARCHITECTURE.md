# AegisScan Architecture

_Stub — expanded as sprints progress._

## Layered pipeline (PRD §66)

```
Next.js → FastAPI → Scan Manager → Scanner Engine → Finding Normalizer
→ Security Engine (severity/CVSS/confidence/score) → AI Manager / Rule Engine
→ Report Generator (Web / JSON / PDF)
```

## Backend (backend/)

- **API layer** — `app/api/routes.py` (FastAPI, `/api/v1/...`)
- **Core** — `app/core/` (settings via `pydantic-settings`, async SQLAlchemy engine)
- **Models** — `app/models/` (SQLAlchemy 2.0 typed ORM)
- **Services** — `app/services/` (target validation, authorization, orchestration, scan runner)
- **Scanners** — `app/scanners/` (`Scanner` ABC + HTTP/DNS/TLS/Header/Cookie/CORS/Technology)

## Scan lifecycle

`QUEUED → INITIALIZING → RECON → SCANNING → ANALYZING → GENERATING_REPORT →
COMPLETED | COMPLETED_WITH_WARNINGS | FAILED | CANCELLED`

Sprint 1 runs scans inline; worker/queue separation is a later sprint.

## Orchestration (PRD §10)

Independent scanners run concurrently (bounded by `SCAN_MAX_CONCURRENCY`).
A failing scanner never fails the scan — its error is recorded in recon and the
scan ends as `COMPLETED_WITH_WARNINGS`.
