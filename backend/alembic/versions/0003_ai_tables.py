"""add ai_analyses and ai_provider_usage tables

Revision ID: 0003_ai_tables
Revises: 0002_findings_cvss
Create Date: 2026-08-08

"""
from alembic import op
import sqlalchemy as sa

revision = "0003_ai_tables"
down_revision = "0002_findings_cvss"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_analyses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "scan_id",
            sa.Integer(),
            sa.ForeignKey("scans.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "finding_id",
            sa.Integer(),
            sa.ForeignKey("findings.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("analysis_type", sa.String(length=32), nullable=False),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=True),
        sa.Column("prompt_version", sa.String(length=64), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("impact", sa.Text(), nullable=True),
        sa.Column("technical_analysis", sa.Text(), nullable=True),
        sa.Column("remediation", sa.Text(), nullable=True),
        sa.Column("priority", sa.String(length=16), nullable=True),
        sa.Column("raw_response", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_ai_analyses_scan_id", "ai_analyses", ["scan_id"])
    op.create_index("ix_ai_analyses_finding_id", "ai_analyses", ["finding_id"])

    op.create_table(
        "ai_provider_usage",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider", sa.String(length=64), nullable=False),
        sa.Column("model", sa.String(length=128), nullable=True),
        sa.Column("requests", sa.Integer(), nullable=False),
        sa.Column("successes", sa.Integer(), nullable=False),
        sa.Column("failures", sa.Integer(), nullable=False),
        sa.Column("rate_limit_hits", sa.Integer(), nullable=False),
        sa.Column("tokens_used", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.UniqueConstraint(
            "provider", "model", "date", name="uq_ai_provider_usage_provider_model_date"
        ),
    )


def downgrade() -> None:
    op.drop_table("ai_provider_usage")
    op.drop_table("ai_analyses")
