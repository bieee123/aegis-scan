# FR-033 — Admin AI Provider Health

| Field | Value |
|---|---|
| **ID** | FR-033 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.5 · PRD §27, §40 |

## Summary

`/admin/ai-providers` is the operational view of the AI layer, reusing the existing `ai_provider_usage` table: request count, success rate, rate-limit hits, token usage per provider, fallback rate chart, and alerts when a provider repeatedly fails. Makes the "AI down ≠ app down" principle visible in data.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa melihat kesehatan tiap provider AI dan seberapa sering sistem fallback/rule-based agar bisa menonaktifkan provider bermasalah.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-033-01 | Ringkasan per provider: request count, success rate, rate-limit hits, token usage. |
| FR-033-02 | Grafik fallback rate — frekuensi sistem turun ke provider berikutnya atau Rule Engine. |
| FR-033-03 | Alert/penanda bila satu provider terus-menerus gagal. |
| FR-033-04 | Reuse tabel `ai_provider_usage` (sudah ada sejak v1.0.0). |
| FR-033-05 | Filter rentang waktu (hari/minggu/bulan). |
| FR-033-06 | Menampilkan status konfigurasi provider aktif (urutan, enabled) secara read-only. |

## Acceptance Criteria

- [ ] Data usage per provider akurat dan teragregasi.
- [ ] Fallback rate terlihat per periode.
- [ ] Provider yang gagal berulang ditandai jelas.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/ai-providers` (agregat dari `ai_provider_usage`)
- **DB:** `ai_provider_usage`, `ai_config`/settings
- **UI:** `app/admin/ai-providers/page.tsx`

## Edge Cases & Errors

- Belum ada pemakaian → state kosong.
- Provider dinonaktifkan/konfigurasi kosong → tampil sebagai non-aktif.

## Out of Scope

- Mengubah konfigurasi provider dari UI admin (saat ini read-only; perubahan via env/config).
- Penggantian key platform dari UI.
