# FR-003 — Scan Profiles

| Field | Value |
|---|---|
| **ID** | FR-003 |
| **Status** | Implemented (Quick + Standard); Deep = future |
| **Area** | Full-stack |
| **References** | PRD §7 FR-003 · `backend/app/scanners/registry.py` |

## Summary

Users choose how deep a scan runs. **Quick** covers the core deterministic scanner set; **Standard** adds extended tooling (Nuclei). **Deep** is a future profile (expanded enumeration, crawling, JS endpoint discovery).

## Actors & User Story

- **Actor:** anonymous visitor, authenticated user
- **Story:** Sebagai user, saya memilih profile scan sesuai kebutuhan (cepat vs menyeluruh).

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-003-01 | **Quick:** scanner `http`, `dns`, `tls`, `headers`, `cookies`, `cors`, `technology`. |
| FR-003-02 | **Standard:** Quick + Nuclei (templates safe/appropriate) + extended HTTP analysis. |
| FR-003-03 | **Deep (future):** Standard + expanded enumeration + crawling + JS endpoint discovery. |
| FR-003-04 | Semua profile wajib menghormati otorisasi, scope, rate limit, dan safety controls. |
| FR-003-05 | Profile dipilih saat membuat scan (landing/chat/dashboard) dan disimpan di record scan. |
| FR-003-06 | Profile memengaruhi susunan scanner lewat `PROFILE_SCANNERS` di registry. |

## Acceptance Criteria

- [ ] Scan Quick hanya menjalankan 7 scanner inti.
- [ ] Scan Standard menjalankan Quick + Nuclei.
- [ ] Profile tersimpan di `ScanOut` dan tampil di scan detail/meta.
- [ ] Scanner yang gagal diisolasi; scan tetap selesai dengan partial results (lihat FR-006).

## Technical Reference

- **API:** field `profile` pada `POST /api/v1/scans` dan `POST /api/v1/scans/anonymous`
- **Code:** `models/scan.py::ScanProfile`, `scanners/registry.py::PROFILE_SCANNERS`, `scanners_for_profile()`
- **UI:** dropdown profile (Quick/Standard) di `landing-scan-form.tsx` dan `scan-chat.tsx`

## Edge Cases & Errors

- Profile tidak dikenal → validasi request menolak.
- Nuclei tidak tersedia di environment → scanner gagal terisolasi, scan menjadi `COMPLETED_WITH_WARNINGS`.

## Out of Scope

- Profile `DEEP` (belum diimplementasikan).
