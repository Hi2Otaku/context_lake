"""Add property_provenance table and integration priority column.

Revision ID: 007
Revises: 006
Create Date: 2026-03-31
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create property_provenance table and add priority column to integration_configs."""
    op.create_table(
        "property_provenance",
        sa.Column(
            "id",
            sa.dialects.postgresql.UUID(as_uuid=True),
            primary_key=True,
        ),
        sa.Column(
            "entity_id",
            sa.dialects.postgresql.UUID(as_uuid=True),
            sa.ForeignKey("entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("property_key", sa.String(255), nullable=False),
        sa.Column("source_connector_id", sa.String(255), nullable=False),
        sa.Column("source_connector_type", sa.String(100), nullable=False),
        sa.Column(
            "source_priority",
            sa.Integer,
            nullable=False,
            server_default="100",
        ),
        sa.Column(
            "sync_run_id",
            sa.dialects.postgresql.UUID(as_uuid=True),
            nullable=True,
        ),
        sa.Column("value_written", sa.dialects.postgresql.JSONB, nullable=True),
        sa.Column("previous_value", sa.dialects.postgresql.JSONB, nullable=True),
        sa.Column(
            "is_current",
            sa.Boolean,
            nullable=False,
            server_default="1",
        ),
        sa.Column("conflict_resolution", sa.String(255), nullable=True),
        sa.Column(
            "written_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )

    op.create_index(
        "ix_provenance_entity_current",
        "property_provenance",
        ["entity_id", "is_current"],
    )
    op.create_index(
        "ix_provenance_entity_key",
        "property_provenance",
        ["entity_id", "property_key"],
    )

    op.add_column(
        "integration_configs",
        sa.Column("priority", sa.Integer, server_default="100", nullable=False),
    )


def downgrade() -> None:
    """Drop property_provenance table and remove priority column."""
    op.drop_column("integration_configs", "priority")
    op.drop_table("property_provenance")
