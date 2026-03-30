"""Integration tests for Blueprint CRUD API endpoints."""

import httpx
import pytest


def _make_blueprint(identifier: str = "test-service", title: str = "Test Service", **kwargs):
    """Helper to create a valid blueprint payload."""
    payload = {
        "identifier": identifier,
        "title": title,
        "schema": {
            "properties": {
                "name": {"type": "string", "title": "Name"},
            },
            "required": ["name"],
        },
    }
    payload.update(kwargs)
    return payload


async def test_create_blueprint(authenticated_client: httpx.AsyncClient):
    """POST /api/v1/blueprints with valid data returns 201."""
    payload = _make_blueprint()
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["identifier"] == "test-service"
    assert data["title"] == "Test Service"
    assert "schema" in data
    assert "relations" in data
    assert "created_at" in data
    assert "updated_at" in data


async def test_create_blueprint_invalid_identifier(authenticated_client: httpx.AsyncClient):
    """POST with uppercase identifier returns 422."""
    payload = _make_blueprint(identifier="UPPER")
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 422


async def test_create_blueprint_duplicate(authenticated_client: httpx.AsyncClient):
    """POST same identifier twice returns 409."""
    payload = _make_blueprint(identifier="dup-test")
    resp1 = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp1.status_code == 201
    resp2 = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp2.status_code == 409


async def test_get_blueprint(authenticated_client: httpx.AsyncClient):
    """GET /api/v1/blueprints/{id} returns 200 with correct data."""
    payload = _make_blueprint(identifier="get-test")
    await authenticated_client.post("/api/v1/blueprints", json=payload)
    resp = await authenticated_client.get("/api/v1/blueprints/get-test")
    assert resp.status_code == 200
    data = resp.json()
    assert data["identifier"] == "get-test"
    assert data["title"] == "Test Service"


async def test_get_blueprint_not_found(authenticated_client: httpx.AsyncClient):
    """GET nonexistent returns 404 with RFC 7807 format."""
    resp = await authenticated_client.get("/api/v1/blueprints/nonexistent")
    assert resp.status_code == 404
    data = resp.json()
    # RFC 7807 fields
    assert "type" in data
    assert "title" in data
    assert "status" in data
    assert "detail" in data
    assert data["status"] == 404


async def test_list_blueprints(authenticated_client: httpx.AsyncClient):
    """GET /api/v1/blueprints returns paginated response."""
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint(identifier="list-a"))
    resp = await authenticated_client.get("/api/v1/blueprints")
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "next_cursor" in data
    assert "has_more" in data
    assert isinstance(data["items"], list)


async def test_list_blueprints_pagination(authenticated_client: httpx.AsyncClient):
    """Create 3 blueprints, list with limit=2, verify cursor works."""
    for i in range(3):
        await authenticated_client.post(
            "/api/v1/blueprints",
            json=_make_blueprint(identifier=f"page-{i}", title=f"Page {i}"),
        )

    # First page
    resp1 = await authenticated_client.get("/api/v1/blueprints", params={"limit": 2})
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert len(data1["items"]) == 2
    assert data1["has_more"] is True
    assert data1["next_cursor"] is not None

    # Second page
    resp2 = await authenticated_client.get(
        "/api/v1/blueprints", params={"limit": 2, "cursor": data1["next_cursor"]}
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert len(data2["items"]) >= 1


async def test_update_blueprint(authenticated_client: httpx.AsyncClient):
    """PUT /api/v1/blueprints/{id} updates title/schema, returns 200."""
    await authenticated_client.post(
        "/api/v1/blueprints", json=_make_blueprint(identifier="update-test")
    )
    resp = await authenticated_client.put(
        "/api/v1/blueprints/update-test",
        json={"title": "Updated Title"},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Updated Title"


async def test_delete_blueprint(authenticated_client: httpx.AsyncClient):
    """DELETE /api/v1/blueprints/{id} returns 204."""
    await authenticated_client.post(
        "/api/v1/blueprints", json=_make_blueprint(identifier="delete-test")
    )
    resp = await authenticated_client.delete("/api/v1/blueprints/delete-test")
    assert resp.status_code == 204

    # Verify it is gone
    resp2 = await authenticated_client.get("/api/v1/blueprints/delete-test")
    assert resp2.status_code == 404


async def test_upsert_create(authenticated_client: httpx.AsyncClient):
    """POST ?upsert=true for new blueprint returns 201."""
    payload = _make_blueprint(identifier="upsert-new")
    resp = await authenticated_client.post(
        "/api/v1/blueprints", json=payload, params={"upsert": "true"}
    )
    assert resp.status_code == 201
    assert resp.json()["identifier"] == "upsert-new"


async def test_upsert_update(authenticated_client: httpx.AsyncClient):
    """POST ?upsert=true for existing blueprint returns 200."""
    payload = _make_blueprint(identifier="upsert-existing")
    resp1 = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp1.status_code == 201

    payload["title"] = "Updated via Upsert"
    resp2 = await authenticated_client.post(
        "/api/v1/blueprints", json=payload, params={"upsert": "true"}
    )
    assert resp2.status_code == 200
    assert resp2.json()["title"] == "Updated via Upsert"
