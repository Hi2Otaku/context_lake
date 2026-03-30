"""Tests for entity owner enforcement (DMOD-08).

Verifies that entities must have at least one owner on create,
and cannot have owner set to empty on update.
"""

import uuid

import pytest
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate
from context_lake.entities.repository import EntityRepository
from context_lake.entities.schemas import EntityCreate, EntityUpdate
from context_lake.entities.service import EntityService
from context_lake.exceptions import ValidationError


async def _create_simple_blueprint(bp_repo: BlueprintRepository) -> str:
    """Create a minimal blueprint for owner tests."""
    bp_id = f"owner-bp-{uuid.uuid4().hex[:8]}"
    await bp_repo.create(
        BlueprintCreate(
            identifier=bp_id,
            title="Owner Test Blueprint",
            schema={"properties": {}, "required": []},
            relations={},
        )
    )
    return bp_id


@pytest.mark.asyncio
async def test_create_entity_with_owner(db_session: AsyncSession):
    """Entity creation succeeds with a valid owner list."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_simple_blueprint(bp_repo)

    data = EntityCreate(
        identifier="owned-entity",
        title="Owned Entity",
        owner=["team-alpha"],
        properties={},
    )
    entity = await service.create(bp_id, data)

    assert entity.owner == ["team-alpha"]


@pytest.mark.asyncio
async def test_create_entity_without_owner_rejected(db_session: AsyncSession):
    """Entity creation with empty owner list is rejected by Pydantic (min_length=1)."""
    with pytest.raises(PydanticValidationError):
        EntityCreate(
            identifier="no-owner",
            title="No Owner",
            owner=[],
            properties={},
        )


@pytest.mark.asyncio
async def test_create_entity_multiple_owners(db_session: AsyncSession):
    """Entity creation succeeds with multiple owners."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_simple_blueprint(bp_repo)

    data = EntityCreate(
        identifier="multi-owner",
        title="Multi Owner Entity",
        owner=["team-a", "team-b"],
        properties={},
    )
    entity = await service.create(bp_id, data)

    assert entity.owner == ["team-a", "team-b"]


@pytest.mark.asyncio
async def test_update_entity_owner_to_empty_rejected(db_session: AsyncSession):
    """Updating owner to empty list is rejected by Pydantic validator."""
    with pytest.raises(PydanticValidationError):
        EntityUpdate(owner=[])


@pytest.mark.asyncio
async def test_update_entity_owner_preserved(db_session: AsyncSession):
    """Updating only title preserves the existing owner."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_simple_blueprint(bp_repo)

    create_data = EntityCreate(
        identifier="preserve-owner",
        title="Original Title",
        owner=["team-alpha"],
        properties={},
    )
    await service.create(bp_id, create_data)

    update_data = EntityUpdate(title="Updated Title")
    updated = await service.update(bp_id, "preserve-owner", update_data)

    assert updated.title == "Updated Title"
    assert updated.owner == ["team-alpha"]
