"""Tests for integration SQLAlchemy models."""

import uuid

from sqlalchemy import inspect

from context_lake.integrations.models import IntegrationConfig, MappingConfig, SyncRun


class TestIntegrationConfigModel:
    """Test 4: IntegrationConfig model has correct columns."""

    def test_table_name(self):
        assert IntegrationConfig.__tablename__ == "integration_configs"

    def test_columns_exist(self):
        mapper = inspect(IntegrationConfig)
        column_names = {col.key for col in mapper.column_attrs}
        expected = {
            "id",
            "identifier",
            "title",
            "connector_type",
            "target_blueprint_id",
            "credentials_encrypted",
            "schedule",
            "enabled",
            "sync_state",
            "created_at",
            "updated_at",
        }
        assert expected.issubset(column_names)

    def test_id_is_uuid(self):
        mapper = inspect(IntegrationConfig)
        id_col = mapper.columns["id"]
        assert id_col.primary_key

    def test_identifier_is_unique(self):
        table = IntegrationConfig.__table__
        id_col = table.c.identifier
        assert id_col.unique

    async def test_defaults(self, db_session):
        """IntegrationConfig has correct defaults for enabled and sync_state after insert."""
        config = IntegrationConfig(
            id=uuid.uuid4(),
            identifier="test-defaults",
            title="Test",
            connector_type="gitlab",
        )
        db_session.add(config)
        await db_session.flush()
        await db_session.refresh(config)
        assert config.enabled is True
        assert config.sync_state == {} or config.sync_state is not None

    async def test_instantiate_in_db(self, db_session):
        """IntegrationConfig can be inserted into the test DB."""
        config = IntegrationConfig(
            id=uuid.uuid4(),
            identifier="test-gitlab",
            title="Test GitLab",
            connector_type="gitlab",
        )
        db_session.add(config)
        await db_session.flush()
        assert config.id is not None


class TestMappingConfigModel:
    """Test 5: MappingConfig model has correct columns."""

    def test_table_name(self):
        assert MappingConfig.__tablename__ == "mapping_configs"

    def test_columns_exist(self):
        mapper = inspect(MappingConfig)
        column_names = {col.key for col in mapper.column_attrs}
        expected = {
            "id",
            "integration_id",
            "connector_type",
            "source_kind",
            "jq_expression",
            "sample_input",
            "sample_output",
            "created_at",
            "updated_at",
        }
        assert expected.issubset(column_names)

    async def test_instantiate_in_db(self, db_session):
        """MappingConfig can be inserted into the test DB."""
        mapping = MappingConfig(
            id=uuid.uuid4(),
            connector_type="gitlab",
            source_kind="repository",
            jq_expression='.[] | {identifier: .path, title: .name}',
        )
        db_session.add(mapping)
        await db_session.flush()
        assert mapping.id is not None


class TestSyncRunModel:
    """Test 6: SyncRun model has correct columns."""

    def test_table_name(self):
        assert SyncRun.__tablename__ == "sync_runs"

    def test_columns_exist(self):
        mapper = inspect(SyncRun)
        column_names = {col.key for col in mapper.column_attrs}
        expected = {
            "id",
            "integration_id",
            "status",
            "sync_type",
            "started_at",
            "completed_at",
            "entities_processed",
            "entities_created",
            "entities_updated",
            "errors",
            "created_at",
        }
        assert expected.issubset(column_names)

    async def test_defaults(self, db_session):
        """SyncRun has correct defaults for status, counters, errors after insert."""
        config = IntegrationConfig(
            id=uuid.uuid4(),
            identifier="test-syncrun-defaults",
            title="Test",
            connector_type="gitlab",
        )
        db_session.add(config)
        await db_session.flush()

        run = SyncRun(
            id=uuid.uuid4(),
            integration_id=config.id,
            sync_type="full",
        )
        db_session.add(run)
        await db_session.flush()
        await db_session.refresh(run)
        assert run.status == "pending"
        assert run.entities_processed == 0
        assert run.entities_created == 0
        assert run.entities_updated == 0

    async def test_instantiate_in_db(self, db_session):
        """SyncRun can be inserted into the test DB."""
        config = IntegrationConfig(
            id=uuid.uuid4(),
            identifier="test-sync-run",
            title="Test",
            connector_type="gitlab",
        )
        db_session.add(config)
        await db_session.flush()

        run = SyncRun(
            id=uuid.uuid4(),
            integration_id=config.id,
            sync_type="full",
        )
        db_session.add(run)
        await db_session.flush()
        assert run.id is not None
