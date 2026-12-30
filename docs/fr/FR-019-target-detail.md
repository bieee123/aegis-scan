# FR-019 — Target Detail

| Field | Value |
|---|---|
| **ID** | FR-019 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | PRD §43–44 · `frontend/src/app/dashboard/targets/[id]/page.tsx`, `frontend/src/components/dashboard/target-detail.tsx` |

## Summary

Target detail page shows a target's hostname and its scan history, so users can follow results for a single website over time.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa melihat detail satu target dan semua scan yang pernah dilakukan terhadapnya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-019-01 | Halaman `/dashboard/targets/[id]` memuat data target (`GET /api/v1/targets/{id}`). |
| FR-019-02 | Judul menampilkan hostname target; fallback "Target" bila hostname tidak tersedia. |
| FR-019-03 | Menampilkan daftar scan history untuk target tersebut (profile, skor, waktu relatif, status). |
| FR-019-04 | Klik item scan membuka `/dashboard/scans/{id}`. |
| FR-019-05 | Loading menampilkan skeleton; target tanpa scan menampilkan state kosong. |
| FR-019-06 | Data ter-scoping ke pemilik (FR-024). |

## Acceptance Criteria

- [ ] Target detail tampil dengan hostname dan scan history.
- [ ] Klik scan membuka scan detail.
- [ ] Target tanpa scan tidak error.

## Technical Reference

- **API:** `GET /api/v1/targets/{target_id}`, daftar scan user
- **Code:** `components/dashboard/target-detail.tsx`, `app/dashboard/targets/[id]/page.tsx`
- **UI:** route `/dashboard/targets/[id]`

## Edge Cases & Errors

- Target tidak ada / bukan milik user → state kosong/error wajar.
- Scan dengan `security_score` null → skor tidak ditampilkan.

## Out of Scope

- Scheduled monitoring per target (roadmap v1.2.0).
- Edit/delete target dari UI.
