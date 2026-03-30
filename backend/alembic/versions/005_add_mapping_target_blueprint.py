"""Add target_blueprint_id column to mapping_configs table.

Revision ID: 005
Revises: 004
Create Date: 2026-03-30
"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "mapping_configs",
        sa.Column(
            "target_blueprint_id",
            sa.String(255),
            sa.ForeignKey("blueprints.identifier"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("mapping_configs", "target_blueprint_id")
