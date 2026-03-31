"""Tests for graph REST endpoints with mocked Neo4j."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from context_lake.graph.client import Neo4jClient
from context_lake.graph.service import GraphSyncService


SAMPLE_ENTITY_ID = "550e8400-e29b-41d4-a716-446655440000"

SAMPLE_TRAVERSE_RESULT = [
    {"pg_id": "uuid-1", "title": "Svc A", "identifier": "svc-a",
     "blueprint_id": "service", "depth": 1},
    {"pg_id": "uuid-2", "title": "Svc B", "identifier": "svc-b",
     "blueprint_id": "service", "depth": 2},
]

SAMPLE_BLAST_RESULT = [
    {"pg_id": "uuid-a", "title": "Frontend", "identifier": "frontend",
     "blueprint_id": "web-app", "depth": 1,
     "path": ["frontend", "target-svc"]},
]

SAMPLE_HEALTH_RESULT = {
    "neo4j_connected": True,
    "pg_entity_count": 10,
    "neo4j_entity_count": 10,
    "pg_relation_count": 5,
    "neo4j_relation_count": 5,
    "in_sync": True,
}


@pytest.mark.asyncio
async def test_traverse_endpoint_returns_200(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=True):
        with patch.object(
            GraphSyncService, "traverse", new_callable=AsyncMock,
            return_value=SAMPLE_TRAVERSE_RESULT,
        ):
            resp = await authenticated_client.get(
                f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}?depth=2"
            )
    assert resp.status_code == 200
    data = resp.json()
    assert data["start_entity_id"] == SAMPLE_ENTITY_ID
    assert data["depth"] == 2
    assert len(data["nodes"]) == 2


@pytest.mark.asyncio
async def test_traverse_endpoint_with_filters(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=True):
        mock_traverse = AsyncMock(return_value=SAMPLE_TRAVERSE_RESULT)
        with patch.object(GraphSyncService, "traverse", mock_traverse):
            resp = await authenticated_client.get(
                f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}"
                "?depth=2&blueprint_type=git-repository&relation_type=deployed_in"
            )
    assert resp.status_code == 200
    # Verify filters were passed to service
    mock_traverse.assert_called_once_with(
        entity_pg_id=SAMPLE_ENTITY_ID,
        depth=2,
        blueprint_filter="git-repository",
        relation_filter="deployed_in",
    )


@pytest.mark.asyncio
async def test_traverse_endpoint_validates_depth_range(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=True):
        # depth=0 should fail validation
        resp = await authenticated_client.get(
            f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}?depth=0"
        )
        assert resp.status_code == 422

        # depth=6 should fail validation
        resp = await authenticated_client.get(
            f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}?depth=6"
        )
        assert resp.status_code == 422


@pytest.mark.asyncio
async def test_blast_radius_endpoint_returns_200(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=True):
        with patch.object(
            GraphSyncService, "blast_radius", new_callable=AsyncMock,
            return_value=SAMPLE_BLAST_RESULT,
        ):
            resp = await authenticated_client.get(
                f"/api/v1/graph/blast-radius/{SAMPLE_ENTITY_ID}"
            )
    assert resp.status_code == 200
    data = resp.json()
    assert data["target_entity_id"] == SAMPLE_ENTITY_ID
    assert data["total_affected"] == 1
    assert len(data["affected"]) == 1


@pytest.mark.asyncio
async def test_rebuild_endpoint_returns_200(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=True):
        with patch.object(
            GraphSyncService, "rebuild", new_callable=AsyncMock,
            return_value={"entities_synced": 10, "relations_synced": 5},
        ):
            resp = await authenticated_client.post("/api/v1/graph/rebuild")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["entities_synced"] == 10
    assert data["relations_synced"] == 5


@pytest.mark.asyncio
async def test_health_endpoint_returns_200(authenticated_client):
    with patch.object(
        GraphSyncService, "health", new_callable=AsyncMock,
        return_value=SAMPLE_HEALTH_RESULT,
    ):
        resp = await authenticated_client.get("/api/v1/graph/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["neo4j_connected"] is True
    assert data["in_sync"] is True
    assert data["pg_entity_count"] == 10
    assert data["neo4j_entity_count"] == 10


@pytest.mark.asyncio
async def test_traverse_returns_503_when_neo4j_disconnected(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=False):
        resp = await authenticated_client.get(
            f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}"
        )
    assert resp.status_code == 503
    assert "Neo4j is not available" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_blast_radius_returns_503_when_neo4j_disconnected(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=False):
        resp = await authenticated_client.get(
            f"/api/v1/graph/blast-radius/{SAMPLE_ENTITY_ID}"
        )
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_rebuild_returns_503_when_neo4j_disconnected(authenticated_client):
    with patch.object(Neo4jClient, "is_connected", return_value=False):
        resp = await authenticated_client.post("/api/v1/graph/rebuild")
    assert resp.status_code == 503


@pytest.mark.asyncio
async def test_health_works_without_neo4j(authenticated_client):
    disconnected_health = {
        "neo4j_connected": False,
        "pg_entity_count": 5,
        "neo4j_entity_count": 0,
        "pg_relation_count": 3,
        "neo4j_relation_count": 0,
        "in_sync": False,
    }
    with patch.object(
        GraphSyncService, "health", new_callable=AsyncMock,
        return_value=disconnected_health,
    ):
        resp = await authenticated_client.get("/api/v1/graph/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["neo4j_connected"] is False
    assert data["in_sync"] is False


@pytest.mark.asyncio
async def test_graph_endpoints_require_auth(client):
    """Unauthenticated requests should get 401."""
    resp = await client.get(f"/api/v1/graph/traverse/{SAMPLE_ENTITY_ID}")
    assert resp.status_code == 401

    resp = await client.get(f"/api/v1/graph/blast-radius/{SAMPLE_ENTITY_ID}")
    assert resp.status_code == 401

    resp = await client.post("/api/v1/graph/rebuild")
    assert resp.status_code == 401

    resp = await client.get("/api/v1/graph/health")
    assert resp.status_code == 401
