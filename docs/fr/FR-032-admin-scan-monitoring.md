# FR-032 — Admin Scan Monitoring

| Field | Value |
|---|---|
| **ID** | FR-032 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.4 · PRD §59 |

## Summary

`/admin/scans` monitors all scans platform-wide: filterable list, live view of running scans, per-scan detail with per-scanner status / partial results / error logs, and the ability to cancel stuck scans.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa memantau scan yang sedang berjalan, mendiagnosis scan stuck, dan membatalkan scan bermasalah.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-032-01 | List semua scan lintas platform; filter by status, tanggal, user. |
| FR-032-02 | Live view scan berjalan: status stage, progress, pesan terakhir. |
| FR-032-03 | Detail scan → status per scanner (partial results), log error, info job. |
| FR-032-04 | Aksi cancel scan yang stuck/berjalan; status menjadi `CANCELLED`. |
| FR-032-05 | Link ke finding/scan detail user (sesuai batas privasi metadata). |
| FR-032-06 | Semua aksi cancel tercatat di audit log (FR-037). |

## Acceptance Criteria

- [ ] Scan yang sedang berjalan tampil dengan progres terkini.
- [ ] Filter status/tanggal/user bekerja.
- [ ] Cancel scan menghentikan job dan mengubah status menjadi CANCELLED.
- [ ] Detail scan menampilkan scanner mana yang gagal/parsial.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/scans`, `GET /api/v1/admin/scans/{id}`, `POST /api/v1/admin/scans/{id}/cancel`
- **DB:** `scans`, `scan_jobs`, `findings` (existing)
- **UI:** `app/admin/scans/page.tsx`, `app/admin/scans/[id]/page.tsx`

## Edge Cases & Errors

- Cancel scan yang sudah selesai → ditolak dengan pesan jelas.
- Worker mati → tampilan scan stuck + opsi cancel manual.

## Out of Scope

- Retry scan otomatis dari panel admin.
- Melihat isi evidence sensitif tanpa alasan investigasi (tunduk FR-028-06).
