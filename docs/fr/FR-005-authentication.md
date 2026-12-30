# FR-005 — Authentication

| Field | Value |
|---|---|
| **ID** | FR-005 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | `backend/app/api/auth.py`, `frontend/src/app/login`, `frontend/src/app/register` |

## Summary

Email + password authentication using JWT bearer tokens. Covers register, login, current-user profile retrieval/update, and claiming anonymous scans. Logout is client-side token clearing.

## Actors & User Story

- **Actor:** visitor, registered user
- **Story:** Sebagai user, saya bisa mendaftar dan login agar scan saya tersimpan dan bisa dikelola di dashboard.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-005-01 | `POST /api/v1/auth/register` membuat akun baru (email unik, password di-hash). |
| FR-005-02 | `POST /api/v1/auth/login` mengembalikan JWT access token (`TokenOut`). |
| FR-005-03 | `GET /api/v1/auth/me` mengembalikan profil user (`UserOut`) untuk request terautentikasi. |
| FR-005-04 | `PATCH /api/v1/auth/me` memperbarui profil/preferensi (nama, theme, locale). |
| FR-005-05 | `POST /api/v1/auth/claim` memindahkan scan anonim ke akun (FR-004). |
| FR-005-06 | Request terproteksi memakai header `Authorization: Bearer <token>`; token invalid/expired → 401. |
| FR-005-07 | Logout menghapus token di klien dan membersihkan cache query. |
| FR-005-08 | Halaman `/login` dan `/register` memvalidasi input dan menampilkan error API. |

## Acceptance Criteria

- [ ] Register dengan email baru sukses; email duplikat ditolak.
- [ ] Login mengembalikan token dan user bisa mengakses `/dashboard`.
- [ ] `GET /me` dengan token valid mengembalikan data user; tanpa token → 401.
- [ ] Logout mengembalikan user ke halaman publik dan cache data user hilang.

## Technical Reference

- **API:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/claim`, `GET /api/v1/auth/me`, `PATCH /api/v1/auth/me`
- **Code:** `api/auth.py` (`get_current_user`), `schemas/auth.py`, `core/config.py` (`JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`), `frontend/src/lib/api.ts` (`clearAuth`, token storage), `frontend/src/lib/use-auth.ts` (`useIsAuthed`, `useStoredUser`)
- **UI:** `frontend/src/app/login/page.tsx`, `frontend/src/app/register/page.tsx`, `components/auth/auth-form.tsx`

## Edge Cases & Errors

- Password lemah / format email invalid → validasi (`email-validator`).
- Token expired → 401, klien redirect ke login.
- Claim tanpa scan anonim → sukses dengan nol item.

## Out of Scope

- OAuth/social login, refresh token, reset password via email, 2FA.
