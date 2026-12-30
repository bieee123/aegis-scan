# FR-012 — AI Model Selection & Free Quota

| Field | Value |
|---|---|
| **ID** | FR-012 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | `backend/app/ai/catalog.py`, `frontend/src/components/ai-model-select.tsx` |

## Summary

Users choose how AI analyzes their scan: **Auto** (platform default), a **free-tier provider/model**, or **BYOK** (their saved key + model). A daily free quota caps platform-funded analyses and is surfaced in the UI.

## Actors & User Story

- **Actor:** anonymous visitor, authenticated user
- **Story:** Sebagai user, saya memilih provider/model AI yang dipakai untuk scan saya dan tahu sisa kuota gratis hari ini.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-012-01 | `GET /api/v1/ai/models` mengembalikan katalog: model free-tier, provider BYOK + daftar modelnya, `free_quota {used, limit}`, dan `my_keys`. |
| FR-012-02 | Pilihan AI: `auto`, `free:<provider>`, atau `byok:<provider>` (dengan `byokModel` + `apiKey` opsional). |
| FR-012-03 | Payload scan mengirim `provider`, `model`, `api_key` yang sesuai pilihan (`aiSelectionPayload`). |
| FR-012-04 | Validasi pilihan (`aiSelectionError`): BYOK tanpa key/belum pilih model ditolak dengan pesan jelas. |
| FR-012-05 | Kuota gratis harian per owner (user/anon session) default 3 (`AI_FREE_DAILY_QUOTA`); 0 menonaktifkan cap. |
| FR-012-06 | Kuota hanya berlaku untuk scan yang memakai key platform — scan BYOK tidak pernah kena cap. |
| FR-012-07 | Landing page menampilkan counter `used/limit free analyses used today` bila limit > 0. |
| FR-012-08 | Dropdown "auto" berupa pill kecil di baris kontrol; panel BYOK (model + key) muncul full-width hanya saat provider BYOK dipilih. |

## Acceptance Criteria

- [ ] Katalog tampil dengan provider free + BYOK yang tersedia.
- [ ] Scan dengan Auto mengurangi kuota; scan BYOK tidak.
- [ ] Pilih BYOK tanpa key → error sebelum scan dibuat.
- [ ] Counter kuota di landing akurat setelah scan.

## Technical Reference

- **API:** `GET /api/v1/ai/models` → `AiModelCatalogOut`; field `provider`/`model`/`api_key` di `POST /scans` & `POST /scans/anonymous`
- **Code:** `ai/catalog.py` (`BYOK_PROVIDERS`, `byok_model_options`, `ModelSelectionError`, `AiModelCatalogOut`), `services/byok.py::count_free_scans_today`, `core/config.py::ai_free_daily_quota`
- **UI:** `frontend/src/components/ai-model-select.tsx` (`AiModelSelector`, `AiModelByokPanel`, `AI_CHOICE_AUTO`, `aiSelectionError`, `aiSelectionPayload`), `landing-scan-form.tsx`, `scan-chat.tsx`

## Edge Cases & Errors

- Kuota habis → API menolak scan free-tier dengan pesan jelas; user bisa beralih ke BYOK.
- Provider/model tidak ada di katalog → ditolak.
- Katalog gagal dimuat → pilihan Auto tetap berfungsi (key BYOK hanya butuh input manual).

## Out of Scope

- Billing berbayar untuk kuota tambahan (roadmap billing v2.0.0).
- Pemilihan model untuk mode Auto per-user (auto selalu memakai urutan platform).
