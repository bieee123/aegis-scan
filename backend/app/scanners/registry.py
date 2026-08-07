"""Scanner registry (PRD section 9/10).

Registers all available scanners so orchestration can select by scan profile.
"""

from __future__ import annotations

from app.models.scan import ScanProfile
from app.scanners.base import Scanner
from app.scanners.cookies import CookieScanner
from app.scanners.cors import CORSScanner
from app.scanners.dns import DNSScanner
from app.scanners.headers import HeaderScanner
from app.scanners.http import HTTPScanner
from app.scanners.nuclei import NucleiScanner
from app.scanners.technology import TechnologyScanner
from app.scanners.tls import TLSScanner

ALL_SCANNERS: list[Scanner] = [
    HTTPScanner(),
    DNSScanner(),
    TLSScanner(),
    HeaderScanner(),
    CookieScanner(),
    CORSScanner(),
    TechnologyScanner(),
    NucleiScanner(),
]

_BY_NAME: dict[str, Scanner] = {s.name: s for s in ALL_SCANNERS}

# Profile -> scanner names. Quick is the Sprint 1 set; Standard adds Nuclei
# (PRD FR-003). Cookie/CORS need the HTTP snapshot so they always run after or
# in parallel with HTTP.
PROFILE_SCANNERS: dict[ScanProfile, list[str]] = {
    ScanProfile.QUICK: ["http", "dns", "tls", "headers", "cookies", "cors", "technology"],
    ScanProfile.STANDARD: [
        "http",
        "dns",
        "tls",
        "headers",
        "cookies",
        "cors",
        "technology",
        "nuclei",
    ],
}


def get_scanner(name: str) -> Scanner:
    return _BY_NAME[name]


def scanners_for_profile(profile: ScanProfile) -> list[Scanner]:
    return [get_scanner(name) for name in PROFILE_SCANNERS[profile]]
