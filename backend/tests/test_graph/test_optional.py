"""Tests for graceful degradation without Neo4j (D-11)."""

from unittest.mock import AsyncMock, patch

import pytest

from context_lake.exceptions import ServiceUnavailable
from context_lake.graph.client import Neo4jClient
from context_lake.graph.service import GraphSyncService


def _make_mock_entity():
    """Create a minimal mock entity for testing."""
    from unittest.mock import MagicMock
    from datetime import datetime, timezone
    import uuid

    entity = MagicMock()
    entity.id = uuid.uuid4()
    entity.blueprint_id = "test-bp"
    entity.identifier = "test-entity"
    entity.title = "Test Entity"
    entity.owner = ["team-a"]
    entity.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    entity.updated_at = datetime(2026, 1, 2, tzinfo=timezone.utc)
    return entity


class TestGracefulDegradation:
    async def test_service_unavailable_when_disconnected(self, disconnected_graph_sync):
        service = disconnected_graph_sync
        entity = _make_mock_entity()

        with pytest.raises(ServiceUnavailable):
            await service.sync_entity(entity)

    async def test_neo4j_client_is_connected_false_when_no_driver(self):
        with patch.object(Neo4jClient, "_driver", None):
            assert Neo4jClient.is_connected() is False

    async def test_neo4j_client_is_connected_true_when_driver_set(self):
        mock_driver = AsyncMock()
        with patch.object(Neo4jClient, "_driver", mock_driver):
            assert Neo4jClient.is_connected() is True
