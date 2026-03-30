"""Entity relation REST API endpoints under /api/v1/entities/{entity_id}/relations."""

import uuid

from fastapi import APIRouter, Depends

from context_lake.relations.schemas import RelationCreate, RelationResponse
from context_lake.relations.service import RelationService, get_relation_service

router = APIRouter(
    prefix="/api/v1/entities/{entity_id}/relations",
    tags=["relations"],
)


@router.post("", response_model=RelationResponse, status_code=201)
async def create_relation(
    entity_id: uuid.UUID,
    data: RelationCreate,
    service: RelationService = Depends(get_relation_service),
):
    """Create a relation from this entity to another entity."""
    return await service.create(entity_id, data)


@router.get("", response_model=list[RelationResponse])
async def list_relations(
    entity_id: uuid.UUID,
    service: RelationService = Depends(get_relation_service),
):
    """List all relations for an entity (both as source and target)."""
    return await service.list_for_entity(entity_id)


@router.delete("/{relation_id}", status_code=204)
async def delete_relation(
    entity_id: uuid.UUID,
    relation_id: uuid.UUID,
    service: RelationService = Depends(get_relation_service),
):
    """Delete a specific relation belonging to this entity."""
    await service.delete(entity_id, relation_id)
