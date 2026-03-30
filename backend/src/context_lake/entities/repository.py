"""Data access layer for Entity CRUD operations."""

import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.entities.models import EntityModel
from context_lake.relations.models import EntityRelationModel


class EntityRepository:
    """Async data access layer for Entity and EntityRelation operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, entity_id: uuid.UUID) -> EntityModel | None:
        """Fetch a single Entity by its primary key."""
        stmt = select(EntityModel).where(EntityModel.id == entity_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        blueprint_id: str,
        identifier: str,
        title: str,
        team: str | None,
        properties: dict,
    ) -> EntityModel:
        """Insert a new Entity and return it."""
        entity = EntityModel(
            blueprint_id=blueprint_id,
            identifier=identifier,
            title=title,
            team=team,
            properties=properties,
        )
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def delete(self, entity_id: uuid.UUID) -> None:
        """Delete an entity row by primary key."""
        stmt = delete(EntityModel).where(EntityModel.id == entity_id)
        await self.session.execute(stmt)
        await self.session.flush()

    async def get_relations_as_source(
        self, entity_id: uuid.UUID
    ) -> list[EntityRelationModel]:
        """Get all junction rows where this entity is the source."""
        stmt = select(EntityRelationModel).where(
            EntityRelationModel.source_entity_id == entity_id
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_relations_as_target(
        self, entity_id: uuid.UUID
    ) -> list[EntityRelationModel]:
        """Get all junction rows where this entity is the target."""
        stmt = select(EntityRelationModel).where(
            EntityRelationModel.target_entity_id == entity_id
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def delete_relation(self, relation_id: uuid.UUID) -> None:
        """Delete a single junction row by its primary key."""
        stmt = delete(EntityRelationModel).where(
            EntityRelationModel.id == relation_id
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def create_relation(
        self,
        source_id: uuid.UUID,
        target_id: uuid.UUID,
        relation_name: str,
    ) -> EntityRelationModel:
        """Create a junction row linking two entities."""
        relation = EntityRelationModel(
            source_entity_id=source_id,
            target_entity_id=target_id,
            relation_id=relation_name,
        )
        self.session.add(relation)
        await self.session.flush()
        await self.session.refresh(relation)
        return relation
