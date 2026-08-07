"""Rule-based fallback provider (PRD section 25).

Deterministic, reliable security information — it does NOT try to imitate an
LLM. Given a finding, it selects a rule by category (with a generic default)
and renders explanation / impact / analysis / remediation text. The output is
routed through the same JSON schema validator as real LLM output, so the rest
of the pipeline cannot tell the difference.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from app.ai.base import AIProvider, FindingContext, ProviderInfo, ProviderResponse, SummaryContext


@dataclass(frozen=True)
class Rule:
    why: str
    impact: str
    analysis: str
    remediation: str


GENERIC_RULE = Rule(
    why="The detected issue is a security-relevant condition that should be reviewed.",
    impact="If left unaddressed it may be exploited by an attacker or violate the target's "
    "security policy.",
    analysis="The issue falls under the '{category}' category with {severity} severity. "
    "Confirm the finding against the evidence and the affected endpoint before deploying fixes.",
    remediation="Review the affected component, reproduce the condition against a test "
    "environment, apply the recommended security controls, and re-run the scan to verify.",
)

RULES: dict[str, Rule] = {
    "security_headers": Rule(
        why="A security hardening header is missing, present but disabled, or misconfigured.",
        impact="The browser/HTTP client is not given instructions that mitigate common attacks "
        "(clickjacking, MIME sniffing, mixed content, or script injection).",
        analysis="HTTP security headers are a defense-in-depth layer. The response is missing or "
        "misapplying a header that the scan expected based on the target's content type.",
        remediation="Add the missing header with a restrictive value (e.g. Content-Security-Policy, "
        "Strict-Transport-Security, X-Content-Type-Options) on all responses, and verify it "
        "survives redirects.",
    ),
    "cookies": Rule(
        why="A cookie is set without the required security attributes.",
        impact="The cookie can be transmitted over plain HTTP or read by script, increasing the "
        "risk of session hijacking and CSRF-style attacks.",
        analysis="Cookies that handle authentication or sensitive state should set Secure, "
        "HttpOnly, and an appropriate SameSite policy.",
        remediation="Set Secure and HttpOnly on session cookies, apply SameSite (Lax or Strict), "
        "and review the cookie's scope and lifetime.",
    ),
    "transport_security": Rule(
        why="Transport security for the target is weak or misconfigured.",
        impact="Traffic may be readable or modifiable in transit, or users may be downgraded to "
        "plaintext HTTP.",
        analysis="The target serves content over cleartext HTTP or lacks HSTS, allowing "
        "man-in-the-middle interception.",
        remediation="Serve everything over HTTPS, enable HTTP Strict Transport Security once HTTPS "
        "is confirmed, and redirect HTTP to HTTPS.",
    ),
    "cors": Rule(
        why="CORS policy is overly permissive or misconfigured.",
        impact="A malicious origin may be able to read responses that contain sensitive data.",
        analysis="The Access-Control-Allow-Origin (and credentials) configuration accepts origins "
        "that should not be trusted.",
        remediation="Restrict Access-Control-Allow-Origin to a fixed allow-list, never echo "
        "arbitrary origins alongside credentials, and validate Origin server-side.",
    ),
    "technology": Rule(
        why="The target discloses its technology stack.",
        impact="Disclosed technologies help an attacker focus on known vulnerabilities for those "
        "components.",
        analysis="Server and framework banners are exposed in headers or page content.",
        remediation="Remove or obfuscate verbose version banners in headers and error pages, and "
        "keep all exposed components patched.",
    ),
    "xss": Rule(
        why="Cross-site scripting — user input is reflected or rendered without proper encoding.",
        impact="An attacker can execute script in a victim's browser session, steal tokens, or "
        "modify page content.",
        analysis="Untrusted input reaches an HTML/attribute/JS context without context-aware "
        "encoding.",
        remediation="Apply context-aware output encoding, validate input against an allow-list, "
        "and set a strict Content-Security-Policy.",
    ),
    "sqli": Rule(
        why="SQL injection — input is concatenated into a SQL statement.",
        impact="An attacker may read, modify, or delete database records, and in some cases gain "
        "code execution.",
        analysis="A query is built with unsanitized user input instead of parameterized queries.",
        remediation="Use parameterized queries / prepared statements, apply least-privilege DB "
        "accounts, and validate input.",
    ),
    "rce": Rule(
        why="Remote code execution — the target may execute attacker-controlled code.",
        impact="Full compromise of the affected application or host.",
        analysis="An unsafe deserialization, template, or command path allows attacker input to "
        "reach an execution context.",
        remediation="Patch the vulnerable component immediately, restrict execution contexts, and "
        "validate all input that reaches sinks.",
    ),
    "ssrf": Rule(
        why="Server-side request forgery — the server fetches attacker-controlled URLs.",
        impact="Internal services, metadata endpoints, and private network resources may be "
        "reachable from the server.",
        analysis="User input influences an outbound request target without allow-list or "
        "DNS-zone validation.",
        remediation="Validate and allow-list outbound fetch targets, block private/loopback "
        "addresses, and use egress firewalls.",
    ),
    "misconfiguration": Rule(
        why="The target is configured insecurely.",
        impact="Sensitive behavior or data may be exposed through an avoidable configuration "
        "issue.",
        analysis="A configuration deviates from the secure baseline expected for this service.",
        remediation="Apply the documented secure configuration baseline and verify with a re-scan.",
    ),
    "default-login": Rule(
        why="A default or well-known credential may be accepted.",
        impact="The service may be accessible with publicly documented credentials.",
        analysis="The target responds as expected for default credentials for this product.",
        remediation="Force unique credentials on deployment, rotate any default passwords, and "
        "disable default accounts.",
    ),
    "exposure": Rule(
        why="A sensitive endpoint, directory, or file is publicly exposed.",
        impact="Potentially sensitive data may be accessible without authentication.",
        analysis="The scan matched a known sensitive path or information-disclosure signature.",
        remediation="Restrict access to the exposed resource with authentication and "
        "authorization, and remove it if not required.",
    ),
    "secrets": Rule(
        why="A secret or credential may be present in the response or source.",
        impact="Exposed credentials can be used to access other systems or services.",
        analysis="A secret-shaped value (API key, token, password) was detected in the response "
        "content or headers.",
        remediation="Rotate the exposed credential, remove it from any public surface, and add a "
        "scan/CI check to prevent recurrence.",
    ),
    "info_leak": Rule(
        why="Sensitive information is disclosed in responses or errors.",
        impact="Attackers can use leaked details (versions, paths, stack traces) to refine attacks.",
        analysis="Detailed error messages, debug output, or internal details are returned to "
        "unprivileged clients.",
        remediation="Return generic error pages, redact internal details, and disable debug "
        "output in production.",
    ),
    "weak-auth": Rule(
        why="Authentication or session management is weak.",
        impact="Accounts or sessions may be more easily compromised.",
        analysis="The observed authentication behavior does not meet the baseline for the "
        "service.",
        remediation="Enforce strong password/account policies, multi-factor authentication where "
        "possible, and secure session handling.",
    ),
    "open-redirect": Rule(
        why="A redirect endpoint forwards to attacker-controlled locations.",
        impact="Users can be redirected to phishing or malicious sites.",
        analysis="A URL parameter is used as a redirect destination without validation.",
        remediation="Only allow redirects to an internal allow-list or relative paths, and "
        "validate the target before redirecting.",
    ),
}

SEVERITY_PRIORITY = {"critical": "critical", "high": "high", "medium": "medium", "low": "low", "info": "info"}


def _rule_for(category: str) -> Rule:
    key = category.strip().lower()
    return RULES.get(key, GENERIC_RULE)


def _severity(context: FindingContext) -> str:
    return SEVERITY_PRIORITY.get(context.severity, "info")


class RuleBasedProvider(AIProvider):
    name = "rule_based"
    kind = "rule_based"
    model = None

    @property
    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, kind=self.kind, model=None)

    async def analyze_finding(self, prompt: str, context: FindingContext) -> ProviderResponse:
        rule = _rule_for(context.category)
        severity = _severity(context)
        payload = {
            "summary": f"{rule.why} ({context.title}).",
            "impact": rule.impact,
            "technical_analysis": rule.analysis.format(
                category=context.category, severity=severity
            ),
            "remediation": rule.remediation,
            "priority": severity,
        }
        return ProviderResponse(content=json.dumps(payload))

    async def generate_summary(self, prompt: str, context: SummaryContext) -> ProviderResponse:
        if context.findings:
            risk_counts: dict[str, int] = {}
            for f in context.findings:
                risk_counts[f["severity"]] = risk_counts.get(f["severity"], 0) + 1
            overview = (
                f"Automated scan of {context.target_url} completed with security score "
                f"{context.security_score if context.security_score is not None else 'N/A'}. "
                f"Findings: {risk_counts}."
            )
            top_risks = [f"{f['severity']}: {f['title']}" for f in context.findings[:3]]
            actions = [
                "Prioritize and remediate critical and high severity findings first.",
                "Re-run the scan after fixes to confirm remediation.",
            ]
            recommendations = (
                "Address the highest-severity findings, review the affected endpoints, and "
                "establish a regular scanning cadence to prevent regressions."
            )
        else:
            overview = (
                f"Automated scan of {context.target_url} completed with security score "
                f"{context.security_score if context.security_score is not None else 'N/A'} "
                "and no significant findings were reported."
            )
            top_risks = []
            actions = ["Continue monitoring the target with periodic scans."]
            recommendations = "No critical issues found; maintain a routine scanning schedule."
        payload = {
            "overview": overview,
            "top_risks": top_risks,
            "priority_actions": actions,
            "recommendations": recommendations,
        }
        return ProviderResponse(content=json.dumps(payload))

    async def generate_remediation(self, prompt: str, context: FindingContext) -> ProviderResponse:
        rule = _rule_for(context.category)
        return ProviderResponse(content=rule.remediation)
