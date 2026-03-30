"""Initial schema - blueprints, entities, entity_relations tables.

Revision ID: 001
Revises: None
Create Date: 2026-03-30
"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Blueprints table
    op.create_table(
        "blueprints",
        sa.Column("identifier", sa.String(255), primary_key=True),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("icon", sa.String(100), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("schema", postgresql.JSONB, nullable=False),
        sa.Column(
            "relations", postgresql.JSONB, nullable=False, server_default="{}"
        ),
        sa.Column(
            "mirror_properties",
            postgresql.JSONB,
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "calculation_properties",
            postgresql.JSONB,
            nullable=False,
            server_default="{}",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
    )

    # Entities table
    op.create_table(
        "entities",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "blueprint_id",
            sa.String(255),
            sa.ForeignKey("blueprints.identifier"),
            nullable=False,
        ),
        sa.Column("identifier", sa.String(500), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("team", sa.String(255), nullable=True),
        sa.Column(
            "properties", postgresql.JSONB, nullable=False, server_default="{}"
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "blueprint_id", "identifier", name="uq_entity_blueprint_identifier"
        ),
    )

    # Entity relations junction table
    op.create_table(
        "entity_relations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "source_entity_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "target_entity_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("relation_id", sa.String(255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint(
            "source_entity_id",
            "target_entity_id",
            "relation_id",
            name="uq_entity_relation",
        ),
    )


def downgrade() -> None:
    op.drop_table("entity_relations")
    op.drop_table("entities")
    op.drop_table("blueprints")
