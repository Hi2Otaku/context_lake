"""Tests for ProvenanceService conflict resolution algorithm.

Covers first write, manual override, priority-based conflict resolution,
timestamp tiebreaker, audit trail storage, and provenance queries.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate
from context_lake.entities.models import EntityModel
from context_lake.provenance.schemas import ProvenanceContext
from context_lake.provenance.service import ProvenanceService


async def _create_test_entity(db_session: AsyncSession) -> uuid.UUID:
    """Create a minimal blueprint and entity for provenance tests."""
    bp_repo = BlueprintRepository(db_session)
    bp_id = f"prov-test-{uuid.uuid4().hex[:8]}"
    await bp_repo.create(
        BlueprintCreate(
            identifier=bp_id,
            title="Provenance Test",
            schema={"properties": {"name": {"type": "string", "title": "Name"}}, "required": []},
            relations={},
        )
    )
    entity = EntityModel(
        id=uuid.uuid4(),
        blueprint_id=bp_id,
        identifier=f"entity-{uuid.uuid4().hex[:8]}",
        title="Test Entity",
        owner=["team-a"],
        properties={"name": "initial"},
    )
    db_session.add(entity)
    await db_session.flush()
    return entity.id


def _connector_context(
    connector_id: str = "gitlab-main",
    connector_type: str = "gitlab",
    priority: int = 100,
    source_type: str = "connector",
) -> ProvenanceContext:
    """Create a ProvenanceContext for tests."""
    return ProvenanceContext(
        source_type=source_type,
        connector_id=connector_id,
        connector_type=connector_type,
        sync_run_id=uuid.uuid4(),
        priority=priority,
    )


def _manual_context() -> ProvenanceContext:
    """Create a manual ProvenanceContext."""
    return ProvenanceContext(
        source_type="manual",
        connector_id="user:admin",
        connector_type="manual",
        priority=0,
    )


@pytest.mark.asyncio
async def test_record_provenance_first_write(db_session: AsyncSession):
    """First write for a property is always accepted with 'first_write' resolution."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)
    ctx = _connector_context()

    result = await service.record_property_write(
        entity_id, "name", "new-value", None, ctx
    )

    assert result.accepted is True
    assert result.resolution == "first_write"


@pytest.mark.asyncio
async def test_manual_provenance(db_session: AsyncSession):
    """Manual write on a fresh property is accepted as first_write."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)
    ctx = _manual_context()

    result = await service.record_property_write(
        entity_id, "name", "manual-value", None, ctx
    )

    assert result.accepted is True
    assert result.resolution == "first_write"


@pytest.mark.asyncio
async def test_manual_override_wins(db_session: AsyncSession):
    """Manual write overrides existing connector provenance."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # First: connector writes
    connector_ctx = _connector_context()
    await service.record_property_write(
        entity_id, "name", "connector-value", None, connector_ctx
    )

    # Then: manual override
    manual_ctx = _manual_context()
    result = await service.record_property_write(
        entity_id, "name", "manual-value", "connector-value", manual_ctx
    )

    assert result.accepted is True
    assert result.resolution == "manual_override"


@pytest.mark.asyncio
async def test_existing_manual_blocks_connector(db_session: AsyncSession):
    """Connector write is rejected when existing source is manual."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # First: manual writes
    manual_ctx = _manual_context()
    await service.record_property_write(
        entity_id, "name", "manual-value", None, manual_ctx
    )

    # Then: connector tries to overwrite
    connector_ctx = _connector_context()
    result = await service.record_property_write(
        entity_id, "name", "connector-value", "manual-value", connector_ctx
    )

    assert result.accepted is False
    assert result.resolution == "existing_manual_priority"


@pytest.mark.asyncio
async def test_priority_conflict_higher_wins(db_session: AsyncSession):
    """Higher priority connector (lower number) wins over lower priority."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # First: low priority connector writes (priority=200)
    low_ctx = _connector_context(
        connector_id="github-backup", connector_type="github", priority=200
    )
    await service.record_property_write(
        entity_id, "name", "github-value", None, low_ctx
    )

    # Then: high priority connector writes (priority=50)
    high_ctx = _connector_context(
        connector_id="gitlab-main", connector_type="gitlab", priority=50
    )
    result = await service.record_property_write(
        entity_id, "name", "gitlab-value", "github-value", high_ctx
    )

    assert result.accepted is True
    assert result.resolution == "priority_win"


@pytest.mark.asyncio
async def test_priority_conflict_lower_loses(db_session: AsyncSession):
    """Lower priority connector (higher number) loses to existing higher priority."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # First: high priority connector writes (priority=50)
    high_ctx = _connector_context(
        connector_id="gitlab-main", connector_type="gitlab", priority=50
    )
    await service.record_property_write(
        entity_id, "name", "gitlab-value", None, high_ctx
    )

    # Then: low priority connector writes (priority=200)
    low_ctx = _connector_context(
        connector_id="github-backup", connector_type="github", priority=200
    )
    result = await service.record_property_write(
        entity_id, "name", "github-value", "gitlab-value", low_ctx
    )

    assert result.accepted is False
    assert result.resolution == "priority_loss"


@pytest.mark.asyncio
async def test_timestamp_tiebreaker(db_session: AsyncSession):
    """Same priority connectors use timestamp: newer write wins."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # First: connector A writes
    ctx_a = _connector_context(
        connector_id="connector-a", connector_type="gitlab", priority=100
    )
    await service.record_property_write(
        entity_id, "name", "value-a", None, ctx_a
    )

    # Then: connector B writes with same priority (newer timestamp wins)
    ctx_b = _connector_context(
        connector_id="connector-b", connector_type="github", priority=100
    )
    result = await service.record_property_write(
        entity_id, "name", "value-b", "value-a", ctx_b
    )

    assert result.accepted is True
    assert result.resolution == "timestamp_win"


@pytest.mark.asyncio
async def test_audit_trail_stores_loser(db_session: AsyncSession):
    """Conflict loser is stored in audit trail with is_current=False."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # Manual writes first
    manual_ctx = _manual_context()
    await service.record_property_write(
        entity_id, "name", "manual-value", None, manual_ctx
    )

    # Connector tries and loses
    connector_ctx = _connector_context()
    await service.record_property_write(
        entity_id, "name", "connector-value", "manual-value", connector_ctx
    )

    # Check audit trail
    trail = await service.get_audit_trail(entity_id, "name")
    assert len(trail) >= 2

    # Find the loser record
    losers = [r for r in trail if r.is_current is False]
    assert len(losers) >= 1
    loser = losers[0]
    assert loser.conflict_resolution == "existing_manual_priority"
    assert loser.source_connector_id == "gitlab-main"


@pytest.mark.asyncio
async def test_get_provenance_for_entity(db_session: AsyncSession):
    """get_provenance_for_entity returns property_key -> ProvenanceInfo map."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # Write two properties
    ctx = _connector_context()
    await service.record_property_write(entity_id, "name", "val1", None, ctx)
    await service.record_property_write(entity_id, "url", "http://example.com", None, ctx)

    prov_map = await service.get_provenance_for_entity(entity_id)

    assert "name" in prov_map
    assert "url" in prov_map
    assert prov_map["name"].source_connector_id == "gitlab-main"
    assert prov_map["url"].source_connector_type == "gitlab"


@pytest.mark.asyncio
async def test_get_audit_trail(db_session: AsyncSession):
    """get_audit_trail returns ordered history for a property."""
    entity_id = await _create_test_entity(db_session)
    service = ProvenanceService(db_session)

    # Multiple writes from same source
    ctx = _connector_context()
    await service.record_property_write(entity_id, "name", "v1", None, ctx)
    await service.record_property_write(entity_id, "name", "v2", "v1", ctx)
    await service.record_property_write(entity_id, "name", "v3", "v2", ctx)

    trail = await service.get_audit_trail(entity_id, "name")

    assert len(trail) == 3
    # Newest first
    assert trail[0].value_written == "v3"
    assert trail[-1].value_written == "v1"
