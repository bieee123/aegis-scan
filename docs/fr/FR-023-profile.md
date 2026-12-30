# FR-023 — Profile

| Field | Value |
|---|---|
| **ID** | FR-023 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | `frontend/src/app/dashboard/profile/page.tsx` |

## Summary

The profile page shows the logged-in user's identity (name, email, role badge) and their recent scan activity with quick links into scan details.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa melihat info akun dan aktivitas scan terbaru saya di satu halaman.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-023-01 | Menampilkan nama, email, dan badge role user (admin/user/guest/editor sesuai peta role). |
| FR-023-02 | Menampilkan daftar scan terbaru milik user dengan status dot, skor, waktu relatif, dan link ke scan detail. |
| FR-023-03 | Data scan diambil dari `GET /api/v1/scans?scope=me`. |
| FR-023-04 | Loading menampilkan skeleton; belum ada scan → state kosong. |
| FR-023-05 | User info diambil dari store user yang tersedia (`useStoredUser`). |

## Acceptance Criteria

- [ ] Profil menampilkan nama/email/role yang benar.
- [ ] Recent scan list menampilkan scan milik user dan bisa diklik.
- [ ] User tanpa scan melihat state kosong.

## Technical Reference

- **API:** `GET /api/v1/scans?scope=me` (via `api.listScans`), `GET /api/v1/auth/me` (data user)
- **Code:** `app/dashboard/profile/page.tsx` (`ROLE_KEY`, `STATUS_DOT`), `lib/use-auth.ts` (`useStoredUser`)
- **UI:** route `/dashboard/profile`; link dari `profileButton` di sidebar

## Edge Cases & Errors

- Role tidak dikenal → fallback ke label default.
- Scan dengan skor null → skor tidak ditampilkan.

## Out of Scope

- Edit profil dari halaman ini (API `PATCH /auth/me` ada, form edit belum).
- Upload avatar.
