"""SQLAlchemy model for entity embeddings (pgvector)."""

import uuid

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from context_lake.database import Base


class EntityEmbedding(Base):
    """Stores a vector embedding for an entity's metadata.

    One embedding per entity (enforced by unique constraint on entity_id).
    The embedding is generated from the entity's title and blueprint_id.
    """

    __tablename__ = "entity_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )
    content: Mapped[str] = mapped_column(String(1000), nullable=False)
    embedding: Mapped[list] = mapped_column(Vector(384), nullable=False)

    __table_args__ = (
        UniqueConstraint("entity_id", name="uq_entity_embedding"),
    )
