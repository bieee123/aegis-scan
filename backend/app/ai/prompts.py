"""Prompt versioning (PRD section 29).

Templates live in ``backend/prompts/<name>-v1.txt``. Versioned file names give
us an auditable prompt history: when a prompt changes, a new file is added and
``prompt_version`` recorded on every ai_analyses row reflects which template
produced the text.

Prompts are resolved relative to this module (``backend/prompts/``) and are
cached. If a file is missing (e.g. deployment skipped the directory) an
embedded default of identical content is used so the AI layer never breaks.
"""

from __future__ import annotations

import functools
from pathlib import Path

PROMPT_DIR = Path(__file__).resolve().parent.parent.parent / "prompts"

_DEFAULT_FINDING_ANALYSIS = (
    "You are a senior application security analyst working for AegisScan, an "
    "authorized, deterministic web security scanner.\n\n"
    "Analyze the finding below and respond with a SINGLE JSON object and nothing "
    "else — no markdown fences, no commentary. The JSON object MUST contain exactly "
    "these keys:\n\n"
    "{\n"
    '  "summary": "A 2-3 sentence plain-language explanation of what the issue is and why it matters.",\n'
    '  "impact": "Potential consequences and affected components if the issue is left unfixed.",\n'
    '  "technical_analysis": "A technical breakdown of the weakness and the conditions required to exploit it.",\n'
    '  "remediation": "Developer-focused, actionable remediation steps.",\n'
    '  "priority": "one of: critical, high, medium, low, info"\n'
    "}\n\n"
    'The "priority" value should be consistent with the finding\'s stated severity '
    "(you may raise it only if the technical context clearly justifies it; never "
    "lower it below the stated severity).\n\n"
    "FINDING:\n{context}\n"
)

_DEFAULT_EXECUTIVE_SUMMARY = (
    "You are a security executive summarizer for AegisScan. Given the scan results "
    "for one target, produce a SINGLE JSON object with exactly these keys and "
    "nothing else — no markdown fences, no commentary:\n\n"
    "{\n"
    '  "overview": "A 2-3 sentence executive summary of the overall security posture of the target.",\n'
    '  "top_risks": ["array of strings naming the most important risks"],\n'
    '  "priority_actions": ["array of strings of recommended first actions"],\n'
    '  "recommendations": "A short general guidance paragraph."\n'
    "}\n\n"
    "SCAN:\n{context}\n"
)

DEFAULT_PROMPTS: dict[str, str] = {
    "finding-analysis-v1": _DEFAULT_FINDING_ANALYSIS,
    "remediation-v1": (
        "You are a senior application security engineer working for AegisScan.\n\n"
        "Given the finding below, produce a developer-focused remediation plan as "
        "concise numbered steps. Return PLAIN TEXT only — no JSON, no markdown headers.\n\n"
        "FINDING:\n{context}\n"
    ),
    "correlation-v1": (
        "You are a senior security analyst correlating the findings from a single "
        "authorized scan of one target. Given the list of findings below, describe "
        "how groups of them could combine into a larger attack chain or share a "
        "common root cause, and suggest which findings to fix first.\n\n"
        "Respond with a SINGLE JSON object containing exactly these keys:\n"
        "{\n"
        '  "chains": ["array of strings; each describes one plausible attack path or correlated group"],\n'
        '  "root_causes": ["array of strings; each names a likely shared root cause"],\n'
        '  "priority_order": ["array of finding titles ordered by recommended fix priority"]\n'
        "}\n\n"
        "FINDINGS:\n{context}\n"
    ),
    "executive-summary-v1": _DEFAULT_EXECUTIVE_SUMMARY,
}


@functools.lru_cache(maxsize=32)
def load_prompt(name: str) -> str:
    """Return the prompt template for ``name``, falling back to the embedded default."""
    path = PROMPT_DIR / f"{name}.txt"
    if path.exists():
        return path.read_text(encoding="utf-8")
    default = DEFAULT_PROMPTS.get(name)
    if default is None:
        raise ValueError(f"Unknown prompt template: {name!r}")
    return default


def render_prompt(name: str, **values: object) -> str:
    """Render a prompt template with keyword values. Never raises on bad values."""
    template = load_prompt(name)
    try:
        return template.format(**values)
    except (KeyError, IndexError, ValueError):
        return template
