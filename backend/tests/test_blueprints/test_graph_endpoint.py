"""Integration tests for GET /api/v1/blueprints/graph endpoint."""

import httpx
import pytest


def _make_blueprint(identifier: str, title: str, **kwargs):
    """Helper to create a valid blueprint payload."""
    payload = {
        "identifier": identifier,
        "title": title,
        "schema": {"properties": {}, "required": []},
        "relations": {},
    }
    payload.update(kwargs)
    return payload


async def test_graph_endpoint_empty(authenticated_client: httpx.AsyncClient):
    """GET /api/v1/blueprints/graph with no blueprints returns empty nodes and edges."""
    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    assert resp.status_code == 200
    data = resp.json()
    assert data["nodes"] == []
    assert data["edges"] == []


async def test_graph_endpoint_returns_nodes_and_edges(authenticated_client: httpx.AsyncClient):
    """Graph endpoint returns blueprint nodes with relations as edges."""
    # Create two blueprints with a relation
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint("environment", "Environment"))
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint(
        "service", "Service",
        relations={
            "deploys_to": {
                "target": "environment",
                "many": False,
                "required": False,
                "title": "Deploys To",
            }
        },
    ))

    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    assert resp.status_code == 200
    data = resp.json()

    # Should have 2 nodes
    assert len(data["nodes"]) == 2
    identifiers = {n["identifier"] for n in data["nodes"]}
    assert identifiers == {"service", "environment"}

    # Should have exactly 1 forward edge (reverse filtered out per API-02)
    forward_edges = [e for e in data["edges"] if e["source"] == "service"]
    assert len(forward_edges) == 1
    edge = forward_edges[0]
    assert edge["target"] == "environment"
    assert edge["relation_id"] == "deploys_to"
    assert edge["title"] == "Deploys To"
    assert edge["many"] is False
    assert edge["required"] is False


async def test_graph_endpoint_reverse_relations_excluded(authenticated_client: httpx.AsyncClient):
    """Reverse relations (auto-generated with _reverse_of) must not appear as edges (API-02)."""
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint("team", "Team"))
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint(
        "member", "Member",
        relations={
            "belongs_to": {
                "target": "team",
                "many": False,
                "required": True,
                "title": "Belongs To",
            }
        },
    ))

    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    data = resp.json()

    # Only forward edge from member -> team, no reverse edge from team -> member
    edges = data["edges"]
    assert len(edges) == 1
    assert edges[0]["source"] == "member"
    assert edges[0]["target"] == "team"


async def test_graph_endpoint_entity_counts(authenticated_client: httpx.AsyncClient):
    """Entity counts are batch-computed and included on nodes (API-01)."""
    # Create blueprint
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint(
        "counted-bp", "Counted",
        schema={"properties": {"name": {"type": "string", "title": "Name"}}, "required": []},
    ))

    # Create 2 entities under this blueprint
    for i in range(2):
        await authenticated_client.post(
            "/api/v1/blueprints/counted-bp/entities",
            json={"identifier": f"entity-{i}", "title": f"Entity {i}", "owner": ["team-a"], "properties": {"name": f"e{i}"}},
        )

    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    data = resp.json()

    node = next(n for n in data["nodes"] if n["identifier"] == "counted-bp")
    assert node["entity_count"] == 2


async def test_graph_endpoint_zero_entity_count(authenticated_client: httpx.AsyncClient):
    """Blueprint with no entities has entity_count of 0."""
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint("empty-bp", "Empty"))

    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    data = resp.json()

    node = next(n for n in data["nodes"] if n["identifier"] == "empty-bp")
    assert node["entity_count"] == 0


async def test_graph_endpoint_node_fields(authenticated_client: httpx.AsyncClient):
    """Each node includes identifier, title, icon, description, entity_count."""
    await authenticated_client.post("/api/v1/blueprints", json=_make_blueprint(
        "field-test", "Field Test", icon="server", description="A test blueprint",
    ))

    resp = await authenticated_client.get("/api/v1/blueprints/graph")
    data = resp.json()

    node = next(n for n in data["nodes"] if n["identifier"] == "field-test")
    assert node["title"] == "Field Test"
    assert node["icon"] == "server"
    assert node["description"] == "A test blueprint"
    assert node["entity_count"] == 0
