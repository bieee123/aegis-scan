# AegisScan — Functional Requirements (FR)

Satu dokumen per fitur. Nama file: `FR-NNN-feature-name.md`.

## Status Legend

| Status | Arti |
|---|---|
| **Implemented** | Sudah ada di codebase (backend + frontend) |
| **Placeholder** | Halaman/endpoint ada, data menunggu fitur lain (mis. v1.2.0) |
| **Proposed** | Rencana — belum dieksekusi (menunggu approval) |
| **Planned** | Terjadwal di roadmap rilis (lihat `docs/updatev*.md`) |

## FR Index

### Core Scanning

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-001 | Target Management | Implemented | [FR-001-target-management.md](FR-001-target-management.md) |
| FR-002 | Authorization Confirmation | Implemented | [FR-002-authorization-confirmation.md](FR-002-authorization-confirmation.md) |
| FR-003 | Scan Profiles | Implemented | [FR-003-scan-profiles.md](FR-003-scan-profiles.md) |

### Scan Execution & Findings

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-006 | Scanner Engine | Implemented | [FR-006-scanner-engine.md](FR-006-scanner-engine.md) |
| FR-007 | Finding Normalization & Deduplication | Implemented | [FR-007-finding-normalization-deduplication.md](FR-007-finding-normalization-deduplication.md) |
| FR-008 | Severity, CVSS & Security Score | Implemented | [FR-008-severity-cvss-security-score.md](FR-008-severity-cvss-security-score.md) |
| FR-009 | Scan Job & Progress | Implemented | [FR-009-scan-job-progress.md](FR-009-scan-job-progress.md) |

### Accounts & Access

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-004 | Anonymous Scan & Claim | Implemented | [FR-004-anonymous-scan.md](FR-004-anonymous-scan.md) |
| FR-005 | Authentication | Implemented | [FR-005-authentication.md](FR-005-authentication.md) |
| FR-024 | Scan Ownership & Visibility | Implemented | [FR-024-scan-ownership-visibility.md](FR-024-scan-ownership-visibility.md) |

### AI Layer

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-010 | AI Analysis Pipeline | Implemented | [FR-010-ai-analysis-pipeline.md](FR-010-ai-analysis-pipeline.md) |
| FR-011 | BYOK API Keys | Implemented | [FR-011-byok-api-keys.md](FR-011-byok-api-keys.md) |
| FR-012 | AI Model Selection & Free Quota | Implemented | [FR-012-ai-model-selection-and-quota.md](FR-012-ai-model-selection-and-quota.md) |

### Reporting & UI Pages

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-013 | Report Generation | Implemented | [FR-013-report-generation.md](FR-013-report-generation.md) |
| FR-014 | Scan Detail | Implemented | [FR-014-scan-detail.md](FR-014-scan-detail.md) |
| FR-015 | Finding Detail | Implemented | [FR-015-finding-detail.md](FR-015-finding-detail.md) |
| FR-016 | Chat-Style Scan Interface | Implemented | [FR-016-chat-scan-interface.md](FR-016-chat-scan-interface.md) |
| FR-017 | Dashboard Overview | Implemented | [FR-017-dashboard-overview.md](FR-017-dashboard-overview.md) |
| FR-018 | Projects | Implemented | [FR-018-projects.md](FR-018-projects.md) |
| FR-019 | Target Detail | Implemented | [FR-019-target-detail.md](FR-019-target-detail.md) |
| FR-020 | User Preferences (Theme & Language) | Implemented | [FR-020-user-preferences.md](FR-020-user-preferences.md) |
| FR-021 | AI Settings | Implemented | [FR-021-ai-settings.md](FR-021-ai-settings.md) |
| FR-022 | Security Overview | Implemented | [FR-022-security-overview.md](FR-022-security-overview.md) |
| FR-023 | Profile | Implemented | [FR-023-profile.md](FR-023-profile.md) |

### Platform & Security

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-025 | System Health & Metrics | Implemented | [FR-025-system-health-metrics.md](FR-025-system-health-metrics.md) |
| FR-026 | Rate Limiting | Implemented | [FR-026-rate-limiting.md](FR-026-rate-limiting.md) |
| FR-027 | SSRF Protection | Implemented | [FR-027-ssrf-protection.md](FR-027-ssrf-protection.md) |

### Admin Dashboard

| ID | Feature | Status | Doc |
|---|---|---|---|
| FR-028 | Admin Access Control | Implemented | [FR-028-admin-access-control.md](FR-028-admin-access-control.md) |
| FR-029 | Admin Overview | Implemented | [FR-029-admin-overview.md](FR-029-admin-overview.md) |
| FR-030 | Admin User Management | Implemented | [FR-030-admin-user-management.md](FR-030-admin-user-management.md) |
| FR-031 | Admin Project & Target Management | Implemented | [FR-031-admin-project-target-management.md](FR-031-admin-project-target-management.md) |
| FR-032 | Admin Scan Monitoring | Implemented | [FR-032-admin-scan-monitoring.md](FR-032-admin-scan-monitoring.md) |
| FR-033 | Admin AI Provider Health | Implemented | [FR-033-admin-ai-provider-health.md](FR-033-admin-ai-provider-health.md) |
| FR-034 | Admin Schedule & Notification Monitoring | Placeholder | [FR-034-admin-schedule-notification-monitoring.md](FR-034-admin-schedule-notification-monitoring.md) |
| FR-035 | Admin Abuse & Rate Limit Monitoring | Placeholder | [FR-035-admin-abuse-rate-limit-monitoring.md](FR-035-admin-abuse-rate-limit-monitoring.md) |
| FR-036 | Admin System & Infra Health | Implemented | [FR-036-admin-system-infra-health.md](FR-036-admin-system-infra-health.md) |
| FR-037 | Admin Audit Log | Implemented | [FR-037-admin-audit-log.md](FR-037-admin-audit-log.md) |

## Template

```markdown
# FR-NNN — Feature Name

| Field | Value |
|---|---|
| ID | FR-NNN |
| Status | Implemented / Proposed / Planned |
| Area | Backend / Frontend / Full-stack |
| References | PRD §x, docs/... |

## Summary
## Actors & User Story
## Functional Requirements (FR-NNN-01, ...)
## Acceptance Criteria
## Technical Reference (API, code, UI)
## Edge Cases & Errors
## Out of Scope
```
