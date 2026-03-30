"""Tests for Blueprint relation logic: reverse relations, cascade behavior."""

import httpx
import pytest


def _make_blueprint(identifier: str, title: str | None = None, **kwargs):
    """Helper to create a valid blueprint payload."""
    payload = {
        "identifier": identifier,
        "title": title or identifier.replace("-", " ").title(),
        "schema": {
            "properties": {
                "name": {"type": "string", "title": "Name"},
            },
            "required": [],
        },
    }
    payload.update(kwargs)
    return payload


async def _create_blueprint(authenticated_client: httpx.AsyncClient, identifier: str, **kwargs):
    """Create a blueprint and return the response data."""
    payload = _make_blueprint(identifier, **kwargs)
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201, f"Failed to create {identifier}: {resp.text}"
    return resp.json()


async def test_create_relation_single(authenticated_client: httpx.AsyncClient):
    """Blueprint with many=false relation validates."""
    await _create_blueprint(authenticated_client, "rel-target-single")
    payload = _make_blueprint(
        "rel-source-single",
        relations={
            "depends_on": {
                "target": "rel-target-single",
                "many": False,
                "required": False,
                "title": "Depends On",
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201


async def test_create_relation_many(authenticated_client: httpx.AsyncClient):
    """Blueprint with many=true relation validates."""
    await _create_blueprint(authenticated_client, "rel-target-many")
    payload = _make_blueprint(
        "rel-source-many",
        relations={
            "uses": {
                "target": "rel-target-many",
                "many": True,
                "required": False,
                "title": "Uses",
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201


async def test_create_relation_required(authenticated_client: httpx.AsyncClient):
    """Blueprint with required=true relation validates."""
    await _create_blueprint(authenticated_client, "rel-target-req")
    payload = _make_blueprint(
        "rel-source-req",
        relations={
            "owned_by": {
                "target": "rel-target-req",
                "many": False,
                "required": True,
                "title": "Owned By",
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201


async def test_create_relation_optional(authenticated_client: httpx.AsyncClient):
    """Blueprint with required=false relation validates."""
    await _create_blueprint(authenticated_client, "rel-target-opt")
    payload = _make_blueprint(
        "rel-source-opt",
        relations={
            "links_to": {
                "target": "rel-target-opt",
                "many": False,
                "required": False,
                "title": "Links To",
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201


async def test_reverse_relation_auto_created(authenticated_client: httpx.AsyncClient):
    """Create A with relation to B, verify B now has reverse relation pointing to A."""
    await _create_blueprint(authenticated_client, "rev-target")
    await _create_blueprint(
        authenticated_client,
        "rev-source",
        relations={
            "depends_on": {
                "target": "rev-target",
                "many": False,
                "required": False,
                "title": "Depends On",
            }
        },
    )

    resp = await authenticated_client.get("/api/v1/blueprints/rev-target")
    assert resp.status_code == 200
    target_data = resp.json()
    # Should have a reverse relation pointing back to rev-source
    assert any(
        v.get("target") == "rev-source" if isinstance(v, dict) else False
        for v in target_data["relations"].values()
    ), f"Expected reverse relation on rev-target: {target_data['relations']}"


async def test_reverse_relation_custom_name(authenticated_client: httpx.AsyncClient):
    """Relation with reverse_name='custom' creates that named reverse on target."""
    await _create_blueprint(authenticated_client, "cust-target")
    await _create_blueprint(
        authenticated_client,
        "cust-source",
        relations={
            "uses": {
                "target": "cust-target",
                "many": False,
                "required": False,
                "title": "Uses",
                "reverse_name": "custom_reverse",
            }
        },
    )

    resp = await authenticated_client.get("/api/v1/blueprints/cust-target")
    target_data = resp.json()
    assert "custom_reverse" in target_data["relations"]
    assert target_data["relations"]["custom_reverse"]["target"] == "cust-source"


async def test_reverse_relation_auto_name(authenticated_client: httpx.AsyncClient):
    """Without reverse_name, auto-generated name is the source blueprint identifier."""
    await _create_blueprint(authenticated_client, "autoname-target")
    await _create_blueprint(
        authenticated_client,
        "autoname-source",
        relations={
            "depends_on": {
                "target": "autoname-target",
                "many": False,
                "required": False,
                "title": "Depends On",
            }
        },
    )

    resp = await authenticated_client.get("/api/v1/blueprints/autoname-target")
    target_data = resp.json()
    # Auto-generated name should be the source identifier
    assert "autoname-source" in target_data["relations"]


async def test_reverse_relation_collision_handled(authenticated_client: httpx.AsyncClient):
    """Two relations from different sources to same target: second gets _via_ suffix."""
    await _create_blueprint(authenticated_client, "collision-target")
    # First source creates reverse named "collision-src-a"
    await _create_blueprint(
        authenticated_client,
        "collision-src-a",
        relations={
            "uses": {
                "target": "collision-target",
                "many": False,
                "required": False,
                "title": "Uses",
            }
        },
    )
    # Second source also from collision-src-a but via different relation
    # To test collision: create a different source that would collide
    # Actually, collision occurs when SAME source creates TWO relations to same target
    # But per naming convention, collision is on source_identifier
    # Let's use a second blueprint that creates a relation, then update the first
    # to add a second relation -- but simpler: test the _generate_reverse_name logic
    # by having two separate blueprints whose auto-name would collide is impossible
    # since identifiers are unique. The collision happens when same source has 2 relations to same target.

    # Update collision-src-a to add a second relation to collision-target
    resp = await authenticated_client.put(
        "/api/v1/blueprints/collision-src-a",
        json={
            "relations": {
                "uses": {
                    "target": "collision-target",
                    "many": False,
                    "required": False,
                    "title": "Uses",
                },
                "deploys_to": {
                    "target": "collision-target",
                    "many": False,
                    "required": False,
                    "title": "Deploys To",
                },
            }
        },
    )
    assert resp.status_code == 200

    target_resp = await authenticated_client.get("/api/v1/blueprints/collision-target")
    target_data = target_resp.json()
    relations = target_data["relations"]
    # Should have "collision-src-a" and "collision-src-a_via_deploys_to" (or similar)
    reverse_names = [
        k for k, v in relations.items()
        if isinstance(v, dict) and v.get("_source_blueprint") == "collision-src-a"
    ]
    assert len(reverse_names) == 2, f"Expected 2 reverse relations, got: {reverse_names}"


async def test_cascade_default_restrict(authenticated_client: httpx.AsyncClient):
    """Relation without explicit on_delete defaults to RESTRICT (D-07)."""
    await _create_blueprint(authenticated_client, "cascade-target")
    payload = _make_blueprint(
        "cascade-source",
        relations={
            "uses": {
                "target": "cascade-target",
                "many": False,
                "required": False,
                "title": "Uses",
                # No on_delete specified
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["relations"]["uses"]["on_delete"] == "RESTRICT"


async def test_cascade_values_accepted(authenticated_client: httpx.AsyncClient):
    """All four cascade values accepted: CASCADE, SET_NULL, RESTRICT, DETACH."""
    await _create_blueprint(authenticated_client, "cascade-val-target")

    for cascade_val in ["CASCADE", "SET_NULL", "RESTRICT", "DETACH"]:
        ident = f"cascade-val-{cascade_val.lower().replace('_', '-')}"
        payload = _make_blueprint(
            ident,
            relations={
                "rel": {
                    "target": "cascade-val-target",
                    "many": False,
                    "required": False,
                    "title": "Rel",
                    "on_delete": cascade_val,
                }
            },
        )
        resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
        assert resp.status_code == 201, f"Failed for {cascade_val}: {resp.text}"


async def test_cascade_invalid_rejected(authenticated_client: httpx.AsyncClient):
    """Invalid on_delete value rejected with 422."""
    await _create_blueprint(authenticated_client, "cascade-invalid-target")
    payload = _make_blueprint(
        "cascade-invalid-source",
        relations={
            "rel": {
                "target": "cascade-invalid-target",
                "many": False,
                "required": False,
                "title": "Rel",
                "on_delete": "INVALID_VALUE",
            }
        },
    )
    resp = await authenticated_client.post("/api/v1/blueprints", json=payload)
    assert resp.status_code == 422


async def test_delete_blueprint_with_dependents_blocked(authenticated_client: httpx.AsyncClient):
    """Blueprint targeted by another's forward relation cannot be deleted."""
    await _create_blueprint(authenticated_client, "dep-target")
    await _create_blueprint(
        authenticated_client,
        "dep-source",
        relations={
            "uses": {
                "target": "dep-target",
                "many": False,
                "required": False,
                "title": "Uses",
            }
        },
    )

    # Try to delete the target -- should be blocked
    resp = await authenticated_client.delete("/api/v1/blueprints/dep-target")
    assert resp.status_code == 409


async def test_circular_relation_warning(authenticated_client: httpx.AsyncClient):
    """A->B and B->A circular relations are allowed (D-08)."""
    await _create_blueprint(authenticated_client, "circ-a")
    await _create_blueprint(authenticated_client, "circ-b")

    # A -> B
    resp1 = await authenticated_client.put(
        "/api/v1/blueprints/circ-a",
        json={
            "relations": {
                "uses": {
                    "target": "circ-b",
                    "many": False,
                    "required": False,
                    "title": "Uses B",
                }
            }
        },
    )
    assert resp1.status_code == 200

    # B -> A (forward relation, not just the auto-generated reverse)
    resp2 = await authenticated_client.put(
        "/api/v1/blueprints/circ-b",
        json={
            "relations": {
                "circ-a": {  # Keep auto-generated reverse
                    "target": "circ-a",
                    "many": True,
                    "required": False,
                    "title": "circ-a (reverse of uses)",
                    "_reverse_of": "uses",
                    "_source_blueprint": "circ-a",
                },
                "depends_on": {
                    "target": "circ-a",
                    "many": False,
                    "required": False,
                    "title": "Depends On A",
                },
            }
        },
    )
    assert resp2.status_code == 200


async def test_delete_blueprint_removes_reverse_relations(authenticated_client: httpx.AsyncClient):
    """Deleting A removes reverse relations A created on B."""
    await _create_blueprint(authenticated_client, "rm-target")
    await _create_blueprint(
        authenticated_client,
        "rm-source",
        relations={
            "uses": {
                "target": "rm-target",
                "many": False,
                "required": False,
                "title": "Uses",
            }
        },
    )

    # Verify B has reverse relation
    resp1 = await authenticated_client.get("/api/v1/blueprints/rm-target")
    assert any(
        v.get("_source_blueprint") == "rm-source"
        for v in resp1.json()["relations"].values()
        if isinstance(v, dict)
    )

    # Delete source
    resp2 = await authenticated_client.delete("/api/v1/blueprints/rm-source")
    assert resp2.status_code == 204

    # Verify reverse relation is gone
    resp3 = await authenticated_client.get("/api/v1/blueprints/rm-target")
    for v in resp3.json()["relations"].values():
        if isinstance(v, dict):
            assert v.get("_source_blueprint") != "rm-source"
