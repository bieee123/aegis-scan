# AegisScan

AI-enhanced authorized web security scanner. The platform scans, scores, and
reports deterministically and remains fully functional when AI providers are
unavailable — AI enhances the scanner, it never controls it.

> Full spec: [`docs/AegisScan_PRD.md`](docs/AegisScan_PRD.md) · sprint plan: [`docs/AegisScan_SPRINT_PLAN.md`](docs/AegisScan_SPRINT_PLAN.md)

## Repo layout

```
backend/        FastAPI backend (this repo's active work)
frontend/       Next.js frontend (assigned to another agent)
docs/           PRD + sprint plan + architecture docs
```

## Sprint 1 — Foundation + Core Scanner Engine (backend)

Delivered (see `backend/`):

- **Infrastructure:** Docker Compose (FastAPI + PostgreSQL), `.env.example`
- **Database:** SQLAlchemy models + Alembic migration for `users`, `projects`,
  `targets`, `scans`, `findings`. The `scans` table supports both `user_id`
  and `anonymous_session_id` ownership from day one.
- **Target validation (FR-001):** protocol/scheme/hostname/URL validation,
  canonicalization, base SSRF guard.
- **Authorization confirmation (FR-002):** targets cannot be scanned until
  authorization is confirmed; confirmation is logged.
- **Scanner engine:** `Scanner` interface, parallel orchestration with bounded
  concurrency and per-scanner failure isolation, finding normalization +
  SHA-256 deduplication fingerprinting.
- **Scanners:** HTTP, DNS, TLS, Header, Cookie, CORS, Technology.

## Quickstart

### One command (no Docker required)

```powershell
.\run.ps1 setup      # one-time: create .env, venv, install backend + frontend deps
.\run.ps1 all        # run backend (:8000) + frontend (:3000) in two windows
```

Backend DB is auto-detected:

- If `DATABASE_URL` is set in the environment, it is used as-is.
- Else if the configured Postgres credentials work on `localhost:5432` (or you
  pass `.\run.ps1 backend -UsePostgres`), migrations run via `alembic` and the
  backend connects to Postgres.
- Otherwise the backend falls back to a local SQLite file
  (`backend/aegisscan_dev.db`) via `python -m app.core.init_db` — so the whole
  stack runs without Docker.

Other commands: `.\run.ps1 db` (start Postgres via Docker),
`.\run.ps1 stop` (kill :8000/:3000), `.\run.ps1 test`, `.\run.ps1 lint`,
`.\run.ps1 help`.

### Docker (recommended for Postgres)

```bash
cp .env.example .env
docker compose up --build
```

The API starts on `http://localhost:8000` (docs at `/docs`), Postgres on `5432`,
and the frontend on `http://localhost:3000`. Migrations run automatically on
`api` startup via `alembic upgrade head`.

## Production deployment (Sprint 5)

```bash
docker compose -f docker-compose.prod.yml up --build
```

The prod stack runs `db`, `migrate` (one-shot), `api` (non-root, read-only
rootfs, healthcheck), `worker` (async scan loop), `monitor` (Prometheus), and
`backup` (scheduled Postgres dumps). Helpers:

```bash
./docker/deploy.sh up        # generates secrets into .env, starts the stack
./docker/deploy.sh status    # ps / logs / health
./docker/deploy.sh backup    # dump now
./docker/deploy.sh restore   # restore latest dump
```

`docker/deploy.sh` never commits secrets: it generates random values for
`POSTGRES_PASSWORD`, `JWT_SECRET`, and the AI provider keys into `.env` on
deploy. Prometheus scrapes the API and worker at `:8000/api/v1/metrics`.

## Tests (backend)

```bash
.\run.ps1 test    # or:
cd backend
pip install -e ".[dev]"
pytest
ruff check app tests
```

Tests use an in-memory SQLite database and a local HTTP server — no Docker
required to run the suite. CI (`.github/workflows/ci.yml`) runs ruff, pytest,
gitleaks secret scanning, and validates the prod compose config.
