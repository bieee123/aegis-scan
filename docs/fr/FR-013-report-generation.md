# FR-013 — Report Generation

| Field | Value |
|---|---|
| **ID** | FR-013 |
| **Status** | Implemented |
| **Area** | Backend + Frontend |
| **References** | PRD §47 · `backend/app/services/reporting.py` |

## Summary

Completed scans can be exported as three report formats: interactive HTML (Web), PDF (executive-ready), and JSON (machine-readable). A dedicated reports page lists the download options for a scan.

## Actors & User Story

- **Actor:** scan owner (authenticated), user
- **Story:** Sebagai user, saya bisa mengunduh laporan scan dalam format web, PDF, atau JSON untuk dibagikan/diarsipkan.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-013-01 | `GET /api/v1/scans/{id}/reports/json` mengembalikan dump JSON lengkap. |
| FR-013-02 | `GET /api/v1/scans/{id}/reports/web` mengembalikan HTML interaktif. |
| FR-013-03 | `GET /api/v1/scans/{id}/reports/pdf` mengembalikan PDF (reportlab): cover, executive summary, security score, risk distribution, findings + remediation. |
| FR-013-04 | Data report dibangun dari scan + findings + AI analyses (`build_report_data`). |
| FR-013-05 | Endpoint report hanya untuk pemilik scan; non-pemilik ditolak. |
| FR-013-06 | Halaman `/dashboard/reports/[id]` menampilkan info scan dan kartu unduhan Web/PDF/JSON. |
| FR-013-07 | Tombol unduh Web/PDF/JSON juga tersedia di header scan detail. |
| FR-013-08 | Unduhan memakai `downloadBlob` dengan nama file `aegisscan-report-{id}.{ext}`. |

## Acceptance Criteria

- [ ] Ketiga format dapat diunduh untuk scan yang sudah selesai.
- [ ] PDF memuat skor, distribusi severity, dan daftar temuan.
- [ ] JSON valid dan memuat seluruh data report.
- [ ] Non-owner tidak bisa mengunduh report scan orang lain.

## Technical Reference

- **API:** `GET /api/v1/scans/{scan_id}/reports/json|web|pdf`, `GET /api/v1/scans/{scan_id}/report`
- **Code:** `services/reporting.py` (`build_report_data`, `build_json_report`, `build_web_report_html`, PDF builder), `routes.py::get_json_report|get_web_report|get_pdf_report`
- **UI:** `frontend/src/app/dashboard/reports/[id]/page.tsx`, tombol download di `scan-detail.tsx`, `lib/api.ts::downloadReport`

## Edge Cases & Errors

- Scan belum selesai / gagal → report tidak tersedia atau menampilkan data parsial sesuai kondisi.
- Report sangat besar → respons streaming/file download.

## Out of Scope

- White-label branding (roadmap v2.0.0), public shareable report link (roadmap v1.2.0 §2.9).
