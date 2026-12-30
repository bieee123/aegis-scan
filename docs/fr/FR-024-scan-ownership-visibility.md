# FR-024 — Scan Ownership & Visibility

| Field | Value |
|---|---|
| **ID** | FR-024 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | PRD §42–44, §55 · `backend/app/api/routes.py`, `frontend/src/components/landing/teaser-card.tsx` |

## Summary

Every scan belongs to a user account or an anonymous session. Owners see full details (evidence, remediation, AI analysis); non-owners only ever receive a sanitized, truncated preview. Listing scopes to the caller's identity.

## Actors & User Story

- **Actor:** scan owner, anonymous session owner, other visitors
- **Story:** Sebagai pemilik scan, saya melihat semua detail; sebagai orang lain, saya hanya melihat ringkasan aman agar data sensitif tidak bocor.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-024-01 | Kepemilikan scan: `user_id` (auth) atau `anonymous_session_id` (anonim). |
| FR-024-02 | `GET /api/v1/scans?scope=me` hanya mengembalikan scan milik caller (user atau session). |
| FR-024-03 | Detail scan oleh non-pemilik hanya mengembalikan preview tersanitasi: hostname, security score, server header, daftar judul finding terbatas. |
| FR-024-04 | Evidence, remediation, AI analysis, recon lengkap hanya untuk pemilik. |
| FR-024-05 | Endpoint report (FR-013) dan detail finding (FR-015) mengikuti aturan kepemilikan yang sama. |
| FR-024-06 | Saat auth berubah (login/logout), cache query klien dibersihkan agar data user lain tidak terlihat. |
| FR-024-07 | Guest melihat `TeaserCard`; owner melihat `AuthedResult` / detail lengkap. |

## Acceptance Criteria

- [ ] User A tidak bisa melihat scan milik User B (hanya preview bila diizinkan, tanpa detail sensitif).
- [ ] Scan anonim hanya terlihat oleh session id yang sama.
- [ ] Logout membersihkan cache dan scan user sebelumnya tidak tampil.
- [ ] Owner melihat seluruh evidence/remediation/AI analysis.

## Technical Reference

- **API:** `GET /api/v1/scans`, `GET /api/v1/scans/{id}?detail=preview|full`, `GET /api/v1/scans/{id}/findings?detail=...`, `GET /api/v1/scans/{id}/reports/*`, `GET /api/v1/chat/messages`
- **Code:** `routes.py` (ownership checks + `build_recon_teaser`), `services/reporting.py::build_recon_teaser`, `lib/api.ts` (`clearSessionId`, `claim`)
- **UI:** `teaser-card.tsx`, `scan-chat.tsx` (`AuthedResult`), `scan-detail.tsx`

## Edge Cases & Errors

- Session id palsu → tidak ada data yang cocok (diperlakukan sebagai non-owner).
- Scan tanpa owner (orphan) → hanya preview yang tersedia.

## Out of Scope

- Public share link (roadmap v1.2.0 §2.9).
- Role admin lintas-tenant (FR-028 admin, proposed).
