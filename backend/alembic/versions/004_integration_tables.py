"""Create integration_configs, mapping_configs, and sync_runs tables.

Revision ID: 004
Revises: 003
Create Date: 2026-03-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # integration_configs
    op.create_table(
        "integration_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("identifier", sa.String(255), unique=True, nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("connector_type", sa.String(100), nullable=False),
        sa.Column(
            "target_blueprint_id",
            sa.String(255),
            sa.ForeignKey("blueprints.identifier"),
            nullable=True,
        ),
        sa.Column("credentials_encrypted", sa.Text, nullable=True),
        sa.Column("schedule", sa.String(255), nullable=True),
        sa.Column("enabled", sa.Boolean, server_default="1", nullable=False),
        sa.Column(
            "sync_state",
            postgresql.JSONB,
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # mapping_configs
    op.create_table(
        "mapping_configs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "integration_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("integration_configs.id"),
            nullable=True,
        ),
        sa.Column("connector_type", sa.String(100), nullable=False),
        sa.Column("source_kind", sa.String(100), nullable=False),
        sa.Column("jq_expression", sa.Text, nullable=False),
        sa.Column("sample_input", postgresql.JSONB, nullable=True),
        sa.Column("sample_output", postgresql.JSONB, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )

    # sync_runs
    op.create_table(
        "sync_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "integration_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("integration_configs.id"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(50),
            server_default="pending",
            nullable=False,
        ),
        sa.Column("sync_type", sa.String(50), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "entities_processed", sa.Integer, server_default="0", nullable=False
        ),
        sa.Column(
            "entities_created", sa.Integer, server_default="0", nullable=False
        ),
        sa.Column(
            "entities_updated", sa.Integer, server_default="0", nullable=False
        ),
        sa.Column(
            "errors",
            postgresql.JSONB,
            server_default="{}",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("sync_runs")
    op.drop_table("mapping_configs")
    op.drop_table("integration_configs")
