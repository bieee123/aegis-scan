# FR-036 — Admin System & Infra Health

| Field | Value |
|---|---|
| **ID** | FR-036 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.8 · PRD §57 · FR-025 |

## Summary

`/admin/system` shows infrastructure health: queue length (scans waiting), worker status, database size, report storage usage, and basic uptime metrics reusing the existing observability layer (Prometheus/metrics).

## Actors / User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa memeriksa kesehatan infrastruktur (antrean, worker, DB, storage) dari dalam dashboard admin.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-036-01 | Queue length — jumlah scan yang menunggu (`QUEUED`). |
| FR-036-02 | Worker status — hidup/mati, aktivitas terakhir. |
| FR-036-03 | Database size dan storage report PDF. |
| FR-036-04 | Uptime/metrik dasar — reuse data observability (FR-025). |
| FR-036-05 | Read-only; tidak ada aksi destruktif dari halaman ini. |

## Acceptance Criteria

- [ ] Angka queue dan worker status mencerminkan kondisi aktual.
- [ ] Ukuran DB dan storage report ditampilkan.
- [ ] Metrik uptime tersedia dari layer observability.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/system`
- **DB/queries:** agregat `scans` status QUEUED, `pg_database_size`, statistik storage report, metrics existing
- **UI:** `app/admin/system/page.tsx`

## Edge Cases & Errors

- Metrik tidak tersedia → tampilkan state tidak diketahui.
- Worker nonaktif → penanda merah/jelas.

## Out of Scope

- Restart worker/service dari UI.
- Manajemen backup/restore (sudah ada via `docker/deploy.sh`).
