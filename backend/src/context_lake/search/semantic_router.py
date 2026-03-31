"""Semantic search endpoint for natural language entity queries."""

from fastapi import APIRouter, Depends

from context_lake.entities.schemas import EntityResponse
from context_lake.search.semantic_schemas import (
    SemanticSearchRequest,
    SemanticSearchResponse,
    SemanticSearchResult,
)
from context_lake.search.semantic_service import (
    SemanticSearchService,
    get_semantic_search_service,
)

router = APIRouter(prefix="/api/v1/entities", tags=["semantic-search"])


@router.post("/semantic-search", response_model=SemanticSearchResponse)
async def semantic_search(
    request: SemanticSearchRequest,
    service: SemanticSearchService = Depends(get_semantic_search_service),
):
    """Search entities using natural language queries ranked by semantic similarity."""
    results = await service.search(
        query=request.query,
        limit=request.limit,
        min_score=request.min_score,
        blueprint_id=request.blueprint_id,
    )
    return SemanticSearchResponse(
        items=[
            SemanticSearchResult(
                entity=EntityResponse.model_validate(entity), score=score
            )
            for entity, score in results
        ],
        query=request.query,
    )
