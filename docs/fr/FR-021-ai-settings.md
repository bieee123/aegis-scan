# FR-021 — AI Settings

| Field | Value |
|---|---|
| **ID** | FR-021 |
| **Status** | Implemented |
| **Area** | Frontend + Backend |
| **References** | `frontend/src/app/dashboard/settings/ai/page.tsx`, `frontend/src/components/settings/ai-tab.tsx` |

## Summary

The AI settings page gives users visibility and control over the AI layer: platform AI configuration status, per-provider status/usage, daily usage chart, self-managed BYOK API keys, and recent AI-powered scans.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa memeriksa provider AI yang tersedia, pemakaiannya, mengelola API key sendiri, dan melihat scan yang memakai AI.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-021-01 | **Configuration** card: enabled, provider order (badge), max retries, timeout (s), max tokens, prompt versions. |
| FR-021-02 | **Provider status** card: status tiap provider (free/BYOK/usage, health, ketersediaan). |
| FR-021-03 | **Usage chart**: request/failure per hari per provider (bar chart). |
| FR-021-04 | **Your API keys** card: pilih provider, input API key (type password, placeholder `sk-…`, default kosong), tombol Save key; daftar key tersimpan dengan badge "Your key" + tombol hapus. |
| FR-021-05 | Form API key default kosong; provider select default kosong (placeholder "Select provider"); user harus memilih provider + mengetik key sebelum Save aktif. |
| FR-021-06 | Input API key dilindungi dari autofill browser/password manager (`autoComplete="new-password"`, `data-1p-ignore`, `data-lpignore="true"`). |
| FR-021-07 | **Recent AI scans**: daftar scan dengan `ai_mode` (link ke scan detail, skor). |
| FR-021-08 | Error simpan/hapus key ditampilkan (`keyError` / `apiError`). |
| FR-021-09 | Data dari `ai/status`, `ai/models`, `ai/my-keys`, `ai/usage`, `scans`. |

## Acceptance Criteria

- [ ] Keempat kartu tampil dengan data yang benar.
- [ ] Save key sukses → key muncul di daftar saved, input kembali kosong.
- [ ] Hapus key → provider hilang dari daftar saved.
- [ ] Field API key benar-benar kosong saat halaman dimuat, hanya placeholder `sk-…`.
- [ ] Chart usage menampilkan requests/failures per hari.

## Technical Reference

- **API:** `GET /api/v1/ai/status`, `GET /api/v1/ai/models`, `GET/PUT/DELETE /api/v1/ai/my-keys`, `GET /api/v1/ai/usage`, `GET /api/v1/scans`
- **Code:** `components/settings/ai-tab.tsx` (`ConfigRow`, `providerLabel`, `providerHealth`, `providerRows`, `aggregateByProvider`, `buildProviderRows`, `usageByDay`), `lib/api.ts` (`aiModelCatalog`, `listMyKeys`, `saveMyKey`, `deleteMyKey`)
- **UI:** `app/dashboard/settings/ai/page.tsx`

## Edge Cases & Errors

- Katalog BYOK kosong → form menampilkan state kosong, tidak crash.
- User belum punya key → pesan "No keys saved yet..." tampil.
- Simpan key tanpa provider/key → tombol disabled; submit handler juga guard.

## Out of Scope

- Key sharing antar user/org (roadmap v2.0.0).
- Konfigurasi platform AI editable dari UI (hanya read-only config status).
