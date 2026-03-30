"""Tests for entity deletion cascade behavior enforcement (DMOD-05 / SC-3).

Tests verify that EntityService.delete_entity reads the on_delete field from
blueprint relation definitions and enforces the correct behavior:
  - RESTRICT: blocks deletion when related entities exist
  - CASCADE: recursively deletes dependent entities
  - SET_NULL: removes junction row, keeps related entity
  - DETACH: removes junction row, keeps related entity
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.models import BlueprintModel
from context_lake.blueprints.repository import BlueprintRepository
from context_lake.entities.models import EntityModel
from context_lake.entities.repository import EntityRepository
from context_lake.entities.service import EntityService
from context_lake.exceptions import Conflict, NotFound
from context_lake.relations.models import EntityRelationModel


async def _setup_blueprints(
    bp_repo: BlueprintRepository,
    on_delete: str = "RESTRICT",
) -> tuple[BlueprintModel, BlueprintModel]:
    """Create two blueprints: service-a with a 'depends_on' relation to service-b."""
    from context_lake.blueprints.schemas import BlueprintCreate

    bp_b = await bp_repo.create(
        BlueprintCreate(
            identifier=f"svc-b-{uuid.uuid4().hex[:8]}",
            title="Service B",
            schema={"properties": {}, "required": []},
            relations={},
        )
    )
    bp_a = await bp_repo.create(
        BlueprintCreate(
            identifier=f"svc-a-{uuid.uuid4().hex[:8]}",
            title="Service A",
            schema={"properties": {}, "required": []},
            relations={
                "depends_on": {
                    "target": bp_b.identifier,
                    "many": False,
                    "required": False,
                    "title": "Depends On",
                    "on_delete": on_delete,
                }
            },
        )
    )
    return bp_a, bp_b


async def _create_entity(
    entity_repo: EntityRepository,
    blueprint_id: str,
    identifier: str | None = None,
) -> EntityModel:
    """Create an entity for the given blueprint."""
    ident = identifier or f"entity-{uuid.uuid4().hex[:8]}"
    return await entity_repo.create(
        blueprint_id=blueprint_id,
        identifier=ident,
        title=ident.replace("-", " ").title(),
        owner=["default-team"],
        properties={},
    )


@pytest.mark.asyncio
async def test_restrict_blocks_deletion(db_session: AsyncSession):
    """RESTRICT: deleting a target entity with incoming relations raises Conflict(409)."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    bp_a, bp_b = await _setup_blueprints(bp_repo, on_delete="RESTRICT")
    entity_a = await _create_entity(entity_repo, bp_a.identifier)
    entity_b = await _create_entity(entity_repo, bp_b.identifier)

    # A depends_on B (source=A, target=B)
    await entity_repo.create_relation(entity_a.id, entity_b.id, "depends_on")

    service = EntityService(entity_repo, bp_repo)

    # Deleting B should be blocked because A->B has on_delete=RESTRICT
    with pytest.raises(Conflict):
        await service.delete_entity(entity_b.id)

    # B should still exist
    assert await entity_repo.get_by_id(entity_b.id) is not None


@pytest.mark.asyncio
async def test_cascade_deletes_source_entity(db_session: AsyncSession):
    """CASCADE: deleting the target also deletes the source entity that depends on it."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    bp_a, bp_b = await _setup_blueprints(bp_repo, on_delete="CASCADE")
    entity_a = await _create_entity(entity_repo, bp_a.identifier)
    entity_b = await _create_entity(entity_repo, bp_b.identifier)

    # A depends_on B (source=A, target=B)
    await entity_repo.create_relation(entity_a.id, entity_b.id, "depends_on")

    service = EntityService(entity_repo, bp_repo)

    # Deleting B should cascade: delete A (the source that points to B), then B itself
    await service.delete_entity(entity_b.id)

    # Both entities should be gone
    assert await entity_repo.get_by_id(entity_a.id) is None
    assert await entity_repo.get_by_id(entity_b.id) is None

    # Junction row should be gone too
    assert await entity_repo.get_relations_as_source(entity_a.id) == []


@pytest.mark.asyncio
async def test_set_null_removes_junction_keeps_entity(db_session: AsyncSession):
    """SET_NULL: deleting target removes the junction row but keeps the source entity."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    bp_a, bp_b = await _setup_blueprints(bp_repo, on_delete="SET_NULL")
    entity_a = await _create_entity(entity_repo, bp_a.identifier)
    entity_b = await _create_entity(entity_repo, bp_b.identifier)

    await entity_repo.create_relation(entity_a.id, entity_b.id, "depends_on")

    service = EntityService(entity_repo, bp_repo)
    await service.delete_entity(entity_b.id)

    # A still exists, B is gone, junction is gone
    assert await entity_repo.get_by_id(entity_a.id) is not None
    assert await entity_repo.get_by_id(entity_b.id) is None
    assert await entity_repo.get_relations_as_source(entity_a.id) == []


@pytest.mark.asyncio
async def test_detach_removes_junction_keeps_entity(db_session: AsyncSession):
    """DETACH: deleting target removes the junction row but keeps the source entity."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    bp_a, bp_b = await _setup_blueprints(bp_repo, on_delete="DETACH")
    entity_a = await _create_entity(entity_repo, bp_a.identifier)
    entity_b = await _create_entity(entity_repo, bp_b.identifier)

    await entity_repo.create_relation(entity_a.id, entity_b.id, "depends_on")

    service = EntityService(entity_repo, bp_repo)
    await service.delete_entity(entity_b.id)

    # A still exists, B is gone, junction is gone
    assert await entity_repo.get_by_id(entity_a.id) is not None
    assert await entity_repo.get_by_id(entity_b.id) is None
    assert await entity_repo.get_relations_as_source(entity_a.id) == []


@pytest.mark.asyncio
async def test_delete_entity_no_relations(db_session: AsyncSession):
    """Deleting an entity with no relations succeeds without error."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    from context_lake.blueprints.schemas import BlueprintCreate

    bp = await bp_repo.create(
        BlueprintCreate(
            identifier=f"standalone-{uuid.uuid4().hex[:8]}",
            title="Standalone",
            schema={"properties": {}, "required": []},
            relations={},
        )
    )
    entity = await _create_entity(entity_repo, bp.identifier)

    service = EntityService(entity_repo, bp_repo)
    await service.delete_entity(entity.id)

    assert await entity_repo.get_by_id(entity.id) is None


@pytest.mark.asyncio
async def test_delete_entity_not_found(db_session: AsyncSession):
    """Deleting a non-existent entity raises NotFound(404)."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    with pytest.raises(NotFound):
        await service.delete_entity(uuid.uuid4())


@pytest.mark.asyncio
async def test_cascade_handles_circular_relations(db_session: AsyncSession):
    """Circular relation graphs do not cause infinite recursion (visited set prevents it)."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)

    from context_lake.blueprints.schemas import BlueprintCreate

    # Create a single blueprint that can relate to itself
    bp_id = f"circular-{uuid.uuid4().hex[:8]}"
    bp = await bp_repo.create(
        BlueprintCreate(
            identifier=bp_id,
            title="Circular",
            schema={"properties": {}, "required": []},
            relations={
                "depends_on": {
                    "target": bp_id,
                    "many": False,
                    "required": False,
                    "title": "Depends On",
                    "on_delete": "CASCADE",
                }
            },
        )
    )

    entity_a = await _create_entity(entity_repo, bp_id)
    entity_b = await _create_entity(entity_repo, bp_id)

    # A -> B and B -> A (circular)
    await entity_repo.create_relation(entity_a.id, entity_b.id, "depends_on")
    await entity_repo.create_relation(entity_b.id, entity_a.id, "depends_on")

    service = EntityService(entity_repo, bp_repo)

    # Should not infinite loop -- both should be deleted
    await service.delete_entity(entity_a.id)

    assert await entity_repo.get_by_id(entity_a.id) is None
    assert await entity_repo.get_by_id(entity_b.id) is None
