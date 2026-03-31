from fastapi import APIRouter, Depends, Query, Response

from context_lake.blueprints.schema_validator import SchemaChangeResult
from context_lake.blueprints.schemas import (
    BlueprintCreate,
    BlueprintResponse,
    BlueprintUpdate,
    SchemaChangeResponse,
)
from context_lake.blueprints.service import BlueprintService, get_blueprint_service
from context_lake.pagination import PaginatedResponse

router = APIRouter(prefix="/api/v1/blueprints", tags=["blueprints"])


@router.post("", response_model=BlueprintResponse, status_code=201)
async def create_blueprint(
    data: BlueprintCreate,
    response: Response,
    upsert: bool = Query(False),
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Create a new Blueprint, or upsert if ?upsert=true (D-11)."""
    if upsert:
        blueprint, created = await service.upsert(data)
        if not created:
            response.status_code = 200
        return blueprint
    return await service.create(data)


@router.get("/{identifier}", response_model=BlueprintResponse)
async def get_blueprint(
    identifier: str,
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Retrieve a single Blueprint by identifier."""
    return await service.get(identifier)


@router.get("", response_model=PaginatedResponse[BlueprintResponse])
async def list_blueprints(
    cursor: str | None = Query(None),
    limit: int = Query(25, ge=1, le=100),
    service: BlueprintService = Depends(get_blueprint_service),
):
    """List Blueprints with cursor-based pagination (D-09)."""
    items, next_cursor = await service.list(cursor, limit)
    return PaginatedResponse(
        items=items,
        next_cursor=next_cursor,
        has_more=next_cursor is not None,
    )


@router.put("/{identifier}", response_model=None)
async def update_blueprint(
    identifier: str,
    data: BlueprintUpdate,
    dry_run: bool = Query(False),
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Update a Blueprint. Identifier is immutable (D-04).

    Use ?dry_run=true to preview schema change impact without applying.
    """
    result = await service.update(identifier, data, dry_run=dry_run)

    if isinstance(result, SchemaChangeResult):
        return SchemaChangeResponse(
            total_entities=result.total_entities,
            affected_count=result.affected_count,
            safe_to_apply=result.safe_to_apply,
            violations=[
                impact.model_dump() for impact in result.violations
            ],
        )

    return BlueprintResponse.model_validate(result)


@router.delete("/{identifier}", status_code=204)
async def delete_blueprint(
    identifier: str,
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Delete a Blueprint by identifier."""
    await service.delete(identifier)
