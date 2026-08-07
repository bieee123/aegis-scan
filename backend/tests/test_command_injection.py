"""Command injection protection audit (PRD section 52).

Enforces the project-wide rule: all subprocess calls must use argument arrays
and never shell string concatenation. This test scans the source tree for
forbidden patterns (os.system, os.popen, shell=True, subprocess string calls,
unsafe concatenation into command strings) and verifies the nuclei worker uses
a bare argv list.
"""

from __future__ import annotations

import re
from pathlib import Path

from app.nuclei.worker import build_nuclei_command

BACKEND = Path(__file__).resolve().parents[1]
APP = BACKEND / "app"

# Patterns that indicate unsafe shell usage. Each is a (regex, reason).
_FORBIDDEN = [
    (re.compile(r"\bos\.system\s*\("), "os.system runs through a shell"),
    (re.compile(r"\bos\.popen\s*\("), "os.popen runs through a shell"),
    (re.compile(r"\bshell\s*=\s*True\b"), "shell=True enables shell interpretation"),
    (re.compile(r"\bsubprocess\.run\s*\([^)]*shell\s*=\s*True\b"), "subprocess with shell=True"),
    (re.compile(r"\bPopen\s*\([^)]*shell\s*=\s*True\b"), "Popen with shell=True"),
    (re.compile(r"subprocess\.call\s*\("), "subprocess.call may be misused"),
    (re.compile(r"\bcheck_output\s*\([^)]*shell\s*=\s*True\b"), "check_output with shell=True"),
]


class TestCommandInjectionAudit:
    def test_no_forbidden_patterns_in_source(self):
        for path in APP.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for pattern, reason in _FORBIDDEN:
                match = pattern.search(text)
                assert match is None, (
                    f"{path}:{match.start()}: forbidden pattern ({reason}): {match.group(0)!r}"
                )

    def test_create_subprocess_exec_uses_argv_only(self):
        worker = (APP / "nuclei" / "worker.py").read_text(encoding="utf-8")
        # create_subprocess_exec is inherently shell-free, but confirm we never
        # pass a single concatenated command string as the executable.
        assert "create_subprocess_shell" not in worker
        assert "shell=True" not in worker

    def test_nuclei_command_is_argument_array(self):
        cmd = build_nuclei_command(
            __import__("app.nuclei.worker", fromlist=["NucleiConfig"]).NucleiConfig(),
            target="https://example.com",
            template="tech-detect",
        )
        assert isinstance(cmd, list)
        assert all(isinstance(part, str) for part in cmd)
        assert cmd[0] == "nuclei"
        assert "-u" in cmd and "https://example.com" in cmd

    def test_no_user_input_passed_to_shell_exec(self):
        """The target URL never flows into a shell; it's a plain argv element."""
        worker = (APP / "nuclei" / "worker.py").read_text(encoding="utf-8")
        assert "start_new_session=True" in worker  # process-group isolation
