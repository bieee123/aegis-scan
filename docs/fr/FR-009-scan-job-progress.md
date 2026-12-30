# FR-009 — Scan Job & Progress

| Field | Value |
|---|---|
| **ID** | FR-009 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | PRD §31–32 · `backend/app/services/scan_job.py`, `backend/app/workers/scan_worker.py` |

## Summary

Scans run asynchronously as jobs tracked in the database. A worker processes queued scans through stages while the API exposes progress, stage status, and messages so the UI can display a live progress bar and timeline.

## Actors & User Story

- **Actor:** system worker, user
- **Story:** Sebagai user, saya melihat progres scan secara real-time (tahap, persentase, pesan) sampai selesai atau gagal.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-009-01 | Scan dibuat dengan status awal `QUEUED` lalu diproses worker async. |
| FR-009-02 | Status scan mengikuti lifecycle: `QUEUED` → `INITIALIZING` → `RECON` → `SCANNING` → `ANALYZING` → `GENERATING_REPORT` → `COMPLETED` / `COMPLETED_WITH_WARNINGS` / `FAILED` / `CANCELLED`. |
| FR-009-03 | Job menyimpan daftar stage (`stage`, `status`, pesan), `progress` 0–100, dan `message` terakhir. |
| FR-009-04 | `GET /api/v1/scans/{id}/job` mengembalikan `ScanJobOut`. |
| FR-009-05 | Frontend polling job untuk menampilkan progress bar, persentase, dan pesan. |
| FR-009-06 | Tab Timeline di scan detail menampilkan seluruh stage beserta statusnya. |
| FR-009-07 | Scan yang gagal dicatat dengan pesan error yang dapat ditelusuri. |

## Acceptance Criteria

- [ ] Scan baru muncul sebagai QUEUED lalu berubah status sampai selesai tanpa reload manual.
- [ ] Progress bar di chat/dashboard bergerak sesuai `progress`.
- [ ] Timeline menampilkan semua stage dengan status done/running/pending.
- [ ] Scan gagal berstatus FAILED dan tidak membuat worker stuck.

## Technical Reference

- **API:** `GET /api/v1/scans/{scan_id}/job` → `ScanJobOut`
- **Code:** `models/scan_job.py`, `services/scan_job.py`, `workers/scan_worker.py`, `services/scan_runner.py`
- **UI:** `scan-chat.tsx` (Progress + "% complete"), `scan-detail.tsx` tab Timeline, `lib/format.ts` (`PROGRESS_BY_STAGE`, `STAGE_LABELS`)

## Edge Cases & Errors

- Job belum ada untuk scan → endpoint mengembalikan state yang wajar (bukan crash).
- Worker mati di tengah scan → scan dapat ditandai gagal/stuck; monitoring admin (FR-032) menangani kasus ini.

## Out of Scope

- Cancel scan oleh user biasa (direncanakan lewat admin monitoring FR-032).
- Real-time push/WebSocket (saat ini polling).
