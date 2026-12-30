# FR-020 — User Preferences (Theme & Language)

| Field | Value |
|---|---|
| **ID** | FR-020 |
| **Status** | Implemented |
| **Area** | Frontend + Backend |
| **References** | `frontend/src/components/settings/settings-tab.tsx`, `frontend/src/lib/i18n/`, `frontend/src/lib/theme.tsx` |

## Summary

Settings page lets users pick the appearance theme (light/dark/system) and interface language (English/Indonesia/中文). Preferences are persisted to the user profile via API and cached client-side.

## Actors & User Story

- **Actor:** authenticated user
- **Story:** Sebagai user, saya bisa mengatur tampilan terang/gelap dan bahasa antarmuka sesuai preferensi saya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-020-01 | Pilihan theme: `light`, `dark`, `system` (ikuti OS). |
| FR-020-02 | Pilihan locale: `en`, `id`, `zh`. |
| FR-020-03 | Perubahan theme/locale langsung diterapkan di UI (tanpa reload). |
| FR-020-04 | Preferensi disimpan via `PATCH /api/v1/auth/me` (`theme`, `locale`). |
| FR-020-05 | Preferensi tersimpan di profil dan dipakai lagi saat login berikutnya. |
| FR-020-06 | Semua teks UI memakai hook `useI18n().t(...)`; perubahan locale mengganti bahasa seluruh halaman. |
| FR-020-07 | Halaman `/dashboard/settings` menampilkan pilihan theme dan language dalam kartu terpisah. |

## Acceptance Criteria

- [ ] Pilih dark → UI langsung gelap dan tetap gelap setelah reload.
- [ ] Pilih Indonesia → label UI berubah ke Bahasa Indonesia.
- [ ] Preferensi tersimpan di backend dan dikembalikan oleh `GET /me`.

## Technical Reference

- **API:** `PATCH /api/v1/auth/me` (field `theme`, `locale`), `GET /api/v1/auth/me`
- **Code:** `components/settings/settings-tab.tsx`, `lib/theme.tsx` (`useTheme`), `lib/i18n/index.tsx` (`useI18n`, `LocaleCode`), `lib/i18n/{en,id,zh}.ts`, `lib/types.ts` (`ThemeMode`, `LocaleCode`)
- **UI:** `app/dashboard/settings/page.tsx` → `SettingsTab`

## Edge Cases & Errors

- Gagal simpan ke server → preferensi lokal tetap berlaku, error ditangani tanpa crash.
- `system` theme berubah mengikuti event perubahan tema OS.

## Out of Scope

- Locale lain di luar en/id/zh.
- Sinkronisasi preferensi lintas perangkat (selain via profil API).
