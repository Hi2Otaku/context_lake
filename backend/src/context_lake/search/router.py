"""Search API endpoint for cross-entity queries."""

from fastapi import APIRouter, Depends

from context_lake.entities.schemas import EntityResponse
from context_lake.pagination import PaginatedResponse
from context_lake.search.schemas import SearchRequest
from context_lake.search.service import SearchService, get_search_service

router = APIRouter(prefix="/api/v1/entities", tags=["search"])


@router.post("/search", response_model=PaginatedResponse[EntityResponse])
async def search_entities(
    request: SearchRequest,
    service: SearchService = Depends(get_search_service),
):
    """Search across entities with filters and text search (APUI-01)."""
    items, next_cursor = await service.search(request)
    return PaginatedResponse(
        items=items,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )
