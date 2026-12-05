"""add fresh reauthentication timestamp

Revision ID: 9c71f0d4a62e
Revises: 02d6a201a08b
Create Date: 2026-12-04 10:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "9c71f0d4a62e"
down_revision: str | Sequence[str] | None = "02d6a201a08b"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "admin_sessions",
        sa.Column("fresh_reauthenticated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("admin_sessions", "fresh_reauthenticated_at")
