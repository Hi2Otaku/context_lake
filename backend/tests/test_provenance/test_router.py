"""Integration tests for provenance API endpoints.

Tests the GET /api/provenance/{entity_id} and
GET /api/provenance/{entity_id}/{property_key}/history endpoints.
"""

import uuid

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.repository import BlueprintRepository
from context_lake.blueprints.schemas import BlueprintCreate
from context_lake.entities.models import EntityModel
from context_lake.provenance.schemas import ProvenanceContext
from context_lake.provenance.service import ProvenanceService


async def _setup_entity(db_session: AsyncSession) -> EntityModel:
    """Create a blueprint and entity for router tests."""
    bp_repo = BlueprintRepository(db_session)
    bp_id = f"prov-router-{uuid.uuid4().hex[:8]}"
    await bp_repo.create(
        BlueprintCreate(
            identifier=bp_id,
            title="Provenance Router Test",
            schema={
                "properties": {
                    "language": {"type": "string", "title": "Language"},
                    "version": {"type": "string", "title": "Version"},
                },
                "required": [],
            },
            relations={},
        )
    )
    entity = EntityModel(
        id=uuid.uuid4(),
        blueprint_id=bp_id,
        identifier=f"entity-{uuid.uuid4().hex[:8]}",
        title="Test Entity",
        owner=["team-a"],
        properties={"language": "python", "version": "3.12"},
    )
    db_session.add(entity)
    await db_session.flush()
    return entity


@pytest.mark.asyncio
async def test_get_provenance_empty(authenticated_client, db_session):
    """GET /api/provenance/{entity_id} returns empty dict when no provenance recorded."""
    entity = await _setup_entity(db_session)
    resp = await authenticated_client.get(f"/api/provenance/{entity.id}")
    assert resp.status_code == 200
    assert resp.json() == {}


@pytest.mark.asyncio
async def test_get_provenance_after_write(authenticated_client, db_session):
    """GET /api/provenance/{entity_id} returns provenance map after service writes."""
    entity = await _setup_entity(db_session)
    service = ProvenanceService(db_session)

    ctx = ProvenanceContext(
        source_type="connector",
        connector_id="gitlab-main",
        connector_type="gitlab",
        sync_run_id=None,
        priority=100,
    )
    await service.record_property_write(
        entity.id, "language", "python", None, ctx
    )

    resp = await authenticated_client.get(f"/api/provenance/{entity.id}")
    assert resp.status_code == 200
    data = resp.json()
    assert "language" in data
    assert data["language"]["source_connector_id"] == "gitlab-main"
    assert data["language"]["source_connector_type"] == "gitlab"


@pytest.mark.asyncio
async def test_get_audit_trail(authenticated_client, db_session):
    """GET history returns ordered records after multiple writes."""
    entity = await _setup_entity(db_session)
    service = ProvenanceService(db_session)

    ctx1 = ProvenanceContext(
        source_type="connector",
        connector_id="gitlab-main",
        connector_type="gitlab",
        sync_run_id=None,
        priority=100,
    )
    await service.record_property_write(
        entity.id, "version", "3.11", None, ctx1
    )

    ctx2 = ProvenanceContext(
        source_type="connector",
        connector_id="github-main",
        connector_type="github",
        sync_run_id=None,
        priority=50,
    )
    await service.record_property_write(
        entity.id, "version", "3.12", "3.11", ctx2
    )

    resp = await authenticated_client.get(
        f"/api/provenance/{entity.id}/version/history"
    )
    assert resp.status_code == 200
    records = resp.json()
    assert len(records) >= 2
    # Records should contain both sources
    connector_ids = {r["source_connector_id"] for r in records}
    assert "gitlab-main" in connector_ids
    assert "github-main" in connector_ids


@pytest.mark.asyncio
async def test_get_audit_trail_empty(authenticated_client, db_session):
    """GET history for non-existent property returns empty list."""
    entity = await _setup_entity(db_session)
    resp = await authenticated_client.get(
        f"/api/provenance/{entity.id}/nonexistent/history"
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_conflicts_count(authenticated_client, db_session):
    """GET conflicts-count returns count of conflict-resolved records."""
    entity = await _setup_entity(db_session)
    resp = await authenticated_client.get(
        f"/api/provenance/{entity.id}/conflicts-count"
    )
    assert resp.status_code == 200
    assert resp.json()["conflicts_count"] == 0
