"""Tests for entity property validation against blueprint schema (DMOD-07).

Verifies that EntityService.create and EntityService.update validate
entity properties using build_validator_model() and reject invalid data.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate
from context_lake.entities.repository import EntityRepository
from context_lake.entities.schemas import EntityCreate, EntityUpdate
from context_lake.entities.service import EntityService
from context_lake.exceptions import ValidationError


async def _create_test_blueprint(
    bp_repo: BlueprintRepository,
) -> str:
    """Create a blueprint with a known schema for entity validation tests.

    Schema: name (string, required), port (number), url (string, format=url),
    status (string, enum=[active, inactive]).
    """
    bp_id = f"test-svc-{uuid.uuid4().hex[:8]}"
    await bp_repo.create(
        BlueprintCreate(
            identifier=bp_id,
            title="Test Service",
            schema={
                "properties": {
                    "name": {"type": "string", "title": "Name"},
                    "port": {"type": "number", "title": "Port"},
                    "url": {"type": "string", "title": "URL", "format": "url"},
                    "status": {
                        "type": "string",
                        "title": "Status",
                        "enum": ["active", "inactive"],
                    },
                },
                "required": ["name"],
            },
            relations={},
        )
    )
    return bp_id


@pytest.mark.asyncio
async def test_create_entity_valid_properties(db_session: AsyncSession):
    """Entity creation succeeds with valid properties matching blueprint schema."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="my-service",
        title="My Service",
        owner=["team-alpha"],
        properties={
            "name": "my-service",
            "port": 8080,
            "url": "https://example.com",
            "status": "active",
        },
    )
    entity = await service.create(bp_id, data)

    assert entity.identifier == "my-service"
    assert entity.properties["name"] == "my-service"
    assert entity.properties["port"] == 8080


@pytest.mark.asyncio
async def test_create_entity_missing_required_property(db_session: AsyncSession):
    """Entity creation fails when a required property (name) is missing."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="no-name-svc",
        title="No Name Service",
        owner=["team-alpha"],
        properties={"port": 8080},  # missing required "name"
    )

    with pytest.raises(ValidationError):
        await service.create(bp_id, data)


@pytest.mark.asyncio
async def test_create_entity_wrong_type(db_session: AsyncSession):
    """Entity creation with wrong type for a field -- string for number field.

    Pydantic may coerce "8080" to 8080.0 for float. We test with a truly invalid value.
    """
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="wrong-type-svc",
        title="Wrong Type Service",
        owner=["team-alpha"],
        properties={"name": "test", "port": "not-a-number"},
    )

    with pytest.raises(ValidationError):
        await service.create(bp_id, data)


@pytest.mark.asyncio
async def test_create_entity_invalid_url_format(db_session: AsyncSession):
    """Entity creation fails when url property has invalid format."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="bad-url-svc",
        title="Bad URL Service",
        owner=["team-alpha"],
        properties={"name": "test", "url": "not-a-url"},
    )

    with pytest.raises(ValidationError):
        await service.create(bp_id, data)


@pytest.mark.asyncio
async def test_create_entity_invalid_enum_value(db_session: AsyncSession):
    """Entity creation fails when enum property has invalid value."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="bad-enum-svc",
        title="Bad Enum Service",
        owner=["team-alpha"],
        properties={"name": "test", "status": "unknown"},
    )

    with pytest.raises(ValidationError):
        await service.create(bp_id, data)


@pytest.mark.asyncio
async def test_create_entity_enum_stored_as_string(db_session: AsyncSession):
    """Enum values are stored as plain strings, not Enum objects like 'StatusEnum.active'."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    data = EntityCreate(
        identifier="enum-str-svc",
        title="Enum String Service",
        owner=["team-alpha"],
        properties={"name": "test", "status": "active"},
    )
    entity = await service.create(bp_id, data)

    # Verify stored as plain string, not "status_enum.active" or similar
    assert entity.properties["status"] == "active"
    assert isinstance(entity.properties["status"], str)


@pytest.mark.asyncio
async def test_update_entity_validates_properties(db_session: AsyncSession):
    """Update with invalid properties is rejected by schema validation."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    # Create valid entity first
    create_data = EntityCreate(
        identifier="update-val-svc",
        title="Update Validation Service",
        owner=["team-alpha"],
        properties={"name": "original"},
    )
    await service.create(bp_id, create_data)

    # Update with invalid properties
    update_data = EntityUpdate(
        properties={"name": "updated", "status": "bogus"},
    )

    with pytest.raises(ValidationError):
        await service.update(bp_id, "update-val-svc", update_data)


@pytest.mark.asyncio
async def test_update_entity_valid_properties(db_session: AsyncSession):
    """Update with valid properties succeeds."""
    bp_repo = BlueprintRepository(db_session)
    entity_repo = EntityRepository(db_session)
    service = EntityService(entity_repo, bp_repo)

    bp_id = await _create_test_blueprint(bp_repo)

    create_data = EntityCreate(
        identifier="update-ok-svc",
        title="Update OK Service",
        owner=["team-alpha"],
        properties={"name": "original"},
    )
    await service.create(bp_id, create_data)

    update_data = EntityUpdate(
        properties={"name": "updated", "status": "inactive"},
    )
    updated = await service.update(bp_id, "update-ok-svc", update_data)

    assert updated.properties["name"] == "updated"
    assert updated.properties["status"] == "inactive"
