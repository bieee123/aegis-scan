"""add BYOK audit columns and scan_api_keys table

Revision ID: 0009_byok_audit_scan_keys
Revises: 0008_ai_provider_usage_owner
Create Date: 2026-08-09

"""
import sqlalchemy as sa

from alembic import op

revision = "0009_byok_audit_scan_keys"
down_revision = "0008_ai_provider_usage_owner"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "scans",
        sa.Column("ai_model_requested", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "scans",
        sa.Column("ai_provider_requested", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "scans",
        sa.Column("ai_key_source", sa.String(length=16), nullable=True),
    )
    op.create_table(
        "scan_api_keys",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "scan_id",
            sa.Integer(),
            sa.ForeignKey("scans.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
        ),
        sa.Column("api_key_encrypted", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_scan_api_keys_scan_id", "scan_api_keys", ["scan_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_scan_api_keys_scan_id", table_name="scan_api_keys")
    op.drop_table("scan_api_keys")
    op.drop_column("scans", "ai_key_source")
    op.drop_column("scans", "ai_provider_requested")
    op.drop_column("scans", "ai_model_requested")
