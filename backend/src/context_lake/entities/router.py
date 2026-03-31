"""Entity CRUD API endpoints nested under /api/v1/blueprints/{blueprint_id}/entities."""

from fastapi import APIRouter, Depends, Query, Response

from context_lake.entities.schemas import EntityCreate, EntityResponse, EntityUpdate
from context_lake.entities.service import EntityService, get_entity_service
from context_lake.pagination import PaginatedResponse
from context_lake.provenance.schemas import ProvenanceContext

router = APIRouter(
    prefix="/api/v1/blueprints/{blueprint_id}/entities",
    tags=["entities"],
)


@router.post("", response_model=EntityResponse, status_code=201)
async def create_entity(
    blueprint_id: str,
    data: EntityCreate,
    response: Response,
    upsert: bool = Query(False),
    service: EntityService = Depends(get_entity_service),
):
    """Create a new Entity, or upsert if ?upsert=true (D-11)."""
    if upsert:
        entity, created = await service.upsert(blueprint_id, data)
        if not created:
            response.status_code = 200
        return entity
    return await service.create(blueprint_id, data)


@router.get("/{identifier}", response_model=EntityResponse)
async def get_entity(
    blueprint_id: str,
    identifier: str,
    service: EntityService = Depends(get_entity_service),
):
    """Retrieve a single Entity by identifier within a blueprint."""
    entity = await service.get(blueprint_id, identifier)
    # Enrich with conflicts_count from provenance (D-08)
    conflicts_count = 0
    if service.provenance_service:
        conflicts_count = await service.provenance_service.count_conflicts(entity.id)
    response = EntityResponse.model_validate(entity)
    response.conflicts_count = conflicts_count
    return response


@router.get("", response_model=PaginatedResponse[EntityResponse])
async def list_entities(
    blueprint_id: str,
    cursor: str | None = Query(None),
    limit: int = Query(25, ge=1, le=100),
    service: EntityService = Depends(get_entity_service),
):
    """List Entities for a blueprint with cursor-based pagination (D-09)."""
    items, next_cursor = await service.list(blueprint_id, cursor, limit)
    return PaginatedResponse(
        items=items,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


@router.put("/{identifier}", response_model=EntityResponse)
async def update_entity(
    blueprint_id: str,
    identifier: str,
    data: EntityUpdate,
    service: EntityService = Depends(get_entity_service),
):
    """Update an Entity. Identifier and blueprint_id are immutable."""
    # Manual edits get provenance with source="manual" (D-04)
    provenance_ctx = ProvenanceContext(
        source_type="manual",
        connector_id="api-user",
        connector_type="manual",
        sync_run_id=None,
        priority=0,
    )
    return await service.update(blueprint_id, identifier, data, provenance_context=provenance_ctx)


@router.delete("/{identifier}", status_code=204)
async def delete_entity(
    blueprint_id: str,
    identifier: str,
    service: EntityService = Depends(get_entity_service),
):
    """Delete an Entity by identifier."""
    entity = await service.get(blueprint_id, identifier)
    await service.delete_entity(entity.id)
