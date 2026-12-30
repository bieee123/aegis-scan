# FR-001 — Target Management

| Field | Value |
|---|---|
| **ID** | FR-001 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | PRD §7 FR-001, §51 · `backend/app/services/target_validation.py` |

## Summary

Users can register a target website (e.g. `https://example.com`). The system validates protocol, hostname, URL syntax and malformed input, then normalizes the target into a canonical representation before any scan is allowed.

## Actors & User Story

- **Actor:** anonymous visitor, authenticated user
- **Story:** Sebagai user, saya bisa memasukkan URL website dan sistem memvalidasi serta menormalkannya agar scan berjalan pada target yang benar.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-001-01 | Hanya protokol `http` dan `https` yang diterima; skema lain ditolak. |
| FR-001-02 | Hostname divalidasi: tidak kosong, panjang wajar, karakter valid, label tidak kosong. |
| FR-001-03 | URL dinormalkan ke bentuk kanonik (skema, host lowercase, path) sebelum disimpan. |
| FR-001-04 | Input malformed menghasilkan pesan error yang jelas (tidak crash). |
| FR-001-05 | Target yang resolve ke alamat privat/reserved/loopback ditolak (lihat FR-027). |
| FR-001-06 | Target disimpan dengan status otorisasi `false` sampai dikonfirmasi (FR-002). |

## Acceptance Criteria

- [ ] `https://example.com` diterima dan tersimpan dalam bentuk kanonik.
- [ ] `ftp://example.com`, `javascript:...`, string acak ditolak dengan pesan jelas.
- [ ] Hostname tidak valid (label kosong, karakter ilegal, terlalu panjang) ditolak.
- [ ] Target tidak bisa di-scan sebelum otorisasi dikonfirmasi.

## Technical Reference

- **API:** `POST /api/v1/targets` → `TargetOut`; `GET /api/v1/targets/{target_id}`
- **Code:** `services/target_validation.py` (`TargetValidationError`, `_normalize_hostname`), `models/target.py`, `schemas/target.py`
- **UI:** input URL di landing/chat composer (`landing-scan-form.tsx`, `scan-chat.tsx`)

## Edge Cases & Errors

- Hostname kosong / terlalu panjang / karakter invalid → `TargetValidationError`.
- URL dengan kredensial atau port non-standar ditangani sesuai normalisasi.

## Out of Scope

- Wildcard domain / subdomain enumeration (masuk roadmap scanner expansion).
