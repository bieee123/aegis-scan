# FR-026 — Rate Limiting

| Field | Value |
|---|---|
| **ID** | FR-026 |
| **Status** | Implemented |
| **Area** | Backend |
| **References** | PRD §53 · `backend/app/services/rate_limit.py` |

## Summary

In-memory sliding-window rate limiting protects AI providers and scan execution from abuse. Limits are keyed by `(bucket, key)` and configured via settings, so tests and deployments can tune them without code changes.

## Actors & User Story

- **Actor:** system, operator
- **Story:** Sebagai platform, saya membatasi laju request AI dan scan paralel agar layanan tetap stabil dan biaya/abuse terkendali.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-026-01 | Limiter memakai sliding window per `(bucket, key)`. |
| FR-026-02 | Bucket mencakup batas request provider AI per window dan batas scan paralel. |
| FR-026-03 | Semua limit dibaca dari `Settings` saat pemanggilan (bisa diubah via env). |
| FR-026-04 | Pelanggaran limit melempar `RateLimitExceededError` dengan `retry_after_seconds`. |
| FR-026-05 | Limiter thread-safe; disengaja process-local untuk single-worker production. |
| FR-026-06 | AI provider requests dan concurrent scans tunduk pada limit masing-masing. |

## Acceptance Criteria

- [ ] Request melebihi limit bucket ditolak dengan error yang menyebut `retry_after`.
- [ ] Setelah window bergeser, request kembali diterima.
- [ ] Mengubah setting limit mengubah perilaku tanpa mengubah kode.
- [ ] Scan paralel melebihi batas ditangani wajar (tidak crash).

## Technical Reference

- **Code:** `services/rate_limit.py` (`SlidingWindowLimiter`, `RateLimitExceededError`), `core/config.py` (setting limit), pemakaian di `ai/manager.py` dan jalur pembuatan scan
- **API:** error dilempar dari endpoint terkait (ditampilkan sebagai pesan error API)

## Edge Cases & Errors

- Multi-worker deployment → limit per proses (bukan global); upgrade interface ke Redis/backing store bersama (dicatat di docstring sebagai jalur upgrade).
- Window reset memakai jam monotonic.

## Out of Scope

- Distributed rate limit (Redis) — butuh bila deploy multi-worker/instance.
- Dashboard abuse monitoring (FR-035, proposed).
