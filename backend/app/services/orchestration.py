"""Scan orchestration (PRD section 10).

Runs independent scanners concurrently with a bounded concurrency limit,
collects their results, and returns normalized, deduplicated findings.
"""

from __future__ import annotations

import asyncio
from typing import Any

from app.scanners.base import Scanner
from app.scanners.normalization import FindingData, deduplicate
from app.services.target_validation import ValidatedTarget


class ScannerExecutionError(RuntimeError):
    """Raised when the whole orchestration cannot run (not per-scanner errors)."""


async def run_scanners_parallel(
    scanners: list[Scanner],
    target: ValidatedTarget,
    options: dict[str, Any],
    *,
    max_concurrency: int = 4,
) -> tuple[list[FindingData], dict[str, dict[str, Any]]]:
    """Run scanners concurrently and return (findings, per-scanner recon).

    A scanner failing never fails the orchestration: its error is recorded in
    the recon map and its findings are simply absent.
    """
    semaphore = asyncio.Semaphore(max_concurrency)

    async def _guarded(scanner: Scanner) -> tuple[Scanner, Any]:
        async with semaphore:
            try:
                return scanner, await scanner.scan(target, options)
            except Exception as exc:  # noqa: BLE001 - boundary for scanner isolation
                return scanner, exc

    results = await asyncio.gather(*(_guarded(s) for s in scanners))

    findings: list[FindingData] = []
    recon_by_scanner: dict[str, dict[str, Any]] = {}

    for scanner, outcome in results:
        entry: dict[str, Any] = {}
        if isinstance(outcome, Exception):
            entry["error"] = f"{type(outcome).__name__}: {outcome}"
            recon_by_scanner[scanner.name] = entry
            continue

        recon_by_scanner[scanner.name] = outcome.recon
        if outcome.error:
            recon_by_scanner[scanner.name]["error"] = outcome.error
        if outcome.warnings:
            recon_by_scanner[scanner.name]["warnings"] = outcome.warnings
        findings.extend(outcome.findings)

    unique = deduplicate(findings)
    return unique, recon_by_scanner
