# FR-006 — Scanner Engine

| Field | Value |
|---|---|
| **ID** | FR-006 |
| **Status** | Implemented |
| **Area** | Backend |
| **References** | PRD §9–16 · `backend/app/scanners/`, `backend/app/services/orchestration.py` |

## Summary

Deterministic scanner engine: modular `Scanner` implementations run in parallel with bounded concurrency and per-scanner failure isolation, producing normalized findings. AI never controls scanning — scanners always run first.

## Actors & User Story

- **Actor:** system (scan worker / API)
- **Story:** Sebagai platform, saya menjalankan seluruh scanner yang relevan untuk sebuah profile secara paralel dan aman, lalu mengumpulkan hasilnya.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-006-01 | Setiap scanner mengimplementasikan interface `Scanner` (`scanners/base.py`). |
| FR-006-02 | Scanner terdaftar di registry dan dipilih berdasarkan profile (FR-003). |
| FR-006-03 | Orkestrasi menjalankan scanner paralel dengan concurrency terbatas. |
| FR-006-04 | Kegagalan satu scanner terisolasi — scanner lain tetap jalan; hasil parsial disimpan. |
| FR-006-05 | Scanner yang tersedia: HTTP, DNS, TLS, Headers, Cookies, CORS, Technology, Nuclei. |
| FR-006-06 | Output mentah dinormalkan dan dideduplikasi (FR-007), lalu diberi severity (FR-008). |
| FR-006-07 | Scan yang sebagian scanner gagal berstatus `COMPLETED_WITH_WARNINGS`. |
| FR-006-08 | HTTP client bersama mematuhi timeout/rate limit dan guard SSRF (FR-027). |

## Acceptance Criteria

- [ ] Quick profile menjalankan 7 scanner inti; Standard menambah Nuclei.
- [ ] Satu scanner exception tidak menggagalkan scan keseluruhan.
- [ ] Status akhir `COMPLETED` atau `COMPLETED_WITH_WARNINGS` sesuai hasil parsial.
- [ ] Hasil tiap scanner masuk sebagai findings/evidence yang terstruktur.

## Technical Reference

- **Code:** `scanners/{http,dns,tls,headers,cookies,cors,technology,nuclei}.py`, `scanners/registry.py`, `scanners/http_client.py`, `services/orchestration.py`, `services/scan_runner.py`, `nuclei/parser.py`, `nuclei/worker.py`
- **Data:** `models/finding.py`, `models/scan.py` (`ScanStatus`)

## Edge Cases & Errors

- Target timeout / unreachable → finding/evidence sesuai, scan tetap selesai.
- Nuclei binary tidak ada → scanner nuclei gagal terisolasi.

## Out of Scope

- Full vulnerability exploitation, authenticated scanning, crawling (Deep profile — future).
