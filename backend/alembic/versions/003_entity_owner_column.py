"""Migrate entities.team (String) to entities.owner (JSONB array).

Revision ID: 003
Revises: 001
Create Date: 2026-03-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "003"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add owner column as JSONB with default empty array
    op.add_column(
        "entities",
        sa.Column(
            "owner",
            postgresql.JSONB,
            nullable=False,
            server_default="[]",
        ),
    )
    # Copy existing team values into owner as single-element arrays
    op.execute(
        "UPDATE entities SET owner = CASE "
        "WHEN team IS NOT NULL THEN jsonb_build_array(team) "
        "ELSE '[]'::jsonb END"
    )
    # Drop old team column
    op.drop_column("entities", "team")


def downgrade() -> None:
    op.add_column(
        "entities",
        sa.Column("team", sa.String(255), nullable=True),
    )
    op.execute("UPDATE entities SET team = owner->>0")
    op.drop_column("entities", "owner")
