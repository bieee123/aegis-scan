# FR-030 — Admin User Management

| Field | Value |
|---|---|
| **ID** | FR-030 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.2, §4 · PRD §55 |

## Summary

`/admin/users` lists all accounts across the platform with metadata, lets admins inspect a user's projects/scans, and perform account actions: suspend/reactivate, change role, force logout (revoke session). Password reset email is deferred until the SMTP/reset flow exists. Passwords and secrets are never displayed.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa mengelola akun user (suspend, ubah role, revoke session) untuk menjaga keamanan platform.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-030-01 | List semua user: email, role, tanggal daftar, jumlah project, status akun (aktif/suspended). |
| FR-030-02 | Filter/pagination daftar user (mis. by email/role/status). |
| FR-030-03 | Detail user → lihat project & scan miliknya (metadata). |
| FR-030-04 | Aksi suspend / reactivate akun (`users.status`). Akun suspended tidak bisa login/scan. |
| FR-030-05 | Aksi ubah role (dengan validasi role yang dikenal). |
| FR-030-06 | Aksi force logout / revoke session (token user lama tidak berlaku). |
| FR-030-07 | **Deferred:** reset password via email — belum ada SMTP/reset flow di AegisScan; tidak termasuk rilis admin pertama. |
| FR-030-08 | Tidak pernah menampilkan password/hash/API key user (PRD §55). |
| FR-030-09 | Semua aksi tercatat di audit log (FR-037). |

## Acceptance Criteria

- [ ] Daftar user lengkap dengan metadata dan status.
- [ ] Suspend user → user gagal login/scan sampai di-reactivat.
- [ ] Ubah role berlaku segera; force logout mencabut akses aktif.
- [ ] Tidak ada field rahasia yang muncul di UI/API admin.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/users`, `GET /api/v1/admin/users/{id}`, `PATCH /api/v1/admin/users/{id}` (status/role), `POST /api/v1/admin/users/{id}/force-logout` (reset-password deferred)
- **DB:** `users.status` kolom baru, `users.role`
- **UI:** `app/admin/users/page.tsx`, detail `app/admin/users/[id]/page.tsx`

## Edge Cases & Errors

- Admin men-suspend dirinya sendiri / menurunkan role admin terakhir → ditolak.
- Aksi pada user yang tidak ada → 404.
- Email reset gagal terkirim → error dicatat, aksi tidak tercatat sukses palsu.

## Out of Scope

- Login sebagai user (impersonation).
- Melihat isi percakapan/AI analysis user (hanya metadata).
