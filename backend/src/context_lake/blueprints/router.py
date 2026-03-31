from fastapi import APIRouter, Depends, Query, Response

from context_lake.blueprints.schema_validator import SchemaChangeResult
from context_lake.blueprints.schemas import (
    BlueprintCreate,
    BlueprintResponse,
    BlueprintUpdate,
    DataModelEdge,
    DataModelGraphResponse,
    DataModelNode,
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


@router.get("/graph", response_model=DataModelGraphResponse)
async def get_blueprint_graph(
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Return all blueprints and relations as an aggregated graph.

    Entity counts are batch-computed via GROUP BY (API-01).
    Reverse relations are filtered out to prevent duplicate edges (API-02).
    """
    # Fetch all blueprints (no pagination -- blueprint count is always small)
    blueprints, _ = await service.list(cursor=None, limit=1000)

    # Batch entity counts: single GROUP BY query (per API-01)
    from sqlalchemy import func, select

    from context_lake.entities.models import EntityModel

    count_stmt = select(
        EntityModel.blueprint_id, func.count()
    ).group_by(EntityModel.blueprint_id)
    result = await service.repo.session.execute(count_stmt)
    count_map = dict(result.all())

    nodes = []
    edges = []
    for bp in blueprints:
        nodes.append(DataModelNode(
            identifier=bp.identifier,
            title=bp.title,
            icon=bp.icon,
            description=bp.description,
            entity_count=count_map.get(bp.identifier, 0),
        ))
        # Extract forward relations only -- skip reverse (API-02)
        for rel_key, rel_def in (bp.relations or {}).items():
            if isinstance(rel_def, dict) and rel_def.get("_reverse_of"):
                continue
            target = rel_def.get("target") if isinstance(rel_def, dict) else rel_def.target
            edges.append(DataModelEdge(
                source=bp.identifier,
                target=target,
                relation_id=rel_key,
                title=rel_def.get("title", rel_key) if isinstance(rel_def, dict) else rel_def.title,
                many=rel_def.get("many", False) if isinstance(rel_def, dict) else rel_def.many,
                required=rel_def.get("required", False) if isinstance(rel_def, dict) else rel_def.required,
            ))

    return DataModelGraphResponse(nodes=nodes, edges=edges)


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
