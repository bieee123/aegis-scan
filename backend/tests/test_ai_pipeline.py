"""Integration tests for the AI pipeline (PRD sections 22-30, 67).

Verifies end-to-end behavior on a real DB session: analyses are written for
every finding, the executive summary is stored, usage counters persist, and the
scan always gets a status even when every external provider is down.
"""

from __future__ import annotations

from sqlalchemy import select

from app.core.config import Settings
from app.models import AiAnalysis, AiProviderUsage, Finding, Scan, ScanStatus
from app.models.ai import ANALYSIS_TYPE_FINDING, ANALYSIS_TYPE_SUMMARY
from app.services.ai_pipeline import run_ai_analysis


def _settings(**overrides) -> Settings:
    base: dict = {
        "ai_enabled": True,
        "ai_provider_order": "openai,anthropic,openrouter,ollama,rule_based",
        "ai_openai_api_key": "",
        "ai_anthropic_api_key": "",
        "ai_openrouter_api_key": "",
        "ai_ollama_enabled": False,
        "ai_max_retries": 0,
        "ai_timeout": 5.0,
    }
    base.update(overrides)
    return Settings(_env_file=None, **base)


async def _make_scan(db_session) -> Scan:
    scan = Scan(
        target_id=1,
        user_id=None,
        anonymous_session_id="ai-pipeline-test",
        status=Scan.status.expression if False else None,
    )
    scan.status = ScanStatus.COMPLETED
    scan.security_score = 75
    db_session.add(scan)
    await db_session.flush()
    return scan


async def _add_finding(db_session, scan: Scan, title: str, category: str, severity: str) -> Finding:
    finding = Finding(
        scan_id=scan.id,
        fingerprint=f"fp-{category}-{severity}",
        title=title,
        category=category,
        severity=severity,
        confidence="high",
        source="headers",
        description=f"description for {title}",
        evidence={"header": "x"},
    )
    db_session.add(finding)
    await db_session.flush()
    return finding


class TestRunAiAnalysis:
    async def test_ai_disabled_reports_unavailable_and_writes_nothing(self, db_session):
        scan = Scan(target_id=1, anonymous_session_id="x")
        scan.status = ScanStatus.COMPLETED
        scan.security_score = 100
        db_session.add(scan)
        await db_session.flush()

        result = await run_ai_analysis(
            db_session, scan, target_url="https://example.com", settings=_settings(ai_enabled=False)
        )
        await db_session.flush()

        assert scan.ai_mode == "AI UNAVAILABLE"
        assert result["status"] == "AI UNAVAILABLE"
        rows = (
            await db_session.execute(select(AiAnalysis).where(AiAnalysis.scan_id == scan.id))
        ).scalars().all()
        assert rows == []

    async def test_all_providers_down_still_produces_complete_report(self, db_session):
        scan = Scan(target_id=1, anonymous_session_id="x")
        scan.status = ScanStatus.COMPLETED
        scan.security_score = 75
        db_session.add(scan)
        await db_session.flush()
        await _add_finding(db_session, scan, "XSS", "xss", "high")
        await _add_finding(db_session, scan, "Insecure cookie", "cookies", "medium")

        result = await run_ai_analysis(
            db_session,
            scan,
            target_url="https://example.com",
            settings=_settings(
                ai_openai_api_key="fake", ai_anthropic_api_key="fake", ai_openrouter_api_key="fake"
            ),
        )
        await db_session.flush()

        assert scan.ai_mode == "RULE-BASED"
        assert result["status"] == "RULE-BASED"
        assert result["analyses"] == 2
        assert result["summary"] is True

        rows = (
            await db_session.execute(select(AiAnalysis).where(AiAnalysis.scan_id == scan.id))
        ).scalars().all()
        finding_rows = [r for r in rows if r.analysis_type == ANALYSIS_TYPE_FINDING]
        summary_rows = [r for r in rows if r.analysis_type == ANALYSIS_TYPE_SUMMARY]
        assert len(finding_rows) == 2
        assert all(r.provider == "rule_based" for r in finding_rows)
        assert all(r.prompt_version == "finding-analysis-v1" for r in finding_rows)
        assert all(r.summary and r.impact and r.remediation for r in finding_rows)
        assert len(summary_rows) == 1
        assert summary_rows[0].finding_id is None

        usage = (
            await db_session.execute(
                select(AiProviderUsage).where(AiProviderUsage.provider == "rule_based")
            )
        ).scalars().all()
        assert len(usage) == 1
        assert usage[0].successes == 3  # 2 findings + 1 summary

    async def test_cloud_provider_succeeds_when_mocked(self, db_session, monkeypatch):
        scan = Scan(target_id=1, anonymous_session_id="x")
        scan.status = ScanStatus.COMPLETED
        scan.security_score = 75
        db_session.add(scan)
        await db_session.flush()
        await _add_finding(db_session, scan, "XSS", "xss", "high")

        from app.ai.providers import openai as openai_mod

        real_build = openai_mod.OpenAICompatibleProvider

        class FakeOpenAI(real_build):
            name = "openai"
            kind = "cloud"

            def __init__(self, **kwargs) -> None:
                super().__init__(**kwargs)
                self.model = "fake-model"

            async def analyze_finding(self, prompt: str, context):
                from app.ai.base import ProviderResponse

                return ProviderResponse(
                    content=(
                        '{"summary":"s","impact":"i","technical_analysis":"t",'
                        '"remediation":"r","priority":"high"}'
                    ),
                    tokens_used=7,
                )

            async def generate_summary(self, prompt: str, context):
                from app.ai.base import ProviderResponse

                return ProviderResponse(
                    content=(
                        '{"overview":"o","top_risks":["high"],"priority_actions":["a"],'
                        '"recommendations":"r"}'
                    ),
                    tokens_used=5,
                )

            async def generate_remediation(self, prompt: str, context):
                from app.ai.base import ProviderResponse

                return ProviderResponse(content="step 1. fix", tokens_used=1)

        monkeypatch.setattr(openai_mod, "OpenAICompatibleProvider", FakeOpenAI)

        await run_ai_analysis(
            db_session,
            scan,
            target_url="https://example.com",
            settings=_settings(ai_openai_api_key="test-key"),
        )
        await db_session.flush()

        assert scan.ai_mode == "AI ENHANCED"
        rows = (
            await db_session.execute(select(AiAnalysis).where(AiAnalysis.scan_id == scan.id))
        ).scalars().all()
        finding_rows = [r for r in rows if r.analysis_type == ANALYSIS_TYPE_FINDING]
        assert len(finding_rows) == 1
        assert finding_rows[0].provider == "openai"
        assert finding_rows[0].model == "fake-model"
