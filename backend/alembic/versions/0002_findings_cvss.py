"""add cvss_score / cvss_vector to findings

Revision ID: 0002_findings_cvss
Revises: 0001_initial
Create Date: 2026-08-08

"""
from alembic import op
import sqlalchemy as sa

revision = "0002_findings_cvss"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("findings", sa.Column("cvss_score", sa.Float(), nullable=True))
    op.add_column("findings", sa.Column("cvss_vector", sa.String(length=512), nullable=True))


def downgrade() -> None:
    op.drop_column("findings", "cvss_vector")
    op.drop_column("findings", "cvss_score")
