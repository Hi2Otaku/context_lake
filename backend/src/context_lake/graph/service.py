"""GraphSyncService — projects entities and relations to Neo4j."""

from __future__ import annotations

import uuid

from neo4j import AsyncDriver
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.entities.models import EntityModel
from context_lake.exceptions import ServiceUnavailable
from context_lake.graph import queries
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

    # ── Query methods ──────────────────────────────────────────────

    async def traverse(
        self,
        entity_pg_id: str,
        depth: int = 3,
        blueprint_filter: str | None = None,
        relation_filter: str | None = None,
    ) -> list[dict]:
        """Execute multi-hop traversal query."""
        driver = self._get_driver()
        async with driver.session() as session:
            return await session.execute_read(
                queries.traverse, entity_pg_id, depth,
                blueprint_filter, relation_filter,
            )

    async def blast_radius(
        self,
        entity_pg_id: str,
        max_depth: int = 5,
    ) -> list[dict]:
        """Execute blast radius query."""
        driver = self._get_driver()
        async with driver.session() as session:
            return await session.execute_read(
                queries.blast_radius, entity_pg_id, max_depth,
            )

    # ── Rebuild & health ───────────────────────────────────────────

    async def rebuild(self, db_session: AsyncSession) -> dict:
        """Full graph rebuild from PostgreSQL.

        1. Load all entities and relations from PostgreSQL
        2. Clear Neo4j graph
        3. Batch-insert entities (500 per transaction)
        4. Batch-insert relations (500 per transaction)
        Returns: {entities_synced, relations_synced}
        """
        from context_lake.relations.models import EntityRelationModel

        driver = self._get_driver()

        # Load from PostgreSQL
        entities_result = await db_session.execute(select(EntityModel))
        all_entities = list(entities_result.scalars().all())

        relations_result = await db_session.execute(select(EntityRelationModel))
        all_relations = list(relations_result.scalars().all())

        # Convert to dicts
        entity_dicts = [
            {
                "pg_id": str(e.id),
                "title": e.title,
                "identifier": e.identifier,
                "blueprint_id": e.blueprint_id,
                "owner": str(e.owner),
                "created_at": e.created_at.isoformat() if e.created_at else "",
                "updated_at": e.updated_at.isoformat() if e.updated_at else "",
            }
            for e in all_entities
        ]
        relation_dicts = [
            {
                "source_pg_id": str(r.source_entity_id),
                "target_pg_id": str(r.target_entity_id),
                "relation_id": r.relation_id,
            }
            for r in all_relations
        ]

        # Clear and rebuild
        BATCH_SIZE = 500
        async with driver.session() as session:
            await session.execute_write(queries.clear_graph)

        # Batch entities
        for i in range(0, len(entity_dicts), BATCH_SIZE):
            batch = entity_dicts[i : i + BATCH_SIZE]
            async with driver.session() as session:
                await session.execute_write(queries.batch_merge_entities, batch)

        # Batch relations
        for i in range(0, len(relation_dicts), BATCH_SIZE):
            batch = relation_dicts[i : i + BATCH_SIZE]
            async with driver.session() as session:
                await session.execute_write(queries.batch_merge_relations, batch)

        return {
            "entities_synced": len(entity_dicts),
            "relations_synced": len(relation_dicts),
        }

    async def health(self, db_session: AsyncSession) -> dict:
        """Compare entity/relation counts between PostgreSQL and Neo4j."""
        from context_lake.relations.models import EntityRelationModel

        # PostgreSQL counts
        pg_entity_result = await db_session.execute(
            select(func.count()).select_from(EntityModel)
        )
        pg_entity_count = pg_entity_result.scalar() or 0

        pg_relation_result = await db_session.execute(
            select(func.count()).select_from(EntityRelationModel)
        )
        pg_relation_count = pg_relation_result.scalar() or 0

        # Neo4j counts
        connected = Neo4jClient.is_connected()
        neo4j_entity_count = 0
        neo4j_relation_count = 0
        if connected:
            driver = self._get_driver()
            async with driver.session() as session:
                counts = await session.execute_read(queries.count_graph)
                neo4j_entity_count = counts["entity_count"]
                neo4j_relation_count = counts["relation_count"]

        in_sync = (
            connected
            and pg_entity_count == neo4j_entity_count
            and pg_relation_count == neo4j_relation_count
        )

        return {
            "neo4j_connected": connected,
            "pg_entity_count": pg_entity_count,
            "neo4j_entity_count": neo4j_entity_count,
            "pg_relation_count": pg_relation_count,
            "neo4j_relation_count": neo4j_relation_count,
            "in_sync": in_sync,
        }
