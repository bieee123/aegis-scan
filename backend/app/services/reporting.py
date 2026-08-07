"""Report generation (PRD section 47).

Produces the three owner-only report formats for a completed scan:
- Web report â€” interactive HTML.
- JSON report â€” machine-readable full dump.
- PDF report â€” cover, executive summary, security score, risk distribution,
  top findings, detailed findings, technology stack, security headers, TLS,
  recommendations, and scan metadata.

All functions here are synchronous, deterministic report builders; routes call
them after loading the scan, findings, and AI analyses.
"""

from __future__ import annotations

import html
import json
from datetime import datetime, timezone
from typing import Any

from app.models import AiAnalysis, Finding, Scan

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


def build_recon_teaser(recon: dict[str, Any] | None) -> dict[str, Any] | None:
    """Extract the safe, high-level recon subset for public previews."""
    if not recon:
        return None

    teaser: dict[str, Any] = {}
    http = recon.get("http") or {}
    if http.get("url"):
        for key in (
            "url",
            "final_url",
            "status_code",
            "server",
            "title",
            "content_type",
            "response_time_ms",
        ):
            if http.get(key) is not None:
                teaser[key] = http[key]

    technology = recon.get("technology") or {}
    technologies = technology.get("technologies") or {}
    if technologies:
        teaser["technologies"] = sorted(technologies.keys())

    return teaser or None


def build_report_data(
    scan: Scan,
    findings: list[Finding],
    analyses: list[AiAnalysis],
    target_url: str,
) -> dict[str, Any]:
    """Assemble the full report payload shared by all report formats."""
    sorted_findings = sorted(
        findings, key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.title or "")
    )
    summary = next(
        (a for a in analyses if a.analysis_type == "executive_summary"), None
    )
    finding_analyses = {a.finding_id: a for a in analyses if a.finding_id}

    return {
        "meta": {
            "report_version": "1.0",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "scan_id": scan.id,
            "target_url": target_url,
            "profile": scan.profile.value if hasattr(scan.profile, "value") else str(scan.profile),
            "status": scan.status.value if hasattr(scan.status, "value") else str(scan.status),
            "security_score": scan.security_score,
            "ai_mode": scan.ai_mode,
            "started_at": scan.started_at.isoformat() if scan.started_at else None,
            "completed_at": scan.completed_at.isoformat() if scan.completed_at else None,
        },
        "executive_summary": {
            "overview": summary.summary if summary else None,
            "recommendations": summary.remediation if summary else None,
        },
        "recon": scan.recon,
        "severity_counts": _severity_counts(findings),
        "findings": [
            {
                "id": f.id,
                "title": f.title,
                "category": f.category,
                "severity": f.severity,
                "confidence": f.confidence,
                "source": f.source,
                "description": f.description,
                "impact": f.impact,
                "evidence": f.evidence,
                "remediation": f.remediation,
                "cvss_score": f.cvss_score,
                "cvss_vector": f.cvss_vector,
                "analysis": {
                    "summary": finding_analyses[f.id].summary if f.id in finding_analyses else None,
                    "impact": finding_analyses[f.id].impact if f.id in finding_analyses else None,
                    "technical_analysis": (
                        finding_analyses[f.id].technical_analysis if f.id in finding_analyses else None
                    ),
                    "remediation": (
                        finding_analyses[f.id].remediation if f.id in finding_analyses else None
                    ),
                    "provider": finding_analyses[f.id].provider if f.id in finding_analyses else None,
                },
            }
            for f in sorted_findings
        ],
    }


def _severity_counts(findings: list[Finding]) -> dict[str, int]:
    counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    return counts


def build_json_report(data: dict[str, Any]) -> str:
    """Serialize the report as JSON for machine consumption."""
    return json.dumps(data, indent=2, default=str)


def build_web_report_html(data: dict[str, Any]) -> str:
    """Render an interactive standalone HTML report (PRD section 47)."""
    meta = data["meta"]
    findings = data["findings"]
    counts = data["severity_counts"]

    rows = []
    for f in findings:
        analysis = f.get("analysis") or {}
        rows.append(
            f"""
            <article class="finding" data-severity="{html.escape(f['severity'])}">
              <div class="finding-head">
                <span class="badge sev-{html.escape(f['severity'])}">{html.escape(f['severity'])}</span>
                <h3>{html.escape(f['title'] or '')}</h3>
              </div>
              <p class="meta">{html.escape(f['source'] or '')} Â· {html.escape(f['category'] or '')} Â· {html.escape(f['confidence'] or '')} confidence{f' Â· CVSS {f["cvss_score"]}' if f.get('cvss_score') else ''}</p>
              <p>{html.escape(f['description'] or '')}</p>
              <details><summary>Remediation</summary><p>{html.escape(f['remediation'] or '')}</p></details>
              <details><summary>Evidence</summary><pre>{html.escape(json.dumps(f.get('evidence'), indent=2, default=str) if f.get('evidence') else '')}</pre></details>
              {f'<details class="ai"><summary>AI Analysis ({html.escape(analysis.get("provider") or "")})</summary><p>{html.escape(analysis.get("summary") or "")}</p><p>{html.escape(analysis.get("technical_analysis") or "")}</p></details>' if analysis.get('summary') else ''}
            </article>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>AegisScan Report — {html.escape(meta['target_url'])}</title>
<style>
  body {{ font-family: -apple-system, 'Segoe UI', Roboto, sans-serif; margin: 0; background: #f6f8fa; color: #1f2328; }}
  header {{ background: #101828; color: #fff; padding: 32px 40px; }}
  header h1 {{ margin: 0 0 4px; font-size: 22px; }}
  header .score {{ font-size: 40px; font-weight: 700; margin: 12px 0 4px; }}
  .wrap {{ max-width: 920px; margin: 0 auto; padding: 24px 16px 80px; }}
  .grid {{ display: flex; gap: 16px; flex-wrap: wrap; margin: 20px 0; }}
  .stat {{ background: #fff; border: 1px solid #e1e4e8; border-radius: 8px; padding: 16px; flex: 1 1 140px; }}
  .stat b {{ font-size: 26px; display: block; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; color: #fff; font-size: 12px; text-transform: uppercase; }}
  .sev-critical {{ background: #b91c1c; }} .sev-high {{ background: #ea580c; }}
  .sev-medium {{ background: #ca8a04; }} .sev-low {{ background: #16a34a; }} .sev-info {{ background: #64748b; }}
  .finding {{ background: #fff; border: 1px solid #e1e4e8; border-radius: 8px; padding: 16px 20px; margin: 12px 0; }}
  .finding-head {{ display: flex; align-items: center; gap: 12px; }}
  .finding h3 {{ margin: 0; font-size: 17px; }}
  .meta {{ color: #57606a; font-size: 13px; }}
  details {{ margin-top: 8px; }}
  pre {{ background: #0d1117; color: #e6edf3; padding: 12px; border-radius: 6px; overflow: auto; }}
  .ai summary {{ color: #7c3aed; }}
  .exec {{ background: #fff; border: 1px solid #e1e4e8; border-radius: 8px; padding: 20px; margin: 20px 0; }}
</style>
</head>
<body>
<header>
  <h1>AegisScan Security Report</h1>
  <p>{html.escape(meta['target_url'])} Â· {html.escape(meta['profile'])} profile Â· {html.escape(meta['status'])}</p>
  <div class="score">Security Score: {meta['security_score'] if meta['security_score'] is not None else 'N/A'}/100</div>
  <p>{html.escape(meta['ai_mode'] or '')} Â· generated {html.escape(meta['generated_at'])}</p>
</header>
<div class="wrap">
  <div class="grid">
    <div class="stat"><b>{counts['critical']}</b> Critical</div>
    <div class="stat"><b>{counts['high']}</b> High</div>
    <div class="stat"><b>{counts['medium']}</b> Medium</div>
    <div class="stat"><b>{counts['low']}</b> Low</div>
    <div class="stat"><b>{counts['info']}</b> Info</div>
    <div class="stat"><b>{len(findings)}</b> Total findings</div>
  </div>
  <div class="exec">
    <h2>Executive Summary</h2>
    <p>{html.escape(data['executive_summary']['overview'] or 'No executive summary available.')}</p>
    <p>{html.escape(data['executive_summary']['recommendations'] or '')}</p>
  </div>
  <h2>Findings</h2>
  {''.join(rows)}
</div>
</body>
</html>
"""


def build_pdf_report(data: dict[str, Any]) -> bytes:
    """Render the PDF report with reportlab (PRD section 47)."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    meta = data["meta"]
    counts = data["severity_counts"]
    findings = data["findings"]

    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle("AegisTitle", parent=styles["Title"], fontSize=24, spaceAfter=6)
    )
    styles.add(
        ParagraphStyle(
            "AegisScore",
            parent=styles["Normal"],
            fontSize=20,
            textColor=colors.HexColor("#101828"),
        )
    )
    styles.add(
        ParagraphStyle(
            "AegisSubtitle",
            parent=styles["Normal"],
            fontSize=11,
            textColor=colors.HexColor("#57606a"),
        )
    )
    styles.add(
        ParagraphStyle("AegisH2", parent=styles["Heading2"], spaceBefore=14, spaceAfter=6)
    )
    styles.add(
        ParagraphStyle(
            "AegisFindingTitle", parent=styles["Normal"], fontSize=11, spaceAfter=2
        )
    )

    story: list = []

    # Cover
    story.append(Spacer(1, 40 * mm))
    story.append(Paragraph("AegisScan Security Report", styles["AegisTitle"]))
    story.append(Spacer(1, 6 * mm))
    story.append(Paragraph(html.escape(meta["target_url"]), styles["Normal"]))
    story.append(
        Paragraph(
            f"Profile: {meta['profile']}  Â·  Status: {meta['status']}",
            styles["AegisSubtitle"],
        )
    )
    story.append(Spacer(1, 10 * mm))
    story.append(Paragraph(
        f"Security Score: {meta['security_score'] if meta['security_score'] is not None else 'N/A'} / 100",
        styles["AegisScore"],
    ))
    story.append(Spacer(1, 6 * mm))
    story.append(
        Paragraph(
            f"AI mode: {meta['ai_mode'] or 'AI UNAVAILABLE'}  Â·  Generated: {meta['generated_at']}",
            styles["AegisSubtitle"],
        )
    )
    story.append(PageBreak())

    # Executive summary
    story.append(Paragraph("Executive Summary", styles["AegisH2"]))
    story.append(Paragraph(
        html.escape(data["executive_summary"]["overview"] or "No executive summary available."),
        styles["Normal"],
    ))
    story.append(Spacer(1, 4 * mm))
    if data["executive_summary"].get("recommendations"):
        story.append(Paragraph(
            html.escape(data["executive_summary"]["recommendations"]), styles["Normal"]
        ))
    story.append(Spacer(1, 8 * mm))

    # Risk distribution
    story.append(Paragraph("Risk Distribution", styles["AegisH2"]))
    risk_rows = [["Severity", "Count"]]
    for severity in ("critical", "high", "medium", "low", "info"):
        risk_rows.append([severity, str(counts[severity])])
    risk_table = Table(risk_rows, colWidths=[60 * mm, 30 * mm])
    risk_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101828")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d0d7de")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    story.append(risk_table)
    story.append(Spacer(1, 8 * mm))

    # Technology stack + headers from recon
    recon = data["recon"] or {}
    tech = (recon.get("technology") or {}).get("technologies") or {}
    if tech:
        story.append(Paragraph("Technology Stack", styles["AegisH2"]))
        story.append(Paragraph(html.escape(", ".join(sorted(tech.keys()))), styles["Normal"]))
        story.append(Spacer(1, 6 * mm))
    http = recon.get("http") or {}
    headers = http.get("headers") or {}
    if headers:
        story.append(Paragraph("Security Headers", styles["AegisH2"]))
        header_rows = [["Header", "Value"]] + [[k, str(v)] for k, v in headers.items()]
        header_table = Table(header_rows, colWidths=[55 * mm, 75 * mm])
        header_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101828")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d0d7de")),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        story.append(header_table)
        story.append(Spacer(1, 8 * mm))
    if http.get("tls"):
        story.append(Paragraph("TLS Analysis", styles["AegisH2"]))
        story.append(Paragraph(html.escape(str(http.get("tls"))), styles["Normal"]))
        story.append(Spacer(1, 8 * mm))

    story.append(PageBreak())

    # Findings
    story.append(Paragraph("Findings", styles["AegisH2"]))
    for f in findings:
        analysis = f.get("analysis") or {}
        story.append(
            Paragraph(
                f"[{html.escape(f['severity'].upper())}] {html.escape(f['title'] or '')}",
                styles["Heading3"],
            )
        )
        story.append(
            Paragraph(
                f"{html.escape(f['source'] or '')} Â· {html.escape(f['category'] or '')} Â· "
                f"CVSS {f['cvss_score'] if f.get('cvss_score') is not None else 'N/A'}",
                styles["AegisSubtitle"],
            )
        )
        if f.get("description"):
            story.append(Paragraph(html.escape(f["description"]), styles["Normal"]))
        if f.get("remediation"):
            story.append(
                Paragraph(f"<b>Remediation:</b> {html.escape(f['remediation'])}", styles["Normal"])
            )
        if analysis.get("summary"):
            story.append(
                Paragraph(f"<b>AI:</b> {html.escape(analysis['summary'])}", styles["Normal"])
            )
        story.append(Spacer(1, 4 * mm))

    buffer = __import__("io").BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, title="AegisScan Report")
    doc.build(story)
    return buffer.getvalue()
