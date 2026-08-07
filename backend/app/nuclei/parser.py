"""Nuclei JSONL result parser (PRD section 16).

Nuclei emits one JSON object per matched result when run with `-jsonl`. The
parser maps each entry onto the canonical normalized finding shape so the rest
of the pipeline is scanner-agnostic.

Evidence is kept metadata-only (template, matcher, matched-at, extractor, IP)
with a truncated response snippet, so preview mode never exposes payloads and
full mode stays small.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Iterable
from urllib.parse import urlparse

from app.rules.severity import normalize_severity
from app.scanners.normalization import FindingData

logger = logging.getLogger("aegisscan.nuclei.parser")

RESPONSE_SNIPPET_LIMIT = 1000


def parse_nuclei_jsonl(lines: Iterable[str]) -> list[FindingData]:
    """Parse nuclei `-jsonl` output into normalized findings.

    Malformed or non-object lines are skipped defensively — nuclei may emit
    progress/error lines even with `-silent`.
    """
    findings: list[FindingData] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        finding = entry_to_finding(entry)
        if finding is not None:
            findings.append(finding)
    return findings


def _endpoint_from_url(matched_at: str | None, host: str | None) -> str:
    url = matched_at or host
    if not url:
        return "/"
    try:
        parsed = urlparse(url if "://" in url else f"http://{url}")
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"
        return path
    except ValueError:
        return "/"


def _truncate_response(response: Any) -> str | None:
    if not response:
        return None
    if isinstance(response, list):
        text = "\n".join(str(chunk) for chunk in response)
    else:
        text = str(response)
    return text[:RESPONSE_SNIPPET_LIMIT]


def entry_to_finding(entry: dict[str, Any]) -> FindingData | None:
    """Convert a single nuclei JSONL entry to a FindingData (None if unusable)."""
    template_id = entry.get("template-id") or entry.get("template_id")
    info = entry.get("info") or {}
    if not isinstance(info, dict):
        info = {}

    title = info.get("name") or template_id
    if not title:
        return None

    raw_severity = normalize_severity(info.get("severity")) or "info"
    tags = info.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    tags = [t for t in tags if isinstance(t, str)]

    classification = info.get("classification") or {}
    if not isinstance(classification, dict):
        classification = {}
    cvss_vector = classification.get("cvss-metrics") or classification.get("cvss_metrics")
    cvss_score = classification.get("cvss-score") or classification.get("cvss_score")
    if cvss_score is not None:
        try:
            cvss_score = round(float(cvss_score), 1)
        except (TypeError, ValueError):
            cvss_score = None

    matched_at = entry.get("matched-at") or entry.get("matched_at")
    host = entry.get("host")
    references = info.get("reference") or []
    if isinstance(references, str):
        references = [references]

    evidence: dict[str, Any] = {
        "template_id": template_id,
        "template": entry.get("template"),
        "matcher_name": entry.get("matcher-name"),
        "matched_at": matched_at,
        "host": host,
        "ip": entry.get("ip"),
        "type": entry.get("type"),
    }
    response_snippet = _truncate_response(entry.get("response"))
    if response_snippet:
        evidence["response_snippet"] = response_snippet
    if entry.get("extractor"):
        evidence["extractor"] = entry.get("extractor")
    if entry.get("request"):
        evidence["request"] = str(entry.get("request"))[:RESPONSE_SNIPPET_LIMIT]

    # Deterministic confidence: a confirmed template match is high confidence;
    # informational detections (tech fingerprinting, etc.) are medium so they
    # never dominate the security score.
    confidence = "high" if raw_severity != "info" else "medium"

    return FindingData(
        title=title,
        category=(tags[0] if tags else template_id or "nuclei"),
        severity=raw_severity,
        confidence=confidence,
        source="nuclei",
        target=matched_at or host or "",
        endpoint=_endpoint_from_url(matched_at, host),
        evidence=evidence,
        description=info.get("description"),
        remediation=info.get("remediation"),
        references=list(references),
        cvss_vector=cvss_vector,
        cvss_score=cvss_score,
    )
