# FR-025 — System Health & Metrics

| Field | Value |
|---|---|
| **ID** | FR-025 |
| **Status** | Implemented |
| **Area** | Backend + Infra |
| **References** | PRD §56–57 · `backend/app/api/routes.py`, `backend/app/services/metrics.py`, `docker-compose.prod.yml` |

## Summary

The platform exposes health and Prometheus metrics endpoints for liveness checks and operational monitoring. Production stack includes a Prometheus service scraping API/worker metrics, plus healthchecks on containers.

## Actors & User Story

- **Actor:** operator, monitoring system
- **Story:** Sebagai operator, saya bisa memantau kesehatan API/worker dan metrik dasar platform untuk mendeteksi masalah lebih awal.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-025-01 | `GET /api/v1/health` mengembalikan status kesehatan API. |
| FR-025-02 | `GET /api/v1/metrics` mengembalikan metrik format Prometheus (plain text). |
| FR-025-03 | Stack produksi menjalankan service `monitor` (Prometheus) yang scrape API dan worker di `/api/v1/metrics`. |
| FR-025-04 | Container penting memiliki healthcheck (db `pg_isready`, api healthcheck). |
| FR-025-05 | Logging terstruktur dikonfigurasi di `core/logging.py`. |
| FR-025-06 | Endpoint bersifat operasional — tidak butuh auth khusus (di balik jaringan/internal di prod). |

## Acceptance Criteria

- [ ] `GET /health` merespons 200 saat API hidup.
- [ ] `GET /metrics` mengembalikan metrik Prometheus valid.
- [ ] Prometheus berhasil scrape API dan worker.
- [ ] Container unhealthy terdeteksi oleh compose healthcheck.

## Technical Reference

- **API:** `GET /api/v1/health`, `GET /api/v1/metrics`
- **Code:** `services/metrics.py`, `routes.py::health|metrics`, `core/logging.py`, `docker-compose.prod.yml` (`monitor`, healthchecks), `.github/workflows/ci.yml`/`aegisscan-deploy.yml`
- **UI:** tidak ada halaman publik (metrik untuk monitoring).

## Edge Cases & Errors

- Metrics endpoint gagal serialisasi → respons error tanpa crash API.
- Prometheus tidak tersedia → API tetap berjalan normal.

## Out of Scope

- Dashboard admin khusus system/infra (FR-036, proposed).
- Tracing/APM terdistribusi.
