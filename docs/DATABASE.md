# AegisScan Database

_Stub — schema frozen for Sprint 1; expanded in later sprints._

## Stack

PostgreSQL 16, async SQLAlchemy 2.0, Alembic migrations (`backend/alembic`).

## Core tables (Sprint 1)

### users (PRD §34)
`id, email, password_hash, name, role, created_at, updated_at` — role: `USER | ADMIN`

### projects (PRD §35)
`id, user_id, name, description, created_at, updated_at`

### targets (PRD §36)
`id, project_id, url, hostname, authorization_confirmed, created_at, updated_at`

### scans (PRD §37)
`id, target_id, user_id (nullable), anonymous_session_id (nullable), profile,
status, security_score, ai_mode, recon (JSON), started_at, completed_at, created_at`

- `user_id = NULL` for scans started pre-login from the public landing page.
- `anonymous_session_id` tracks the pre-login browser session so the scan can be
  claimed and attached to `user_id` after registration/login (Sprint 4). Once
  claimed, `anonymous_session_id` is cleared.
- Profiles: `QUICK | STANDARD`; statuses per PRD §31.

### findings (PRD §38)
`id, scan_id, fingerprint, title, category, severity, confidence, source,
description, impact, evidence (JSON), remediation, created_at`

- Deduplication enforced in app (SHA-256 fingerprint) and backed by a
  `UNIQUE(scan_id, fingerprint)` constraint.

## Full schema (later sprints)

`scan_jobs, finding_evidence, ai_analyses, reports, scan_logs, ai_provider_usage,
scanner_runs, technologies` (PRD §33).
