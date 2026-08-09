# AegisScan — Super Admin Dashboard

**Terkait rilis:** v1.2.0 ("Continuous Security")
**Status:** Proposed — menunggu approval sebelum digabung ke `updatev1.2.0.md`
**Sifat:** Panel operasional terpisah untuk memantau seluruh platform (lintas user/project/scan), bukan bagian dari dashboard user biasa.

---

## 0. Apakah Mungkin?

Ya, sangat mungkin dan cukup umum. Super Admin Dashboard pada dasarnya adalah panel terpisah dengan role tambahan (`SUPER_ADMIN`) yang punya visibilitas lintas-tenant (lintas semua user/project/scan), sementara dashboard biasa tetap scoped ke project milik user. Ini **tidak mengubah arsitektur inti** — cukup tambahan role-based access layer di atas data yang sudah ada.

---

## 1. Role & Akses

Tambahkan role baru di tabel `users` (sudah ada `USER`/`ADMIN` sejak PRD v1.0.0 section 34 — kita perluas):

```
Roles:
USER          → user biasa, akses project miliknya (+ project_members dari v1.2.0)
SUPER_ADMIN   → akses penuh lintas semua project/user/scan di platform
```

`SUPER_ADMIN` harus:

- Route terpisah: `/admin/*` (bukan bagian dari `/dashboard/*` biasa)
- Auth guard tambahan (bukan cuma cek login, tapi cek role eksplisit tiap request)
- Idealnya dilindungi 2FA (karena akses ke seluruh data platform, termasuk data milik user lain)
- Semua aksi admin **wajib di-log** (audit trail) — siapa lihat/ubah apa, kapan

---

## 2. Halaman/Dashboard yang Dibutuhkan

### 2.1 Admin Overview (`/admin`)

Ringkasan kesehatan platform secara keseluruhan:

- Total user, total project, total target, total scan (all-time & growth mingguan)
- Scan yang sedang berjalan saat ini (real-time)
- Distribusi status scan: `COMPLETED` / `FAILED` / `COMPLETED_WITH_WARNINGS`
- AI mode distribution: berapa % scan pakai `AI ENHANCED` vs `RULE-BASED` (indikator kesehatan AI provider)
- Grafik trafik scan per hari/minggu

### 2.2 User Management (`/admin/users`)

- List semua user: email, role, tanggal daftar, jumlah project, status akun (aktif/suspended)
- Detail user → lihat project & scan miliknya
- Aksi: suspend/reactivate akun, ubah role, force logout (revoke session), reset password (trigger email, bukan lihat password)
- **Tidak** menampilkan password/secret apapun — sesuai prinsip secrets protection di PRD section 55

### 2.3 Project & Target Management (`/admin/projects`)

- List semua project lintas user, dengan owner-nya
- Detail project → target, member, riwayat scan
- Berguna untuk investigasi kalau ada laporan abuse (misalnya target yang tidak authorized)

### 2.4 Scan Monitoring (`/admin/scans`)

- List semua scan lintas platform, filter by status/tanggal/user
- Live view scan yang sedang jalan (progress real-time) — untuk debugging kalau ada scan stuck
- Detail scan → scanner status per tool (HTTP✓ TLS✓ Nuclei⚠ dst, sesuai partial results section 59), log error
- Aksi: cancel scan yang stuck/nyangkut

### 2.5 AI Provider Health (`/admin/ai-providers`)

Ini yang paling penting secara operasional — reuse tabel `ai_provider_usage` yang **sudah ada** sejak PRD v1.0.0 section 40:

- Status tiap provider (Cloud A/B/C/Ollama): request count, success rate, rate-limit hits, token usage
- Grafik fallback rate — seberapa sering sistem jatuh ke provider berikutnya atau ke Rule Engine
- Alert kalau satu provider terus-menerus gagal (kandidat untuk dimatikan/diganti config)
- Ini yang bikin prinsip *"AI mati ≠ aplikasi mati"* dari PRD terlihat nyata secara data, bukan cuma klaim

### 2.6 Notification & Schedule Monitoring (`/admin/schedules`)

*(khusus karena berkaitan dengan fitur scheduled scan v1.2.0)*

- List semua scheduled scan lintas platform, next run time
- Notification delivery log — email/webhook mana yang gagal terkirim (untuk debug, bukan baca isi notif orang)

### 2.7 Abuse & Rate Limit Monitoring (`/admin/security`)

- User/IP/anonymous session yang kena rate limit paling sering (kandidat abuse)
- Target yang paling sering di-scan tanpa hasil (indikasi scanning tidak authorized ke domain orang lain)
- SSRF attempt log (dari proteksi section 51) — siapa yang coba scan `localhost`/internal IP

### 2.8 System / Infra Health (`/admin/system`)

- Queue length (scan yang antre)
- Worker status
- Database size, storage report PDF
- Uptime metrics dasar (reuse observability section 57)

### 2.9 Audit Log (`/admin/audit-log`)

- Semua aksi admin tercatat: siapa suspend user mana, siapa cancel scan mana, kapan
- Ini wajib ada begitu ada halaman admin — bukan opsional, demi akuntabilitas

---

## 3. Perubahan Teknis yang Dibutuhkan

- Tabel baru: `admin_audit_logs` (`id`, `admin_user_id`, `action`, `target_type`, `target_id`, `metadata`, `created_at`)
- Kolom baru di `users`: `status` (`active`/`suspended`)
- Middleware/guard baru: `require_role(SUPER_ADMIN)` di backend, terpisah dari guard `/dashboard` biasa
- Sebagian besar data **sudah tersedia** dari tabel v1.0.0/v1.2.0 (`scans`, `findings`, `ai_provider_usage`, `scan_schedules`, `notification_channels`) — admin dashboard ini lebih ke *query & visualisasi baru* di atas data existing, bukan sistem data baru dari nol. Yang benar-benar baru cuma `admin_audit_logs` dan kontrol suspend/role.

---

## 4. Pertimbangan Privasi

Karena ini akses lintas-user, perlu batasan jelas:

- Admin bisa lihat **metadata** scan (status, jumlah finding, severity distribution) tanpa perlu membuka **isi finding sensitif** kecuali memang untuk investigasi (dan itu pun harus tercatat di audit log)
- Jangan tampilkan password, API key user, atau isi percakapan Copilot (jika sudah ada v1.3.0) di admin panel — cukup metadata (jumlah, waktu, provider) untuk troubleshooting

---

## 5. Ringkasan Nilai

Feasible dan value-nya besar untuk operasional platform — terutama:

- **2.5 AI Provider Health** — membuktikan prinsip *"AI mati ≠ aplikasi mati"* secara data nyata, bukan klaim
- **2.7 Abuse & Rate Limit Monitoring** — blind spot paling umum kalau tidak ada admin panel

---

## 6. Status Approval

- [ ] Disetujui untuk digabung ke `updatev1.2.0.md`
- [ ] Ada revisi sebelum digabung (catat di sini jika ada)
