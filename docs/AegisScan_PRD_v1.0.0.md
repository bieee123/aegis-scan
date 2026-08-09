# Product Requirements Document — AegisScan

**Product Name:** AegisScan
**Product Type:** AI-Enhanced Authorized Web Security Scanner
**Document Version:** PRD v1.2
**Status:** Development Specification
**Primary Goal:** Build a professional web security assessment platform that remains functional without AI APIs.

---

## 1. Product Overview

AegisScan is an authorized web security assessment platform combining traditional security scanners, deterministic security rules, and an optional AI security analyst layer.

The core principle is:

> **AI enhances the scanner; AI does not control the scanner.**

The platform must continue scanning, scoring, and generating a useful report when all AI providers are unavailable.

### 1.1 Product Flow

```
Authorized Target
      ↓
Target Validation
      ↓
Reconnaissance
      ↓
Web / API / TLS Analysis
      ↓
Security Scanners
      ↓
Finding Normalization
      ↓
Deterministic Severity + Scoring
      ↓
AI Analysis (optional)
      ↓
Fallback Rule Engine
      ↓
Security Report
```

---

## 2. Problem Statement

Traditional scanners often produce technically correct but difficult-to-understand results.

Example:

```
Missing Content-Security-Policy
Severity: Medium
Evidence: Header not found
```

Developers may still need to understand:

- Why the issue matters
- Potential impact
- How to remediate it
- Which issues should be prioritized
- Whether multiple findings are related

AI can improve interpretation, but relying entirely on AI creates an availability problem.

AegisScan therefore separates:

```
Detection
+
Deterministic Security Analysis
+
Optional AI Intelligence
```

---

## 3. Product Goals

### 3.1 Primary Goals

AegisScan must:

1. Scan authorized web applications.
2. Perform automated reconnaissance.
3. Detect common web security weaknesses.
4. Support multiple security tools.
5. Normalize scanner results.
6. Calculate deterministic severity.
7. Calculate a deterministic security score.
8. Provide AI-enhanced analysis when available.
9. Automatically fail over between AI providers.
10. Support local AI.
11. Fall back to deterministic rules.
12. Generate web, JSON, and PDF reports.
13. Maintain scan history.
14. Provide a professional cybersecurity dashboard.
15. Support asynchronous long-running scans.
16. Be modular enough to add scanners and providers later.
17. Protect the scanner itself against SSRF, command injection, and abuse.

---

## 4. Non-Goals

The MVP is not intended to replace a professional penetration-testing platform.

Out of scope:

- Unrestricted exploitation
- Destructive testing
- Denial-of-service testing
- Credential attacks against arbitrary systems
- Malware deployment
- Persistence mechanisms
- Stealth/evasion mechanisms
- Autonomous unrestricted exploitation
- Internet-wide arbitrary scanning

The platform is designed for: **Authorized defensive security assessment.**

---

## 5. Target Users

### 5.1 Developer
Needs: simple security scan, clear findings, evidence, remediation guidance.

### 5.2 Security Student
Needs: technical explanations, vulnerability references, severity, evidence, remediation.

### 5.3 Security Researcher
Needs: detailed scan output, HTTP information, technology detection, scanner results, raw evidence, finding correlation.

### 5.4 Small Organization
Needs: security score, executive summary, prioritized findings, PDF report, scan history.

---

## 6. Product Scope (MVP)

```
Target Input
     ↓
Authorization Confirmation
     ↓
Recon
     ↓
HTTP Analysis
     ↓
DNS Analysis
     ↓
TLS Analysis
     ↓
Technology Detection
     ↓
Security Header Analysis
     ↓
Cookie Analysis
     ↓
Nuclei
     ↓
Finding Normalization
     ↓
Severity Engine
     ↓
AI Layer
     ↓
Fallback Rule Engine
     ↓
Report
```

---

## 7. Functional Requirements

### FR-001 — Target Management
Users can enter a target such as `https://example.com`. The system validates protocol, hostname, URL syntax, redirects, unsupported schemes, and malformed input. The target must be normalized into a canonical representation.

### FR-002 — Authorization Confirmation
Before scanning, users must explicitly confirm authorization to test the target. The system records `user_id`, `target`, `timestamp`, and `authorization_confirmed`.

### FR-003 — Scan Profiles

**Quick:** DNS, HTTP, Headers, TLS, Technology, basic configuration checks.

**Standard:** Quick profile + Nuclei safe/appropriate templates + extended HTTP analysis + cookie analysis + basic API detection.

**Deep (future):** Standard profile + expanded enumeration + web crawling + JavaScript endpoint discovery + additional security checks.

All profiles must respect authorization, scope, rate limits, and safety controls.

---

## 8. Security Tooling Matrix

| Category | Tool | Purpose | Priority |
|---|---|---|---|
| Port Scanning | Nmap | Port/service discovery | MVP |
| HTTP Probing | HTTPX | HTTP probing and metadata | MVP |
| Vulnerability Scanning | Nuclei | Template-based vulnerability checks | MVP |
| Technology Detection | WhatWeb | Technology fingerprinting | MVP |
| Technology Detection | Wappalyzer-compatible data | Web technology identification | Phase 2 |
| DNS | DNSPython | DNS queries | MVP |
| DNS | Dig | DNS diagnostics | MVP |
| DNS Enumeration | dnsx | DNS resolution/enumeration | Phase 2 |
| Subdomain Discovery | Subfinder | Passive subdomain discovery | Phase 2 |
| Subdomain Discovery | Amass | Asset/subdomain enumeration | Phase 3 |
| URL Discovery | Katana | Web crawling | Phase 3 |
| Web Crawling | Playwright | Browser-based crawling | Phase 3 |
| TLS | OpenSSL | TLS/certificate inspection | MVP |
| TLS | testssl.sh | Advanced TLS analysis | Phase 3 |
| HTTP Security | Custom Python | Security header checks | MVP |
| Cookie Analysis | Custom Python | Cookie flags and security | MVP |
| CORS | Custom Python | CORS configuration analysis | MVP |
| Robots/Sitemap | Custom Python | robots.txt/sitemap analysis | MVP |
| JS Analysis | LinkFinder-style logic | Endpoint discovery | Phase 3 |
| Secret Detection | Gitleaks | Secret detection in repositories/assets | Phase 3 |
| Secret Detection | TruffleHog | Credential/secret detection | Phase 3 |
| Pattern Scanning | Semgrep | Static security analysis | Phase 3 |
| Dependency Security | OSV-Scanner | Dependency vulnerability detection | Phase 3 |
| Dependency Security | Syft | SBOM generation | Phase 3 |
| Dependency Security | Grype | SBOM/package vulnerability scanning | Phase 3 |
| Container Security | Trivy | Container/filesystem vulnerability scanning | Phase 3 |
| API Security | Schemathesis | OpenAPI/property-based API testing | Phase 3 |
| API Security | OWASP ZAP | Web/API security testing | Phase 3 |
| API Discovery | OpenAPI parser | Swagger/OpenAPI analysis | MVP/Phase 2 |
| HTTP Testing | cURL | Low-level HTTP diagnostics | MVP |
| Network Analysis | RustScan | Fast port discovery | Future |
| OSINT | theHarvester | Public-domain reconnaissance | Future |
| OSINT | SpiderFoot | Automated OSINT | Future |
| Cloud Security | Prowler | Cloud security assessment | Future |
| Cloud Security | ScoutSuite | Cloud configuration auditing | Future |
| IaC Security | Checkov | Terraform/IaC security | Phase 3 |
| IaC Security | tfsec | Terraform security analysis | Phase 3 |
| SAST | Bandit | Python security analysis | Phase 3 |
| Container | Hadolint | Dockerfile linting | Phase 3 |
| Risk Intelligence | NVD data | CVE metadata | Phase 2 |
| Risk Intelligence | OSV | Open-source vulnerability metadata | Phase 3 |
| Risk Intelligence | CISA KEV | Known exploited vulnerability context | Phase 3 |
| Risk Scoring | CVSS | Standardized vulnerability scoring | MVP |
| Web Standards | OWASP Top 10 | Vulnerability classification | MVP |
| API Standards | OWASP API Top 10 | API security classification | Phase 2 |
| Web Standards | CWE | Weakness classification | MVP |

> **Note:** Not every tool needs to be bundled into the first release. The architecture must provide a plugin/adapter system so tools can be enabled independently.

---

## 9. Scanner Architecture

Each scanner implements a common abstraction:

```python
class Scanner:
    name: str
    version: str

    async def scan(self, target, options):
        ...
```

**Initial scanners:** HTTPScanner, DNSScanner, TLSScanner, HeaderScanner, CookieScanner, TechnologyScanner, CORSScanner, RobotsScanner, NucleiScanner

**Future scanners:** SubdomainScanner, CrawlerScanner, APIScanner, ZAPScanner, JSScanner, DependencyScanner, ContainerScanner, CloudScanner

---

## 10. Scanner Orchestration

```
Scan Manager
     ↓
Scope Validator
     ↓
Recon Phase
     ↓
Parallel Scanner Execution
     ├── DNS
     ├── HTTP
     ├── TLS
     ├── Headers
     ├── Cookies
     ├── Technology
     └── Nuclei
     ↓
Result Collection
     ↓
Normalization
```

Independent scanners should run concurrently where safe.

---

## 11. Reconnaissance Engine

**DNS:** IPv4, IPv6, A, AAAA, CNAME, MX, TXT, NS where appropriate.

**HTTP:** Status code, response time, content type, server, HTTP version, redirect chain, response headers, page title.

**Technology:** Web server, framework, CMS, frontend framework, common libraries, CDN indicators.

**Metadata:** robots.txt, sitemap.xml, security.txt, favicon, HTML metadata.

---

## 12. Security Header Analyzer

Initial checks: `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy`.

Future: COOP, COEP, CORP, Cache-Control, Clear-Site-Data.

---

## 13. Cookie Analyzer

Analyze: Secure, HttpOnly, SameSite, Domain, Path, Expiration, Prefix usage.

Potential findings: missing Secure, missing HttpOnly, weak SameSite, overly broad Domain.

---

## 14. CORS Analyzer

Check: `Access-Control-Allow-Origin`, `Access-Control-Allow-Credentials`, allowed methods, allowed headers, origin reflection, wildcard behavior.

The analyzer must avoid treating every permissive CORS configuration as automatically exploitable — context and confidence are required.

---

## 15. TLS Analyzer

Inspect: HTTPS availability, certificate validity, certificate expiration, hostname match, issuer, certificate chain, TLS version, weak protocol support, basic cipher configuration where feasible.

Advanced TLS analysis can use testssl.sh in a later phase.

---

## 16. Nuclei Integration

```
FastAPI
  ↓
Nuclei Worker
  ↓
JSONL
  ↓
Nuclei Parser
  ↓
Finding Normalizer
```

Nuclei templates must be configurable by scan profile. The application must not blindly enable arbitrary destructive templates.

---

## 17. Finding Normalization

All scanner results must map to:

```json
{
  "id": "uuid",
  "scan_id": "uuid",
  "fingerprint": "sha256",
  "title": "Missing Content-Security-Policy",
  "category": "security_headers",
  "severity": "medium",
  "confidence": "high",
  "source": "header_scanner",
  "target": "https://example.com",
  "endpoint": "/",
  "evidence": {},
  "description": "...",
  "impact": "...",
  "remediation": "...",
  "references": []
}
```

---

## 18. Finding Deduplication

```
fingerprint =
hash(
  normalized_title +
  category +
  target +
  endpoint +
  relevant_parameter
)
```

This prevents multiple scanners from producing duplicate findings.

---

## 19. Severity Engine

Levels: `INFO`, `LOW`, `MEDIUM`, `HIGH`, `CRITICAL`

The deterministic engine evaluates: vulnerability class, exploitability, impact, authentication requirement, exposure, confidence, CVSS, known exploitation status where available.

**AI cannot arbitrarily change the authoritative severity.**

---

## 20. CVSS Integration

Support CVSS v3.1 and v4.0. Store `cvss_score`, `cvss_vector`, `severity`. AI can explain the score but should not invent CVSS vectors.

---

## 21. Security Score

```
90–100 Excellent
75–89  Good
60–74  Fair
40–59  Poor
0–39   Critical
```

Score factors: critical findings, high findings, medium findings, low findings, configuration quality, confidence. **AI does not directly determine the score.**

---

## 22. AI Layer

Responsibilities:

1. **Finding Explanation** — what happened, why it matters, technical context.
2. **Impact Analysis** — potential consequences, affected components, security implications.
3. **Remediation** — recommended fix, configuration guidance, developer-focused instructions.
4. **Executive Summary** — overall posture, top risks, priority actions, general recommendations.
5. **Finding Correlation** — identify relationships between findings.

---

## 23. AI Provider Abstraction

```
AIManager
│
├── CloudProviderA
├── CloudProviderB
├── CloudProviderC
├── OllamaProvider
└── RuleBasedProvider
```

```python
class AIProvider:
    async def analyze_finding(self, finding):
        ...

    async def generate_summary(self, findings):
        ...

    async def generate_remediation(self, finding):
        ...
```

Providers must be configurable through environment variables.

---

## 24. AI Fallback Chain

```
Cloud Provider A
      ↓ failure
Cloud Provider B
      ↓ failure
Cloud Provider C
      ↓ failure
Ollama
      ↓ unavailable
Rule Engine
```

Failure conditions: 429, quota exceeded, timeout, connection failure, server error, invalid response, authentication failure, malformed structured output. **The scan must continue.**

---

## 25. Rule-Based Fallback

Example:

```
Finding: Missing HSTS
Rule: SEC-HEADER-001
Severity: Medium
Explanation: Strict-Transport-Security is not present.
Impact: The browser may not be instructed to enforce HTTPS-only connections.
Remediation: Configure Strict-Transport-Security after confirming HTTPS is correctly deployed.
```

The fallback does not attempt to imitate an LLM — it provides reliable deterministic security information.

---

## 26. Local AI

Optional provider: **Ollama**.

Advantages: no cloud quota, better privacy, offline capability, no per-request cost.
Limitations: hardware requirements, model quality, latency.

---

## 27. AI Provider Status

UI states: `AI ENHANCED`, `LOCAL AI`, `RULE-BASED`, `AI UNAVAILABLE`.

---

## 28. AI Cost Optimization

- Deduplicate findings.
- Group similar findings.
- Cache AI analysis.
- Avoid repeated prompts.
- Analyze high-value findings first.
- Generate one executive summary per scan.
- Avoid sending unnecessary raw scanner output.
- Truncate excessive evidence.
- Store analysis fingerprints.

---

## 29. Prompt Management

```
prompts/
├── finding-analysis-v1.txt
├── remediation-v1.txt
├── correlation-v1.txt
└── executive-summary-v1.txt
```

Store `provider`, `model`, `prompt_version`, `timestamp` with every result.

---

## 30. AI Output Validation

```json
{
  "summary": "...",
  "impact": "...",
  "technical_analysis": "...",
  "remediation": "...",
  "priority": "high"
}
```

```
AI → Schema Validation → invalid → Retry / Next Provider → Rule Engine
```

---

## 31. Scan Jobs

Statuses: `QUEUED`, `INITIALIZING`, `RECON`, `SCANNING`, `ANALYZING`, `GENERATING_REPORT`, `COMPLETED`, `COMPLETED_WITH_WARNINGS`, `FAILED`, `CANCELLED`

---

## 32. Scan Progress (example UI)

```
Security Scan
██████████████░░░░░░ 72%

✓ Target validation
✓ DNS analysis
✓ HTTP analysis
✓ Security headers
✓ Technology detection
● Vulnerability scanning
○ AI analysis
○ Report generation
```

---

## 33. Database

PostgreSQL. Core tables: `users`, `projects`, `targets`, `scans`, `scan_jobs`, `findings`, `finding_evidence`, `ai_analyses`, `reports`, `scan_logs`, `ai_provider_usage`, `scanner_runs`, `technologies`.

### 34. users
```
id, email, password_hash, name, role, created_at, updated_at
```
Roles: `USER`, `ADMIN`

### 35. projects
```
id, user_id, name, description, created_at, updated_at
```

### 36. targets
```
id, project_id, url, hostname, authorization_confirmed, created_at, updated_at
```

### 37. scans
```
id, target_id, user_id (nullable), anonymous_session_id (nullable),
profile, status, security_score, ai_mode, started_at, completed_at, created_at
```
- `user_id` is null for scans started from the public landing page before login.
- `anonymous_session_id` tracks the pre-login browser session so the scan can be claimed and attached to `user_id` immediately after registration/login (see section 42.1). Once claimed, `anonymous_session_id` is cleared and `user_id` is set — anonymous scans are never left permanently unowned, and are purged after a short retention window if never claimed.

### 38. findings
```
id, scan_id, fingerprint, title, category, severity, confidence, source,
description, impact, evidence, remediation, created_at
```

### 39. ai_analyses
```
id, finding_id, provider, model, prompt_version, summary, impact,
technical_analysis, remediation, priority, raw_response, created_at
```

### 40. ai_provider_usage
```
id, provider, model, requests, successes, failures, rate_limit_hits, tokens_used, date
```

---

## 41. API

```
/api/v1/auth
/api/v1/projects
/api/v1/targets
/api/v1/scans
/api/v1/findings
/api/v1/reports
/api/v1/ai
```

Example endpoints:
```
POST /api/v1/scans
GET  /api/v1/scans/{id}
GET  /api/v1/scans/{id}/findings
GET  /api/v1/scans/{id}/report
POST /api/v1/scans/{id}/cancel
```

---

## 42. UX Concept — Chat-Style Landing & Gated Dashboard

AegisScan's frontend is modeled after **Claude Chat** for the public entry flow and **Claude Cowork** for the authenticated workspace. Two distinct experiences:

### 42.1 Public Flow — "New Chat" Landing (unauthenticated, no login required)

```
Landing Page ("/")
      ↓
Centered input, like Claude's new-chat screen:
"Enter a website URL you're authorized to scan"
      ↓
User submits target URL
      ↓
Transition animation: input bar shifts up,
a scan "conversation" streams in below it —
same visual rhythm as a Claude response streaming in
      ↓
Streamed content (partial, teaser-level only):
  - "Analyzing target..."
  - Recon summary (server, tech stack — high level)
  - Security score (blurred/partial or headline number only)
  - 1–2 example findings (title + severity badge only,
    no evidence/remediation/AI analysis)
      ↓
CTA fixed at the end of the stream:
"See full results" / "View full report"
      ↓
Not authenticated → redirect to /register
      ↓
After successful registration → redirect to /login
      ↓
After successful login → redirect to /dashboard
      ↓
Dashboard shows the FULL result of the scan just run
(pre-selected in the sidebar/recent list)
```

Key rules:

- The public landing page never shows full findings, evidence, remediation, or AI analysis — only enough to demonstrate value (teaser/preview).
- The scan that was started pre-login must be associated with the user's account immediately after registration (via session/anonymous scan ID), so they land on **their own result**, not a demo.
- The streaming/transition effect should reuse standard chat-style incremental rendering (progressive reveal), not a plain loading spinner — this is a core brand differentiator, not cosmetic.
- No dashboard, project, or settings pages are reachable without authentication. `/dashboard/*` is a protected route group.

### 42.2 Authenticated Flow — Cowork-Style Dashboard

Once logged in, the layout follows Claude Cowork's shell:

```
┌─────────┬──────────────────────────────────────────┐
│ Sidebar │              Main Panel                   │
│(collaps-│                                            │
│  ible)  │   Selected scan's full result set:         │
│         │   Overview / Findings / Recon / Tech /     │
│ + New   │   Headers / Cookies / TLS / CORS /         │
│  Scan   │   AI Analysis / Raw Evidence / Timeline    │
│         │                                            │
│ Recent  │                                            │
│ Scans ▾ │                                            │
│ ─────── │                                            │
│ scan A  │                                            │
│ scan B  │                                            │
│ scan C  │                                            │
│         │                                            │
│ Projects│                                            │
│ Settings│                                            │
└─────────┴──────────────────────────────────────────┘
```

- **Sidebar** — collapsible/closeable exactly like Claude Chat's sidebar: a toggle collapses it to an icon-only rail, and it can be fully hidden. Persists collapsed/expanded state per user (local preference, not a backend requirement).
- **New Scan** — top of sidebar, always accessible; opens the same chat-style input experience inside the dashboard (not the public landing page) so authenticated users can start new scans without leaving the app.
- **Recent Scans** — a select/dropdown-style list in the sidebar (grouped by recency, similar to chat history grouping — e.g. Today / Previous 7 Days / Older). Selecting an entry loads that scan's full results into the main panel without a full page reload.
- **Main panel** — the selected scan's full report (all sections from 44–45 below), always addressable directly via `/scans/[id]` as well.

---

## 43. Frontend Pages

```
Public (unauthenticated):
/                        → chat-style new scan landing + streamed teaser result
/register
/login

Protected (authenticated, dashboard shell with sidebar):
/dashboard               → default view: most recent scan or empty state ("start a new scan")
/dashboard/scans/[id]    → full scan result (same content reachable from sidebar selection)
/dashboard/projects
/dashboard/projects/[id]
/dashboard/targets/[id]
/dashboard/findings/[id]
/dashboard/reports/[id]
/dashboard/settings
/dashboard/settings/ai
/dashboard/settings/security
```

---

## 44. Dashboard Requirements

Display: security score, critical/high/medium/low findings, recent scans (sidebar, collapsible/closeable), AI status, scan duration, top risks, target count. The sidebar's recent-scans list is a select-style control — choosing an entry swaps the main panel's content to that scan.

## 45. Scan Detail
Sections: Overview, Findings, Reconnaissance, Technologies, HTTP Headers, Cookies, TLS, CORS, AI Analysis, Raw Evidence, Scanner Status, Timeline.

## 46. Finding Detail
Title, Severity, Confidence, Category, Affected URL, Source, Description, Evidence, Why It Matters, Technical Analysis, Potential Impact, Remediation, References, AI Analysis.

---

## 47. Reports

- **Web Report** — interactive.
- **JSON Report** — machine-readable.
- **PDF Report** — Cover, Executive Summary, Security Score, Risk Distribution, Top Findings, Detailed Findings, Technology Stack, Security Headers, TLS Analysis, Recommendations, Scan Metadata.

---

## 48. Recommended Technology Stack

**Frontend:** Next.js, TypeScript, Tailwind CSS, shadcn/ui, Lucide React, TanStack Query, Zod, React Hook Form, Recharts

**Backend:** Python, FastAPI, Pydantic, SQLAlchemy, Alembic, httpx, asyncio

**Database:** PostgreSQL

**Cache/Queue:** Redis, Celery / RQ / ARQ *(optional for first local MVP, recommended once worker scaling is introduced)*

**Infrastructure:** Docker, Docker Compose, Nginx / Traefik, GitHub Actions

---

## 49. Security Tool Integration Roadmap

**Phase 1 — Core:** Nmap, HTTPX, Nuclei, WhatWeb, OpenSSL, cURL, DNSPython

**Phase 2 — Web Expansion:** Subfinder, dnsx, Katana, OWASP ZAP, testssl.sh, OpenAPI parser

**Phase 3 — Source/API/Dependency Security:** Semgrep, Bandit, Gitleaks, TruffleHog, OSV-Scanner, Syft, Grype, Trivy, Schemathesis, Checkov, KICS, Hadolint

**Phase 4 — Advanced Recon/Cloud:** Amass, SpiderFoot, theHarvester, Prowler, ScoutSuite, Cloudlist

Tools must be selectively enabled based on scope and authorization.

---

## 50. Security Standards and Knowledge Sources

OWASP Top 10, OWASP API Security Top 10, CWE, CVE, CVSS, NVD, CISA KEV, OSV. This knowledge layer should be versioned independently from scanner code.

---

## 51. SSRF Protection

Block or carefully control: localhost, 127.0.0.0/8, 0.0.0.0, ::1, RFC1918 private ranges, link-local addresses, cloud metadata endpoints, internal DNS. Re-check DNS/IP resolution after redirects to prevent SSRF bypasses.

---

## 52. Command Injection Protection

Never build commands through unsafe shell concatenation.

```python
# Bad
os.system(f"nmap {user_input}")

# Preferred
subprocess.run(["nmap", "-sV", target], check=False, timeout=...)
```

---

## 53. Rate Limiting

Limit: scans per user, concurrent scans, requests per target, scanner concurrency, AI requests, API requests.

## 54. Scanner Isolation

```
FastAPI → Queue → Isolated Scanner Worker → Security Tools → Normalized Results
```
Workers should run with: non-root user, restricted filesystem, limited network access, CPU/memory limits, execution timeouts.

## 55. Secrets

Never commit API keys, database passwords, JWT secrets, Redis passwords, provider credentials. Use `.env`, `.env.example`, Docker secrets, or a deployment secret manager.

## 56. Logging

Log scan/scanner lifecycle events and AI provider selection/failures. Never log API keys, passwords, session tokens, authorization headers, or sensitive credentials.

## 57. Observability

Metrics: total/successful/failed scans, scan duration, findings per scan, AI success/fallback rate, provider errors, scanner errors, queue latency. Future: Prometheus, Grafana, OpenTelemetry.

## 58. Error Handling

Differentiate Scanner/AI/Network/Target/Configuration/System errors. A failed scanner must not automatically fail the entire scan.

## 59. Partial Results

UI must clearly indicate `COMPLETED` vs `COMPLETED WITH WARNINGS`. Never silently hide unavailable scanner results.

## 60. Performance Requirements

Quick scan: < 30 seconds. Standard scan: < 2–5 minutes. Long-running scans must never block API requests.

---

## 61. Repository Structure

```
aegisscan/
│
├── apps/
│   ├── web/
│   │   ├── app/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   └── types/
│   │
│   └── api/
│       ├── app/
│       │   ├── api/
│       │   ├── core/
│       │   ├── models/
│       │   ├── schemas/
│       │   ├── services/
│       │   ├── scanners/
│       │   ├── ai/
│       │   ├── rules/
│       │   ├── workers/
│       │   └── reports/
│       │
│       └── tests/
│
├── packages/
│   ├── shared-types/
│   └── security-rules/
│
├── prompts/
│   ├── finding-analysis/
│   ├── remediation/
│   ├── correlation/
│   └── executive-summary/
│
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── API.md
│   ├── SECURITY.md
│   ├── SCANNERS.md
│   ├── AI.md
│   └── DEVELOPMENT.md
│
├── docker/
├── scripts/
├── tests/
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## 62. Testing Strategy

**Unit Tests:** URL validation, SSRF protection, finding normalization, severity calculation, CVSS mapping, fingerprinting, rule engine, AI output validation.

**Integration Tests:** HTTP scanner, Nuclei parser, PostgreSQL, AI provider, fallback chain, report generation.

**End-to-End Test Scenario:**
```
Create project → Add authorized target → Start scan → Scan completes
→ Findings generated → AI analyzes findings → Report generated
```

**Failure Tests:** AI 429, AI timeout, AI invalid response, Nuclei unavailable, DNS failure, target timeout, database failure, Redis unavailable. The platform should degrade gracefully.

---

## 63. MVP Acceptance Criteria

**Target:** URL validation works; authorization confirmation is required; target scope is recorded.

**Scanner:** HTTP, DNS, TLS, Header, Cookie scanners work; technology detection works; Nuclei integration works; results are normalized.

**Findings:** Severity, confidence, evidence, remediation, references exist; findings are deduplicated.

**AI:** At least one cloud provider works; provider abstraction and fallback work; local AI provider can be configured; rule-based fallback works; AI failure does not fail scans; AI output is schema validated; AI usage is tracked.

**Dashboard:** Scan can be started; progress, findings, score, AI status, and history are displayed.

**Reports:** Web, JSON, and PDF reports work.

**Security:** SSRF protection (including redirect handling), rate limiting, safe command execution, secret protection, appropriate scanner isolation, and authorization logging are all in place.

---

## 64. Future Features

- Advanced recon (subdomain discovery, port scanning, DNS enumeration, asset/URL discovery)
- Web crawler (endpoint discovery, JS endpoint extraction, form discovery, API discovery)
- Advanced web security (CORS, cookies, auth security, JWT, API/GraphQL security)
- AI Security Copilot (natural-language Q&A about findings and prioritization)
- AI finding correlation (attack-path reasoning across multiple findings)

---

## 65. Product Differentiator

AegisScan should not position itself as *"an AI that scans websites."*

Instead: **an AI-enhanced security scanner that remains useful without AI.**

```
Traditional Security Tools
          +
Deterministic Security Engine
          +
AI Security Analyst
          +
Automatic AI Fallback
          +
Local AI
          +
Professional Reporting
```

---

## 66. Final Architecture

```
                         ┌─────────────────────┐
                         │      Next.js        │
                         │    Web Dashboard    │
                         └──────────┬──────────┘
                                    │
                                    ▼
                         ┌─────────────────────┐
                         │       FastAPI       │
                         │      API Layer      │
                         └──────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │    Scan Manager     │
                         └──────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │    Scanner Engine   │
                         └──────────┬──────────┘
                                    │
       ┌───────────────┬────────────┼───────────────┬──────────────┐
       ▼               ▼            ▼               ▼              ▼
     Nmap            HTTPX       Nuclei          WhatWeb        OpenSSL
       │               │            │               │              │
       └───────────────┴────────────┼───────────────┴──────────────┘
                                    ▼
                         ┌─────────────────────┐
                         │ Finding Normalizer  │
                         └──────────┬──────────┘
                                    │
                         ┌──────────▼──────────┐
                         │   Security Engine   │
                         │ Severity + CVSS +   │
                         │ Confidence + Score  │
                         └──────────┬──────────┘
                                    │
                     ┌──────────────┴──────────────┐
                     │                             │
                     ▼                             ▼
              ┌──────────────┐             ┌──────────────┐
              │  AI Manager  │             │ Rule Engine  │
              └──────┬───────┘             └──────┬───────┘
                     │                            │
       ┌─────────────┼─────────────┐              │
       ▼             ▼             ▼              │
   Cloud A       Cloud B       Cloud C         Local Rules
       │             │             │              │
       └─────────────┼─────────────┘              │
                     │                            │
                     ▼                            │
                  Ollama                          │
                     │                            │
                     └──────────────┬─────────────┘
                                    ▼
                         ┌─────────────────────┐
                         │   Report Generator  │
                         └──────────┬──────────┘
                                    │
                       ┌────────────┼────────────┐
                       ▼            ▼            ▼
                      Web          PDF          JSON
```

---

## 67. Definition of Done

The MVP is complete only when **both** paths work:

**AI Available:** Scanner → Security Engine → AI Analyst → AI-Enhanced Report

**AI Unavailable:** Scanner → Security Engine → Rule Engine → Deterministic Report

Both paths must produce a valid security report.

---

## 68. Core Engineering Principle

```
                    ┌───────────────┐
                    │     AI ON     │
                    └───────┬───────┘
                            │
Scanner ──→ Security Engine ──→ AI ──→ Better Report
              │
              └─────────────────────────────┐
                                            │
                    ┌───────────────┐       │
                    │     AI OFF    │       │
                    └───────┬───────┘       │
                            │                │
Scanner ──→ Security Engine ──→ Rule Engine ┘
                            │
                            ▼
                    Reliable Report
```

**AI should make AegisScan smarter, not make AegisScan functional.**
