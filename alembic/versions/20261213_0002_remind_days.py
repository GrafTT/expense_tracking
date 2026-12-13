"""add remind_days_before to recurring_payments

Revision ID: 0002_remind_days
Revises: 0001_initial_tables
Create Date: 2026-12-13
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_remind_days"
down_revision = "0001_initial_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "recurring_payments",
        sa.Column("remind_days_before", sa.Integer(), server_default="1", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("recurring_payments", "remind_days_before")
