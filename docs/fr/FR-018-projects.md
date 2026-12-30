# FR-018 — Projects

| Field | Value |
|---|---|
| **ID** | FR-018 |
| **Status** | Implemented |
| **Area** | Frontend (data model backend tersedia) |
| **References** | PRD §43–44 · `frontend/src/app/dashboard/projects/`, `frontend/src/components/dashboard/project-detail.tsx` |

## Summary

Projects group scans/targets. The projects page lists projects/targets derived from the user's scans; the project detail page shows scans associated with a project.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa melihat kumpulan target/project saya dan riwayat scan di dalamnya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-018-01 | `/dashboard/projects` menampilkan daftar project/target milik user beserta skor terakhir. |
| FR-018-02 | Data diambil dari scan user (`GET /api/v1/scans?limit=50&scope=me`) dan dikelompokkan per target/host. |
| FR-018-03 | Klik item membuka `/dashboard/projects/{id}`. |
| FR-018-04 | `/dashboard/projects/[id]` menampilkan judul project dan daftar scan terkait dengan link ke scan detail. |
| FR-018-05 | Loading menampilkan skeleton; daftar kosong menampilkan state kosong yang jelas. |
| FR-018-06 | Semua data ter-scoping ke user yang login. |

## Acceptance Criteria

- [ ] Daftar project muncul dari hasil scan user.
- [ ] Halaman detail project menampilkan scan-scan terkait.
- [ ] Klik scan membuka scan detail.

## Technical Reference

- **API:** `GET /api/v1/scans?limit=50&scope=me`
- **Code:** `app/dashboard/projects/page.tsx`, `app/dashboard/projects/[id]/page.tsx`, `components/dashboard/project-detail.tsx`

## Edge Cases & Errors

- User tanpa scan → empty state.
- Project id tidak ada → data kosong/error wajar.

## Out of Scope

- CRUD project penuh (create/rename/delete project) — model `models/project.py` ada, UI manajemen penuh belum.
- Sharing project ke anggota tim (roadmap v1.2.0 multi-user per project).
