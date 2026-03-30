"""Integration tests for Entity CRUD API endpoints."""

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
                "status": {"type": "string", "title": "Status"},
            },
            "required": ["name"],
        },
    }


def _make_entity(
    identifier: str = "payment-svc",
    title: str = "Payment Service",
    owner: list[str] | None = None,
    properties: dict | None = None,
):
    """Helper to create a valid entity payload."""
    return {
        "identifier": identifier,
        "title": title,
        "owner": owner or ["team-backend"],
        "properties": properties if properties is not None else {"name": "Payment"},
    }


async def _setup_blueprint(client: httpx.AsyncClient, bp_id: str = "service"):
    """Create a blueprint for entity tests. Returns the blueprint identifier."""
    resp = await client.post(
        "/api/v1/blueprints", json=_make_blueprint(identifier=bp_id)
    )
    assert resp.status_code == 201, f"Blueprint setup failed: {resp.text}"
    return bp_id


@pytest.mark.asyncio
async def test_create_entity(authenticated_client: httpx.AsyncClient):
    """POST /api/v1/blueprints/{bp}/entities with valid data returns 201."""
    bp_id = await _setup_blueprint(authenticated_client, "create-ent-bp")
    payload = _make_entity()
    resp = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities", json=payload
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["identifier"] == "payment-svc"
    assert data["title"] == "Payment Service"
    assert data["owner"] == ["team-backend"]
    assert data["blueprint_id"] == bp_id
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_entity_invalid_blueprint(authenticated_client: httpx.AsyncClient):
    """POST to nonexistent blueprint returns 404."""
    payload = _make_entity()
    resp = await authenticated_client.post(
        "/api/v1/blueprints/nonexistent-bp/entities", json=payload
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_create_entity_invalid_properties(authenticated_client: httpx.AsyncClient):
    """POST with wrong property types returns 422."""
    bp_id = await _setup_blueprint(authenticated_client, "invalid-prop-bp")
    payload = _make_entity(properties={"name": 12345})  # name should be string
    resp = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities", json=payload
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_create_entity_no_owner(authenticated_client: httpx.AsyncClient):
    """POST with empty owner array returns 422 (DMOD-08)."""
    bp_id = await _setup_blueprint(authenticated_client, "no-owner-bp")
    # Build payload manually — _make_entity's `or` fallback treats [] as falsy
    payload = {
        "identifier": "no-owner-ent",
        "title": "No Owner Entity",
        "owner": [],
        "properties": {"name": "Test"},
    }
    resp = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities", json=payload
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_get_entity(authenticated_client: httpx.AsyncClient):
    """GET by identifier returns 200 with correct data."""
    bp_id = await _setup_blueprint(authenticated_client, "get-ent-bp")
    await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities", json=_make_entity(identifier="get-me")
    )
    resp = await authenticated_client.get(
        f"/api/v1/blueprints/{bp_id}/entities/get-me"
    )
    assert resp.status_code == 200
    assert resp.json()["identifier"] == "get-me"


@pytest.mark.asyncio
async def test_get_entity_not_found(authenticated_client: httpx.AsyncClient):
    """GET nonexistent identifier returns 404."""
    bp_id = await _setup_blueprint(authenticated_client, "get-nf-bp")
    resp = await authenticated_client.get(
        f"/api/v1/blueprints/{bp_id}/entities/nonexistent"
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_entities(authenticated_client: httpx.AsyncClient):
    """Create 3 entities, GET list, expect 200 with 3 items."""
    bp_id = await _setup_blueprint(authenticated_client, "list-ent-bp")
    for i in range(3):
        await authenticated_client.post(
            f"/api/v1/blueprints/{bp_id}/entities",
            json=_make_entity(identifier=f"svc-{i}", title=f"Service {i}"),
        )
    resp = await authenticated_client.get(f"/api/v1/blueprints/{bp_id}/entities")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 3
    assert "next_cursor" in data
    assert "has_more" in data


@pytest.mark.asyncio
async def test_list_entities_pagination(authenticated_client: httpx.AsyncClient):
    """Create entities and verify cursor pagination works."""
    bp_id = await _setup_blueprint(authenticated_client, "page-ent-bp")
    for i in range(5):
        await authenticated_client.post(
            f"/api/v1/blueprints/{bp_id}/entities",
            json=_make_entity(identifier=f"page-{i}", title=f"Page {i}"),
        )

    # First page
    resp1 = await authenticated_client.get(
        f"/api/v1/blueprints/{bp_id}/entities", params={"limit": 2}
    )
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert len(data1["items"]) == 2
    assert data1["has_more"] is True
    assert data1["next_cursor"] is not None

    # Second page
    resp2 = await authenticated_client.get(
        f"/api/v1/blueprints/{bp_id}/entities",
        params={"limit": 2, "cursor": data1["next_cursor"]},
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert len(data2["items"]) == 2

    # Ensure no overlap
    ids1 = {item["identifier"] for item in data1["items"]}
    ids2 = {item["identifier"] for item in data2["items"]}
    assert ids1.isdisjoint(ids2)


@pytest.mark.asyncio
async def test_update_entity(authenticated_client: httpx.AsyncClient):
    """PUT with new title returns 200 with updated data."""
    bp_id = await _setup_blueprint(authenticated_client, "update-ent-bp")
    await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=_make_entity(identifier="update-me"),
    )
    resp = await authenticated_client.put(
        f"/api/v1/blueprints/{bp_id}/entities/update-me",
        json={"title": "Updated Title"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated Title"


@pytest.mark.asyncio
async def test_update_entity_validates_properties(
    authenticated_client: httpx.AsyncClient,
):
    """PUT with invalid properties returns 422."""
    bp_id = await _setup_blueprint(authenticated_client, "upd-val-bp")
    await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=_make_entity(identifier="upd-val-ent"),
    )
    resp = await authenticated_client.put(
        f"/api/v1/blueprints/{bp_id}/entities/upd-val-ent",
        json={"properties": {"name": 12345}},  # name must be string
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_delete_entity(authenticated_client: httpx.AsyncClient):
    """DELETE by identifier returns 204, subsequent GET returns 404."""
    bp_id = await _setup_blueprint(authenticated_client, "delete-ent-bp")
    await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=_make_entity(identifier="delete-me"),
    )
    resp = await authenticated_client.delete(
        f"/api/v1/blueprints/{bp_id}/entities/delete-me"
    )
    assert resp.status_code == 204

    # Verify it is gone
    resp2 = await authenticated_client.get(
        f"/api/v1/blueprints/{bp_id}/entities/delete-me"
    )
    assert resp2.status_code == 404


@pytest.mark.asyncio
async def test_upsert_entity_create(authenticated_client: httpx.AsyncClient):
    """POST with ?upsert=true for new entity returns 201."""
    bp_id = await _setup_blueprint(authenticated_client, "upsert-new-bp")
    payload = _make_entity(identifier="upsert-new")
    resp = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=payload,
        params={"upsert": "true"},
    )
    assert resp.status_code == 201
    assert resp.json()["identifier"] == "upsert-new"


@pytest.mark.asyncio
async def test_upsert_entity_update(authenticated_client: httpx.AsyncClient):
    """POST with ?upsert=true for existing entity returns 200."""
    bp_id = await _setup_blueprint(authenticated_client, "upsert-upd-bp")
    payload = _make_entity(identifier="upsert-existing")
    resp1 = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities", json=payload
    )
    assert resp1.status_code == 201

    payload["title"] = "Updated via Upsert"
    resp2 = await authenticated_client.post(
        f"/api/v1/blueprints/{bp_id}/entities",
        json=payload,
        params={"upsert": "true"},
    )
    assert resp2.status_code == 200
    assert resp2.json()["title"] == "Updated via Upsert"


@pytest.mark.asyncio
async def test_entity_endpoints_require_auth(client: httpx.AsyncClient):
    """Request without token returns 401."""
    resp = await client.post(
        "/api/v1/blueprints/some-bp/entities",
        json=_make_entity(),
    )
    assert resp.status_code == 401

    resp2 = await client.get("/api/v1/blueprints/some-bp/entities")
    assert resp2.status_code == 401
