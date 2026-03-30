"""Tests for BaseConnector, MockConnector, and IntegrationRepository."""

import uuid
from datetime import datetime, timezone

import pytest

from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.connector.mock import MockConnector
from context_lake.integrations.repository import IntegrationRepository


class TestMockConnector:
    """Tests for MockConnector extending BaseConnector."""

    @pytest.fixture
    def connector(self):
        return MockConnector(config={})

    def test_extends_base_connector(self, connector):
        """Test 1: MockConnector is an instance of BaseConnector."""
        assert isinstance(connector, BaseConnector)

    def test_get_kind_returns_mock(self, connector):
        """Test 2: get_kind() returns 'mock'."""
        assert connector.get_kind() == "mock"

    @pytest.mark.asyncio
    async def test_authenticate_succeeds(self, connector):
        """Test 3: authenticate() completes without error."""
        await connector.authenticate()  # Should not raise

    @pytest.mark.asyncio
    async def test_fetch_all_returns_entity_dicts(self, connector):
        """Test 4: fetch_all() returns list of dicts with required keys."""
        results = await connector.fetch_all()
        assert isinstance(results, list)
        assert len(results) >= 1
        for item in results:
            assert "identifier" in item
            assert "title" in item
            assert "properties" in item

    @pytest.mark.asyncio
    async def test_fetch_all_returns_10_entities(self, connector):
        """fetch_all returns exactly 10 mock entities."""
        results = await connector.fetch_all()
        assert len(results) == 10

    @pytest.mark.asyncio
    async def test_fetch_changes_returns_subset(self, connector):
        """Test 5: fetch_changes(since) returns a list (subset or all)."""
        since = datetime(2020, 1, 1, tzinfo=timezone.utc)
        results = await connector.fetch_changes(since)
        assert isinstance(results, list)
        assert len(results) <= 10

    def test_record_error_and_errors_property(self, connector):
        """Test 6: record_error appends; errors property returns list."""
        assert connector.errors == []
        connector.record_error({"id": 1}, "some error")
        assert len(connector.errors) == 1
        assert connector.errors[0]["error"] == "some error"
        connector.record_error({"id": 2}, "another error")
        assert len(connector.errors) == 2


class TestIntegrationRepository:
    """Tests for IntegrationRepository CRUD operations."""

    @pytest.mark.asyncio
    async def test_create_integration(self, db_session):
        """Test 7: create() persists an IntegrationConfig."""
        repo = IntegrationRepository(db_session)
        integration = await repo.create_integration(
            identifier="test-gitlab",
            title="Test GitLab",
            connector_type="gitlab",
            target_blueprint_id=None,
        )
        assert integration.id is not None
        assert integration.identifier == "test-gitlab"
        assert integration.connector_type == "gitlab"
        assert integration.enabled is True

    @pytest.mark.asyncio
    async def test_get_by_identifier(self, db_session):
        """Test 8: get_integration_by_identifier() retrieves by identifier."""
        repo = IntegrationRepository(db_session)
        created = await repo.create_integration(
            identifier="test-github",
            title="Test GitHub",
            connector_type="github",
            target_blueprint_id=None,
        )
        found = await repo.get_integration_by_identifier("test-github")
        assert found is not None
        assert found.id == created.id

    @pytest.mark.asyncio
    async def test_get_by_identifier_not_found(self, db_session):
        """get_integration_by_identifier returns None for missing identifier."""
        repo = IntegrationRepository(db_session)
        found = await repo.get_integration_by_identifier("nonexistent")
        assert found is None

    @pytest.mark.asyncio
    async def test_create_sync_run(self, db_session):
        """Test 9: create_sync_run() creates a SyncRun with status 'pending'."""
        repo = IntegrationRepository(db_session)
        integration = await repo.create_integration(
            identifier="test-sync-run",
            title="Test Sync Run",
            connector_type="mock",
            target_blueprint_id=None,
        )
        sync_run = await repo.create_sync_run(
            integration_id=integration.id,
            sync_type="full",
        )
        assert sync_run.id is not None
        assert sync_run.status == "pending"
        assert sync_run.sync_type == "full"
        assert sync_run.integration_id == integration.id

    @pytest.mark.asyncio
    async def test_update_sync_run(self, db_session):
        """Test 10: update_sync_run() updates status and counts."""
        repo = IntegrationRepository(db_session)
        integration = await repo.create_integration(
            identifier="test-update-sync",
            title="Test Update Sync",
            connector_type="mock",
            target_blueprint_id=None,
        )
        sync_run = await repo.create_sync_run(
            integration_id=integration.id,
            sync_type="full",
        )
        updated = await repo.update_sync_run(
            id=sync_run.id,
            status="completed",
            entities_processed=50,
            entities_created=30,
            entities_updated=20,
        )
        assert updated.status == "completed"
        assert updated.entities_processed == 50
        assert updated.entities_created == 30
        assert updated.entities_updated == 20
