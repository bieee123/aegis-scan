# AegisScan Security

_Stub — full hardening lands in Sprint 5. Base controls from Sprint 1._

## In place (Sprint 1)

- **SSRF guard (base):** targets resolving to private/reserved IPs are rejected
  before scanning (`app/services/target_validation.py`, `app/scanners/http_client.py`).
  Configurable allowlist for local dev via `SCAN_ALLOW_PRIVATE` (default `false`).
  Post-redirect re-validation is a Sprint 5 item.
- **Command injection:** all scanners use Python libraries (httpx, dnspython,
  ssl) — no shell execution in Sprint 1.
- **Secrets:** `.env` is git-ignored; only `.env.example` is committed.
- **Authorization gate:** a target cannot be scanned until
  `authorization_confirmed = true` (FR-002); confirmations are logged.

## Planned (Sprint 5)

Redirect re-validation, rate limiting (incl. per-anonymous-session), scanner
isolation, structured logging with redaction, observability metrics, failure
injection test suite, production deployment.
