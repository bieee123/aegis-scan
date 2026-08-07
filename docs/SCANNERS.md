# AegisScan Scanners

_Stub — Sprint 1 scanners documented; expanded as tools are added._

## Interface (PRD §9)

```python
class Scanner:
    name: str
    version: str
    async def scan(self, target, options) -> ScanResult  # -> normalized findings
```

## Sprint 1 scanners

| Scanner | Module | Checks |
|---|---|---|
| HTTP | `app/scanners/http.py` | status, headers, title, redirect chain, plain-HTTP exposure |
| DNS | `app/scanners/dns.py` | A, AAAA, CNAME, MX, TXT, NS |
| TLS | `app/scanners/tls.py` | reachability, expiry, hostname match, weak versions |
| Headers | `app/scanners/headers.py` | core OWASP security headers + basic value checks |
| Cookies | `app/scanners/cookies.py` | Secure, HttpOnly, SameSite, Domain scope |
| CORS | `app/scanners/cors.py` | origin reflection + credentials (context-aware) |
| Technology | `app/scanners/technology.py` | server, frameworks, CMS, CDN indicators |

## Registration & profiles

Scanners are registered in `app/scanners/registry.py`. Profiles (`quick`,
`standard`) select which scanners run; Nuclei joins `standard` in Sprint 2.

## Normalization & dedup (PRD §17, §18)

Every scanner returns `FindingData`; `app/scanners/normalization.py` maps to the
canonical finding shape and fingerprints with
`sha256(title + category + target + endpoint + relevant_parameter)`.
`deduplicate()` collapses cross-scanner duplicates before persistence.
