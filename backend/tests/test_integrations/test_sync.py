"""Tests for IntegrationService sync orchestration."""

from __future__ import annotations

import uuid

import pytest

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate, PropertyDefinition, SchemaDefinition
from context_lake.entities.repository import EntityRepository
from context_lake.entities.service import EntityService
from context_lake.integrations.encryption import CredentialEncryptor
from context_lake.integrations.models import IntegrationConfig, MappingConfig
from context_lake.integrations.repository import IntegrationRepository
from context_lake.integrations.schemas import IntegrationConfigCreate
from context_lake.integrations.service import IntegrationService


@pytest.fixture
def fernet_key():
    """Generate a valid Fernet key for testing."""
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
async def test_blueprint(blueprint_repo):
    """Create a test blueprint for integration targets."""
    data = BlueprintCreate(
        identifier="mock-service",
        title="Mock Service",
        schema_=SchemaDefinition(
            properties={
                "language": PropertyDefinition(type="string", title="Language"),
                "tier": PropertyDefinition(type="string", title="Tier"),
            },
        ),
    )
    bp, _ = await blueprint_repo.upsert(data)
    return bp


@pytest.fixture
async def test_integration(integration_repo, test_blueprint, encryptor):
    """Create a test integration config."""
    integration = await integration_repo.create_integration(
        identifier="test-mock-integration",
        title="Test Mock Integration",
        connector_type="mock",
        target_blueprint_id=test_blueprint.identifier,
        credentials_encrypted=encryptor.encrypt({"token": "fake"}),
        schedule=None,
        enabled=True,
    )
    return integration


@pytest.fixture
async def test_mapping(integration_repo, test_integration):
    """Create a JQ mapping for the mock connector."""
    mapping = await integration_repo.create_mapping(
        integration_id=test_integration.id,
        connector_type="mock",
        source_kind="service",
        jq_expression=".",
    )
    return mapping


class TestCreateIntegration:
    """Test IntegrationService.create_integration()."""

    async def test_creates_with_encrypted_credentials(self, service, test_blueprint):
        data = IntegrationConfigCreate(
            identifier="new-integration",
            title="New Integration",
            connector_type="mock",
            target_blueprint_id=test_blueprint.identifier,
            credentials={"token": "secret123"},
        )
        result = await service.create_integration(data)
        assert result.identifier == "new-integration"
        assert result.credentials_encrypted is not None
        # Verify we can decrypt it back
        decrypted = service.encryptor.decrypt(result.credentials_encrypted)
        assert decrypted == {"token": "secret123"}

    async def test_creates_with_no_credentials(self, service, test_blueprint):
        data = IntegrationConfigCreate(
            identifier="no-creds-integration",
            title="No Creds Integration",
            connector_type="mock",
            target_blueprint_id=test_blueprint.identifier,
        )
        result = await service.create_integration(data)
        assert result.credentials_encrypted is None


class TestTriggerSync:
    """Test IntegrationService.trigger_full_sync() and trigger_incremental_sync()."""

    async def test_trigger_full_sync_creates_pending_run(
        self, service, test_integration
    ):
        sync_run = await service.trigger_full_sync(test_integration.id)
        assert sync_run.status == "pending"
        assert sync_run.sync_type == "full"
        assert sync_run.integration_id == test_integration.id

    async def test_trigger_incremental_sync_creates_pending_run(
        self, service, test_integration
    ):
        sync_run = await service.trigger_incremental_sync(test_integration.id)
        assert sync_run.status == "pending"
        assert sync_run.sync_type == "incremental"


class TestExecuteSync:
    """Test IntegrationService.execute_sync()."""

    async def test_full_sync_creates_entities(
        self, service, test_integration, test_mapping, entity_repo, integration_repo
    ):
        """Full sync: fetch all -> map -> upsert. Expect 10 mock entities."""
        sync_run = await service.trigger_full_sync(test_integration.id)
        result = await service.execute_sync(sync_run.id)

        assert result.status == "completed"
        assert result.entities_processed == 10
        assert result.entities_created == 10
        assert result.entities_updated == 0
        assert result.errors == {}

    async def test_incremental_sync_uses_since_timestamp(
        self, service, test_integration, test_mapping, integration_repo
    ):
        """Incremental sync uses since from sync_state, fetches 3 changed records."""
        # First do a full sync to set last_sync_at
        full_run = await service.trigger_full_sync(test_integration.id)
        await service.execute_sync(full_run.id)

        # Verify sync_state was updated
        updated_integration = await integration_repo.get_integration_by_id(
            test_integration.id
        )
        assert "last_sync_at" in updated_integration.sync_state

        # Now do incremental
        inc_run = await service.trigger_incremental_sync(test_integration.id)
        result = await service.execute_sync(inc_run.id)

        assert result.status == "completed"
        # MockConnector.fetch_changes returns 3 records
        assert result.entities_processed == 3
        # They already exist from full sync, so should be updates
        assert result.entities_updated == 3

    async def test_partial_failure_records_errors(
        self, service, test_integration, integration_repo, blueprint_repo
    ):
        """One bad record fails, others succeed -> completed_with_errors."""
        # Create a mapping that produces an invalid identifier for one record
        # Use a JQ expression that makes first record have invalid identifier
        mapping = await integration_repo.create_mapping(
            integration_id=test_integration.id,
            connector_type="mock",
            source_kind="service",
            jq_expression='{identifier: .identifier, title: .title, owner: ["system"], properties: .properties}',
        )

        # Monkey-patch the mock connector to produce one bad record
        from context_lake.integrations.connector.mock import MockConnector

        original_fetch = MockConnector.fetch_all

        async def bad_fetch(self_):
            records = await original_fetch(self_)
            # Add a record with an invalid identifier (uppercase, which violates pattern)
            records.append(
                {
                    "identifier": "INVALID_ID",
                    "title": "Bad Record",
                    "properties": {"language": "python", "tier": "tier-1"},
                }
            )
            return records

        MockConnector.fetch_all = bad_fetch
        try:
            sync_run = await service.trigger_full_sync(test_integration.id)
            result = await service.execute_sync(sync_run.id)

            assert result.status == "completed_with_errors"
            assert result.entities_created > 0
            assert result.errors.get("items") is not None
            assert len(result.errors["items"]) > 0
        finally:
            MockConnector.fetch_all = original_fetch

    async def test_total_failure_connector_auth(
        self, service, test_integration, test_mapping
    ):
        """Connector authenticate() raises -> status='failed'."""
        from context_lake.integrations.connector.mock import MockConnector

        original_auth = MockConnector.authenticate

        async def bad_auth(self_):
            raise ConnectionError("Authentication failed: invalid token")

        MockConnector.authenticate = bad_auth
        try:
            sync_run = await service.trigger_full_sync(test_integration.id)
            result = await service.execute_sync(sync_run.id)

            assert result.status == "failed"
            assert result.errors.get("items") is not None
            assert len(result.errors["items"]) > 0
        finally:
            MockConnector.authenticate = original_auth


class TestCeleryTask:
    """Test Celery task registration."""

    def test_run_full_sync_task_exists(self):
        """Verify the Celery task is importable."""
        from context_lake.integrations.tasks import run_full_sync

        assert callable(run_full_sync)

    def test_run_incremental_sync_task_exists(self):
        """Verify the incremental sync task is importable."""
        from context_lake.integrations.tasks import run_incremental_sync

        assert callable(run_incremental_sync)
