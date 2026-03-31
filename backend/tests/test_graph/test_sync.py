"""Tests for entity and relation sync to Neo4j via GraphSyncService."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from context_lake.graph.service import GraphSyncService


def _make_mock_entity(
    blueprint_id: str = "git-repository",
    identifier: str = "my-repo",
    title: str = "MyRepo",
    owner: list | None = None,
) -> MagicMock:
    """Create a mock EntityModel for testing."""
    entity = MagicMock()
    entity.id = uuid.uuid4()
    entity.blueprint_id = blueprint_id
    entity.identifier = identifier
    entity.title = title
    entity.owner = owner or ["team-a"]
    entity.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    entity.updated_at = datetime(2026, 1, 2, tzinfo=timezone.utc)
    entity.properties = {}
    return entity


class TestSyncEntity:
    async def test_sync_entity_calls_merge_with_dual_labels(self, graph_sync_service):
        service, driver, session = graph_sync_service
        entity = _make_mock_entity(blueprint_id="git-repository")

        await service.sync_entity(entity)

        session.execute_write.assert_called_once()
        call_args = session.execute_write.call_args
        tx_fn = call_args[0][0]
        entity_data = call_args[0][1]

        assert entity_data["pg_id"] == str(entity.id)
        assert entity_data["blueprint_id"] == "git-repository"
        assert entity_data["title"] == "MyRepo"
        assert entity_data["identifier"] == "my-repo"

        # Verify the static method constructs correct query with dual labels
        mock_tx = AsyncMock()
        await GraphSyncService._merge_entity_node(mock_tx, entity_data)
        query = mock_tx.run.call_args[0][0]
        assert ":Entity:`git-repository`" in query
        assert "MERGE" in query

    async def test_sync_entity_with_hyphenated_blueprint(self, graph_sync_service):
        service, driver, session = graph_sync_service
        entity = _make_mock_entity(blueprint_id="k8s-deployment")

        await service.sync_entity(entity)

        call_args = session.execute_write.call_args
        entity_data = call_args[0][1]

        mock_tx = AsyncMock()
        await GraphSyncService._merge_entity_node(mock_tx, entity_data)
        query = mock_tx.run.call_args[0][0]
        assert ":Entity:`k8s-deployment`" in query


class TestDeleteEntity:
    async def test_delete_entity_calls_detach_delete(self, graph_sync_service):
        service, driver, session = graph_sync_service
        entity_id = uuid.uuid4()

        await service.delete_entity(entity_id)

        session.execute_write.assert_called_once()
        # The lambda passed to execute_write is not async — it returns a coroutine from tx.run
        # But since it's wrapped in execute_write mock, we just verify it was called
        call_args = session.execute_write.call_args
        tx_fn = call_args[0][0]
        # Execute the lambda with an async-compatible mock
        mock_tx = AsyncMock()
        result = tx_fn(mock_tx)
        # tx_fn is a lambda that returns tx.run(...) which is an awaitable
        query = mock_tx.run.call_args[0][0]
        assert "DETACH DELETE" in query
        assert "pg_id" in query


class TestSyncRelation:
    async def test_sync_relation_creates_edge(self, graph_sync_service):
        service, driver, session = graph_sync_service
        source_id = uuid.uuid4()
        target_id = uuid.uuid4()

        await service.sync_relation(source_id, target_id, "deployed_in")

        session.execute_write.assert_called_once()
        call_args = session.execute_write.call_args
        tx_fn = call_args[0][0]
        source_pg_id = call_args[0][1]
        target_pg_id = call_args[0][2]
        relation_id = call_args[0][3]

        mock_tx = AsyncMock()
        await tx_fn(mock_tx, source_pg_id, target_pg_id, relation_id)
        query = mock_tx.run.call_args[0][0]
        assert ":`deployed_in`" in query
        assert "MERGE" in query

    async def test_delete_relation_removes_edge(self, graph_sync_service):
        service, driver, session = graph_sync_service
        source_id = uuid.uuid4()
        target_id = uuid.uuid4()

        await service.delete_relation(source_id, target_id, "deployed_in")

        session.execute_write.assert_called_once()
        call_args = session.execute_write.call_args
        tx_fn = call_args[0][0]
        source_pg_id = call_args[0][1]
        target_pg_id = call_args[0][2]
        relation_id = call_args[0][3]

        mock_tx = AsyncMock()
        await tx_fn(mock_tx, source_pg_id, target_pg_id, relation_id)
        query = mock_tx.run.call_args[0][0]
        assert "DELETE" in query
        assert ":`deployed_in`" in query
