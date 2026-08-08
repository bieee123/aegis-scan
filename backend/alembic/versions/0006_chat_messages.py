"""add chat_messages for per-account chat history

Revision ID: 0006_chat_messages
Revises: 0005_projects_user_nullable
Create Date: 2026-08-08

"""
import sqlalchemy as sa

from alembic import op

revision = "0006_chat_messages"
down_revision = "0005_projects_user_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "chat_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("anonymous_session_id", sa.String(length=128), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=True),
        sa.Column(
            "scan_id",
            sa.Integer(),
            sa.ForeignKey("scans.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_chat_messages_user_id", "chat_messages", ["user_id"])
    op.create_index(
        "ix_chat_messages_anonymous_session_id", "chat_messages", ["anonymous_session_id"]
    )
    op.create_index("ix_chat_messages_scan_id", "chat_messages", ["scan_id"])


def downgrade() -> None:
    op.drop_index("ix_chat_messages_scan_id", table_name="chat_messages")
    op.drop_index("ix_chat_messages_anonymous_session_id", table_name="chat_messages")
    op.drop_index("ix_chat_messages_user_id", table_name="chat_messages")
    op.drop_table("chat_messages")
