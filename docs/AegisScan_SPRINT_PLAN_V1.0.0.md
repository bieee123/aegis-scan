# AegisScan — 5-Sprint Development Plan (for AI Coding Agent)

This plan breaks the PRD (`AegisScan_PRD.md`, v1.2) into 5 sequential sprints. Each sprint is scoped so an AI coding agent can be given **one sprint at a time** without needing to re-read or reinterpret the whole repository. Give the agent the PRD as reference context plus the specific sprint section below.

---

## Sprint 1 — Foundation + Core Scanner Engine

**PRD sections covered:** 6, 7, 8 (MVP tools only), 9, 10, 11, 12, 13, 14, 15, 17, 18, 33–40 (schema only), 61

### Goal
Stand up the repo, infrastructure, and deterministic scanning pipeline — no AI, no Nuclei, no UI polish yet.

### Deliverables
- Repository structure as defined in section 61 (`apps/web`, `apps/api`, `packages/`, `docs/`, `docker/`)
- Docker Compose with FastAPI, Next.js, PostgreSQL
- `.env.example`, base documentation stubs in `docs/`
- Database models + migrations: `users`, `projects`, `targets`, `scans` (with `user_id` **and** `anonymous_session_id` columns per section 37 — needed later in Sprint 4, build it now to avoid a migration rework), `findings`
- Target validation (FR-001) + authorization confirmation (FR-002)
- `Scanner` abstract interface (section 9)
- Scanners: `HTTPScanner`, `DNSScanner`, `TLSScanner`, `HeaderScanner`, `CookieScanner`, `CORSScanner`, `TechnologyScanner`
- Scan orchestration (parallel execution, section 10)
- Finding normalization schema + deduplication fingerprinting (sections 17, 18)
- A bare-bones Next.js app shell (routing skeleton only, no styling yet) with placeholder pages for `/`, `/register`, `/login`, `/dashboard` — just enough scaffolding so Sprint 4 doesn't start from zero.

### Acceptance Criteria
- [ ] URL validation and canonicalization works
- [ ] Authorization confirmation is required and logged
- [ ] HTTP, DNS, TLS, Header, Cookie, CORS, Technology scanners each run independently and return normalized findings
- [ ] Findings are deduplicated by fingerprint
- [ ] `docker compose up` runs the full stack locally
- [ ] `scans` table supports both anonymous and authenticated ownership from day one

---

## Sprint 2 — Nuclei + Deterministic Rule Engine

**PRD sections covered:** 16, 19, 20, 21, 42 (scan/finding endpoints only)

### Goal
Add vulnerability scanning and make the platform produce a **complete, AI-free security report**. This is the most important reliability milestone in the whole product.

### Deliverables
- Nuclei integration: worker → JSONL output → parser → normalizer (section 16)
- Configurable Nuclei template profiles per scan profile (Quick/Standard)
- Severity engine (deterministic, section 19) — INFO/LOW/MEDIUM/HIGH/CRITICAL
- CVSS v3.1/v4.0 scoring integration (section 20)
- Confidence system (LOW/MEDIUM/HIGH)
- Security Score calculation (section 21)
- API endpoints: `POST /api/v1/scans`, `GET /api/v1/scans/{id}`, `GET /api/v1/scans/{id}/findings`
- API response must support a **"preview" mode** (truncated findings, no evidence/remediation fields) vs **"full" mode** — the public landing page (Sprint 4) will call preview, the dashboard will call full. Build the flag now (`?view=preview|full` or similar) so Sprint 4 doesn't need backend changes.

### Acceptance Criteria
- [x] Nuclei runs safely against an authorized target with scoped templates
- [x] Every finding has severity, confidence, CVSS score (where applicable)
- [x] Security score is computed deterministically from findings
- [x] A scan can go from target input to a complete report **with zero AI calls**
- [x] Preview vs full response modes both work and are access-controlled correctly (preview = public, full = requires ownership)

---

## Sprint 3 — AI Layer + Fallback Chain

**PRD sections covered:** 22–30, 42 (`/api/v1/ai` endpoints)

### Goal
Layer AI-powered explanation on top of the deterministic pipeline, with full automatic fallback — AI must never be a single point of failure.

### Deliverables
- `AIProvider` interface + `AIManager` (section 23)
- At least 2–3 cloud provider adapters (configurable via env vars)
- Ollama (local) provider adapter (section 26)
- `RuleBasedProvider` fallback (section 25) — deterministic explanation/remediation text
- Automatic fallback chain: Cloud A → Cloud B → Cloud C → Ollama → Rule Engine (section 24)
- Prompt versioning system under `prompts/` (section 29)
- Structured output validation with retry-on-invalid (section 30)
- AI cost optimization: dedupe, cache, group findings before calling AI (section 28)
- `ai_analyses` and `ai_provider_usage` tables + usage tracking
- AI status indicator logic: `AI ENHANCED` / `LOCAL AI` / `RULE-BASED` / `AI UNAVAILABLE` (section 27)

### Acceptance Criteria
- [x] AI failure (timeout, 429, invalid JSON) never fails the scan
- [x] Fallback chain is automatic and logged
- [x] AI output is schema-validated before being stored
- [x] Findings are deduplicated/grouped before AI calls (no redundant requests)
- [x] Simulating "all AI providers down" still produces a complete, useful report

---

## Sprint 4 — Chat-Style Landing, Auth Gate, and Cowork-Style Dashboard

**PRD sections covered:** 31, 32, 42 (UX Concept, full — read this section closely before starting), 43–47

### Goal
Build the actual product experience: a Claude-Chat-style public landing that streams a teaser scan result, a registration/login gate to unlock the full report, and a Claude-Cowork-style authenticated dashboard with a collapsible sidebar and scan history.

This sprint is UX-critical — treat PRD section 42 as the spec of record, not just a reference.

### Deliverables

**A. Public landing (`/`) — chat-style**
- Centered input box on first load, styled like a new-chat screen (no sidebar, no chrome)
- Submitting a URL creates an **anonymous scan** (`user_id = null`, `anonymous_session_id` = a generated session token stored in a cookie/localStorage)
- Progressive/streamed reveal of scan progress and partial results — reuse chat-style incremental rendering (e.g. server-sent events or polling that appends content), not a plain spinner
- Only teaser-level content is shown: recon summary, headline security score, 1–2 finding titles + severity badges — **no evidence, remediation, or AI analysis**
- Fixed CTA at the end of the stream: "See full results"

**B. Auth gate**
- CTA → `/register` (if not authenticated)
- On successful registration → `/login`
- On successful login → the anonymous scan (via `anonymous_session_id`) is claimed and attached to the new `user_id` (backend: `PATCH`/claim endpoint), then redirect to `/dashboard/scans/[id]` for that exact scan
- `/dashboard/*` is a protected route group — full auth guard, no partial access

**C. Authenticated dashboard shell — Cowork-style**
- Collapsible sidebar (icon-rail collapse + full hide, state persisted client-side)
- "New Scan" entry point at top of sidebar — opens the same chat-style input, but inside the dashboard shell, and creates a scan owned by the logged-in user directly (no anonymous step)
- "Recent Scans" as a select-style list in the sidebar, grouped by recency (Today / Previous 7 Days / Older); selecting an entry swaps the main panel's content via client-side navigation (no full reload)
- Main panel renders the **full** scan detail (all sections 45–46): Overview, Findings, Recon, Technologies, Headers, Cookies, TLS, CORS, AI Analysis, Raw Evidence, Timeline
- Dashboard home view: security score, severity breakdown, AI status, scan duration, top risks, target count

**D. Reports**
- Report generation: Web (interactive), JSON, and PDF (section 47), including executive summary in PDF — only available from the authenticated full view

### Acceptance Criteria
- [ ] Landing page has no login-wall friction until the user explicitly wants full results
- [x] Streamed teaser result never leaks evidence, remediation, or AI analysis before login
- [x] An anonymous scan started pre-login is correctly claimed and shown immediately after login (not a re-scan, not a demo)
- [ ] Sidebar collapses to icon rail and can be fully closed; state persists across reloads
- [ ] Selecting a recent scan from the sidebar updates the main panel without a full page reload
- [ ] "New Scan" from inside the dashboard creates a scan directly owned by the user
- [x] Web, JSON, and PDF full reports can all be generated and downloaded from the dashboard
- [ ] Unauthenticated users cannot reach any `/dashboard/*` route directly (redirect to `/login`)

---

## Sprint 5 — Security Hardening + Testing + Deployment

**PRD sections covered:** 51–60, 62, 63 (full acceptance pass), 64 (optional stretch)

### Goal
Make the platform safe to expose and ready for production deployment.

### Deliverables
- SSRF protection, including re-validation of DNS/IP after redirects (section 51)
- Command injection protection audit across all subprocess calls (section 52)
- Rate limiting: per-user scans, concurrent scans, per-target requests, AI requests, **and per-anonymous-session scan creation** (to prevent abuse of the public landing page before registration) (section 53)
- Scanner isolation (non-root, restricted filesystem/network, timeouts) (section 54)
- Secrets management via `.env` / Docker secrets (section 55)
- Structured logging with sensitive-data redaction (section 56)
- Observability metrics (section 57)
- Graceful error handling and `COMPLETED_WITH_WARNINGS` partial-result support (sections 58, 59)
- Unit, integration, end-to-end, and failure-injection test suites (section 62), including a test for the anonymous-scan-to-account claim flow
- Full MVP Acceptance Criteria pass (section 63)
- Production Docker deployment: migrations, worker, monitoring, backups, CI/CD

### Acceptance Criteria
- [x] SSRF test suite passes against internal/private targets and redirect bypass attempts
- [x] All subprocess calls use argument arrays, never shell string concatenation
- [x] Rate limits are enforced (including anonymous pre-login scan abuse) and return proper error responses
- [x] Secrets never appear in logs or committed files
- [x] Every item in PRD section 63 (MVP Acceptance Criteria) is checked off (backend; Dashboard *display* is frontend scope)
- [ ] `docker compose -f docker-compose.prod.yml up` deploys a working production stack (compose config validated; run on a Docker host)

---

## How to Use This With an AI Coding Agent

1. Give the agent `AegisScan_PRD.md` as background context (read-only reference) — especially section 42 before Sprint 4.
2. Give it **one sprint section** at a time as the active task.
3. Require the agent to stop and report acceptance-criteria status before moving to the next sprint.
4. Don't let the agent jump ahead to a later sprint's scanners/AI/UI work — this keeps changes reviewable and prevents it from restructuring the whole repo mid-task.
