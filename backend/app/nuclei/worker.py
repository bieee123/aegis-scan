"""Nuclei subprocess runner (PRD sections 16, 52).

Security model:
- The binary is launched WITHOUT a shell — `asyncio.create_subprocess_exec`
  with an explicit argument list, never a command string. Template selection
  and the target come from configuration/validation, not user input.
- Templates are scoped: only the configured template set for the scan profile
  is passed via `-t`; templates are not chosen per-host from arbitrary input.
- The process is killed after the configured timeout, and its stdout (JSONL)
  is parsed by `app.nuclei.parser`.

Graceful degradation: a missing binary, non-zero exit, or timeout raises a
typed error the scanner converts into a ScanResult.error — a failed Nuclei
integration never fails the whole scan.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import signal
import time
from dataclasses import dataclass, field
from typing import Any

from app.nuclei.parser import parse_nuclei_jsonl
from app.scanners.normalization import FindingData


class NucleiUnavailableError(RuntimeError):
    """Nuclei binary is not installed or not executable."""


class NucleiRunError(RuntimeError):
    """Nuclei started but exited with a non-zero status."""


class NucleiTimeoutError(RuntimeError):
    """Nuclei did not finish within the configured time budget."""


@dataclass(frozen=True)
class NucleiConfig:
    binary: str = "nuclei"
    timeout: float = 180.0
    rate_limit: int = 150
    concurrency: int = 10
    request_timeout: int = 10


@dataclass
class NucleiRun:
    findings: list[FindingData] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


def _resolve_binary(binary: str) -> str | None:
    """Return an absolute path to the nuclei binary, or None if unavailable.

    Bare names are resolved via PATH; absolute paths must exist.
    """
    if os.path.isabs(binary):
        return binary if os.path.exists(binary) else None
    if os.sep in binary or (os.altsep and os.altsep in binary):
        return binary if os.path.exists(binary) else None
    return shutil.which(binary)


def _kill_process_group(process: asyncio.subprocess.Process) -> None:
    """Kill the whole process group so child scanners are terminated too.

    The scanner worker launches with ``start_new_session=True`` so its children
    share the process group; killing the group (not just the direct process)
    prevents orphaned nuclei/child processes after a timeout (PRD section 54).
    """
    try:
        pgid = os.getpgid(process.pid)
        os.killpg(pgid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError, OSError, AttributeError):
        try:
            process.kill()
        except ProcessLookupError:
            pass


def build_nuclei_command(
    config: NucleiConfig,
    *,
    target: str,
    template: str,
) -> list[str]:
    """Build the argv for a nuclei run. Never used through a shell."""
    return [
        config.binary,
        "-u",
        target,
        "-t",
        template,
        "-jsonl",
        "-silent",
        "-timeout",
        str(config.request_timeout),
        "-rl",
        str(config.rate_limit),
        "-c",
        str(config.concurrency),
    ]


async def run_nuclei(
    config: NucleiConfig,
    *,
    target: str,
    template: str,
) -> NucleiRun:
    """Run nuclei against a target and return parsed findings + metadata."""
    binary = _resolve_binary(config.binary)
    if binary is None:
        raise NucleiUnavailableError(
            f"Nuclei binary {config.binary!r} not found. Install nuclei and add it to "
            "PATH (or set NUCLEI_BINARY) to enable the Standard profile Nuclei scans."
        )

    cmd = build_nuclei_command(config, target=target, template=template)
    started = time.monotonic()

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
        start_new_session=True,
    )

    try:
        stdout, stderr = await asyncio.wait_for(
            process.communicate(), timeout=config.timeout
        )
    except asyncio.TimeoutError:
        _kill_process_group(process)
        await process.wait()
        raise NucleiTimeoutError(
            f"Nuclei exceeded the {config.timeout:.0f}s time budget against {target}."
        ) from None

    elapsed_ms = int((time.monotonic() - started) * 1000)

    if process.returncode != 0:
        stderr_text = stderr.decode("utf-8", errors="replace").strip()
        raise NucleiRunError(
            f"Nuclei exited with status {process.returncode}: "
            f"{stderr_text[:500] or 'no stderr output'}"
        )

    lines = stdout.decode("utf-8", errors="replace").splitlines()
    findings = parse_nuclei_jsonl(lines)

    metadata: dict[str, Any] = {
        "binary": binary,
        "command": cmd,
        "duration_ms": elapsed_ms,
        "matches": len(lines),
        "template": template,
    }
    return NucleiRun(findings=findings, metadata=metadata)
