# FR-029 — Admin Overview

| Field | Value |
|---|---|
| **ID** | FR-029 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.1 |

## Summary

The `/admin` landing page summarizes overall platform health: totals and weekly growth for users/projects/targets/scans, scans currently running, scan status distribution, AI mode distribution, and daily/weekly scan traffic.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya langsung melihat kondisi platform secara keseluruhan dari satu halaman overview.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-029-01 | Kartu total: jumlah user, project, target, scan (all-time + growth mingguan). |
| FR-029-02 | Menampilkan scan yang sedang berjalan saat ini (real-time). |
| FR-029-03 | Distribusi status scan: `COMPLETED` / `FAILED` / `COMPLETED_WITH_WARNINGS`. |
| FR-029-04 | Distribusi AI mode: berapa % scan `AI ENHANCED` vs `RULE-BASED` (indikator kesehatan AI provider). |
| FR-029-05 | Grafik trafik scan per hari/minggu. |
| FR-029-06 | Query agregat lintas user (tanpa membuka data sensitif per user). |

## Acceptance Criteria

- [ ] Semua angka total sesuai data database.
- [ ] Scan yang sedang berjalan muncul dengan status live.
- [ ] Grafik trafik merender data per hari/minggu.
- [ ] Hanya SUPER_ADMIN yang bisa mengakses.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/overview` (agregat totals, status distribution, AI mode distribution, traffic)
- **DB:** `users`, `projects`, `targets`, `scans` (existing), `ai_provider_usage`
- **UI:** `app/admin/page.tsx`

## Edge Cases & Errors

- Database kosong → tampilkan angka nol tanpa error.
- Rentang tanggal tanpa data → grafik kosong dengan label jelas.

## Out of Scope

- Export laporan overview (bisa menyusul).
- Drill-down detail (ada di halaman admin lain).
