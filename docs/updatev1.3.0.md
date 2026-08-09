# AegisScan — Update v1.3.0

**Codename:** "Copilot"
**Status:** Planned
**Previous Release:** v1.2.0 ("Continuous Security")
**Sifat Update:** Perubahan besar pada AI Layer — mengubah AegisScan dari *"scanner yang menjelaskan temuan"* menjadi **security analyst interaktif** yang bisa diajak diskusi langsung oleh user.

---

## 1. Tema Utama Rilis

v1.0.0 membangun fondasi AI sebagai **enhancement layer** (finding explanation, remediation, executive summary — satu arah, AI → user).

v1.2.0 memperdalam AI jadi bisa **korelasi antar finding** (masih satu arah).

v1.3.0 membalik arah itu: **user bisa bertanya balik ke AI**, spesifik terhadap finding yang sedang dilihat, dan mendapat jawaban kontekstual — bukan FAQ generik.

```
v1.0.0   Scanner → AI → Report                (AI menjelaskan)
v1.2.0   Findings → AI → Correlated Narrative  (AI menghubungkan)
v1.3.0   User ⇄ AI (per finding, per scan)     (AI berdiskusi)
```

Fitur utama rilis ini: **AI Security Copilot**.

---

## 2. AI Security Copilot

### 2.1 Konsep

Chat box yang muncul di halaman detail finding (dan opsional di level scan/dashboard), memungkinkan user bertanya bebas seputar temuan tersebut. Contoh pertanyaan yang harus bisa dijawab dengan baik:

- "Kenapa ini bahaya?"
- "Gimana cara fix di Nginx?"
- "Apakah ini bisa dieksploitasi tanpa login?"
- "Mana yang harus saya perbaiki dulu?"
- "Jelaskan finding ini untuk manager saya yang non-teknis"

Ini adalah realisasi dari **Security Copilot** yang sudah disebut di PRD v1.0.0 section 64 (Future Features) — v1.3.0 adalah rilis yang mewujudkannya.

### 2.2 Prinsip Desain (mengikuti prinsip inti AI Layer v1.0.0)

> **AI menjelaskan dan mendiskusikan, AI tidak mengambil alih keputusan sistem.**

Aturan yang tetap dipertahankan dari v1.0.0 (section 19, 21):

- Copilot **tidak boleh** mengubah severity, CVSS, atau security score suatu finding — itu tetap otoritas rule engine. Copilot hanya menjelaskan/mendiskusikan angka yang sudah ada.
- Copilot **tidak boleh** merekomendasikan tindakan destruktif atau exploitation di luar target yang sudah authorized (selaras dengan Non-Goals PRD section 4).
- Jika Copilot tidak yakin atau finding tidak punya cukup evidence, Copilot harus bilang terus terang, bukan mengarang jawaban.
- Copilot tunduk pada AI Provider fallback chain yang sama (section 24) — kalau semua cloud provider + Ollama tidak tersedia, chat box menampilkan status `AI UNAVAILABLE` dan tidak berfungsi, **tidak** membuat scan atau report jadi rusak.

### 2.3 Scope Percakapan

Copilot dibatasi dalam 3 level context, supaya jawaban tetap relevan dan tidak "ngambang":

```
Level 1 — Per Finding (default)
  Context: 1 finding spesifik (title, severity, evidence,
  description, remediation, CVSS)

Level 2 — Per Scan
  Context: semua finding dalam 1 scan + security score
  Contoh: "Mana yang harus saya perbaiki dulu?"

Level 3 — Per Project (opsional, fase 2 dari rilis ini)
  Context: tren beberapa scan dalam 1 project
  Contoh: "Apakah keamanan project ini membaik bulan ini?"
```

v1.3.0 fokus penuh ke **Level 1 dan Level 2**. Level 3 boleh masuk sebagai stretch goal bila waktu memungkinkan, kalau tidak didorong ke rilis berikutnya.

### 2.4 Arsitektur

Dibangun di atas `AIManager` yang sudah ada (PRD v1.0.0 section 22–24) — bukan sistem AI baru.

```
User Question (finding page)
      ↓
Copilot Service
      ↓
Context Builder
  ├── Finding data (evidence, severity, CVSS, remediation)
  ├── Related findings (jika Level 2)
  ├── Conversation history (short-term, per sesi chat)
      ↓
AIManager.ask_copilot(context, question)
      ↓
Fallback chain (sama seperti v1.0.0):
Cloud A → Cloud B → Cloud C → Ollama → "AI Unavailable"
      ↓
Structured / streamed response
      ↓
Chat UI (finding page)
```

Method baru pada `AIProvider` interface:

```python
class AIProvider:
    # sudah ada sejak v1.0.0
    async def analyze_finding(self, finding): ...
    async def generate_summary(self, findings): ...
    async def generate_remediation(self, finding): ...

    # baru di v1.3.0
    async def ask_copilot(self, context, question, history): ...
```

### 2.5 Prompt Management

Mengikuti pola versioning yang sudah ada (section 29):

```
prompts/
├── finding-analysis-v1.txt        (v1.0.0)
├── remediation-v1.txt             (v1.0.0)
├── executive-summary-v1.txt       (v1.0.0)
├── correlation-v1.txt             (v1.2.0)
└── copilot-chat-v1.txt            (BARU — v1.3.0)
```

`copilot-chat-v1.txt` harus secara eksplisit menginstruksikan model untuk:
- Menjawab hanya berdasarkan context finding/scan yang diberikan
- Tidak mengarang CVE, versi software, atau statistik yang tidak ada di evidence
- Menyesuaikan gaya bahasa (teknis vs non-teknis) berdasarkan cara user bertanya

### 2.6 Streaming Response

Copilot harus terasa seperti chat sungguhan, bukan tunggu-lalu-muncul:

- Gunakan streaming response (SSE) dari backend ke frontend — pola incremental rendering ini **sama persis** dengan yang sudah dibangun untuk landing page chat-style di v1.0.0 (PRD section 42.1), tinggal reuse komponennya di context finding page.
- Typing indicator saat AI sedang memproses.

### 2.7 Rate Limiting & Cost Control

Copilot berpotensi menambah panggilan AI secara signifikan dibanding v1.0.0/v1.2.0 yang cuma sekali per finding. Perlu kontrol tambahan:

- Rate limit percakapan per user per hari (reuse pola rate limiting section 53)
- Cache jawaban untuk pertanyaan yang identik/mirip pada finding yang sama (fingerprint pertanyaan + finding_id)
- Batasi panjang conversation history yang dikirim ke model (mis. maksimal 6 pesan terakhir) supaya token tidak membengkak
- Tampilkan indikator provider yang sedang dipakai (AI Enhanced / Local AI / Rule-Based — kalau Rule-Based, chat box nonaktif karena rule engine tidak bisa berdialog bebas)

### 2.8 Database

Tabel baru:

```
copilot_conversations
----------------------
id
finding_id (nullable — null jika Level 2/scan-wide)
scan_id
user_id
level              -- "finding" | "scan"
created_at

copilot_messages
-----------------
id
conversation_id
role               -- "user" | "assistant"
content
provider           -- provider AI yang menjawab (untuk audit)
created_at
```

### 2.9 API

```
POST /api/v1/copilot/conversations          -- mulai percakapan baru (per finding/scan)
POST /api/v1/copilot/conversations/{id}/messages   -- kirim pertanyaan, stream jawaban
GET  /api/v1/copilot/conversations/{id}            -- ambil riwayat chat
```

Semua endpoint di atas mengikuti proteksi akses yang sama dengan full report (hanya pemilik/anggota project — reuse `project_members` dari v1.2.0).

### 2.10 UI

- **Finding detail page** (PRD section 46): tambahkan panel chat di sisi kanan atau sebagai expandable drawer di bawah AI Analysis
- **Scan detail page** (PRD section 45): tambahkan entry point "Ask Copilot about this scan" di bagian Overview
- Riwayat chat tersimpan dan bisa dibuka lagi saat user kembali ke finding/scan yang sama (bukan hilang begitu ditutup)
- Visual harus konsisten dengan bahasa desain chat yang sudah dipakai di landing page v1.0.0 — supaya terasa satu produk, bukan fitur tempelan

---

## 3. Yang TIDAK Termasuk di v1.3.0

Supaya rilis ini fokus dan tidak melebar:

- Level 3 (per-project conversation) — stretch goal, bisa mundur ke rilis berikutnya
- Copilot yang bisa **menjalankan aksi** (misalnya "scan ulang subdomain ini") — di v1.3.0 Copilot murni percakapan/penjelasan, belum agentic
- Voice input/output
- Copilot multi-bahasa otomatis (default ikut bahasa pertanyaan user, tapi belum ada language switcher khusus)

---

## 4. Kriteria Rilis v1.3.0

- [ ] Chat box muncul di halaman finding dan bisa menjawab pertanyaan kontekstual berdasarkan evidence finding tersebut
- [ ] Level 2 (per scan) bisa menjawab pertanyaan lintas finding, mis. prioritas perbaikan
- [ ] Copilot tidak pernah mengubah severity/CVSS/security score — hanya menjelaskan
- [ ] Fallback chain AI tetap berlaku; saat AI tidak tersedia, chat box menunjukkan status jelas dan tidak mengganggu fitur lain
- [ ] Streaming response terasa responsif (bukan tunggu penuh baru muncul)
- [ ] Riwayat percakapan tersimpan per finding/scan dan bisa dibuka kembali
- [ ] Rate limiting & caching mencegah biaya AI membengkak tak terkendali
- [ ] Akses chat dibatasi sesuai role project member (dari v1.2.0) — VIEWER tetap bisa bertanya, tapi tidak bisa mengubah data apa pun lewat chat
