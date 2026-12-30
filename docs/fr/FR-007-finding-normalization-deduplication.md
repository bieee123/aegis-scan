# FR-007 — Finding Normalization & Deduplication

| Field | Value |
|---|---|
| **ID** | FR-007 |
| **Status** | Implemented |
| **Area** | Backend |
| **References** | PRD §17–18 · `backend/app/scanners/normalization.py` |

## Summary

Raw output from every scanner is normalized into one common finding shape, then deduplicated using a deterministic SHA-256 fingerprint so the same issue surfaced by multiple scanners (or repeated evidence) appears once.

## Actors & User Story

- **Actor:** system
- **Story:** Sebagai platform, saya menyeragamkan dan menghapus duplikat temuan agar laporan bersih dan tidak menggandakan hitungan.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-007-01 | Semua finding memiliki field standar: `title`, `severity`, `category`, `description`, `impact`, `remediation`, `evidence`, `source`, `confidence`, `fingerprint`. |
| FR-007-02 | Fingerprint dihitung deterministik dengan SHA-256 dari identitas temuan (source/category/target/lokasi). |
| FR-007-03 | Finding duplikat dalam satu scan digabung (satu record per fingerprint). |
| FR-007-04 | Normalisasi mempertahankan evidence asli untuk audit. |
| FR-007-05 | Field opsional seperti `cvss_score` diisi bila tersedia. |

## Acceptance Criteria

- [ ] Dua scanner yang melaporkan masalah sama hanya menghasilkan satu finding.
- [ ] Fingerprint konsisten untuk input yang sama.
- [ ] Finding tampil dengan severity, kategori, dan sumber yang benar.

## Technical Reference

- **Code:** `scanners/normalization.py`, `models/finding.py` (`fingerprint`, `source`, `confidence`), `schemas/finding.py`
- **UI:** badge `src: {source}`, `conf: {confidence}`, fingerprint ditampilkan di detail finding scan (`scan-detail.tsx`)

## Edge Cases & Errors

- Evidence kosong tetap valid (field opsional).
- Fingerprint bentrok untuk temuan berbeda → dicegah lewat komposisi identitas yang memadai.

## Out of Scope

- Cross-scan deduplication (dipakai fitur diff/trend di roadmap v1.2.0, memanfaatkan fingerprint ini).
