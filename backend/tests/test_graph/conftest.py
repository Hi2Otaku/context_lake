"""Test fixtures for graph sync tests with mocked Neo4j driver."""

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


@pytest.fixture
def mock_neo4j_driver():
    """Mock AsyncDriver with session that supports execute_write/execute_read."""
    driver = MagicMock()
    session = AsyncMock()
    driver.session.return_value = _AsyncContextManager(session)
    return driver, session


@pytest.fixture
def graph_sync_service(mock_neo4j_driver):
    """GraphSyncService with mocked Neo4j driver."""
    driver, session = mock_neo4j_driver
    with patch.object(Neo4jClient, "_driver", driver):
        with patch.object(Neo4jClient, "is_connected", return_value=True):
            service = GraphSyncService()
            yield service, driver, session


@pytest.fixture
def disconnected_graph_sync():
    """GraphSyncService with Neo4j disconnected."""
    with patch.object(Neo4jClient, "_driver", None):
        with patch.object(Neo4jClient, "is_connected", return_value=False):
            service = GraphSyncService()
            yield service
