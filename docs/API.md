# AegisScan API

_Stub — Sprint 1 endpoints only; expanded with auth/ownership checks in Sprint 4._

Base path: `/api/v1`

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service health |
| POST | `/targets` | Create a target (requires `authorization_confirmed: true`) |
| GET | `/targets/{id}` | Get a target |
| POST | `/targets/{id}/authorize` | Confirm authorization for a target |
| POST | `/scans` | Start a scan (runs synchronously in Sprint 1) |
| GET | `/scans/{id}` | Get a scan |
| GET | `/scans/{id}/findings` | List a scan's findings |
| GET | `/scans/{id}/report` | Full scan report (findings + recon) |

Interactive docs: `http://localhost:8000/docs`.

## Note on ownership

`POST /scans` accepts `user_id` and/or `anonymous_session_id`. Sprint 4 adds
real auth; ownership enforcement and the anonymous-scan claim endpoint are added
there.
