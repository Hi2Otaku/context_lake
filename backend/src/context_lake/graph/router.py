"""Graph query REST endpoints."""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.database import get_session
from context_lake.exceptions import ServiceUnavailable
from context_lake.graph.client import Neo4jClient
from context_lake.graph.schemas import (
    BlastRadiusNode,
    BlastRadiusResponse,
    GraphHealthResponse,
    TraversalNode,
    TraversalResponse,
)
from context_lake.graph.service import GraphSyncService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/graph", tags=["graph"])


def require_neo4j() -> GraphSyncService:
    """Dependency that ensures Neo4j is connected. Returns 503 if not."""
    if not Neo4jClient.is_connected():
        raise ServiceUnavailable(
            detail="Neo4j is not available. Graph features are disabled."
        )
    return GraphSyncService()


@router.get("/traverse/{entity_id}", response_model=TraversalResponse)
async def traverse(
    entity_id: str,
    depth: int = Query(default=3, ge=1, le=5, description="Traversal depth (1-5)"),
    blueprint_type: str | None = Query(
        default=None, description="Filter by blueprint type"
    ),
    relation_type: str | None = Query(
        default=None, description="Filter by relation type"
    ),
    graph_sync: GraphSyncService = Depends(require_neo4j),
) -> TraversalResponse:
    """Multi-hop dependency traversal from an entity."""
    nodes = await graph_sync.traverse(
        entity_pg_id=entity_id,
        depth=depth,
        blueprint_filter=blueprint_type,
        relation_filter=relation_type,
    )
    return TraversalResponse(
        start_entity_id=entity_id,
        depth=depth,
        nodes=[TraversalNode(**n) for n in nodes],
    )


@router.get("/blast-radius/{entity_id}", response_model=BlastRadiusResponse)
async def blast_radius(
    entity_id: str,
    max_depth: int = Query(default=5, ge=1, le=10, description="Maximum depth"),
    graph_sync: GraphSyncService = Depends(require_neo4j),
) -> BlastRadiusResponse:
    """Impact analysis: what entities are affected if this entity goes down."""
    affected = await graph_sync.blast_radius(
        entity_pg_id=entity_id,
        max_depth=max_depth,
    )
    return BlastRadiusResponse(
        target_entity_id=entity_id,
        max_depth=max_depth,
        affected=[BlastRadiusNode(**a) for a in affected],
        total_affected=len(affected),
    )


@router.post("/rebuild")
async def rebuild_graph(
    graph_sync: GraphSyncService = Depends(require_neo4j),
    session: AsyncSession = Depends(get_session),
) -> dict:
    """Full graph rebuild from PostgreSQL. Drops all Neo4j data and recreates."""
    result = await graph_sync.rebuild(session)
    return {
        "status": "completed",
        "entities_synced": result["entities_synced"],
        "relations_synced": result["relations_synced"],
    }


@router.get("/health", response_model=GraphHealthResponse)
async def graph_health(
    session: AsyncSession = Depends(get_session),
) -> GraphHealthResponse:
    """Health check comparing entity/relation counts between PostgreSQL and Neo4j.

    Note: This endpoint does NOT require Neo4j to be connected.
    When Neo4j is disconnected, it returns neo4j_connected=False with zero counts.
    """
    graph_sync = GraphSyncService()
    health_data = await graph_sync.health(session)
    return GraphHealthResponse(**health_data)
