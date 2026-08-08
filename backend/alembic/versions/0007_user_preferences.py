"""add theme and locale preferences to users

Revision ID: 0007_user_preferences
Revises: 0006_chat_messages
Create Date: 2026-08-08

"""
import sqlalchemy as sa

from alembic import op

revision = "0007_user_preferences"
down_revision = "0006_chat_messages"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "theme",
            sa.String(length=16),
            server_default="light",
            nullable=False,
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "locale",
            sa.String(length=8),
            server_default="en",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "locale")
    op.drop_column("users", "theme")
