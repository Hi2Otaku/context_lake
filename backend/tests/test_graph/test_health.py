"""Tests for health check and rebuild operations."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from context_lake.graph.client import Neo4jClient
from context_lake.graph.service import GraphSyncService


class _AsyncContextManager:
    """Helper async context manager wrapping a mock session."""

    def __init__(self, session):
        self._session = session

    async def __aenter__(self):
        return self._session

    async def __aexit__(self, *args):
        return False


def _make_driver_and_session():
    """Create a mock driver with session support."""
    driver = MagicMock()
    session = AsyncMock()
    driver.session.return_value = _AsyncContextManager(session)
    return driver, session


def _make_db_session(entity_count=5, relation_count=3):
    """Create a mock SQLAlchemy async session with count results."""
    db_session = AsyncMock()

    # For health: select(func.count()) calls
    entity_result = MagicMock()
    entity_result.scalar.return_value = entity_count
    relation_result = MagicMock()
    relation_result.scalar.return_value = relation_count

    db_session.execute = AsyncMock(side_effect=[entity_result, relation_result])
    return db_session


@pytest.mark.asyncio
async def test_health_returns_counts_when_connected():
    driver, session = _make_driver_and_session()
    session.execute_read = AsyncMock(
        return_value={"entity_count": 5, "relation_count": 3}
    )
    db_session = _make_db_session(entity_count=5, relation_count=3)

    with patch.object(Neo4jClient, "_driver", driver):
        with patch.object(Neo4jClient, "is_connected", return_value=True):
            service = GraphSyncService()
            result = await service.health(db_session)

    assert result["neo4j_connected"] is True
    assert result["pg_entity_count"] == 5
    assert result["pg_relation_count"] == 3
    assert result["neo4j_entity_count"] == 5
    assert result["neo4j_relation_count"] == 3
    assert "in_sync" in result


@pytest.mark.asyncio
async def test_health_in_sync_true_when_counts_match():
    driver, session = _make_driver_and_session()
    session.execute_read = AsyncMock(
        return_value={"entity_count": 10, "relation_count": 7}
    )
    db_session = _make_db_session(entity_count=10, relation_count=7)

    with patch.object(Neo4jClient, "_driver", driver):
        with patch.object(Neo4jClient, "is_connected", return_value=True):
            service = GraphSyncService()
            result = await service.health(db_session)

    assert result["in_sync"] is True


@pytest.mark.asyncio
async def test_health_in_sync_false_when_counts_differ():
    driver, session = _make_driver_and_session()
    session.execute_read = AsyncMock(
        return_value={"entity_count": 8, "relation_count": 3}
    )
    db_session = _make_db_session(entity_count=10, relation_count=3)

    with patch.object(Neo4jClient, "_driver", driver):
        with patch.object(Neo4jClient, "is_connected", return_value=True):
            service = GraphSyncService()
            result = await service.health(db_session)

    assert result["in_sync"] is False


@pytest.mark.asyncio
async def test_health_when_neo4j_disconnected():
    db_session = _make_db_session(entity_count=5, relation_count=3)

    with patch.object(Neo4jClient, "_driver", None):
        with patch.object(Neo4jClient, "is_connected", return_value=False):
            service = GraphSyncService()
            result = await service.health(db_session)

    assert result["neo4j_connected"] is False
    assert result["neo4j_entity_count"] == 0
    assert result["neo4j_relation_count"] == 0
    assert result["in_sync"] is False


@pytest.mark.asyncio
async def test_rebuild_clears_and_repopulates():
    driver, session = _make_driver_and_session()
    session.execute_write = AsyncMock()

    # Mock db_session to return entities and relations
    db_session = AsyncMock()

    # Create mock entity
    mock_entity = MagicMock()
    mock_entity.id = "ent-uuid-1"
    mock_entity.title = "Service A"
    mock_entity.identifier = "svc-a"
    mock_entity.blueprint_id = "service"
    mock_entity.owner = "team-1"
    mock_entity.created_at = MagicMock()
    mock_entity.created_at.isoformat.return_value = "2026-01-01T00:00:00"
    mock_entity.updated_at = MagicMock()
    mock_entity.updated_at.isoformat.return_value = "2026-01-02T00:00:00"

    # Create mock relation
    mock_relation = MagicMock()
    mock_relation.source_entity_id = "ent-uuid-1"
    mock_relation.target_entity_id = "ent-uuid-2"
    mock_relation.relation_id = "depends_on"

    # Mock select results
    entity_result = MagicMock()
    entity_scalars = MagicMock()
    entity_scalars.all.return_value = [mock_entity]
    entity_result.scalars.return_value = entity_scalars

    relation_result = MagicMock()
    relation_scalars = MagicMock()
    relation_scalars.all.return_value = [mock_relation]
    relation_result.scalars.return_value = relation_scalars

    db_session.execute = AsyncMock(side_effect=[entity_result, relation_result])

    with patch.object(Neo4jClient, "_driver", driver):
        with patch.object(Neo4jClient, "is_connected", return_value=True):
            service = GraphSyncService()
            result = await service.rebuild(db_session)

    assert result["entities_synced"] == 1
    assert result["relations_synced"] == 1

    # Verify clear_graph, batch_merge_entities, batch_merge_relations were called
    write_calls = session.execute_write.call_args_list
    assert len(write_calls) == 3
    # First call is clear_graph
    from context_lake.graph.queries import clear_graph, batch_merge_entities, batch_merge_relations
    assert write_calls[0].args[0] is clear_graph
    assert write_calls[1].args[0] is batch_merge_entities
    assert write_calls[2].args[0] is batch_merge_relations
