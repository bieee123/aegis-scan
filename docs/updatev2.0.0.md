# AegisScan — Update v2.0.0

**Codename:** "Platform"
**Status:** Draft
**Rilis Sebelumnya:** v1.3.0 ("Copilot") ← v1.2.0 ("Continuous Security") ← v1.0.0 ("Foundation")
**Sifat Update:** Transformasi dari aplikasi scan menjadi **platform keamanan berkelanjutan** — Risk Intelligence bertenaga data (CVE), organisasi multi-tenant, monetisasi berbasis paket, dan integrasi ekosistem CI/CD. Fondasi BYOK + free-tier yang sudah ada menjadi dasar skema paket berbayar.

> Catatan posisi rilis: dokumen ini **melanjutkan**, bukan menggantikan, roadmap v1.2.0 dan v1.3.0. Fitur yang sudah tercakup di sana (scheduled scan, diff/trend, notifikasi, API key programatik, Copilot percakapan) tidak diulang di sini.

---

## 1. Tema Utama Rilis

```
v1.0.0   Foundation            (scan engine + AI layer + report)
v1.2.0   Continuous Security   (scheduled + diff + notif + team per project)
v1.3.0   Copilot               (user ⇄ AI, percakapan per finding/scan)
v2.0.0   Platform              (CVE engine + org multi-tenant + billing + CI/CD)
```

Tiga pilar v2.0.0:

1. **Intelligence** — temuan bertenaga database (CVE/NVD), deterministik, tanpa biaya LLM.
2. **Organization** — dari personal tool menjadi workspace tim/agensi.
3. **Monetization & Ecosystem** — paket berbayar, white-label, gate pipeline CI/CD.

Prasyarat: v1.2.0 dan v1.3.0 sudah produksi (API key programatik dan endpoint scan publik stabil).

---

## 2. Daftar Fitur Baru

### 2.1 Risk Intelligence Engine (CVE Matching)

**Konsep:** Recon sudah mendeteksi teknologi + versi (`recon.technology.technologies`). v2.0.0 mencocokkannya secara deterministik ke database CVE lokal — temuan baru tanpa memanggil LLM sama sekali.

**Komponen:**
- Tabel `cves`: `cve_id`, product/cpe, rentang versi, severity/CVSS, deskripsi, referensi, flag `kev` (CISA Known Exploited Vulnerabilities).
- Job import feed NVD JSON (bulanan) + sinkronisasi KEV catalog (mingguan). Feed disimpan lokal — konsisten dengan prinsip tidak bergantung layanan eksternal saat runtime scanning.
- Matcher product+version-range → findings baru dengan `source="cve_match"`, severity ikut CVSS.
- Flag KEV diprioritaskan di urutan tampilan dan masuk executive summary.

**Nilai:** temuan high-value gratis dan konsisten; memenuhi item PRD Phase 2 ("Risk Intelligence"); membedakan AegisScan dari scanner header-only.

**Effort:** Sedang-besar — kompleksitas utama di normalisasi data NVD (CPE ↔ nama teknologi hasil deteksi).

### 2.2 Organisasi / Workspace Multi-Tenant

**Konsep:** v1.2.0 menyediakan multi-user **per project**. v2.0.0 menaikkan unit kepemilikan ke organisasi — satu workspace berisi banyak project, target, schedule, dan anggota.

**Komponen:**
- Tabel `orgs`, `org_members` (`org_id`, `user_id`, role: owner/admin/member/viewer).
- Kolom `org_id` pada `projects`, `targets`, `scans`, `scan_schedules`, `api_keys`.
- Semua query di-scoping ke org context aktif (bukan lagi hanya user); UI workspace switcher; invite anggota via email.
- Personal space default tetap ada (user tanpa org = org personal implisit) agar migrasi tidak mengganggu user existing.

**Nilai:** syarat pasar B2B/agensi — tim keamanan internal dan konsultan mengelola banyak klien dalam satu tempat.

**Effort:** Besar — refactor scoping hampir semua query list/detail. Dikerjakan sebelum billing karena entitlement ditempel pada level org.

### 2.3 Billing & Paket Berbayar

**Konsep:** free-tier quota yang sudah jalan (AI_FREE_DAILY_QUOTA + counter harian) diperluas menjadi skema paket resmi.

**Komponen:**
- Tabel `plans` (free/pro/team: kuota scan per periode, retensi riwayat, jadwal aktif, seat), `subscriptions` (org/user ↔ plan ↔ status), `usage_events` (metering pemakaian).
- Gateway pembayaran Indonesia (Midtrans/Xendit): checkout link + webhook verifikasi → aktivasi/langganan otomatis.
- Middleware enforcement sebelum enqueue scan dan sebelum relay chat Copilot.
- **BYOK tetap jalur terpisah:** user yang membawa sendiri AI key tidak dikenakan biaya AI platform — biaya platform hanya untuk scan engine & penyimpanan. Ini menjaga janji konsep awal produk.

**Nilai:** monetisasi nyata dengan upgrade path alami dari free quota existing.

**Effort:** Besar.

### 2.4 White-Label Report

**Konsep:** agensi/konsultan memberikan laporan PDF atas nama merek mereka sendiri.

**Komponen:**
- Generator PDF reportlab existing menerima parameter brand: logo, nama entitas, warna aksen, footer kontak.
- Tabel `brand_settings` per org (+ upload logo ke storage lokal/volume).
- Preview brand di dashboard sebelum unduh.

**Nilai:** fitur penjual untuk segmen agensi; effort rendah dibanding nilai persepsi.

**Effort:** Kecil. (Catatan: bisa dirilis lebih awal sebagai hotfix minor pasca-v1.3.0 karena tidak bergantung fitur lain — brand per *user* dulu, naik ke org setelah 2.2.)

### 2.5 Integrasi CI/CD

**Konsep:** ditunda dari v1.2.0; kini dibangun **di atas** API key programatik + endpoint publik yang sudah stabil di v1.2.0 §2.11.

**Komponen:**
- GitHub Action resmi `aegisscan/scan-action` — input: url, api-key, profile, fail-on-severity; output: ringkasan temuan + job summary Markdown.
- Template GitLab CI (paket `.gitlab-ci` snippet di dokumentasi).
- Perilaku gate: exit code non-zero jika ada temuan ≥ threshold → pipeline deploy gagal sebelum rilis.
- Stretch goal opsional: CLI ringan `aegisscan scan <url>` untuk penggunaan lokal/script.

**Nilai:** menempatkan AegisScan di dalam alur kerja developer sejak sebelum situs online — posisi paling strategis untuk retensi.

**Effort:** Sedang (murni konsumen API publik, tanpa perubahan backend besar).

### 2.6 Ekspansi Scanner Berat: Cloud / IaC / SBOM (stretch)

**Konsep:** item yang ditunda dari v1.2.0 — pemindaian konfigurasi cloud (Prowler/ScoutSuite), IaC (Checkov/tfsec), dan SBOM/dependency (Syft/Grype/Trivy).

**Komponen:**
- Worker terpisah `worker-heavy` (image GHCR tersendiri, tooling binary di dalamnya) agar tidak membebani worker web utama.
- Hasil masuk sebagai findings dengan `source` khusus per kategori; severity dinormalisasi ke skala existing.

**Status:** desain arsitektur saja pada v2.0.0; implementasi pecah ke v2.1+ sesuai permintaan pasar. Tidak semua binary muat di VPS kelas 8 GB — sizing ulang diperlukan.

---

## 3. Perubahan Database (Ringkasan)

| Tabel/Kolom | Rilis Fitur |
|---|---|
| `cves` + index product matching | 2.1 |
| `orgs`, `org_members`; kolom `org_id` di resources | 2.2 |
| `plans`, `subscriptions`, `usage_events` | 2.3 |
| `brand_settings` | 2.4 |

Migration Alembic bertahap per sub-rilis; kolom `org_id` nullable pada awalnya (backfill personal-org implisit).

---

## 4. Yang TIDAK Termasuk di v2.0.0

- **Agentic Copilot** (menjalankan aksi nyata: "rescan subdomain", "tambahkan target") — lanjutan Level 3 v1.3.0, kandidat v2.1.
- Dark web/breach monitoring lanjutan — dasarnya sudah di v1.2.0, pendalaman menyusul.
- Marketplace integrasi pihak ketiga.
- Mobile app.
- Implementasi penuh cloud/IaC/SBOM (hanya arsitektur di 2.6).

---

## 5. Urutan Eksekusi Internal

```
2.4 White-label        (quick win, bisa pre-release v2)
2.1 CVE Engine         (nilai produk terbesar, independen)
2.2 Org multi-tenant   (prasyarat billing)
2.3 Billing            (setelah scoping org stabil)
2.5 CI/CD Action       (paralel kapan pun, konsumen API publik)
2.6 Heavy scanner      (desain saja)
```

Alasan: quick win dulu untuk momentum; refactor scoping (2.2) harus mendahului entitlement (2.3) supaya tabel langgangan tidak dua kali dimigrasi.

---

## 6. Kriteria Rilis v2.0.0

- [ ] Temuan CVE muncul otomatis dari deteksi teknologi tanpa panggilan LLM; flag CISA KEV tampil dan diprioritaskan
- [ ] Feed NVD & KEV ter-refresh via job tanpa downtime scanning
- [ ] Org: invite member, role bekerja benar, seluruh resource ter-scoping ke workspace aktif; user lama tidak terganggu
- [ ] Pembayaran via gateway mengaktifkan paket otomatis; enforcement kuota jalan untuk scan dan Copilot
- [ ] PDF white-label menampilkan logo/nama/warna org dan bisa dipreview dari dashboard
- [ ] GitHub Action dapat men-gate pipeline berdasarkan severity threshold
