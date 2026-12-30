# FR-035 — Admin Abuse & Rate Limit Monitoring

| Field | Value |
|---|---|
| **ID** | FR-035 |
| **Status** | Placeholder (v1.2.0 dependency) |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.7 · PRD §51, §53 |

## Summary

`/admin/security` surfaces abuse signals: users/IPs/anonymous sessions most often hitting rate limits, targets most frequently scanned without results (indication of unauthorized scanning), and SSRF attempt logs from the SSRF guard.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator, saya bisa mendeteksi penyalahgunaan platform (rate-limit abuse, scan ke domain orang lain, percobaan SSRF) dari satu halaman.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-035-01 | List user/IP/anonymous session yang paling sering terkena rate limit. |
| FR-035-02 | List target yang paling sering di-scan tanpa hasil (kandidat scanning tidak authorized). |
| FR-035-03 | Log percobaan SSRF (dari guard FR-027): siapa, target/alamat apa, kapan. |
| FR-035-04 | Filter rentang waktu dan urutan (top N). |
| FR-035-05 | Semua akses SUPER_ADMIN; data ditampilkan metadata saja. |
| FR-035-06 | Bergantung pada pencatatan event rate-limit dan SSRF yang perlu ditambahkan ke penyimpanan (selain limiter in-memory saat ini). |

## Acceptance Criteria

- [ ] Pelaku rate-limit teratas terlihat.
- [ ] Target mencurigakan (scan berulang tanpa hasil) terdeteksi.
- [ ] Percobaan SSRF tercatat dan bisa ditelusuri.

## Technical Reference

- **API (baru):** `GET /api/v1/admin/security/abuse` (agregat rate-limit, target mencurigakan, SSRF logs)
- **DB:** log event rate-limit/SSRF (baru), `scans`, `targets`, `users`
- **UI:** `app/admin/security/page.tsx`

## Edge Cases & Errors

- Belum ada event tercatat → state kosong.
- Volume log tinggi → butuh pagination/limit + retensi.

## Out of Scope

- Auto-ban otomatis berdasarkan sinyal (bisa menyusul).
- Analisis forensik isi payload request.
