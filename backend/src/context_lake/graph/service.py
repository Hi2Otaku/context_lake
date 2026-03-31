"""GraphSyncService — projects entities and relations to Neo4j."""

from __future__ import annotations

import uuid

from neo4j import AsyncDriver

from context_lake.entities.models import EntityModel
from context_lake.exceptions import ServiceUnavailable
from context_lake.graph.client import Neo4jClient


class GraphSyncService:
    """Synchronizes PostgreSQL entities/relations to Neo4j nodes/edges."""

    def _get_driver(self) -> AsyncDriver:
        """Return the active Neo4j driver or raise ServiceUnavailable."""
        driver = Neo4jClient.get_driver()
        if driver is None:
            raise ServiceUnavailable("Neo4j is not available")
        return driver

    async def sync_entity(self, entity: EntityModel) -> None:
        """Upsert an entity as a dual-labeled Neo4j node (:Entity:`blueprint_id`)."""
        driver = self._get_driver()
        entity_data = {
            "pg_id": str(entity.id),
            "title": entity.title,
            "identifier": entity.identifier,
            "blueprint_id": entity.blueprint_id,
            "owner": str(entity.owner),
            "created_at": entity.created_at.isoformat(),
            "updated_at": entity.updated_at.isoformat(),
        }
        async with driver.session() as session:
            await session.execute_write(self._merge_entity_node, entity_data)

    @staticmethod
    async def _merge_entity_node(tx, entity_data: dict) -> None:
        """Transaction function: MERGE entity node with dual labels."""
        bp_label = entity_data["blueprint_id"]
        query = (
            f"MERGE (e:Entity:`{bp_label}` {{pg_id: $pg_id}}) "
            "ON CREATE SET e.title = $title, e.identifier = $identifier, "
            "  e.blueprint_id = $blueprint_id, e.owner = $owner, "
            "  e.created_at = $created_at, e.updated_at = $updated_at "
            "ON MATCH SET e.title = $title, e.identifier = $identifier, "
            "  e.owner = $owner, e.updated_at = $updated_at"
        )
        await tx.run(query, **entity_data)

    async def delete_entity(self, entity_id: uuid.UUID) -> None:
        """Remove an entity node and all its relationships from Neo4j."""
        driver = self._get_driver()
        pg_id = str(entity_id)
        async with driver.session() as session:
            await session.execute_write(
                lambda tx: tx.run(
                    "MATCH (e:Entity {pg_id: $pg_id}) DETACH DELETE e",
                    pg_id=pg_id,
                )
            )

    async def sync_relation(
        self,
        source_entity_id: uuid.UUID,
        target_entity_id: uuid.UUID,
        relation_id: str,
    ) -> None:
        """Create or merge a typed edge between two entity nodes."""
        driver = self._get_driver()
        async with driver.session() as session:
            await session.execute_write(
                self._merge_relation,
                str(source_entity_id),
                str(target_entity_id),
                relation_id,
            )

    @staticmethod
    async def _merge_relation(
        tx, source_pg_id: str, target_pg_id: str, relation_id: str
    ) -> None:
        """Transaction function: MERGE a typed relationship edge."""
        query = (
            "MATCH (s:Entity {pg_id: $source_pg_id}) "
            "MATCH (t:Entity {pg_id: $target_pg_id}) "
            f"MERGE (s)-[:`{relation_id}`]->(t)"
        )
        await tx.run(query, source_pg_id=source_pg_id, target_pg_id=target_pg_id)

    async def delete_relation(
        self,
        source_entity_id: uuid.UUID,
        target_entity_id: uuid.UUID,
        relation_id: str,
    ) -> None:
        """Remove a specific typed edge between two entity nodes."""
        driver = self._get_driver()
        async with driver.session() as session:
            await session.execute_write(
                self._delete_relation_tx,
                str(source_entity_id),
                str(target_entity_id),
                relation_id,
            )

    @staticmethod
    async def _delete_relation_tx(
        tx, source_pg_id: str, target_pg_id: str, relation_id: str
    ) -> None:
        """Transaction function: DELETE a specific relationship edge."""
        query = (
            "MATCH (s:Entity {pg_id: $source_pg_id})"
            f"-[r:`{relation_id}`]->"
            "(t:Entity {pg_id: $target_pg_id}) "
            "DELETE r"
        )
        await tx.run(query, source_pg_id=source_pg_id, target_pg_id=target_pg_id)
