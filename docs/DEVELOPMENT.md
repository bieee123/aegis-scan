# AegisScan Development

_Stub — quickstart below; expanded as the toolchain matures._

## Prerequisites

- Python 3.11+ (3.14 verified)
- Docker + Docker Compose (for `docker compose up`)

## Backend quickstart

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate           # Windows; use `source .venv/bin/activate` on POSIX
pip install -e ".[dev]"

# Local run against a database from docker compose:
cp .env.example .env
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload
```

## Tests

```bash
cd backend
pytest                      # 55 tests (unit + integration, no Docker required)
ruff check app tests
```

## Migrations

```bash
alembic revision --autogenerate -m "message"   # generate
alembic upgrade head                            # apply
```

Models live in `backend/app/models/`; the initial migration is
`backend/alembic/versions/0001_initial.py`.
