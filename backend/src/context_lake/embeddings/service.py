"""EmbeddingService -- generate, store, and search entity embeddings."""

from __future__ import annotations

import logging
import uuid

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.embeddings.client import EmbeddingClient
from context_lake.embeddings.models import EntityEmbedding
from context_lake.entities.models import EntityModel

logger = logging.getLogger(__name__)


class EmbeddingService:
    """Manages vector embeddings for entity metadata.

    Provides upsert, delete, and semantic search operations.
    All operations gracefully degrade when the embedding model is not loaded.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _build_content(self, entity: EntityModel) -> str:
        """Build embeddable text from entity metadata.

        Combines title and blueprint_id to create a searchable text
        representation of the entity.
        """
        return f"{entity.title} {entity.blueprint_id}"

    async def upsert_embedding(self, entity: EntityModel) -> None:
        """Generate and store an embedding for an entity.

        Uses ON CONFLICT to upsert -- if an embedding already exists for
        the entity, it is updated with the new content and vector.

        Silently returns if the embedding model is not loaded.
        """
        if not EmbeddingClient.is_loaded():
            return
        content = self._build_content(entity)
        vector = EmbeddingClient.encode(content)
        stmt = (
            pg_insert(EntityEmbedding)
            .values(
                id=uuid.uuid4(),
                entity_id=entity.id,
                content=content,
                embedding=vector,
            )
            .on_conflict_do_update(
                constraint="uq_entity_embedding",
                set_={"content": content, "embedding": vector},
            )
        )
        await self.session.execute(stmt)

    async def delete_embedding(self, entity_id: uuid.UUID) -> None:
        """Remove the embedding for a deleted entity."""
        stmt = delete(EntityEmbedding).where(EntityEmbedding.entity_id == entity_id)
        await self.session.execute(stmt)

    async def search(
        self,
        query_text: str,
        limit: int = 10,
        min_score: float = 0.0,
        blueprint_id: str | None = None,
    ) -> list[tuple[EntityModel, float]]:
        """Semantic search: embed query text and find nearest entities.

        Args:
            query_text: Natural language query to embed and search.
            limit: Maximum number of results to return.
            min_score: Minimum similarity score (0.0 to 1.0) to include.
            blueprint_id: Optional filter to restrict results to a blueprint.

        Returns:
            List of (entity, similarity_score) tuples ordered by relevance.

        Raises:
            RuntimeError: If the embedding model is not loaded.
        """
        if not EmbeddingClient.is_loaded():
            raise RuntimeError("Embedding model not loaded")
        query_vector = EmbeddingClient.encode(query_text)
        distance_expr = EntityEmbedding.embedding.cosine_distance(query_vector)
        stmt = (
            select(EntityModel, distance_expr.label("distance"))
            .join(EntityEmbedding, EntityModel.id == EntityEmbedding.entity_id)
            .order_by("distance")
            .limit(limit)
        )
        if blueprint_id:
            stmt = stmt.where(EntityModel.blueprint_id == blueprint_id)
        if min_score > 0.0:
            # cosine_distance = 1 - similarity, so filter distance < 1 - min_score
            stmt = stmt.where(distance_expr < (1.0 - min_score))
        result = await self.session.execute(stmt)
        return [(row[0], round(1.0 - row[1], 4)) for row in result.all()]
