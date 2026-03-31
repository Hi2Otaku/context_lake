"""Pydantic schemas for semantic search requests and responses."""

from pydantic import BaseModel, Field

from context_lake.entities.schemas import EntityResponse


class SemanticSearchRequest(BaseModel):
    """Request body for POST /api/v1/entities/semantic-search."""

    query: str = Field(..., min_length=1, max_length=500)
    blueprint_id: str | None = None
    limit: int = Field(10, ge=1, le=100)
    min_score: float = Field(0.0, ge=0.0, le=1.0)


class SemanticSearchResult(BaseModel):
    """A single semantic search result with entity and similarity score."""

    entity: EntityResponse
    score: float  # Cosine similarity 0-1, higher = more similar


class SemanticSearchResponse(BaseModel):
    """Response for semantic search containing ranked results."""

    items: list[SemanticSearchResult]
    query: str
