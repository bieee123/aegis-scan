# FR-008 — Severity, CVSS & Security Score

| Field | Value |
|---|---|
| **ID** | FR-008 |
| **Status** | Implemented |
| **Area** | Backend + Frontend display |
| **References** | PRD §19–21 · `backend/app/rules/` |

## Summary

Deterministic rules assign severity per finding, optionally compute CVSS, and aggregate a 0–100 security score for the scan. AI never sets these values — they are computed by the rule engine and shown consistently across the UI and reports.

## Actors & User Story

- **Actor:** system, user
- **Story:** Sebagai user, saya melihat severity tiap temuan dan skor keamanan keseluruhan yang konsisten dan bisa dibandingkan antar scan.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-008-01 | Severity mengikuti skala `critical`, `high`, `medium`, `low`, `info` (`rules/severity.py`). |
| FR-008-02 | `rules/cvss.py` menyediakan skor/identitas CVSS untuk temuan yang relevan. |
| FR-008-03 | `rules/security_score.py` menghitung skor keamanan 0–100 per scan. |
| FR-008-04 | Skor/severity ditampilkan dengan warna konsisten (`scoreColor`, `severityClass`). |
| FR-008-05 | Daftar finding diurutkan critical-first lalu judul (default). |
| FR-008-06 | Ringkasan distribusi severity tersedia untuk chart (pie) dan report. |
| FR-008-07 | Nilai rule-based tidak bergantung pada ketersediaan AI provider. |

## Acceptance Criteria

- [ ] `security_score` selalu terisi untuk scan selesai (kecuali gagal total).
- [ ] Finding critical mengalahkan urutan tampilan di atas high/medium/low.
- [ ] Distribusi severity di report sama dengan data findings.
- [ ] Scan tanpa AI tetap punya severity dan skor penuh.

## Technical Reference

- **Code:** `rules/severity.py`, `rules/cvss.py`, `rules/security_score.py`, `services/reporting.py::_severity_counts`
- **Data:** `models/scan.py` (`security_score`), `models/finding.py` (`severity`, `cvss_score`)
- **UI:** `lib/format.ts` (`scoreColor`, `severityClass`, `severityColor`), `scan-detail.tsx` (score card, pie chart, sorted findings), `teaser-card.tsx`

## Edge Cases & Errors

- Scan gagal sebelum analisis → `security_score` null (ditampilkan `—`).
- Daftar finding kosong → skor maksimal; chart menampilkan "No findings."

## Out of Scope

- Severity override manual oleh user.
- CVSS vector string lengkap (bila tidak tersedia dari sumber temuan).
