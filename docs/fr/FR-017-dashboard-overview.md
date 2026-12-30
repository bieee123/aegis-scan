# FR-017 — Dashboard Overview

| Field | Value |
|---|---|
| **ID** | FR-017 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | PRD §44 · `frontend/src/app/dashboard/page.tsx` |

## Summary

The dashboard home gives an at-a-glance view of the user's scans: summary statistics, latest completed scan highlight, and recent scans list, with quick links into scan detail.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya langsung melihat kondisi umum hasil scan saya dan bisa klik scan terbaru.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-017-01 | Menampilkan ringkasan statistik scan milik user (total scan, target, temuan, dsb sesuai data tersedia). |
| FR-017-02 | Menampilkan scan selesai terbaru (skor, URL, status) sebagai highlight. |
| FR-017-03 | Menampilkan daftar recent scans (`RecentScansList`) dengan link ke detail. |
| FR-017-04 | Data diambil dari `GET /api/v1/scans?limit=10&scope=me`. |
| FR-017-05 | Loading menampilkan skeleton; daftar kosong menampilkan empty state yang mengarahkan ke scan baru. |
| FR-017-06 | Hanya menampilkan scan milik user yang login (scoping, lihat FR-024). |

## Acceptance Criteria

- [ ] User baru (belum ada scan) melihat empty state, bukan error.
- [ ] User dengan scan melihat statistik + recent scans yang benar.
- [ ] Klik item recent scan membuka `/dashboard/scans/{id}`.

## Technical Reference

- **API:** `GET /api/v1/scans?limit=10&scope=me`
- **Code:** `app/dashboard/page.tsx`, `components/dashboard/recent-scans-list.tsx`
- **UI:** route `/dashboard`

## Edge Cases & Errors

- Error API → tampilan error/empty yang wajar.
- Scan masih berjalan → ditampilkan dengan status yang sesuai (bukan highlight selesai).

## Out of Scope

- Grafik tren lintas waktu (roadmap v1.2.0).
- Customizable widgets.
