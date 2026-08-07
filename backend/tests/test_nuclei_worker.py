"""Unit tests for the nuclei subprocess worker (PRD sections 16, 52)."""

from __future__ import annotations

import asyncio
import json
import sys

import pytest

import app.nuclei.worker as worker
from app.nuclei.worker import (
    NucleiConfig,
    NucleiRunError,
    NucleiTimeoutError,
    NucleiUnavailableError,
    _resolve_binary,
    build_nuclei_command,
    run_nuclei,
)

JSONL_LINE = json.dumps(
    {
        "template-id": "xss-reflected",
        "info": {"name": "Reflected XSS", "tags": ["xss"], "severity": "high"},
        "matched-at": "https://example.com/?q=1",
        "type": "http",
    }
)


class _AwaitableResult:
    """Minimal awaitable so an abandoned communicate() doesn't warn."""

    def __init__(self, value):
        self._value = value

    def __await__(self):
        if False:  # pragma: no cover - makes this an actual generator
            yield
        return self._value


class FakeProcess:
    def __init__(self, stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0):
        self._stdout = stdout
        self._stderr = stderr
        self._returncode = returncode
        self.killed = False

    def communicate(self):
        return _AwaitableResult((self._stdout, self._stderr))

    def kill(self):
        self.killed = True

    async def wait(self):
        return 1

    @property
    def returncode(self) -> int:
        return self._returncode


class TestBuildCommand:
    def test_returns_argument_list_not_a_shell_string(self):
        cmd = build_nuclei_command(NucleiConfig(), target="https://x/", template="t.yaml")
        assert isinstance(cmd, list)
        assert all(isinstance(part, str) for part in cmd)
        joined = " ".join(cmd)
        assert ";" not in joined and "&&" not in joined and "|" not in joined

    def test_includes_scoped_target_and_template(self):
        cmd = build_nuclei_command(
            NucleiConfig(binary="/usr/bin/nuclei", rate_limit=50, concurrency=5),
            target="https://example.com/",
            template="/templates/cves.yaml",
        )
        assert cmd[0] == "/usr/bin/nuclei"
        assert "-u" in cmd and "https://example.com/" in cmd
        assert "-t" in cmd and "/templates/cves.yaml" in cmd
        assert "-jsonl" in cmd
        assert "-rl" in cmd and "50" in cmd
        assert "-c" in cmd and "5" in cmd


class TestResolveBinary:
    def test_absolute_missing_binary_returns_none(self):
        assert _resolve_binary(r"C:\nonexistent\nuclei.exe") is None

    def test_bare_name_not_on_path_returns_none(self):
        assert _resolve_binary("nuclei-definitely-not-installed-xyz") is None

    def test_existing_absolute_binary_returns_path(self):
        resolved = _resolve_binary(sys.executable)
        assert resolved is not None


class TestRunNuclei:
    async def test_missing_binary_raises_unavailable(self, monkeypatch):
        monkeypatch.setattr(worker, "_resolve_binary", lambda binary: None)
        with pytest.raises(NucleiUnavailableError):
            await run_nuclei(NucleiConfig(), target="https://x/", template="t.yaml")

    async def test_success_parses_jsonl_stdout(self, monkeypatch):
        process = FakeProcess(
            stdout=f"{JSONL_LINE}\n".encode("utf-8"), returncode=0
        )

        async def _fake_create_subprocess_exec(*args, **kwargs):
            return process

        monkeypatch.setattr(worker, "_resolve_binary", lambda binary: sys.executable)
        monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_create_subprocess_exec)

        run = await run_nuclei(NucleiConfig(), target="https://example.com/", template="t.yaml")
        assert len(run.findings) == 1
        assert run.findings[0].title == "Reflected XSS"
        assert run.metadata["matches"] == 1
        assert run.metadata["template"] == "t.yaml"
        assert "duration_ms" in run.metadata

    async def test_nonzero_exit_raises_run_error(self, monkeypatch):
        process = FakeProcess(
            stdout=b"", stderr=b"flag parsing failed", returncode=1
        )

        async def _fake_create_subprocess_exec(*args, **kwargs):
            return process

        monkeypatch.setattr(worker, "_resolve_binary", lambda binary: sys.executable)
        monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_create_subprocess_exec)

        with pytest.raises(NucleiRunError, match="flag parsing failed"):
            await run_nuclei(NucleiConfig(), target="https://x/", template="t.yaml")

    async def test_timeout_kills_process_and_raises(self, monkeypatch):
        process = FakeProcess()

        async def _fake_create_subprocess_exec(*args, **kwargs):
            return process

        monkeypatch.setattr(worker, "_resolve_binary", lambda binary: sys.executable)
        monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_create_subprocess_exec)
        monkeypatch.setattr(
            worker.asyncio, "wait_for", lambda *a, **k: (_ for _ in ()).throw(asyncio.TimeoutError())
        )

        with pytest.raises(NucleiTimeoutError):
            await run_nuclei(NucleiConfig(timeout=0.5), target="https://x/", template="t.yaml")
        assert process.killed is True
