"""Integration tests for Search API endpoint."""

import httpx
import pytest


def _make_blueprint(identifier: str, title: str = "Blueprint"):
    """Helper to create a valid blueprint payload."""
    return {
        "identifier": identifier,
        "title": title,
        "schema": {
            "properties": {
                "name": {"type": "string", "title": "Name"},
                "status": {"type": "string", "title": "Status"},
                "tier": {"type": "string", "title": "Tier"},
            },
            "required": ["name"],
        },
    }


def _make_entity(
    identifier: str,
    title: str,
    owner: list[str] | None = None,
    properties: dict | None = None,
):
    """Helper to create a valid entity payload."""
    return {
        "identifier": identifier,
        "title": title,
        "owner": owner or ["team-platform"],
        "properties": properties if properties is not None else {"name": title},
    }


async def _setup_data(client: httpx.AsyncClient):
    """Create two blueprints with entities for search tests.

    - Blueprint 'search-svc' with entities: payment-svc (active), orders-svc (inactive)
    - Blueprint 'search-team' with entity: backend-team
    """
    # Blueprint: search-svc
    await client.post(
        "/api/v1/blueprints",
        json=_make_blueprint("search-svc", "Service Blueprint"),
    )
    await client.post(
        "/api/v1/blueprints/search-svc/entities",
        json=_make_entity(
            "payment-svc",
            "Payment Service",
            properties={"name": "Payment", "status": "active", "tier": "critical"},
        ),
    )
    await client.post(
        "/api/v1/blueprints/search-svc/entities",
        json=_make_entity(
            "orders-svc",
            "Orders Service",
            properties={"name": "Orders", "status": "inactive", "tier": "standard"},
        ),
    )

    # Blueprint: search-team
    await client.post(
        "/api/v1/blueprints",
        json=_make_blueprint("search-team", "Team Blueprint"),
    )
    await client.post(
        "/api/v1/blueprints/search-team/entities",
        json=_make_entity(
            "backend-team",
            "Backend Team",
            properties={"name": "Backend", "status": "active"},
        ),
    )


@pytest.mark.asyncio
async def test_search_all_entities(authenticated_client: httpx.AsyncClient):
    """POST /api/v1/entities/search with empty body returns all entities."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post("/api/v1/entities/search", json={})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) >= 3
    assert "next_cursor" in data
    assert "has_more" in data


@pytest.mark.asyncio
async def test_search_by_blueprint(authenticated_client: httpx.AsyncClient):
    """POST with blueprint filter returns only matching entities."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post(
        "/api/v1/entities/search", json={"blueprint": "search-svc"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 2
    bp_ids = {item["blueprint_id"] for item in data["items"]}
    assert bp_ids == {"search-svc"}


@pytest.mark.asyncio
async def test_search_by_text_query(authenticated_client: httpx.AsyncClient):
    """POST with query text matches title/identifier."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post(
        "/api/v1/entities/search", json={"query": "payment"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) >= 1
    identifiers = {item["identifier"] for item in data["items"]}
    assert "payment-svc" in identifiers


@pytest.mark.asyncio
async def test_search_by_property_filter_eq(authenticated_client: httpx.AsyncClient):
    """POST with eq property filter returns matching entities."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post(
        "/api/v1/entities/search",
        json={
            "filters": [{"field": "status", "operator": "eq", "value": "active"}]
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    # payment-svc and backend-team are both active
    assert len(data["items"]) >= 2
    for item in data["items"]:
        assert item["properties"]["status"] == "active"


@pytest.mark.asyncio
async def test_search_by_property_filter_contains(
    authenticated_client: httpx.AsyncClient,
):
    """POST with contains property filter returns matching entities."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post(
        "/api/v1/entities/search",
        json={
            "filters": [{"field": "tier", "operator": "contains", "value": "crit"}]
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) >= 1
    assert data["items"][0]["identifier"] == "payment-svc"


@pytest.mark.asyncio
async def test_search_combined_filters(authenticated_client: httpx.AsyncClient):
    """POST with query + blueprint + property filter narrows results."""
    await _setup_data(authenticated_client)
    resp = await authenticated_client.post(
        "/api/v1/entities/search",
        json={
            "blueprint": "search-svc",
            "query": "orders",
            "filters": [{"field": "status", "operator": "eq", "value": "inactive"}],
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 1
    assert data["items"][0]["identifier"] == "orders-svc"


@pytest.mark.asyncio
async def test_search_pagination(authenticated_client: httpx.AsyncClient):
    """Verify cursor pagination in search results."""
    # Create a blueprint with enough entities
    await authenticated_client.post(
        "/api/v1/blueprints",
        json=_make_blueprint("search-page-bp", "Search Page BP"),
    )
    for i in range(5):
        await authenticated_client.post(
            "/api/v1/blueprints/search-page-bp/entities",
            json=_make_entity(
                f"sp-ent-{i}",
                f"SP Entity {i}",
                properties={"name": f"Entity {i}"},
            ),
        )

    # First page
    resp1 = await authenticated_client.post(
        "/api/v1/entities/search",
        json={"blueprint": "search-page-bp", "limit": 2},
    )
    assert resp1.status_code == 200
    data1 = resp1.json()
    assert len(data1["items"]) == 2
    assert data1["has_more"] is True

    # Second page
    resp2 = await authenticated_client.post(
        "/api/v1/entities/search",
        json={
            "blueprint": "search-page-bp",
            "limit": 2,
            "cursor": data1["next_cursor"],
        },
    )
    assert resp2.status_code == 200
    data2 = resp2.json()
    assert len(data2["items"]) == 2

    # No overlap
    ids1 = {item["identifier"] for item in data1["items"]}
    ids2 = {item["identifier"] for item in data2["items"]}
    assert ids1.isdisjoint(ids2)


@pytest.mark.asyncio
async def test_search_no_results(authenticated_client: httpx.AsyncClient):
    """Search for nonexistent term returns empty items."""
    resp = await authenticated_client.post(
        "/api/v1/entities/search",
        json={"query": "zzz-nonexistent-zzz-12345"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["items"]) == 0
    assert data["has_more"] is False


@pytest.mark.asyncio
async def test_search_requires_auth(client: httpx.AsyncClient):
    """POST without token returns 401."""
    resp = await client.post("/api/v1/entities/search", json={})
    assert resp.status_code == 401
