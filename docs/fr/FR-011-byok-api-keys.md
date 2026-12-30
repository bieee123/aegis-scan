# FR-011 — BYOK API Keys

| Field | Value |
|---|---|
| **ID** | FR-011 |
| **Status** | Implemented |
| **Area** | Full-stack |
| **References** | `backend/app/services/byok.py`, `backend/app/models/user_api_key.py`, `backend/app/models/scan_api_key.py` |

## Summary

Bring-Your-Own-Key: users can store their own AI provider API keys (encrypted at rest), use them for scans, or supply a key per scan. Keys are never shown again after saving and are discarded after a scan that used them.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya membawa API key AI sendiri agar bisa memakai model BYOK tanpa biaya AI platform.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-011-01 | User dapat menyimpan API key per provider via `PUT /api/v1/ai/my-keys` (provider + api_key). |
| FR-011-02 | API key dienkripsi saat disimpan (Fernet, kunci dari settings) dan tidak pernah dikembalikan utuh oleh API. |
| FR-011-03 | `GET /api/v1/ai/my-keys` hanya mengembalikan daftar provider yang tersimpan (metadata), bukan key. |
| FR-011-04 | `DELETE /api/v1/ai/my-keys/{provider}` menghapus key provider. |
| FR-011-05 | User dapat mengirim `api_key` per scan (landing/chat/panel BYOK) — key dipakai sekali dan dihapus setelah scan (`discard_api_key`). |
| FR-011-06 | Audit key per scan disimpan di `scan_api_keys` (sumber key: user/saved/ephemeral). |
| FR-011-07 | Scan yang memakai key user tidak memotong free-tier quota. |
| FR-011-08 | Field API key default kosong (hanya placeholder `sk-…`), `type="password"`, dilindungi dari autofill browser/password manager. |

## Acceptance Criteria

- [ ] Key tersimpan lalu muncul sebagai "Your key" di daftar provider.
- [ ] Key tidak pernah tampil kembali setelah disimpan (hanya status saved).
- [ ] Scan BYOK memakai key user dan tidak kena free quota.
- [ ] Menghapus key menghilangkan status saved provider tersebut.
- [ ] Field input kosong saat halaman dibuka, placeholder `sk-…` tampil, mengetik langsung berfungsi.

## Technical Reference

- **API:** `GET/PUT /api/v1/ai/my-keys`, `DELETE /api/v1/ai/my-keys/{provider}`, `api_key` pada body `POST /scans` dan `POST /scans/anonymous`
- **Code:** `services/byok.py` (`encrypt_api_key`, `decrypt_api_key`, `store_api_key`, `retrieve_api_key`, `discard_api_key`, `save_user_api_key`, `get_user_api_key`, `list_user_api_key_providers`, `delete_user_api_key`), `models/user_api_key.py`, `models/scan_api_key.py`, `alembic/versions/0009_byok_audit_scan_keys.py`, `0010_user_api_keys.py`, `backend/tests/test_byok.py`
- **UI:** card "Your API keys" di `frontend/src/components/settings/ai-tab.tsx`, panel BYOK di `frontend/src/components/ai-model-select.tsx` (`AiModelByokPanel`)

## Edge Cases & Errors

- Key kosong saat simpan → tombol Save disabled / error validasi.
- Key invalid saat dipakai scan → provider AI gagal, pipeline fallback (FR-010).
- Provider tidak dikenal → ditolak validasi.

## Out of Scope

- Sharing key antar anggota organisasi (roadmap org multi-tenant v2.0.0).
- Rotasi/expiry otomatis key user.
