"""Add entity_embeddings table with pgvector support.

Revision ID: 006
Revises: 005
Create Date: 2026-03-31
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Enable pgvector extension, create entity_embeddings table with HNSW index."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "entity_embeddings",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "entity_id",
            sa.dialects.postgresql.UUID(as_uuid=True),
            sa.ForeignKey("entities.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("content", sa.String(1000), nullable=False),
        sa.Column("embedding", Vector(384), nullable=False),
        sa.UniqueConstraint("entity_id", name="uq_entity_embedding"),
    )

    # HNSW index for fast approximate nearest neighbor search with cosine distance
    op.execute(
        "CREATE INDEX ix_entity_embeddings_hnsw ON entity_embeddings "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    """Drop entity_embeddings table and pgvector extension."""
    op.drop_table("entity_embeddings")
    op.execute("DROP EXTENSION IF EXISTS vector")
