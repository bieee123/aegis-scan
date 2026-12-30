# FR-027 — SSRF Protection

| Field | Value |
|---|---|
| **ID** | FR-027 |
| **Status** | Implemented |
| **Area** | Backend |
| **References** | PRD §51 · `backend/app/services/target_validation.py` |

## Summary

Server-Side Request Forgery guard: every user-supplied target hostname is resolved and all resolved addresses are validated against private, reserved, loopback, link-local, multicast, and blocked CIDRs before any request is made.

## Actors & User Story

- **Actor:** system (validation layer)
- **Story:** Sebagai platform, saya mencegah user memakai scanner untuk mengakses jaringan internal, metadata cloud, atau alamat yang tidak boleh di-scan.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-027-01 | Hostname target di-resolve ke alamat IP sebelum scan diizinkan. |
| FR-027-02 | Setiap alamat hasil resolve diperiksa terhadap range private/reserved/loopback/link-local/multicast. |
| FR-027-03 | Alamat di `blocked CIDR` tambahan (konfigurasi) ditolak. |
| FR-027-04 | Target yang lolos salah satu cek ditolak dengan `SSRFBlockedError`. |
| FR-027-05 | IPv4 dan IPv6 sama-sama diperiksa. |
| FR-027-06 | Guard dijalankan saat validasi target/scan — sebelum scanner membuat koneksi apa pun. |
| FR-027-07 | Guard berlaku untuk semua jalur pembuatan scan (auth dan anonim). |

## Acceptance Criteria

- [ ] `http://127.0.0.1`, `http://localhost`, `http://169.254.169.254`, `http://10.0.0.1` ditolak.
- [ ] Domain publik normal diterima.
- [ ] Domain publik yang resolve ke IP privat ditolak.
- [ ] Pesan error jelas (bukan stack trace).

## Technical Reference

- **Code:** `services/target_validation.py` (`SSRFBlockedError`, `_ip_is_blocked`, `_hostname_is_ip`), `scanners/http_client.py` (client yang mematuhi guard), `services/scan_runner.py`
- **API:** validasi terjadi saat `POST /api/v1/scans` / `POST /api/v1/scans/anonymous`
- **UI:** pesan error validasi ditampilkan ke user (landing/chat/form)

## Edge Cases & Errors

- DNS gagal di-resolve → target ditolak / error validasi.
- DNS rebinding: pemeriksaan dilakukan pada alamat hasil resolve saat scan; (shortcut: belum ada pinning per-request address).
- Hostname berupa literal IP langsung → dicek langsung terhadap range terlarang.

## Out of Scope

- Log percobaan SSRF ke monitoring admin — FR-035 (proposed) memanfaatkan pencatatan ini.
