from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.blueprints.models import BlueprintModel
from context_lake.blueprints.schemas import BlueprintCreate, BlueprintUpdate
from context_lake.pagination import decode_cursor, encode_cursor


class BlueprintRepository:
    """Async data access layer for Blueprint CRUD operations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, data: BlueprintCreate) -> BlueprintModel:
        """Insert a new Blueprint into the database."""
        blueprint = BlueprintModel(
            identifier=data.identifier,
            title=data.title,
            icon=data.icon,
            description=data.description,
            schema_=data.schema_.model_dump() if data.schema_ else {},
            relations={
                name: rel.model_dump() for name, rel in data.relations.items()
            },
        )
        self.session.add(blueprint)
        await self.session.flush()
        await self.session.refresh(blueprint)
        return blueprint

    async def get_by_identifier(self, identifier: str) -> BlueprintModel | None:
        """Fetch a single Blueprint by its identifier."""
        stmt = select(BlueprintModel).where(BlueprintModel.identifier == identifier)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list(
        self, cursor: str | None = None, limit: int = 25
    ) -> tuple[list[BlueprintModel], str | None]:
        """List Blueprints with keyset pagination on (created_at, identifier)."""
        stmt = select(BlueprintModel).order_by(
            BlueprintModel.created_at, BlueprintModel.identifier
        )

        if cursor:
            cursor_created_at, cursor_id = decode_cursor(cursor)
            stmt = stmt.where(
                (BlueprintModel.created_at > cursor_created_at)
                | (
                    (BlueprintModel.created_at == cursor_created_at)
                    & (BlueprintModel.identifier > cursor_id)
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

    async def update(self, identifier: str, data: BlueprintUpdate) -> BlueprintModel | None:
        """Update a Blueprint. Identifier is immutable (D-04)."""
        blueprint = await self.get_by_identifier(identifier)
        if not blueprint:
            return None

        update_data = data.model_dump(exclude_unset=True, by_alias=False)
        for field, value in update_data.items():
            if field == "schema_" and value is not None:
                # SchemaDefinition was already dumped by model_dump
                setattr(blueprint, "schema_", value)
            elif field == "relations" and value is not None:
                # Relations can be raw dicts (from reverse relation updates)
                # or RelationDefinition model_dump results
                processed = {}
                for name, rel in value.items():
                    if hasattr(rel, "model_dump"):
                        processed[name] = rel.model_dump()
                    else:
                        processed[name] = rel
                blueprint.relations = processed
            elif value is not None:
                setattr(blueprint, field, value)

        await self.session.flush()
        await self.session.refresh(blueprint)
        return blueprint

    async def delete(self, identifier: str) -> bool:
        """Delete a Blueprint by identifier. Returns True if deleted."""
        blueprint = await self.get_by_identifier(identifier)
        if not blueprint:
            return False
        await self.session.delete(blueprint)
        await self.session.flush()
        return True

    async def update_relations_raw(self, identifier: str, relations: dict) -> BlueprintModel | None:
        """Update a Blueprint's relations column with a raw dict.

        Used internally for reverse relation management where extra metadata
        fields (_reverse_of, _source_blueprint) must be preserved.
        """
        blueprint = await self.get_by_identifier(identifier)
        if not blueprint:
            return None
        blueprint.relations = relations
        await self.session.flush()
        await self.session.refresh(blueprint)
        return blueprint

    async def upsert(self, data: BlueprintCreate) -> tuple[BlueprintModel, bool]:
        """Create or update a Blueprint (D-11). Returns (model, created)."""
        existing = await self.get_by_identifier(data.identifier)
        if existing:
            update_data = BlueprintUpdate(
                title=data.title,
                icon=data.icon,
                description=data.description,
                schema_=data.schema_,
                relations=data.relations,
            )
            updated = await self.update(data.identifier, update_data)
            return updated, False
        else:
            created = await self.create(data)
            return created, True
