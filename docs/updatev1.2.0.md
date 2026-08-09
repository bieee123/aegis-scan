# AegisScan — Update v1.2.0

**Codename:** "Continuous Security"
**Status:** Planned
**Previous Release:** v1.0.0 (target rilis: Minggu ini)
**Target Rilis:** 1 bulan setelah v1.0.0
**Sifat Update:** Update terbesar setelah v1.0.0 — memindahkan AegisScan dari *"scan sekali pakai"* menjadi **platform monitoring keamanan yang dipakai terus-menerus**, plus perluasan tooling intelligence-gathering.

---

## 1. Tema Utama Rilis

v1.0.0 membuktikan pipeline inti bekerja: Scanner → Rule Engine → AI Analyst → Report.

v1.2.0 menjawab pertanyaan berikutnya: *"Setelah scan pertama, kenapa user harus balik lagi?"*

Tiga pilar v1.2.0:

```
1. CONTINUOUS   → scheduled scan + trend + notifikasi (dipakai terus, bukan sekali)
2. COLLABORATIVE → multi-user team + shareable report (dipakai bareng tim/klien)
3. DEEPER RECON  → Shodan/Subfinder/Katana/ZAP/dll (temuan lebih dalam & lebih relevan)
```

---

## 2. Daftar Fitur Baru

### 2.1 Scheduled / Recurring Scan
Target bisa dijadwalkan untuk di-scan otomatis (harian/mingguan) tanpa perlu trigger manual.

- Konfigurasi jadwal per target: `daily`, `weekly`, `custom (cron)`
- Scan terjadwal berjalan lewat job queue yang sama seperti scan manual (Sprint 2 & 5 v1.0.0), tidak perlu pipeline baru
- Notifikasi otomatis (lihat 2.3) dikirim jika **security score turun** atau **finding baru Critical/High muncul**
- Tabel baru: `scan_schedules` (`id`, `target_id`, `frequency`, `cron_expression`, `next_run_at`, `enabled`, `created_at`)

### 2.2 Scan History Diff / Trend
Membandingkan hasil scan saat ini dengan scan sebelumnya pada target yang sama.

- Diff finding: **New** / **Resolved** / **Still Open** / **Regressed** (finding yang sempat resolved lalu muncul lagi)
- Grafik tren security score dari waktu ke waktu (line chart per target)
- Tidak perlu tabel baru — cukup query historis dari `scans` + `findings` yang sudah ada per section 37–38 PRD v1.0.0; tambahkan indeks pada `target_id + created_at` untuk performa query trend

### 2.3 Notifikasi
Email dan webhook (Slack/Discord) untuk event penting.

- Trigger: scan selesai, finding baru Critical/High, security score turun signifikan, scan gagal
- Tabel baru: `notification_channels` (`id`, `user_id`/`project_id`, `type` [`email`/`slack`/`discord`], `target_url_or_address`, `events[]`, `enabled`)
- Delivery lewat background worker, retry dengan backoff bila channel gagal — mengikuti pola fallback yang sudah dipakai di AI provider chain (v1.0.0 section 24), bukan pola baru

### 2.4 Multi-User per Project (Team Access)
Project tidak lagi terikat ke satu user.

- Role: `OWNER`, `EDITOR`, `VIEWER`
- Tabel baru: `project_members` (`id`, `project_id`, `user_id`, `role`, `invited_at`, `joined_at`)
- Undangan via email (reuse notification channel dari 2.3)
- `VIEWER` hanya bisa lihat scan & report, tidak bisa membuat scan baru atau mengubah setting target

### 2.5 AI Finding Correlation
AI menghubungkan beberapa finding kecil menjadi satu narasi attack path.

- Contoh: `Missing CSP` + `Weak Cookie Flags` + `Reflected parameter` → *"Peningkatan risiko client-side attack (XSS) karena kombinasi tiga kelemahan ini."*
- Dibangun di atas AI Layer v1.0.0 (`AIManager`, section 22–24) — tambahkan method baru `correlate_findings(findings[])` pada `AIProvider` interface, prompt baru `prompts/correlation-v1.txt` (sudah direncanakan sejak PRD awal)
- Tetap tunduk pada fallback chain — jika AI tidak tersedia, korelasi otomatis tidak muncul (bukan blocking feature, degradasi anggun)

### 2.6 Compliance Mapping
Pemetaan finding ke standar compliance.

- Standar awal: **OWASP Top 10**, **PCI DSS** (checklist relevan), **ISO 27001 Annex A** (checklist relevan)
- Setiap finding di rule engine mendapat tag tambahan `compliance_refs: []`
- Report PDF mendapat section baru: **Compliance Summary** — persentase checklist yang terpenuhi per standar
- Target user utama: *Small Organization* (persona di PRD section 5.4) yang butuh laporan untuk keperluan audit

### 2.7 Perluasan Reconnaissance & Tooling Intelligence

Tools baru yang ditambahkan ke Security Tooling Matrix (PRD section 8), berdasarkan prioritas berikut:

| Tool | Fungsi | Prioritas | Cocok Dengan |
|---|---|---|---|
| Shodan | Internet-facing asset/service intelligence | ★★★★★ | Nuclei |
| Subfinder | Passive subdomain discovery | ★★★★★ | Shodan |
| httpx | Probe HTTP + tech/metadata | ★★★★★ | Subfinder |
| Naabu | Port discovery | ★★★★★ | httpx / Nuclei |
| Nuclei | Vulnerability detection | ★★★★★ | Semua |
| Katana | Web crawling & endpoint discovery | ★★★★☆ | Nuclei |
| OWASP ZAP | DAST / web application testing | ★★★★☆ | Nuclei |
| WhatWeb | Technology fingerprinting | ★★★★☆ | httpx |
| tlsx | TLS intelligence | ★★★★☆ | Shodan |
| dnsx | DNS resolution/enumeration | ★★★★☆ | Subfinder |
| Censys | Internet asset/certificate intelligence | ★★★☆☆ | Shodan |
| Interactsh | OOB (out-of-band) interaction detection | ★★★★☆ | Nuclei |

**Alur recon baru (menggantikan alur recon dasar di v1.0.0):**

```
Target Domain
     ↓
Subfinder ──→ Subdomain List
     ↓
dnsx ──→ DNS Resolution
     ↓
httpx ──→ HTTP Probing + Tech/Metadata
     ↓
Naabu ──→ Port Discovery
     ↓
tlsx ──→ TLS Intelligence
     ↓
Shodan / Censys ──→ Internet-Facing Asset Intelligence (cross-check)
     ↓
Katana ──→ Crawling & Endpoint Discovery
     ↓
Nuclei (+ Interactsh untuk OOB) ──→ Vulnerability Detection
     ↓
OWASP ZAP ──→ DAST pada endpoint yang ditemukan Katana
     ↓
Finding Normalizer (pipeline v1.0.0, tidak berubah)
```

Catatan implementasi:

- **Shodan & Censys butuh API key berbayar/terbatas** — masuk ke `AIManager`-style provider abstraction juga (`IntelProvider`), dengan fallback: jika API key tidak dikonfigurasi, tahap ini di-skip (bukan blocking), sesuai prinsip *"tool mati ≠ scan mati"* dari v1.0.0.
- **Naabu, dnsx, httpx, Subfinder, Katana, tlsx, Interactsh** dari ProjectDiscovery — konsisten dengan Nuclei yang sudah dipakai di v1.0.0, mudah diintegrasikan lewat subprocess pattern yang sama (section 51/52 v1.0.0: argumen terstruktur, bukan shell concatenation).
- **OWASP ZAP** dijalankan sebagai container terpisah (bukan subprocess langsung) karena butuh daemon — ikuti pola isolasi scanner container (section 54 v1.0.0).
- Semua tool baru wajib respek scope/otorisasi target yang sudah dikonfirmasi user (section 8 & FR-002 v1.0.0) — subdomain hasil temuan Subfinder **tidak otomatis** ikut di-scan kecuali secara eksplisit ditambahkan sebagai target oleh user, untuk menghindari scan di luar otorisasi.

### 2.8 API Security Scanning
Scan khusus untuk API/backend.

- Deteksi & parsing OpenAPI/Swagger spec (jika tersedia)
- **Schemathesis** untuk property-based testing terhadap API
- **OWASP ZAP** (reuse dari 2.7) untuk API-specific DAST
- Kategori finding baru: `api_security`, mapping ke OWASP API Security Top 10

### 2.9 Public/Shareable Report Link
Link read-only untuk laporan tanpa perlu akun.

- Endpoint `POST /api/v1/reports/{id}/share` → generate token unik
- Link punya **expiry** (default 7 hari, bisa dikonfigurasi)
- Halaman publik `/shared/reports/[token]` — read-only, tidak menampilkan raw evidence sensitif secara default (opsional toggle oleh pemilik report)

### 2.10 Dark Web / Breach Data Check (Dasar)
Cek dasar apakah domain/email organisasi pernah muncul di breach data.

- Integrasi dengan layanan breach-lookup pihak ketiga (mis. Have I Been Pwned API)
- Ditampilkan sebagai section tambahan di dashboard: *"Exposure Check"* — bukan bagian dari security score utama (informasional saja di v1.2.0)

### 2.11 API Key untuk Akses Programmatic
Memungkinkan integrasi eksternal ke AegisScan.

- User bisa generate API key dari `/dashboard/settings/api`
- Rate limit per API key, terpisah dari rate limit user biasa (reuse pola rate limiting section 53 v1.0.0)
- Endpoint utama yang dibuka: create scan, get scan status, get findings, get report

---

## 3. Perubahan Database (Ringkasan)

Tabel baru di v1.2.0:

```
scan_schedules
notification_channels
project_members
report_shares
api_keys
breach_check_results
```

Perubahan pada tabel existing:

```
findings          + compliance_refs (array)
findings          + category baru: "api_security"
projects          (tidak berubah struktur, akses kini lewat project_members)
```

---

## 4. Yang TIDAK Termasuk di v1.2.0 (Tetap di Roadmap Selanjutnya)

Untuk menjaga scope rilis tetap realistis dalam 1 bulan:

- AI Security Copilot (chat interaktif per finding) — direncanakan v1.3.0
- Cloud security scanning (Prowler/ScoutSuite)
- IaC security scanning (Checkov/tfsec)
- SBOM & dependency scanning (Syft/Grype/Trivy)
- Integrasi Jira/Linear/CI-CD

---

## 5. Kriteria Rilis v1.2.0

- [ ] Scheduled scan berjalan otomatis sesuai jadwal dan mengirim notifikasi saat ada perubahan signifikan
- [ ] Diff/trend antar scan tampil benar (New/Resolved/Still Open/Regressed)
- [ ] Notifikasi email & minimal 1 webhook (Slack atau Discord) berfungsi
- [ ] Team member bisa diundang ke project dengan role yang membatasi akses dengan benar
- [ ] AI correlation muncul saat AI tersedia, dan tidak memblokir scan saat AI tidak tersedia
- [ ] Compliance summary tampil di PDF report untuk minimal OWASP Top 10
- [ ] Pipeline recon baru (Subfinder → dnsx → httpx → Naabu → tlsx → Shodan/Censys → Katana → Nuclei/Interactsh → ZAP) berjalan end-to-end dan tetap menghormati scope otorisasi
- [ ] Shareable report link expired secara otomatis sesuai waktu yang ditentukan
- [ ] API key bisa dibuat, dipakai untuk create scan via API, dan dibatasi rate limit-nya
