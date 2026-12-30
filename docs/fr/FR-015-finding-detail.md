# FR-015 — Finding Detail

| Field | Value |
|---|---|
| **ID** | FR-015 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | PRD §46 · `frontend/src/app/dashboard/findings/[id]/page.tsx`, `frontend/src/components/dashboard/finding-detail.tsx` |

## Summary

A dedicated page to inspect a single finding in depth from a given scan: severity, description, impact, remediation, evidence, AI analysis, and a link back to the source scan.

## Actors & User Story

- **Actor:** scan owner
- **Story:** Sebagai pemilik scan, saya bisa membuka detail satu temuan untuk memahami risikonya dan cara memperbaikinya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-015-01 | Halaman `/dashboard/findings/[id]` memuat finding berdasarkan scan + finding id (dari query `scan`). |
| FR-015-02 | Tanpa `scanId`, halaman menampilkan form input Scan ID untuk memuat konteks finding. |
| FR-015-03 | Header menampilkan judul "Finding details", badge severity, dan judul finding. |
| FR-015-04 | Menampilkan description, impact, remediation, evidence (bila ada). |
| FR-015-05 | Menampilkan blok AI analysis untuk finding tersebut bila tersedia. |
| FR-015-06 | Link "From scan:" menuju `/dashboard/scans/{scanId}` dengan preview URL target. |
| FR-015-07 | Finding yang tidak ditemukan menampilkan pesan jelas (tanpa id `#`). |
| FR-015-08 | Tombol Back memakai `history.back()`. |

## Acceptance Criteria

- [ ] Detail finding tampil lengkap untuk finding valid.
- [ ] Finding tidak ada → pesan "Finding not found in this scan."
- [ ] Link ke scan sumber berfungsi.
- [ ] Form Scan ID memuat finding setelah submit.

## Technical Reference

- **API:** `GET /api/v1/scans/{scan_id}/findings`, `GET /api/v1/scans/{scan_id}/findings/{finding_id}/ai-analysis`
- **Code:** `components/dashboard/finding-detail.tsx` (`FindingDetail`), `app/dashboard/findings/[id]/page.tsx`
- **UI:** route `/dashboard/findings/[id]?scan={scanId}`

## Edge Cases & Errors

- `scanId` tidak ada di query → tampilkan form input Scan ID.
- API error → alert error, bukan crash.
- AI analysis belum ada → blok AI tidak ditampilkan.

## Out of Scope

- Edit status finding (open/fixed) — roadmap finding lifecycle.
- Komentar/timeline per finding.
