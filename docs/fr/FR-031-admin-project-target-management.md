# FR-031 — Admin Project & Target Management

| Field | Value |
|---|---|
| **ID** | FR-031 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.3 |

## Summary

`/admin/projects` gives cross-user visibility of projects and targets with their owners — primarily for investigating abuse reports (e.g. scanning sites without authorization). Supports listing, detail (targets, members, scan history).

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa melihat semua project/target lintas user dan menelusuri riwayat scan-nya saat ada laporan abuse.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-031-01 | List semua project lintas user beserta owner-nya. |
| FR-031-02 | Detail project → daftar target, anggota (bila ada), dan riwayat scan. |
| FR-031-03 | Search/filter berdasarkan nama project/target/owner. |
| FR-031-04 | Link ke detail scan terkait (dengan batas privasi FR-028-06). |
| FR-031-05 | Semua akses hanya SUPER_ADMIN; membuka detail sensitif tercatat di audit log. |

## Acceptance Criteria

- [ ] Semua project muncul dengan owner yang benar.
- [ ] Detail project menampilkan target + scan history.
- [ ] Pencarian/filter menemukan project yang dimaksud.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/projects`, `GET /api/v1/admin/projects/{id}`
- **DB:** `projects`, `targets`, `scans`, `users` (join owner)
- **UI:** `app/admin/projects/page.tsx`, `app/admin/projects/[id]/page.tsx`

## Edge Cases & Errors

- Project tanpa target/scan → state kosong.
- Owner sudah dihapus → tampilkan penanda owner tidak tersedia.

## Out of Scope

- Edit/hapus project milik user dari panel admin.
- Bulk actions.
