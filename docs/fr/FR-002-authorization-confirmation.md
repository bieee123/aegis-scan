# FR-002 — Authorization Confirmation

| Field | Value |
|---|---|
| **ID** | FR-002 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | PRD §7 FR-002 · `backend/app/services/authorization.py` |

## Summary

Before scanning, users must explicitly confirm they own the target or have written permission to test it. The system records `user_id`, `target`, `timestamp`, and `authorization_confirmed` so every scan is traceable to an explicit confirmation.

## Actors & User Story

- **Actor:** anonymous visitor, authenticated user
- **Story:** Sebagai pemilik/penyedia jasa keamanan, saya mengonfirmasi otorisasi sebelum scan agar platform buram dipakai untuk scan ilegal.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-002-01 | Scan hanya boleh dibuat untuk target dengan `authorization_confirmed = true`. |
| FR-002-02 | Konfirmasi dicatat: `user_id`/session, target, timestamp, nilai konfirmasi. |
| FR-002-03 | Konfirmasi diberikan via `POST /targets/{id}/authorize` sebelum scan. |
| FR-002-04 | UI menampilkan checkbox otorisasi yang wajib dicentang sebelum tombol Scan aktif. |
| FR-002-05 | Konfirmasi berlaku per target dan tercatat di audit trail. |

## Acceptance Criteria

- [ ] Scan ditolak/di-block jika target belum terkonfirmasi.
- [ ] Setelah authorize, scan pada target tersebut berjalan normal.
- [ ] Record konfirmasi tersimpan (user, target, timestamp).
- [ ] Tombol Scan di landing/chat disabled sampai checkbox otorisasi dicentang.

## Technical Reference

- **API:** `POST /api/v1/targets/{target_id}/authorize` → `TargetOut`
- **Code:** `services/authorization.py`, `models/target.py` (`authorization_confirmed`), `api/routes.py::authorize_target`
- **UI:** checkbox "I own this site or have explicit permission..." di `landing-scan-form.tsx` dan `scan-chat.tsx` (`Composer`)

## Edge Cases & Errors

- Authorize target yang tidak ada → 404.
- Scan request pada target belum terotorisasi → error yang jelas ke user.

## Out of Scope

- Verifikasi kepemilikan domain (DNS TXT / file upload) — belum ada; konfirmasi murni pernyataan user.
