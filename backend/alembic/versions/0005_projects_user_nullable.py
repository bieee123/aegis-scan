"""allow projects.user_id to be null for anonymous landing scans

Revision ID: 0005_projects_user_nullable
Revises: 0004_scan_jobs
Create Date: 2026-08-08

"""
from alembic import op
import sqlalchemy as sa

revision = "0005_projects_user_nullable"
down_revision = "0004_scan_jobs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "projects",
        "user_id",
        existing_type=sa.Integer(),
        nullable=True,
        existing_nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "projects",
        "user_id",
        existing_type=sa.Integer(),
        nullable=False,
        existing_nullable=True,
    )
