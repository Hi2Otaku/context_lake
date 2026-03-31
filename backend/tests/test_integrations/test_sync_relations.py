"""Tests for __owner_refs relation creation in execute_sync (D-02).

Validates that execute_sync processes __owner_refs after entity upserts
to create catalog relations (two-pass: entities first, then relations).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


def _make_integration(connector_type="mock", sync_state=None):
    """Create a mock IntegrationConfig."""
    return SimpleNamespace(
        id=uuid.uuid4(),
        identifier="test-integration",
        connector_type=connector_type,
        target_blueprint_id="k8s-pod",
        credentials_encrypted="fake-encrypted",
        sync_state=sync_state or {},
        priority=100,
    )


def _make_sync_run(integration_id, sync_type="full"):
    """Create a mock SyncRun."""
    return SimpleNamespace(
        id=uuid.uuid4(),
        integration_id=integration_id,
        sync_type=sync_type,
        status="pending",
    )


def _make_entity(blueprint_id, identifier, properties=None):
    """Create a mock EntityModel."""
    return SimpleNamespace(
        id=uuid.uuid4(),
        blueprint_id=blueprint_id,
        identifier=identifier,
        properties=properties or {},
    )


def _make_mapping(source_kind, target_blueprint_id, jq_expression="."):
    """Create a mock mapping."""
    return SimpleNamespace(
        source_kind=source_kind,
        target_blueprint_id=target_blueprint_id,
        jq_expression=jq_expression,
    )


class _MockConnectorWithOwnerRefs:
    """Mock connector that returns records with __owner_refs."""

    def __init__(self, records):
        self._records = records
        self._errors = []

    async def authenticate(self):
        pass

    async def fetch_all(self):
        return self._records

    async def fetch_changes(self, since):
        return self._records

    def get_kind(self):
        return "mock"

    def record_error(self, raw_record, error):
        self._errors.append({"record": raw_record, "error": error})

    @property
    def errors(self):
        return list(self._errors)


@pytest.fixture
def mock_service():
    """Create a mock IntegrationService with mocked dependencies."""
    from context_lake.integrations.service import IntegrationService

    service = IntegrationService.__new__(IntegrationService)
    service.repo = AsyncMock()
    service.entity_service = AsyncMock()
    service.entity_service.repo = AsyncMock()
    service.blueprint_repo = AsyncMock()
    service.encryptor = MagicMock()
    service.mapping_engine = MagicMock()

    # Default: encryptor returns empty dict
    service.encryptor.decrypt.return_value = {}

    return service


@pytest.mark.asyncio
async def test_execute_sync_creates_relations_from_owner_refs(mock_service):
    """Verify that __owner_refs in mapped records create entity relations."""
    integration = _make_integration()
    sync_run = _make_sync_run(integration.id)

    # Set up repo mocks
    mock_service.repo.get_sync_run = AsyncMock(return_value=sync_run)
    mock_service.repo.get_integration_by_id = AsyncMock(return_value=integration)
    mock_service.repo.update_sync_run = AsyncMock()
    mock_service.repo.update_integration = AsyncMock()
    mock_service.repo.get_mappings_for_integration = AsyncMock(return_value=[])
    mock_service.repo.get_default_mappings = AsyncMock(return_value=[])

    # Mock connector that returns a record with __owner_refs
    raw_records = [
        {
            "__source_kind": "k8s_pod",
            "identifier": "k8s-pod-mycluster-default-nginx-abc123",
            "title": "nginx-abc123",
            "owner": ["system"],
            "properties": {
                "namespace": "default",
                "cluster": "mycluster",
            },
            "__owner_refs": [
                {"kind": "ReplicaSet", "name": "nginx-abc", "uid": "rs-uid-1"},
            ],
        }
    ]

    # Patch connector registry to use our mock connector
    connector = _MockConnectorWithOwnerRefs(raw_records)
    with patch.dict(
        "context_lake.integrations.service.IntegrationService.CONNECTOR_REGISTRY",
        {"mock": lambda config: connector},
    ):
        # Since we have no mappings, the raw record IS the mapped record
        # mapping_engine.transform won't be called (no mappings)

        # Mock entity upsert to succeed
        pod_entity = _make_entity(
            "k8s-pod",
            "k8s-pod-mycluster-default-nginx-abc123",
            {"namespace": "default", "cluster": "mycluster"},
        )
        mock_service.entity_service.upsert = AsyncMock(return_value=(pod_entity, True))

        # Mock get_by_identifier for source entity lookup
        rs_entity = _make_entity("k8s-replicaset", "k8s-rs-mycluster-default-nginx-abc")

        async def get_by_identifier_side_effect(bp_id, identifier):
            if bp_id == "k8s-pod" and identifier == "k8s-pod-mycluster-default-nginx-abc123":
                return pod_entity
            if bp_id == "k8s-replicaset" and identifier == "k8s-rs-mycluster-default-nginx-abc":
                return rs_entity
            if bp_id == "k8s-namespace" and identifier == "k8s-ns-mycluster-default":
                return _make_entity("k8s-namespace", "k8s-ns-mycluster-default")
            return None

        mock_service.entity_service.repo.get_by_identifier = AsyncMock(
            side_effect=get_by_identifier_side_effect
        )
        mock_service.entity_service.repo.create_relation = AsyncMock()

        result = await mock_service.execute_sync(sync_run.id)

        # Verify create_relation was called for the ReplicaSet owner ref
        calls = mock_service.entity_service.repo.create_relation.call_args_list
        assert len(calls) >= 1

        # Check the owner ref relation
        owner_call = calls[0]
        assert owner_call.kwargs["source_id"] == pod_entity.id
        assert owner_call.kwargs["target_id"] == rs_entity.id
        assert owner_call.kwargs["relation_name"] == "replicaset"


@pytest.mark.asyncio
async def test_execute_sync_creates_namespace_relations(mock_service):
    """Verify that namespace relations are created for namespaced entities."""
    integration = _make_integration()
    sync_run = _make_sync_run(integration.id)

    mock_service.repo.get_sync_run = AsyncMock(return_value=sync_run)
    mock_service.repo.get_integration_by_id = AsyncMock(return_value=integration)
    mock_service.repo.update_sync_run = AsyncMock()
    mock_service.repo.update_integration = AsyncMock()
    mock_service.repo.get_mappings_for_integration = AsyncMock(return_value=[])
    mock_service.repo.get_default_mappings = AsyncMock(return_value=[])

    raw_records = [
        {
            "__source_kind": "k8s_pod",
            "identifier": "k8s-pod-cluster1-prod-app-xyz",
            "title": "app-xyz",
            "owner": ["system"],
            "properties": {
                "namespace": "prod",
                "cluster": "cluster1",
            },
            "__owner_refs": [
                {"kind": "ReplicaSet", "name": "app", "uid": "rs-uid-2"},
            ],
        }
    ]

    connector = _MockConnectorWithOwnerRefs(raw_records)
    with patch.dict(
        "context_lake.integrations.service.IntegrationService.CONNECTOR_REGISTRY",
        {"mock": lambda config: connector},
    ):
        pod_entity = _make_entity(
            "k8s-pod",
            "k8s-pod-cluster1-prod-app-xyz",
            {"namespace": "prod", "cluster": "cluster1"},
        )
        ns_entity = _make_entity("k8s-namespace", "k8s-ns-cluster1-prod")
        rs_entity = _make_entity("k8s-replicaset", "k8s-rs-cluster1-prod-app")

        mock_service.entity_service.upsert = AsyncMock(return_value=(pod_entity, True))

        async def get_by_identifier_side_effect(bp_id, identifier):
            if bp_id == "k8s-pod":
                return pod_entity
            if bp_id == "k8s-namespace" and identifier == "k8s-ns-cluster1-prod":
                return ns_entity
            if bp_id == "k8s-replicaset" and identifier == "k8s-rs-cluster1-prod-app":
                return rs_entity
            return None

        mock_service.entity_service.repo.get_by_identifier = AsyncMock(
            side_effect=get_by_identifier_side_effect
        )
        mock_service.entity_service.repo.create_relation = AsyncMock()

        await mock_service.execute_sync(sync_run.id)

        calls = mock_service.entity_service.repo.create_relation.call_args_list
        # Should have owner ref relation + namespace relation
        relation_names = [c.kwargs["relation_name"] for c in calls]
        assert "namespace" in relation_names
        assert "replicaset" in relation_names


@pytest.mark.asyncio
async def test_execute_sync_skips_relations_for_missing_targets(mock_service):
    """Verify that relations are skipped when target entity doesn't exist."""
    integration = _make_integration()
    sync_run = _make_sync_run(integration.id)

    mock_service.repo.get_sync_run = AsyncMock(return_value=sync_run)
    mock_service.repo.get_integration_by_id = AsyncMock(return_value=integration)
    mock_service.repo.update_sync_run = AsyncMock()
    mock_service.repo.update_integration = AsyncMock()
    mock_service.repo.get_mappings_for_integration = AsyncMock(return_value=[])
    mock_service.repo.get_default_mappings = AsyncMock(return_value=[])

    raw_records = [
        {
            "__source_kind": "k8s_pod",
            "identifier": "k8s-pod-c1-ns1-mypod",
            "title": "mypod",
            "owner": ["system"],
            "properties": {"namespace": "ns1", "cluster": "c1"},
            "__owner_refs": [
                {"kind": "ReplicaSet", "name": "myrs", "uid": "rs-uid-missing"},
            ],
        }
    ]

    connector = _MockConnectorWithOwnerRefs(raw_records)
    with patch.dict(
        "context_lake.integrations.service.IntegrationService.CONNECTOR_REGISTRY",
        {"mock": lambda config: connector},
    ):
        pod_entity = _make_entity(
            "k8s-pod", "k8s-pod-c1-ns1-mypod",
            {"namespace": "ns1", "cluster": "c1"},
        )
        mock_service.entity_service.upsert = AsyncMock(return_value=(pod_entity, True))

        # Return source entity but None for target (missing owner)
        async def get_by_identifier_side_effect(bp_id, identifier):
            if bp_id == "k8s-pod" and identifier == "k8s-pod-c1-ns1-mypod":
                return pod_entity
            return None  # All targets missing

        mock_service.entity_service.repo.get_by_identifier = AsyncMock(
            side_effect=get_by_identifier_side_effect
        )
        mock_service.entity_service.repo.create_relation = AsyncMock()

        await mock_service.execute_sync(sync_run.id)

        # create_relation should NOT have been called (targets missing)
        mock_service.entity_service.repo.create_relation.assert_not_called()


@pytest.mark.asyncio
async def test_execute_sync_handles_duplicate_relations(mock_service):
    """Verify that duplicate relation errors are handled gracefully."""
    integration = _make_integration()
    sync_run = _make_sync_run(integration.id)

    mock_service.repo.get_sync_run = AsyncMock(return_value=sync_run)
    mock_service.repo.get_integration_by_id = AsyncMock(return_value=integration)
    mock_service.repo.update_sync_run = AsyncMock()
    mock_service.repo.update_integration = AsyncMock()
    mock_service.repo.get_mappings_for_integration = AsyncMock(return_value=[])
    mock_service.repo.get_default_mappings = AsyncMock(return_value=[])

    raw_records = [
        {
            "__source_kind": "k8s_pod",
            "identifier": "k8s-pod-c1-ns1-dup-pod",
            "title": "dup-pod",
            "owner": ["system"],
            "properties": {"namespace": "ns1", "cluster": "c1"},
            "__owner_refs": [
                {"kind": "Deployment", "name": "mydeployment", "uid": "dep-uid-1"},
            ],
        }
    ]

    connector = _MockConnectorWithOwnerRefs(raw_records)
    with patch.dict(
        "context_lake.integrations.service.IntegrationService.CONNECTOR_REGISTRY",
        {"mock": lambda config: connector},
    ):
        pod_entity = _make_entity(
            "k8s-pod", "k8s-pod-c1-ns1-dup-pod",
            {"namespace": "ns1", "cluster": "c1"},
        )
        dep_entity = _make_entity("k8s-deployment", "k8s-deploy-c1-ns1-mydeployment")
        ns_entity = _make_entity("k8s-namespace", "k8s-ns-c1-ns1")

        mock_service.entity_service.upsert = AsyncMock(return_value=(pod_entity, True))

        async def get_by_identifier_side_effect(bp_id, identifier):
            if bp_id == "k8s-pod":
                return pod_entity
            if bp_id == "k8s-deployment":
                return dep_entity
            if bp_id == "k8s-namespace":
                return ns_entity
            return None

        mock_service.entity_service.repo.get_by_identifier = AsyncMock(
            side_effect=get_by_identifier_side_effect
        )

        # Make create_relation raise an IntegrityError (duplicate)
        from sqlalchemy.exc import IntegrityError

        mock_service.entity_service.repo.create_relation = AsyncMock(
            side_effect=IntegrityError("duplicate", {}, None)
        )

        # Should NOT raise -- duplicates handled gracefully
        result = await mock_service.execute_sync(sync_run.id)

        # Sync still completes
        update_calls = mock_service.repo.update_sync_run.call_args_list
        final_call = update_calls[-1]
        assert final_call.kwargs.get("status") in ("completed", "completed_with_errors")


@pytest.mark.asyncio
async def test_execute_sync_without_owner_refs_skips_relations(mock_service):
    """Verify that records without __owner_refs don't trigger relation creation."""
    integration = _make_integration(connector_type="github")
    sync_run = _make_sync_run(integration.id)

    mock_service.repo.get_sync_run = AsyncMock(return_value=sync_run)
    mock_service.repo.get_integration_by_id = AsyncMock(return_value=integration)
    mock_service.repo.update_sync_run = AsyncMock()
    mock_service.repo.update_integration = AsyncMock()
    mock_service.repo.get_mappings_for_integration = AsyncMock(return_value=[])
    mock_service.repo.get_default_mappings = AsyncMock(return_value=[])

    # Records without __owner_refs (like GitHub repos)
    raw_records = [
        {
            "__source_kind": "repository",
            "identifier": "my-repo",
            "title": "My Repository",
            "owner": ["system"],
            "properties": {"language": "Python"},
        }
    ]

    # Use a mock connector that returns records without __owner_refs
    connector = _MockConnectorWithOwnerRefs(raw_records)
    with patch.dict(
        "context_lake.integrations.service.IntegrationService.CONNECTOR_REGISTRY",
        {"github": lambda config: connector},
    ):
        entity = _make_entity("github-repository", "my-repo", {"language": "Python"})
        mock_service.entity_service.upsert = AsyncMock(return_value=(entity, True))
        mock_service.entity_service.repo.get_by_identifier = AsyncMock(return_value=None)
        mock_service.entity_service.repo.create_relation = AsyncMock()

        await mock_service.execute_sync(sync_run.id)

        # create_relation should NOT be called -- no __owner_refs
        mock_service.entity_service.repo.create_relation.assert_not_called()
