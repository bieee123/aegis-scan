"""TechnologyScanner — technology fingerprinting (PRD section 11, Technology row).

Detects web server, frameworks, CMS, frontend frameworks, common libraries, and
CDN indicators from response headers and page content. Output is recon (and
informational findings when a technology is confidently identified).
"""

from __future__ import annotations

import re
from typing import Any

from app.scanners.base import Scanner, ScanResult
from app.scanners.http_client import fetch_page
from app.scanners.normalization import FindingData
from app.services.target_validation import ValidatedTarget

BODY_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (re.compile(r"wordpress", re.I), "WordPress", "cms"),
    (re.compile(r"wp-content", re.I), "WordPress", "cms"),
    (re.compile(r"drupal", re.I), "Drupal", "cms"),
    (re.compile(r"joomla", re.I), "Joomla", "cms"),
    (re.compile(r"__next", re.I), "Next.js", "frontend_framework"),
    (re.compile(r"__nuxt", re.I), "Nuxt.js", "frontend_framework"),
    (re.compile(r"data-reactroot", re.I), "React", "frontend_framework"),
    (re.compile(r"ng-app|ng-version", re.I), "Angular", "frontend_framework"),
    (re.compile(r"vue\.js|__vue__", re.I), "Vue.js", "frontend_framework"),
    (re.compile(r"bootstrap", re.I), "Bootstrap", "frontend_library"),
    (re.compile(r"jquery", re.I), "jQuery", "frontend_library"),
    (re.compile(r"laravel", re.I), "Laravel", "backend_framework"),
    (re.compile(r"csrf-token", re.I), "Laravel", "backend_framework"),
    (re.compile(r"django", re.I), "Django", "backend_framework"),
    (re.compile(r"rails", re.I), "Ruby on Rails", "backend_framework"),
    (re.compile(r"express", re.I), "Express", "backend_framework"),
    (re.compile(r"next\.js", re.I), "Next.js", "frontend_framework"),
]

HEADER_PATTERNS: dict[str, list[tuple[re.Pattern[str], str, str]]] = {
    "server": [
        (re.compile(r"nginx", re.I), "Nginx", "web_server"),
        (re.compile(r"apache", re.I), "Apache", "web_server"),
        (re.compile(r"cloudflare", re.I), "Cloudflare", "cdn"),
        (re.compile(r"openresty", re.I), "OpenResty", "web_server"),
        (re.compile(r"iis", re.I), "IIS", "web_server"),
        (re.compile(r"caddy", re.I), "Caddy", "web_server"),
    ],
    "x-powered-by": [
        (re.compile(r"php", re.I), "PHP", "language"),
        (re.compile(r"asp\.net", re.I), "ASP.NET", "backend_framework"),
        (re.compile(r"express", re.I), "Express", "backend_framework"),
        (re.compile(r"django", re.I), "Django", "backend_framework"),
    ],
    "x-aspnet-version": [(re.compile(r".*", re.I), "ASP.NET", "backend_framework")],
    "cf-ray": [(re.compile(r".*", re.I), "Cloudflare", "cdn")],
    "cf-cache-status": [(re.compile(r".*", re.I), "Cloudflare", "cdn")],
}


class TechnologyScanner(Scanner):
    name = "technology"
    version = "0.1.0"

    async def scan(self, target: ValidatedTarget, options: dict[str, Any] | None = None) -> ScanResult:
        options = options or {}
        result = ScanResult(scanner_name=self.name)

        snapshot = options.get("http_snapshot", {}).get(target.url)
        if snapshot is None:
            snapshot = await fetch_page(target.url)

        if snapshot.error:
            result.error = snapshot.error
            return result

        technologies: dict[str, dict[str, Any]] = {}
        seen: set[str] = set()

        def add_tech(name: str, category: str, confidence: str, source: str) -> None:
            key = name.lower()
            if key not in seen:
                seen.add(key)
                technologies[name] = {
                    "name": name,
                    "category": category,
                    "confidence": confidence,
                    "source": source,
                }

        for header, patterns in HEADER_PATTERNS.items():
            value = snapshot.headers.get(header)
            if not value:
                continue
            for pattern, tech, category in patterns:
                if pattern.search(value):
                    add_tech(tech, category, "high", header)

        body = snapshot.text[:100_000]
        for pattern, tech, category in BODY_PATTERNS:
            if pattern.search(body):
                add_tech(tech, category, "medium", "body")

        if snapshot.headers.get("server"):
            add_tech(
                snapshot.headers["server"].split("/")[0].strip(),
                "web_server",
                "medium",
                "server",
            )

        result.recon = {"technologies": technologies}

        for tech in technologies.values():
            result.findings.append(
                FindingData(
                    title=f"Technology detected: {tech['name']}",
                    category="technology",
                    severity="info",
                    confidence=tech["confidence"],
                    source=self.name,
                    target=target.url,
                    endpoint=snapshot.final_url,
                    evidence=tech,
                    description=(
                        f"Identified {tech['name']} ({tech['category']}) from {tech['source']}."
                    ),
                    impact="Technology disclosure helps attackers focus their efforts.",
                    remediation=(
                        "Review whether verbose technology banners should be removed from "
                        "headers and responses."
                    ),
                )
            )

        return result
