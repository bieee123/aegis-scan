# FR-014 — Scan Detail

| Field | Value |
|---|---|
| **ID** | FR-014 |
| **Status** | Implemented |
| **Area** | Frontend |
| **References** | PRD §45 · `frontend/src/app/dashboard/scans/[id]/page.tsx`, `frontend/src/components/dashboard/scan-detail.tsx` |

## Summary

The scan detail page is the primary result view. It shows scan identity/status/score, download actions, and six tabs: Overview, Findings, Recon, AI Analysis, Raw Evidence, Timeline.

## Actors & User Story

- **Actor:** scan owner
- **Story:** Sebagai pemilik scan, saya bisa melihat semua hasil scan secara terstruktur — mulai ringkasan, temuan, data recon, analisis AI, bukti mentah, sampai timeline.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-014-01 | Header menampilkan judul URL target, badge status scan, dan waktu dibuat. |
| FR-014-02 | Tombol unduh Web report, PDF, JSON tersedia di header. |
| FR-014-03 | **Overview:** kartu security score, severity breakdown (pie chart), scan meta (profile, started, completed, target URL), executive summary (bila ada), top findings (5 teratas), technologies, security headers. |
| FR-014-04 | **Findings:** daftar finding terurut critical-first; expand menampilkan category, confidence, source, fingerprint, description, impact, remediation, evidence JSON, dan AI analysis per finding. |
| FR-014-05 | **Recon:** kartu HTTP, DNS, TLS, CORS, Technologies, Security headers, Response headers, Cookies. |
| FR-014-06 | **AI Analysis:** kartu "AI analysis status" (status, findings analyzed, executive summary yes/no, providers), lalu kartu Executive summary, lalu kartu analisis finding. |
| FR-014-07 | **Raw Evidence:** dump JSON data recon. |
| FR-014-08 | **Timeline:** daftar stage job + progress bar + pesan. |
| FR-014-09 | Data diambil dari query scan, findings, report, ai-status, job; error API ditampilkan dalam alert. |
| FR-014-10 | Skor/severity diwarnai konsisten; label `#<id>` scan tidak ditampilkan di UI. |

## Acceptance Criteria

- [ ] Semua tab merender data sesuai scan.
- [ ] Expand finding menampilkan detail lengkap + AI analysis bila ada.
- [ ] Executive summary muncul setelah status card di tab AI Analysis.
- [ ] Download ketiga format berfungsi dari header.

## Technical Reference

- **API:** `GET /scans/{id}?detail=full`, `GET /scans/{id}/findings?detail=full`, `GET /scans/{id}/report`, `GET /scans/{id}/ai-status`, `GET /scans/{id}/job`
- **Code:** `components/dashboard/scan-detail.tsx` (`ScanDetail`, `STATUS_BADGE`, `SEVERITY_RANK`)
- **UI:** `app/dashboard/scans/[id]/page.tsx`

## Edge Cases & Errors

- Scan belum selesai → tab menampilkan skeleton/placeholder.
- AI analyses kosong → pesan "No AI analyses available for this scan."
- Recon kosong → nilai `—` / "None detected."

## Out of Scope

- Diff antar scan (roadmap v1.2.0).
- Edit/cancel scan dari halaman ini.
