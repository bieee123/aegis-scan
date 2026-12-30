# FR-004 — Anonymous Scan & Claim

| Field | Value |
|---|---|
| **ID** | FR-004 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | `backend/app/api/routes.py`, `backend/app/api/auth.py`, `frontend/src/lib/api.ts` |

## Summary

Visitors can run a scan from the public landing/chat page without an account. Scans are tied to a private `anonymous_session_id` stored client-side. When the visitor registers or logs in, the anonymous scans are claimed into their account.

## Actors & User Story

- **Actor:** anonymous visitor → new/existing user
- **Story:** Sebagai pengunjung, saya bisa langsung scan tanpa daftar; saat saya daftar/login, hasil scan saya tetap ada di akun saya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-004-01 | Landing/chat dapat membuat scan tanpa login via `POST /api/v1/scans/anonymous`. |
| FR-004-02 | Request menyertakan `anonymous_session_id` (disimpan di browser) sebagai identitas kepemilikan. |
| FR-004-03 | Scan anonim dapat dipantau progress dan dilihat hasilnya oleh session pemilik. |
| FR-004-04 | Setelah register/login, klien memanggil `POST /api/v1/auth/claim` untuk memindahkan scan anonim ke akun. |
| FR-004-05 | Setelah claim berhasil, session id anonim dibersihkan di klien. |
| FR-004-06 | Scan anonim tunduk pada free-tier quota yang sama (lihat FR-012). |
| FR-004-07 | Preview publik disanitasi; detail lengkap hanya untuk pemilik (lihat FR-024). |

## Acceptance Criteria

- [ ] Scan anonim selesai dan tampil di chat/landing tanpa login.
- [ ] User lain/session lain tidak bisa melihat detail scan anonim tersebut.
- [ ] Setelah login/register, scan anonim muncul di daftar scan akun.
- [ ] `clearSessionId()` dipanggil setelah claim sukses.

## Technical Reference

- **API:** `POST /api/v1/scans/anonymous`, `POST /api/v1/auth/claim` → `ClaimResult`
- **Code:** `routes.py::anonymous_scan`, `auth.py::claim_anonymous_scans`, `models/scan.py` (`anonymous_session_id`), `frontend/src/lib/api.ts` (`getSessionId`, `clearSessionId`, `claim`)
- **UI:** `landing-scan-form.tsx` (redirect ke `/chat?scan={id}`), `scan-chat.tsx`

## Edge Cases & Errors

- Session id tidak dikirim → request ditolak validasi.
- Claim tanpa scan anonim → `ClaimResult` dengan jumlah 0.
- Claim gagal (token invalid) → error ditampilkan, session tidak lanjut.

## Out of Scope

- Merge scan anonim dari perangkat berbeda (session id tidak bisa dipindah tanpa login).
