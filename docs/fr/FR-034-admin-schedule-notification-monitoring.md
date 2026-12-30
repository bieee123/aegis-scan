# FR-034 — Admin Schedule & Notification Monitoring

| Field | Value |
|---|---|
| **ID** | FR-034 |
| **Status** | Placeholder (v1.2.0 dependency) |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.6 · roadmap v1.2.0 §2.1–2.3 |

## Summary

`/admin/schedules` monitors scheduled scans across the platform (next run time) and the notification delivery log (which email/webhook deliveries failed), for debugging. It does not expose notification contents.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa melihat jadwal scan semua user dan mengecek pengiriman notifikasi yang gagal tanpa membaca isi pesan orang lain.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-034-01 | List semua scheduled scan lintas platform: owner, target, jadwal, next run time, enabled. |
| FR-034-02 | Notification delivery log: channel, status (sent/failed), waktu, error ringkas. |
| FR-034-03 | Log tidak menampilkan isi notifikasi/pesan lengkap user (privasi). |
| FR-034-04 | Filter by status/failure dan rentang waktu. |
| FR-034-05 | Bergantung pada fitur scheduled scan + notification channels (roadmap v1.2.0); halaman tampil kosong/tersembunyi bila fitur belum ada. |

## Acceptance Criteria

- [ ] Jadwal scan muncul dengan next run time yang benar.
- [ ] Pengiriman gagal terlihat beserta channel dan waktu.
- [ ] Tidak ada konten notifikasi pribadi yang ditampilkan.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/schedules`, `GET /api/v1/admin/notifications`
- **DB:** `scan_schedules`, `notification_channels`, tabel log pengiriman notifikasi (dari v1.2.0)
- **UI:** `app/admin/schedules/page.tsx`

## Edge Cases & Errors

- Fitur v1.2.0 belum aktif → halaman menampilkan state "tidak tersedia".
- Jadwal disable → tetap terlihat dengan status off.

## Out of Scope

- Mengubah jadwal user dari panel admin.
- Resend notifikasi manual (bisa menyusul).
