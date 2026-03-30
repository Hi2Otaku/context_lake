"""Tests for integration REST API endpoints."""

from __future__ import annotations

import pytest


@pytest.fixture
async def test_blueprint(authenticated_client):
    """Create a blueprint via API for integration targets."""
    resp = await authenticated_client.post(
        "/api/v1/blueprints",
        json={
            "identifier": "mock-service",
            "title": "Mock Service",
            "schema_": {
                "properties": {
                    "language": {"type": "string", "title": "Language"},
                    "tier": {"type": "string", "title": "Tier"},
                },
                "required": [],
            },
            "relations": {},
        },
    )
    assert resp.status_code == 201
    return resp.json()


@pytest.fixture
async def test_integration(authenticated_client, test_blueprint):
    """Create an integration via API."""
    resp = await authenticated_client.post(
        "/api/v1/integrations",
        json={
            "identifier": "test-mock",
            "title": "Test Mock Integration",
            "connector_type": "mock",
            "target_blueprint_id": "mock-service",
            "credentials": {"token": "fake"},
        },
    )
    assert resp.status_code == 201
    return resp.json()


class TestIntegrationCRUD:
    """Test integration CRUD endpoints."""

    async def test_create_integration(self, authenticated_client, test_blueprint):
        resp = await authenticated_client.post(
            "/api/v1/integrations",
            json={
                "identifier": "crud-test",
                "title": "CRUD Test",
                "connector_type": "mock",
                "target_blueprint_id": "mock-service",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["identifier"] == "crud-test"
        assert data["connector_type"] == "mock"
        assert data["enabled"] is True
        # credentials should not be in response
        assert "credentials_encrypted" not in data
        assert "credentials" not in data

    async def test_list_integrations(self, authenticated_client, test_integration):
        resp = await authenticated_client.get("/api/v1/integrations")
        assert resp.status_code == 200
        data = resp.json()
        assert "data" in data
        assert len(data["data"]) >= 1
        assert "cursor" in data

    async def test_get_integration(self, authenticated_client, test_integration):
        resp = await authenticated_client.get("/api/v1/integrations/test-mock")
        assert resp.status_code == 200
        data = resp.json()
        assert data["identifier"] == "test-mock"

    async def test_update_integration(self, authenticated_client, test_integration):
        resp = await authenticated_client.patch(
            "/api/v1/integrations/test-mock",
            json={"title": "Updated Title"},
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "Updated Title"

    async def test_delete_integration(self, authenticated_client, test_integration):
        resp = await authenticated_client.delete("/api/v1/integrations/test-mock")
        assert resp.status_code == 204

        # Verify it's gone
        resp = await authenticated_client.get("/api/v1/integrations/test-mock")
        assert resp.status_code == 404

    async def test_get_nonexistent_integration(self, authenticated_client):
        resp = await authenticated_client.get("/api/v1/integrations/nonexistent")
        assert resp.status_code == 404


class TestSyncTrigger:
    """Test sync trigger endpoints."""

    async def test_trigger_full_sync(self, authenticated_client, test_integration):
        resp = await authenticated_client.post(
            "/api/v1/integrations/test-mock/sync"
        )
        assert resp.status_code == 202
        data = resp.json()
        assert "sync_run_id" in data
        assert data["status"] == "pending"

    async def test_trigger_incremental_sync(
        self, authenticated_client, test_integration
    ):
        resp = await authenticated_client.post(
            "/api/v1/integrations/test-mock/sync/incremental"
        )
        assert resp.status_code == 202
        data = resp.json()
        assert "sync_run_id" in data
        assert data["status"] == "pending"


class TestSyncRunStatus:
    """Test sync run status endpoints."""

    async def test_get_sync_run(self, authenticated_client, test_integration):
        # Trigger a sync first
        trigger_resp = await authenticated_client.post(
            "/api/v1/integrations/test-mock/sync"
        )
        sync_run_id = trigger_resp.json()["sync_run_id"]

        # Get sync run status
        resp = await authenticated_client.get(
            f"/api/v1/integrations/test-mock/sync-runs/{sync_run_id}"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == sync_run_id
        assert data["sync_type"] == "full"

    async def test_list_sync_runs(self, authenticated_client, test_integration):
        # Trigger a sync
        await authenticated_client.post("/api/v1/integrations/test-mock/sync")

        # List sync runs
        resp = await authenticated_client.get(
            "/api/v1/integrations/test-mock/sync-runs"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "data" in data
        assert len(data["data"]) >= 1


class TestMappingCRUD:
    """Test mapping CRUD endpoints."""

    async def test_create_mapping(self, authenticated_client, test_integration):
        resp = await authenticated_client.post(
            "/api/v1/integrations/mappings",
            json={
                "connector_type": "mock",
                "source_kind": "service",
                "jq_expression": ".",
                "integration_id": test_integration["id"],
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["jq_expression"] == "."
        assert data["connector_type"] == "mock"

    async def test_create_mapping_with_sample_input(
        self, authenticated_client, test_integration
    ):
        resp = await authenticated_client.post(
            "/api/v1/integrations/mappings",
            json={
                "connector_type": "mock",
                "source_kind": "service",
                "jq_expression": ".identifier",
                "sample_input": {"identifier": "test-svc"},
            },
        )
        assert resp.status_code == 201

    async def test_list_mappings(self, authenticated_client, test_integration):
        # Create a mapping first
        await authenticated_client.post(
            "/api/v1/integrations/mappings",
            json={
                "connector_type": "mock",
                "source_kind": "service",
                "jq_expression": ".",
                "integration_id": test_integration["id"],
            },
        )

        resp = await authenticated_client.get(
            "/api/v1/integrations/test-mock/mappings"
        )
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 1

    async def test_delete_mapping(self, authenticated_client, test_integration):
        # Create a mapping
        create_resp = await authenticated_client.post(
            "/api/v1/integrations/mappings",
            json={
                "connector_type": "mock",
                "source_kind": "service",
                "jq_expression": ".",
                "integration_id": test_integration["id"],
            },
        )
        mapping_id = create_resp.json()["id"]

        # Delete it
        resp = await authenticated_client.delete(
            f"/api/v1/integrations/mappings/{mapping_id}"
        )
        assert resp.status_code == 204


class TestAuthRequired:
    """Test that all endpoints require authentication."""

    async def test_create_requires_auth(self, client):
        resp = await client.post(
            "/api/v1/integrations", json={"identifier": "x", "title": "X", "connector_type": "mock"}
        )
        assert resp.status_code == 401

    async def test_list_requires_auth(self, client):
        resp = await client.get("/api/v1/integrations")
        assert resp.status_code == 401

    async def test_get_requires_auth(self, client):
        resp = await client.get("/api/v1/integrations/test-mock")
        assert resp.status_code == 401

    async def test_sync_requires_auth(self, client):
        resp = await client.post("/api/v1/integrations/test-mock/sync")
        assert resp.status_code == 401

    async def test_sync_runs_requires_auth(self, client):
        resp = await client.get("/api/v1/integrations/test-mock/sync-runs")
        assert resp.status_code == 401

    async def test_mappings_requires_auth(self, client):
        resp = await client.post(
            "/api/v1/integrations/mappings",
            json={"connector_type": "mock", "source_kind": "s", "jq_expression": "."},
        )
        assert resp.status_code == 401
