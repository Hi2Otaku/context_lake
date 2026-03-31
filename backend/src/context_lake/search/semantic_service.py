"""Thin wrapper around EmbeddingService for FastAPI dependency injection."""

from __future__ import annotations

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.database import get_session
from context_lake.embeddings.client import EmbeddingClient
from context_lake.embeddings.service import EmbeddingService
from context_lake.exceptions import ServiceUnavailable


class SemanticSearchService:
    """Provides semantic search with availability checks."""

    def __init__(self, embedding_service: EmbeddingService) -> None:
        self.embedding_service = embedding_service

    async def search(
        self,
        query: str,
        limit: int = 10,
        min_score: float = 0.0,
        blueprint_id: str | None = None,
    ):
        """Search entities by semantic similarity.

        Raises ServiceUnavailable if the embedding model is not loaded.
        """
        if not EmbeddingClient.is_loaded():
            raise ServiceUnavailable(
                "Semantic search unavailable -- embedding model not loaded"
            )
        return await self.embedding_service.search(query, limit, min_score, blueprint_id)


async def get_semantic_search_service(
    session: AsyncSession = Depends(get_session),
) -> SemanticSearchService:
    """FastAPI dependency for SemanticSearchService."""
    return SemanticSearchService(EmbeddingService(session))
