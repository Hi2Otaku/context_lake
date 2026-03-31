"""Cypher query transaction functions for graph traversal, blast radius, and rebuild."""

from __future__ import annotations


async def traverse(
    tx,
    entity_pg_id: str,
    depth: int,
    blueprint_filter: str | None = None,
    relation_filter: str | None = None,
) -> list[dict]:
    """Multi-hop outgoing traversal from an entity.

    Args:
        entity_pg_id: The pg_id of the start entity.
        depth: Max hops (1-5).
        blueprint_filter: Optional blueprint identifier to filter target nodes.
        relation_filter: Optional relation identifier to filter edge types.

    Returns list of dicts: {pg_id, title, identifier, blueprint_id, depth}
    """
    rel_pattern = f":`{relation_filter}`" if relation_filter else ""
    node_filter = f":`{blueprint_filter}`" if blueprint_filter else ":Entity"

    query = (
        "MATCH (start:Entity {pg_id: $pg_id}) "
        f"MATCH path = (start)-[{rel_pattern}*1..{depth}]->(target{node_filter}) "
        "WHERE target <> start "
        "RETURN DISTINCT target.pg_id AS pg_id, target.title AS title, "
        "  target.blueprint_id AS blueprint_id, target.identifier AS identifier, "
        "  length(path) AS depth "
        "ORDER BY depth, target.identifier"
    )
    result = await tx.run(query, pg_id=entity_pg_id)
    return [record.data() async for record in result]


async def blast_radius(
    tx,
    entity_pg_id: str,
    max_depth: int = 5,
) -> list[dict]:
    """Find all entities affected if the given entity goes down.

    Traverses INCOMING relationships -- entities that depend on this one.
    Returns flat list: [{pg_id, title, blueprint_id, identifier, depth, path}]
    """
    query = (
        "MATCH (target:Entity {pg_id: $pg_id}) "
        f"MATCH path = (affected:Entity)-[*1..{max_depth}]->(target) "
        "WHERE affected <> target "
        "RETURN DISTINCT affected.pg_id AS pg_id, affected.title AS title, "
        "  affected.blueprint_id AS blueprint_id, "
        "  affected.identifier AS identifier, "
        "  length(path) AS depth, "
        "  [n IN nodes(path) | n.identifier] AS path "
        "ORDER BY depth, affected.identifier"
    )
    result = await tx.run(query, pg_id=entity_pg_id)
    return [record.data() async for record in result]


async def count_graph(tx) -> dict:
    """Count entities and relations in Neo4j."""
    result = await tx.run("MATCH (e:Entity) RETURN count(e) AS entity_count")
    record = await result.single()
    entity_count = record["entity_count"]

    result = await tx.run("MATCH ()-[r]->() RETURN count(r) AS relation_count")
    record = await result.single()
    relation_count = record["relation_count"]

    return {"entity_count": entity_count, "relation_count": relation_count}


async def clear_graph(tx) -> None:
    """Delete all nodes and relationships. Used before rebuild."""
    await tx.run("MATCH (n) DETACH DELETE n")


async def batch_merge_entities(tx, entities: list[dict]) -> None:
    """Merge a batch of entities into the graph. Called within a single transaction."""
    for entity in entities:
        bp_label = entity["blueprint_id"]
        await tx.run(
            f"MERGE (e:Entity:`{bp_label}` {{pg_id: $pg_id}}) "
            "SET e.title = $title, e.identifier = $identifier, "
            "  e.blueprint_id = $blueprint_id, e.owner = $owner, "
            "  e.created_at = $created_at, e.updated_at = $updated_at",
            **entity,
        )


async def batch_merge_relations(tx, relations: list[dict]) -> None:
    """Merge a batch of relations into the graph."""
    for rel in relations:
        rel_id = rel["relation_id"]
        await tx.run(
            "MATCH (s:Entity {pg_id: $source_pg_id}) "
            "MATCH (t:Entity {pg_id: $target_pg_id}) "
            f"MERGE (s)-[:`{rel_id}`]->(t)",
            source_pg_id=rel["source_pg_id"],
            target_pg_id=rel["target_pg_id"],
        )
