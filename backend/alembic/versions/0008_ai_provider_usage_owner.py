"""add ownership columns to ai_provider_usage

Revision ID: 0008_ai_provider_usage_owner
Revises: 0007_user_preferences
Create Date: 2026-08-08

"""
import sqlalchemy as sa

from alembic import op

revision = "0008_ai_provider_usage_owner"
down_revision = "0007_user_preferences"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "ai_provider_usage",
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "ai_provider_usage",
        sa.Column("anonymous_session_id", sa.String(length=128), nullable=True),
    )
    op.create_index(
        "ix_ai_provider_usage_user_id", "ai_provider_usage", ["user_id"]
    )
    op.create_index(
        "ix_ai_provider_usage_anonymous_session_id",
        "ai_provider_usage",
        ["anonymous_session_id"],
    )
    op.drop_constraint(
        "uq_ai_provider_usage_provider_model_date",
        "ai_provider_usage",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_ai_provider_usage_owner_provider_model_date",
        "ai_provider_usage",
        ["user_id", "anonymous_session_id", "provider", "model", "date"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_ai_provider_usage_owner_provider_model_date",
        "ai_provider_usage",
        type_="unique",
    )
    op.create_unique_constraint(
        "uq_ai_provider_usage_provider_model_date",
        "ai_provider_usage",
        ["provider", "model", "date"],
    )
    op.drop_index(
        "ix_ai_provider_usage_anonymous_session_id", "ai_provider_usage"
    )
    op.drop_index("ix_ai_provider_usage_user_id", "ai_provider_usage")
    op.drop_column("ai_provider_usage", "anonymous_session_id")
    op.drop_column("ai_provider_usage", "user_id")
