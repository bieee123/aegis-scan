# FR-022 — Security Overview

| Field | Value |
|---|---|
| **ID** | FR-022 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | `frontend/src/app/dashboard/settings/security/page.tsx`, `frontend/src/components/settings/security-tab.tsx` |

## Summary

Security settings page is an informational trust page explaining the platform's safety controls, data handling policy, and secrets protection. It is read-only — no destructive actions.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa membaca kebijakan keamanan dan perlindungan data platform agar yakin sebelum scan/berbagi data.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-022-01 | Menampilkan daftar safety checks yang ditegakkan: authorize before scanning, anonymous scans private, full details owner-only. |
| FR-022-02 | Menampilkan data policy: apa yang disimpan, apa yang publik (preview sanitized), apa yang owner-only. |
| FR-022-03 | Menjelaskan perlindungan secrets: API key terenkripsi, tidak pernah ditampilkan kembali. |
| FR-022-04 | Halaman bersifat read-only (tidak mengubah konfigurasi). |
| FR-022-05 | Keterangan sinkron dengan perilaku aktual (FR-002, FR-004, FR-024). |

## Acceptance Criteria

- [ ] Halaman tampil lengkap dengan ketiga sub-bagian (checks, data policy, secrets).
- [ ] Konten konsisten dengan kebijakan akses yang benar-benar diterapkan backend.

## Technical Reference

- **Code:** `components/settings/security-tab.tsx` (`CHECKS`, `DATA_POLICY`)
- **UI:** `app/dashboard/settings/security/page.tsx`

## Edge Cases & Errors

- Tidak ada API khusus; halaman statis. Error hanya bila render gagal.

## Out of Scope

- Manajemen sesi aktif / revoke device.
- Riwayat login.
- Perubahan password (belum ada endpoint ganti password di UI).
