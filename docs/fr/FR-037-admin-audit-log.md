# FR-037 — Admin Audit Log

| Field | Value |
|---|---|
| **ID** | FR-037 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | `docs/add_admin_dashboard.md` §2.9, §3 |

## Summary

Every admin action is recorded in an immutable audit log: who did what to which target and when. This is mandatory as soon as admin pages exist — for accountability and investigation.

## Actors & User Story

- **Actor:** `SUPER_ADMIN`
- **Story:** Sebagai operator/auditor, saya bisa melihat jejak semua aksi admin — siapa suspend user mana, siapa cancel scan mana, kapan.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-037-01 | Tabel `admin_audit_logs`: `id`, `admin_user_id`, `action`, `target_type`, `target_id`, `metadata`, `created_at`. |
| FR-037-02 | Semua aksi admin (mutasi dan akses detail sensitif) tercatat otomatis. |
| FR-037-03 | Halaman `/admin/audit-log` menampilkan log dengan filter admin/aksi/target/tanggal. |
| FR-037-04 | Log immutable — tidak bisa diedit/dihapus lewat UI/admin. |
| FR-037-05 | Metadata menyimpan konteks secukupnya (sebelum/sesudah), tanpa menyimpan secrets. |
| FR-037-06 | Hanya SUPER_ADMIN yang bisa melihat audit log. |

## Acceptance Criteria

- [ ] Suspend user / cancel scan / ubah role menghasilkan entri log lengkap.
- [ ] Filter audit log bekerja berdasarkan admin, aksi, tanggal.
- [ ] Log tidak bisa dimodifikasi dari aplikasi.

## Technical Reference

- **DB:** tabel baru `admin_audit_logs` (+ migration Alembic)
- **API (baru):** `GET /api/v1/admin/audit-logs`
- **UI:** `app/admin/audit-log/page.tsx`
- **Helper:** fungsi pencatat audit dipanggil dari semua endpoint admin mutasi

## Edge Cases & Errors

- Aksi gagal di tengah jalan → dicatat sebagai gagal atau tidak dicatat sesuai semantik yang ditetapkan (dokumentasikan).
- Volume log besar → pagination + retensi.

## Out of Scope

- Export log ke SIEM eksternal.
- Tanda tangan kriptografis tamper-evident (bisa menyusul).
