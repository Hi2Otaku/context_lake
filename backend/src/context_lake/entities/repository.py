"""Data access layer for Entity CRUD operations."""

from __future__ import annotations

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.entities.models import EntityModel
from context_lake.pagination import decode_cursor, encode_cursor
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

    async def get_by_identifier(
        self, blueprint_id: str, identifier: str
    ) -> EntityModel | None:
        """Fetch a single Entity by blueprint_id + identifier unique constraint."""
        stmt = select(EntityModel).where(
            EntityModel.blueprint_id == blueprint_id,
            EntityModel.identifier == identifier,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        blueprint_id: str,
        identifier: str,
        title: str,
        owner: list[str],
        properties: dict,
    ) -> EntityModel:
        """Insert a new Entity and return it."""
        entity = EntityModel(
            blueprint_id=blueprint_id,
            identifier=identifier,
            title=title,
            owner=owner,
            properties=properties,
        )
        self.session.add(entity)
        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def list(
        self,
        blueprint_id: str,
        cursor: str | None = None,
        limit: int = 25,
    ) -> tuple[list[EntityModel], str | None]:
        """List entities for a blueprint with keyset pagination on (created_at, identifier)."""
        stmt = (
            select(EntityModel)
            .where(EntityModel.blueprint_id == blueprint_id)
            .order_by(EntityModel.created_at, EntityModel.identifier)
        )

        if cursor:
            cursor_created_at, cursor_id = decode_cursor(cursor)
            stmt = stmt.where(
                (EntityModel.created_at > cursor_created_at)
                | (
                    (EntityModel.created_at == cursor_created_at)
                    & (EntityModel.identifier > cursor_id)
                )
            )

        stmt = stmt.limit(limit + 1)  # fetch one extra to detect next page
        result = await self.session.execute(stmt)
        items = list(result.scalars().all())

        next_cursor = None
        if len(items) > limit:
            items = items[:limit]
            last = items[-1]
            next_cursor = encode_cursor(last.created_at, last.identifier)

        return items, next_cursor

    async def update(self, entity_id: uuid.UUID, **kwargs) -> EntityModel:
        """Update provided fields on an entity, flush and refresh."""
        entity = await self.get_by_id(entity_id)
        if entity is None:
            raise ValueError(f"Entity '{entity_id}' not found")

        for field, value in kwargs.items():
            setattr(entity, field, value)

        await self.session.flush()
        await self.session.refresh(entity)
        return entity

    async def upsert(
        self,
        blueprint_id: str,
        identifier: str,
        title: str,
        owner: list[str],
        properties: dict,
    ) -> tuple[EntityModel, bool]:
        """Create or update an entity by blueprint_id + identifier.

        Returns (entity, created_bool).
        """
        existing = await self.get_by_identifier(blueprint_id, identifier)
        if existing:
            existing.title = title
            existing.owner = owner
            existing.properties = properties
            await self.session.flush()
            await self.session.refresh(existing)
            return existing, False
        else:
            entity = await self.create(blueprint_id, identifier, title, owner, properties)
            return entity, True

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

    async def count_by_blueprint(self, blueprint_id: str) -> int:
        """Return the number of entities for a given blueprint."""
        stmt = select(func.count()).select_from(EntityModel).where(
            EntityModel.blueprint_id == blueprint_id
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def list_all_properties(self, blueprint_id: str) -> list[dict]:
        """Return all entities for a blueprint as property dicts.

        Uses internal pagination (batches of 500) to avoid loading the
        entire table into memory at once.

        Returns:
            List of dicts with keys: id, identifier, properties.
        """
        batch_size = 500
        offset = 0
        all_entities: list[dict] = []

        while True:
            stmt = (
                select(EntityModel)
                .where(EntityModel.blueprint_id == blueprint_id)
                .order_by(EntityModel.created_at, EntityModel.identifier)
                .offset(offset)
                .limit(batch_size)
            )
            result = await self.session.execute(stmt)
            batch = list(result.scalars().all())

            for entity in batch:
                all_entities.append({
                    "id": entity.id,
                    "identifier": entity.identifier,
                    "properties": entity.properties or {},
                })

            if len(batch) < batch_size:
                break
            offset += batch_size

        return all_entities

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
