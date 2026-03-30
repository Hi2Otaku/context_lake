"""Integration tests for entity relation REST API endpoints."""

import uuid

import httpx
import pytest


def _make_blueprint(identifier: str = "service", title: str = "Service Blueprint"):
    """Helper to create a valid blueprint payload with a schema."""
    return {
        "identifier": identifier,
        "title": title,
        "schema": {
            "properties": {
                "name": {"type": "string", "title": "Name"},
            },
            "required": ["name"],
        },
    }


def _make_entity(
    identifier: str = "svc-a",
    title: str = "Service A",
    owner: list[str] | None = None,
    properties: dict | None = None,
):
    """Helper to create a valid entity payload."""
    return {
        "identifier": identifier,
        "title": title,
        "owner": owner or ["team-a"],
        "properties": properties if properties is not None else {"name": identifier},
    }


async def _setup_two_entities(
    client: httpx.AsyncClient,
    bp_id: str,
) -> tuple[str, str]:
    """Create a blueprint and two entities. Returns (entity_a_id, entity_b_id)."""
    await client.post("/api/v1/blueprints", json=_make_blueprint(identifier=bp_id))

    resp_a = await client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=_make_entity(identifier=f"{bp_id}-a", title="Entity A"),
    )
    assert resp_a.status_code == 201, f"Entity A creation failed: {resp_a.text}"

    resp_b = await client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=_make_entity(identifier=f"{bp_id}-b", title="Entity B"),
    )
    assert resp_b.status_code == 201, f"Entity B creation failed: {resp_b.text}"

    return resp_a.json()["id"], resp_b.json()["id"]


@pytest.mark.asyncio
async def test_create_relation(authenticated_client: httpx.AsyncClient):
    """POST creates a relation between two entities, returns 201."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-create-bp"
    )
    resp = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": entity_b_id, "relation_id": "depends-on"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["source_entity_id"] == entity_a_id
    assert data["target_entity_id"] == entity_b_id
    assert data["relation_id"] == "depends-on"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_relation_nonexistent_source(
    authenticated_client: httpx.AsyncClient,
):
    """POST with nonexistent source entity returns 404."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-nosrc-bp"
    )
    fake_id = str(uuid.uuid4())
    resp = await authenticated_client.post(
        f"/api/v1/entities/{fake_id}/relations",
        json={"target_entity_id": entity_b_id, "relation_id": "depends-on"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_relation_nonexistent_target(
    authenticated_client: httpx.AsyncClient,
):
    """POST with nonexistent target entity returns 404."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-notgt-bp"
    )
    fake_id = str(uuid.uuid4())
    resp = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": fake_id, "relation_id": "depends-on"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_relation_duplicate(authenticated_client: httpx.AsyncClient):
    """POST same relation twice returns 409 Conflict."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-dup-bp"
    )
    payload = {"target_entity_id": entity_b_id, "relation_id": "depends-on"}

    resp1 = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations", json=payload
    )
    assert resp1.status_code == 201

    resp2 = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations", json=payload
    )
    assert resp2.status_code == 409


@pytest.mark.asyncio
async def test_create_relation_self_reference(
    authenticated_client: httpx.AsyncClient,
):
    """POST where target == source returns 422."""
    entity_a_id, _ = await _setup_two_entities(
        authenticated_client, "rel-self-bp"
    )
    resp = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": entity_a_id, "relation_id": "depends-on"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_list_relations(authenticated_client: httpx.AsyncClient):
    """GET lists relations for an entity that is the source."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-list-bp"
    )
    await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": entity_b_id, "relation_id": "depends-on"},
    )

    resp = await authenticated_client.get(
        f"/api/v1/entities/{entity_a_id}/relations"
    )
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(r["relation_id"] == "depends-on" for r in data)


@pytest.mark.asyncio
async def test_list_relations_includes_as_target(
    authenticated_client: httpx.AsyncClient,
):
    """GET relations for entity B shows relation where B is the target."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-tgt-bp"
    )
    await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": entity_b_id, "relation_id": "depends-on"},
    )

    resp = await authenticated_client.get(
        f"/api/v1/entities/{entity_b_id}/relations"
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) >= 1
    assert any(
        r["source_entity_id"] == entity_a_id and r["target_entity_id"] == entity_b_id
        for r in data
    )


@pytest.mark.asyncio
async def test_list_relations_nonexistent_entity(
    authenticated_client: httpx.AsyncClient,
):
    """GET relations for nonexistent entity returns 404."""
    fake_id = str(uuid.uuid4())
    resp = await authenticated_client.get(f"/api/v1/entities/{fake_id}/relations")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_delete_relation(authenticated_client: httpx.AsyncClient):
    """DELETE removes relation and returns 204."""
    entity_a_id, entity_b_id = await _setup_two_entities(
        authenticated_client, "rel-del-bp"
    )
    create_resp = await authenticated_client.post(
        f"/api/v1/entities/{entity_a_id}/relations",
        json={"target_entity_id": entity_b_id, "relation_id": "depends-on"},
    )
    assert create_resp.status_code == 201
    relation_id = create_resp.json()["id"]

    del_resp = await authenticated_client.delete(
        f"/api/v1/entities/{entity_a_id}/relations/{relation_id}"
    )
    assert del_resp.status_code == 204

    # Verify relation is gone
    list_resp = await authenticated_client.get(
        f"/api/v1/entities/{entity_a_id}/relations"
    )
    assert list_resp.status_code == 200
    remaining = list_resp.json()
    assert not any(r["id"] == relation_id for r in remaining)


@pytest.mark.asyncio
async def test_delete_relation_nonexistent(authenticated_client: httpx.AsyncClient):
    """DELETE nonexistent relation returns 404."""
    entity_a_id, _ = await _setup_two_entities(
        authenticated_client, "rel-delnf-bp"
    )
    fake_rel_id = str(uuid.uuid4())
    resp = await authenticated_client.delete(
        f"/api/v1/entities/{entity_a_id}/relations/{fake_rel_id}"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_relations_require_auth(client: httpx.AsyncClient):
    """Unauthenticated request to relations endpoint returns 401."""
    fake_id = str(uuid.uuid4())
    resp = await client.get(f"/api/v1/entities/{fake_id}/relations")
    assert resp.status_code == 401
