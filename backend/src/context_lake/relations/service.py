"""Business logic layer for entity-to-entity relation operations."""

import uuid

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.database import get_session
from context_lake.entities.repository import EntityRepository
from context_lake.exceptions import Conflict, NotFound, ValidationError
from context_lake.graph.service import GraphSyncService
from context_lake.relations.models import EntityRelationModel
from context_lake.relations.schemas import RelationCreate


class RelationService:
    """Service layer for entity relation CRUD operations."""

    def __init__(
        self,
        entity_repo: EntityRepository,
        graph_sync: GraphSyncService | None = None,
    ) -> None:
        self.entity_repo = entity_repo
        self.graph_sync = graph_sync

    async def create(
        self, source_entity_id: uuid.UUID, data: RelationCreate
    ) -> EntityRelationModel:
        """Create a relation between two entities.

        Validates both entities exist, prevents self-referencing,
        and handles duplicate constraint violations.
        """
        # Verify source entity exists
        source = await self.entity_repo.get_by_id(source_entity_id)
        if source is None:
            raise NotFound(detail=f"Source entity '{source_entity_id}' not found")

        # Verify target entity exists
        target = await self.entity_repo.get_by_id(data.target_entity_id)
        if target is None:
            raise NotFound(detail=f"Target entity '{data.target_entity_id}' not found")

        # Prevent self-referencing relations
        if source_entity_id == data.target_entity_id:
            raise ValidationError(
                detail="Cannot create self-referencing relation"
            )

        try:
            relation = await self.entity_repo.create_relation(
                source_entity_id, data.target_entity_id, data.relation_id
            )
        except IntegrityError:
            raise Conflict(detail="Relation already exists")
        if self.graph_sync:
            await self.graph_sync.sync_relation(
                source_entity_id, data.target_entity_id, data.relation_id
            )
        return relation

    async def list_for_entity(
        self, entity_id: uuid.UUID
    ) -> list[EntityRelationModel]:
        """List all relations for an entity (both as source and target).

        Verifies the entity exists before querying relations.
        """
        entity = await self.entity_repo.get_by_id(entity_id)
        if entity is None:
            raise NotFound(detail=f"Entity '{entity_id}' not found")

        as_source = await self.entity_repo.get_relations_as_source(entity_id)
        as_target = await self.entity_repo.get_relations_as_target(entity_id)
        return as_source + as_target

    async def delete(
        self, entity_id: uuid.UUID, relation_id: uuid.UUID
    ) -> None:
        """Delete a specific relation, verifying it belongs to the given entity.

        Ensures the entity exists and the relation involves that entity
        (as source or target) before deleting.
        """
        # Verify entity exists
        entity = await self.entity_repo.get_by_id(entity_id)
        if entity is None:
            raise NotFound(detail=f"Entity '{entity_id}' not found")

        # Fetch the relation by ID
        stmt = select(EntityRelationModel).where(
            EntityRelationModel.id == relation_id
        )
        result = await self.entity_repo.session.execute(stmt)
        relation = result.scalar_one_or_none()

        if relation is None:
            raise NotFound(detail=f"Relation '{relation_id}' not found")

        # Verify the relation involves the given entity
        if (
            relation.source_entity_id != entity_id
            and relation.target_entity_id != entity_id
        ):
            raise NotFound(
                detail=f"Relation '{relation_id}' does not belong to entity '{entity_id}'"
            )

        # Capture relation data before deletion for Neo4j sync
        source_id = relation.source_entity_id
        target_id = relation.target_entity_id
        rel_type = relation.relation_id
        await self.entity_repo.delete_relation(relation_id)
        if self.graph_sync:
            await self.graph_sync.delete_relation(source_id, target_id, rel_type)


async def get_relation_service(
    session: AsyncSession = Depends(get_session),
) -> RelationService:
    """FastAPI dependency that provides a RelationService instance."""
    from context_lake.graph.client import Neo4jClient

    graph_sync = GraphSyncService() if Neo4jClient.is_connected() else None
    return RelationService(EntityRepository(session), graph_sync)
