# FR-028 — Admin Access Control

| Field | Value |
|---|---|
| **ID** | FR-028 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §1, §3, §4 · PRD §34 |

## Summary

Super Admin access layer for the cross-tenant admin dashboard (`/admin/*`). Adds the `SUPER_ADMIN` role, an explicit role guard separate from the normal `/dashboard` guard, and mandatory audit logging for every admin action.

## Actors & User Story

- **Actor:** platform operator (`SUPER_ADMIN`)
- **Story:** Sebagai operator platform, saya punya akses penuh lintas user/project/scan lewat area terpisah `/admin/*` dengan perlindungan ekstra dan jejak audit.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-028-01 | Role baru `SUPER_ADMIN` di tabel `users` (memperluas `USER`/`ADMIN` existing). |
| FR-028-02 | Route admin berada di prefix `/admin/*`, terpisah dari `/dashboard/*`. |
| FR-028-03 | Guard `require_role(SUPER_ADMIN)` di backend diperiksa eksplisit pada setiap request admin — bukan hanya "sudah login". |
| FR-028-04 | Frontend punya layout + auth guard khusus admin; non-admin tidak melihat/akses halaman `/admin`. |
| FR-028-05 | Semua aksi admin wajib tercatat di audit log (FR-037): siapa, apa, target, kapan. |
| FR-028-06 | Admin hanya boleh melihat metadata sensitif sesuai batas privasi (tanpa password/API key/isi percakapan). |
| FR-028-07 | 2FA untuk admin — rekomendasi keamanan (nilai tambah; bukan blocker implementasi awal). |

## Acceptance Criteria

- [ ] User biasa mendapat 403/404 saat mengakses endpoint/halaman admin.
- [ ] SUPER_ADMIN bisa mengakses seluruh halaman admin.
- [ ] Setiap mutasi admin menghasilkan entri audit log.
- [ ] Data rahasia (password hash, API key user) tidak pernah muncul di respons admin.

## Technical Reference

- **DB:** `users.role` (enum + `SUPER_ADMIN`), `users.status` (`active`/`suspended`)
- **Backend:** dependency guard admin baru; router `/api/v1/admin/*`
- **Frontend:** route group `app/admin/*` + guard role; redirect non-admin

## Edge Cases & Errors

- Token user tanpa role admin → ditolak (403).
- Admin menonaktifkan dirinya sendiri → dicegah atau butuh konfirmasi ekstra.
- Sesi admin dicabut (force logout) → token lama invalid.

## Out of Scope

- Hierarki role lebih granular (editor, viewer, dsb).
- SSO/enterprise identity provider.
