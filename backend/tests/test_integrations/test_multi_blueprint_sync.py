"""Tests for multi-blueprint sync dispatch in execute_sync."""

from __future__ import annotations

import pytest

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate, PropertyDefinition, SchemaDefinition
from context_lake.entities.repository import EntityRepository
from context_lake.entities.service import EntityService
from context_lake.integrations.connector.base import BaseConnector
from context_lake.integrations.encryption import CredentialEncryptor
from context_lake.integrations.repository import IntegrationRepository
from context_lake.integrations.service import IntegrationService


class MultiBlueprintConnector(BaseConnector):
    """Test connector that produces records with different __source_kind values."""

    async def authenticate(self) -> None:
        pass

    async def fetch_all(self):
        return [
            {
                "__source_kind": "repo",
                "identifier": "repo-1",
                "title": "Repo 1",
                "properties": {"url": "https://github.com/test/repo-1"},
            },
            {
                "__source_kind": "team",
                "identifier": "team-1",
                "title": "Team 1",
                "properties": {"name": "Core Team"},
            },
            {
                "__source_kind": "repo",
                "identifier": "repo-2",
                "title": "Repo 2",
                "properties": {"url": "https://github.com/test/repo-2"},
            },
        ]

    async def fetch_changes(self, since):
        return []

    def get_kind(self) -> str:
        return "multi-test"


# Register the test connector
IntegrationService.register_connector("multi-test", MultiBlueprintConnector)


@pytest.fixture
def fernet_key():
    return CredentialEncryptor.generate_key()


@pytest.fixture
def encryptor(fernet_key):
    return CredentialEncryptor(fernet_key)


@pytest.fixture
def integration_repo(db_session):
    return IntegrationRepository(db_session)


@pytest.fixture
def entity_repo(db_session):
    return EntityRepository(db_session)


@pytest.fixture
def blueprint_repo(db_session):
    return BlueprintRepository(db_session)


@pytest.fixture
def entity_service(entity_repo, blueprint_repo):
    return EntityService(entity_repo, blueprint_repo)


@pytest.fixture
def service(integration_repo, entity_service, blueprint_repo, encryptor):
    return IntegrationService(
        repo=integration_repo,
        entity_service=entity_service,
        blueprint_repo=blueprint_repo,
        encryptor=encryptor,
    )


@pytest.fixture
async def repo_blueprint(blueprint_repo):
    data = BlueprintCreate(
        identifier="test-repo",
        title="Test Repository",
        schema_=SchemaDefinition(
            properties={
                "url": PropertyDefinition(type="string", title="URL"),
            },
        ),
    )
    bp, _ = await blueprint_repo.upsert(data)
    return bp


@pytest.fixture
async def team_blueprint(blueprint_repo):
    data = BlueprintCreate(
        identifier="test-team",
        title="Test Team",
        schema_=SchemaDefinition(
            properties={
                "name": PropertyDefinition(type="string", title="Name"),
            },
        ),
    )
    bp, _ = await blueprint_repo.upsert(data)
    return bp


class TestMultiBlueprintSync:
    """Test that execute_sync dispatches by __source_kind."""

    async def test_dispatches_by_source_kind(
        self, service, integration_repo, repo_blueprint, team_blueprint, encryptor
    ):
        """Records with different __source_kind go to different blueprints."""
        integration = await integration_repo.create_integration(
            identifier="multi-bp-test",
            title="Multi Blueprint Test",
            connector_type="multi-test",
            target_blueprint_id=repo_blueprint.identifier,  # fallback
            credentials_encrypted=encryptor.encrypt({"token": "fake"}),
        )

        # Create mappings for repo and team source kinds
        await integration_repo.create_mapping(
            integration_id=integration.id,
            connector_type="multi-test",
            source_kind="repo",
            jq_expression=".",
            target_blueprint_id="test-repo",
        )
        await integration_repo.create_mapping(
            integration_id=integration.id,
            connector_type="multi-test",
            source_kind="team",
            jq_expression=".",
            target_blueprint_id="test-team",
        )

        sync_run = await service.trigger_full_sync(integration.id)
        result = await service.execute_sync(sync_run.id)

        assert result.status == "completed"
        assert result.entities_created == 3
        assert result.entities_processed == 3

    async def test_backward_compat_single_mapping(
        self, service, integration_repo, repo_blueprint, encryptor
    ):
        """Single mapping with no __source_kind still works (MockConnector pattern)."""
        from context_lake.integrations.connector.mock import MockConnector

        IntegrationService.register_connector("mock", MockConnector)

        integration = await integration_repo.create_integration(
            identifier="single-mapping-compat",
            title="Single Mapping Compat",
            connector_type="mock",
            target_blueprint_id=repo_blueprint.identifier,
            credentials_encrypted=encryptor.encrypt({"token": "fake"}),
        )
        await integration_repo.create_mapping(
            integration_id=integration.id,
            connector_type="mock",
            source_kind="service",
            jq_expression=".",
        )

        sync_run = await service.trigger_full_sync(integration.id)
        result = await service.execute_sync(sync_run.id)

        assert result.status == "completed"
        assert result.entities_created == 10

    async def test_unknown_source_kind_errors_with_multiple_mappings(
        self, service, integration_repo, repo_blueprint, team_blueprint, encryptor
    ):
        """Records with unknown __source_kind are recorded as errors when multiple mappings exist."""

        class UnknownKindConnector(BaseConnector):
            async def authenticate(self):
                pass

            async def fetch_all(self):
                return [
                    {
                        "__source_kind": "unknown",
                        "identifier": "unknown-1",
                        "title": "Unknown",
                        "properties": {},
                    },
                ]

            async def fetch_changes(self, since):
                return []

            def get_kind(self):
                return "unknown-kind-test"

        IntegrationService.register_connector("unknown-kind-test", UnknownKindConnector)

        integration = await integration_repo.create_integration(
            identifier="unknown-kind-test",
            title="Unknown Kind Test",
            connector_type="unknown-kind-test",
            target_blueprint_id=repo_blueprint.identifier,
        )
        await integration_repo.create_mapping(
            integration_id=integration.id,
            connector_type="unknown-kind-test",
            source_kind="repo",
            jq_expression=".",
            target_blueprint_id="test-repo",
        )
        await integration_repo.create_mapping(
            integration_id=integration.id,
            connector_type="unknown-kind-test",
            source_kind="team",
            jq_expression=".",
            target_blueprint_id="test-team",
        )

        sync_run = await service.trigger_full_sync(integration.id)
        result = await service.execute_sync(sync_run.id)

        assert result.status == "failed"
        assert result.errors.get("items") is not None
        assert len(result.errors["items"]) == 1
        assert "No mapping for source_kind=unknown" in result.errors["items"][0]["error"]
