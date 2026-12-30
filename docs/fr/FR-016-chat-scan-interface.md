# FR-016 — Chat-Style Scan Interface

| Field | Value |
|---|---|
| **ID** | FR-016 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | PRD §42 · `frontend/src/components/chat/scan-chat.tsx`, `frontend/src/app/chat/page.tsx` |

## Summary

The chat page is a conversational scan flow: an empty state with the URL composer, then a message stream showing the submitted URL, assistant status updates, live progress, and result cards (teaser for guests, full summary for owners). Scans can be resumed from `?scan=<id>`.

## Actors & User Story

- **Actor:** anonymous visitor, authenticated user
- **Story:** Sebagai user, saya bisa memulai scan dari chat, melihat progresnya sebagai percakapan, dan membuka kembali hasil scan lewat link.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-016-01 | Empty state menampilkan composer URL (input, profile, AI selector, tombol Scan) dengan layout terpusat. |
| FR-016-02 | Submit membuat scan (anonim atau auth sesuai status login) lalu navigasi ke `/chat?scan={id}`. |
| FR-016-03 | Setelah scan dibuat, chat menampilkan bubble user (URL), pesan asisten ("Scan started — scanning …"), progress bar + persen, lalu kartu hasil. |
| FR-016-04 | Hasil scan untuk guest dirender `TeaserCard`; untuk owner scan dirender `AuthedResult`. |
| FR-016-05 | Error scan ditampilkan sebagai bubble error. |
| FR-016-06 | Resume `?scan={id}` memuat ulang scan, findings, dan pesan riwayat (`/chat/messages`); scan yang gagal dimuat menampilkan pesan error. |
| FR-016-07 | Composer inline (saat sudah ada pesan) memakai container menyatu: input URL borderless di atas, baris kontrol bawah (profile + AI selector kiri, tombol Scan kanan), tanpa garis pemisah solid dari area chat (fade tipis di atas composer). |
| FR-016-08 | Checkbox otorisasi tampil untuk guest sebelum scan. |
| FR-016-09 | Riwayat chat dipersist via `/api/v1/chat/messages` dan dibatasi untuk pemilik sesi/akun. |

## Acceptance Criteria

- [ ] Scan baru dari chat menampilkan progress sampai kartu hasil selesai.
- [ ] Reload `/chat?scan={id}` memulihkan percakapan dan hasil.
- [ ] Guest melihat teaser; owner melihat ringkasan lengkap.
- [ ] Composer menyatu mulus tanpa garis divider solid.

## Technical Reference

- **API:** `POST /api/v1/scans`, `POST /api/v1/scans/anonymous`, `GET /api/v1/scans/{id}`, `GET /api/v1/scans/{id}/findings`, `GET/POST /api/v1/chat/messages`
- **Code:** `components/chat/scan-chat.tsx` (`ScanChat`, `Composer`, `AuthedResult`), `components/landing/teaser-card.tsx`, `models/chat.py`, `schemas/chat.py`
- **UI:** `app/chat/page.tsx`, `app/chat/layout.tsx`

## Edge Cases & Errors

- Session anonim sudah claim → scan tetap bisa diakses sebagai pemilik.
- Scan id tidak ditemukan → pesan error di chat.
- Scan masih berjalan saat resume → polling lanjut sampai selesai.

## Out of Scope

- Percakapan AI tanya-jawab tentang hasil scan (roadmap v1.3.0 "Copilot").
