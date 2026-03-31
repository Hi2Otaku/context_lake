"""Tests for entity and relation sync to Neo4j via GraphSyncService."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate
from context_lake.entities.repository import EntityRepository
from context_lake.entities.schemas import EntityCreate
from context_lake.entities.service import EntityService
from context_lake.graph.service import GraphSyncService
from context_lake.relations.schemas import RelationCreate
from context_lake.relations.service import RelationService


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


# --- Service hook wiring tests ---


async def _create_test_blueprint(db_session, identifier="test-bp"):
    """Helper to create a blueprint for testing.

    Creates without relations first, then updates with self-referencing
    relation since BlueprintService validates targets exist.
    """
    from context_lake.blueprints.service import BlueprintService

    bp_repo = BlueprintRepository(db_session)
    bp_service = BlueprintService(bp_repo)
    bp_data = BlueprintCreate(
        identifier=identifier,
        title="Test Blueprint",
        icon="box",
        schema_={},
        relations={},
    )
    bp = await bp_service.create(bp_data)
    # Now update with self-referencing relation
    from context_lake.blueprints.schemas import BlueprintUpdate

    return await bp_service.update(
        identifier,
        BlueprintUpdate(
            relations={
                "depends_on": {
                    "target": identifier,
                    "title": "Depends On",
                    "many": True,
                    "required": False,
                    "on_delete": "DETACH",
                }
            }
        ),
    )


class TestEntityServiceGraphHooks:
    async def test_entity_service_calls_graph_sync_on_create(self, db_session):
        await _create_test_blueprint(db_session)
        mock_graph_sync = AsyncMock(spec=GraphSyncService)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        service = EntityService(entity_repo, bp_repo, graph_sync=mock_graph_sync)

        entity = await service.create(
            "test-bp",
            EntityCreate(
                identifier="ent-1", title="Entity 1", owner=["team-a"], properties={}
            ),
        )

        mock_graph_sync.sync_entity.assert_called_once_with(entity)

    async def test_entity_service_calls_graph_sync_on_update(self, db_session):
        await _create_test_blueprint(db_session)
        mock_graph_sync = AsyncMock(spec=GraphSyncService)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        service = EntityService(entity_repo, bp_repo, graph_sync=mock_graph_sync)

        await service.create(
            "test-bp",
            EntityCreate(
                identifier="ent-upd", title="Entity Upd", owner=["team-a"], properties={}
            ),
        )
        mock_graph_sync.reset_mock()

        from context_lake.entities.schemas import EntityUpdate

        updated = await service.update("test-bp", "ent-upd", EntityUpdate(title="Updated"))
        mock_graph_sync.sync_entity.assert_called_once_with(updated)

    async def test_entity_service_calls_graph_sync_on_upsert(self, db_session):
        await _create_test_blueprint(db_session)
        mock_graph_sync = AsyncMock(spec=GraphSyncService)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        service = EntityService(entity_repo, bp_repo, graph_sync=mock_graph_sync)

        entity, was_created = await service.upsert(
            "test-bp",
            EntityCreate(
                identifier="ent-ups", title="Entity Ups", owner=["team-a"], properties={}
            ),
        )
        assert was_created is True
        mock_graph_sync.sync_entity.assert_called_once_with(entity)

    async def test_entity_service_skips_graph_sync_when_none(self, db_session):
        await _create_test_blueprint(db_session)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        service = EntityService(entity_repo, bp_repo, graph_sync=None)

        # Should not raise any error
        entity = await service.create(
            "test-bp",
            EntityCreate(
                identifier="ent-no-gs", title="No GS", owner=["team-a"], properties={}
            ),
        )
        assert entity is not None


class TestRelationServiceGraphHooks:
    async def test_relation_service_calls_graph_sync_on_create(self, db_session):
        await _create_test_blueprint(db_session)
        mock_graph_sync = AsyncMock(spec=GraphSyncService)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        entity_svc = EntityService(entity_repo, bp_repo)

        e1 = await entity_svc.create(
            "test-bp",
            EntityCreate(
                identifier="rel-src", title="Source", owner=["team-a"], properties={}
            ),
        )
        e2 = await entity_svc.create(
            "test-bp",
            EntityCreate(
                identifier="rel-tgt", title="Target", owner=["team-a"], properties={}
            ),
        )

        rel_service = RelationService(entity_repo, graph_sync=mock_graph_sync)
        await rel_service.create(
            e1.id,
            RelationCreate(target_entity_id=e2.id, relation_id="depends_on"),
        )

        mock_graph_sync.sync_relation.assert_called_once_with(
            e1.id, e2.id, "depends_on"
        )

    async def test_relation_service_calls_graph_sync_on_delete(self, db_session):
        await _create_test_blueprint(db_session)
        mock_graph_sync = AsyncMock(spec=GraphSyncService)
        entity_repo = EntityRepository(db_session)
        bp_repo = BlueprintRepository(db_session)
        entity_svc = EntityService(entity_repo, bp_repo)

        e1 = await entity_svc.create(
            "test-bp",
            EntityCreate(
                identifier="del-src", title="Del Source", owner=["team-a"], properties={}
            ),
        )
        e2 = await entity_svc.create(
            "test-bp",
            EntityCreate(
                identifier="del-tgt", title="Del Target", owner=["team-a"], properties={}
            ),
        )

        rel_service = RelationService(entity_repo, graph_sync=mock_graph_sync)
        relation = await rel_service.create(
            e1.id,
            RelationCreate(target_entity_id=e2.id, relation_id="depends_on"),
        )
        mock_graph_sync.reset_mock()

        await rel_service.delete(e1.id, relation.id)
        mock_graph_sync.delete_relation.assert_called_once_with(
            e1.id, e2.id, "depends_on"
        )
