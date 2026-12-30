# FR-010 — AI Analysis Pipeline

| Field | Value |
|---|---|
| **ID** | FR-010 |
| **Status** | Implemented |
| **Area** | Backend |
| **References** | PRD §22–30 · `backend/app/ai/`, `backend/app/services/ai_pipeline.py` |

## Summary

AI enhances deterministic scan results with finding analyses and an executive summary. Provider abstraction + fallback chain + deterministic rule-based provider guarantee that AI failure never breaks a scan — every scan gets analysis.

## Actors & User Story

- **Actor:** system, user
- **Story:** Sebagai user, saya mendapat penjelasan temuan dan ringkasan eksekutif; jika provider AI gagal, saya tetap mendapat analisis rule-based.

## Functional Requirements

| ID | Requirement |
|---|---|
| FR-010-01 | Layer AI memakai abstraksi provider (`openai`, `anthropic`, `openrouter`, `groq`, `ollama`, `rule_based`). |
| FR-010-02 | Provider dicoba berurutan sesuai konfigurasi; retry pada provider transient sebelum pindah. |
| FR-010-03 | `RuleBasedProvider` selalu jadi fallback terakhir — analisis tidak pernah kosong. |
| FR-010-04 | Prompt terpusat di `ai/prompts.py` dan hasil divalidasi (`ai/validation.py`). |
| FR-010-05 | Pipeline menghasilkan analisis per finding dan `executive_summary` per scan. |
| FR-010-06 | Status AI scan ditandai (`ai_mode`) sesuai provider yang berhasil (AI vs rule-based). |
| FR-010-07 | Usage per `(provider, model)` dicatat ke `ai_provider_usage` untuk observability (FR-033). |
| FR-010-08 | Konfigurasi AI (enabled, provider order, retries, timeout, max tokens, prompt versions) dibaca dari settings. |

## Acceptance Criteria

- [ ] Scan selesai selalu punya minimal narrative rule-based meski semua provider AI mati.
- [ ] Fallback chain berpindah provider saat error/timeout sesuai urutan.
- [ ] Analisis AI tampil di tab AI Analysis dan per finding.
- [ ] Usage tiap provider tercatat.

## Technical Reference

- **API:** `GET /api/v1/scans/{scan_id}/ai-status` → `AiStatusOut`; `GET /api/v1/scans/{scan_id}/findings/{finding_id}/ai-analysis`; `GET /api/v1/ai/status`
- **Code:** `ai/base.py`, `ai/manager.py`, `ai/context.py`, `ai/prompts.py`, `ai/validation.py`, `ai/providers/*`, `services/ai_pipeline.py`, `models/ai.py`
- **UI:** `scan-detail.tsx` (tab AI Analysis, kartu Executive summary), `finding-detail.tsx` (AI analysis block), `teaser-card.tsx`

## Edge Cases & Errors

- Semua provider gagal → fallback rule-based; status scan tetap selesai.
- Output AI tidak valid → validasi menolak / fallback ke narrative aman.
- Timeout provider → retry transient lalu pindah provider.

## Out of Scope

- Agentic actions (AI menjalankan aksi) — roadmap v1.3.0+.
- Streaming percakapan Copilot — roadmap v1.3.0.
