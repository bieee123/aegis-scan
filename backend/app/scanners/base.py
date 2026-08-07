"""Scanner abstract interface (PRD section 9).

    class Scanner:
        name: str
        version: str

        async def scan(self, target, options):
            ...

Scanners are independent, stateless units. The orchestrator runs them
concurrently and collects their normalized findings.
"""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any

from app.scanners.normalization import FindingData


@dataclass(slots=True)
class ScanResult:
    """Output of a single scanner run."""

    scanner_name: str
    findings: list[FindingData] = field(default_factory=list)
    recon: dict[str, Any] = field(default_factory=dict)
    error: str | None = None
    warnings: list[str] = field(default_factory=list)

    @property
    def success(self) -> bool:
        return self.error is None


class Scanner(abc.ABC):
    """Base class for all scanners."""

    name: str = "base"
    version: str = "0.1.0"

    @abc.abstractmethod
    async def scan(self, target: Any, options: dict[str, Any] | None = None) -> ScanResult:
        """Run the scanner against a target and return normalized findings."""
        raise NotImplementedError

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<{self.__class__.__name__} name={self.name!r} v{self.version}>"
