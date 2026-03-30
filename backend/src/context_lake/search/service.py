"""Search service for cross-entity queries with JSONB property filtering."""

from fastapi import Depends
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.database import get_session
from context_lake.entities.models import EntityModel
from context_lake.pagination import decode_cursor, encode_cursor
from context_lake.search.schemas import SearchRequest


class SearchService:
    """Service that searches entities across blueprints with filters and text search."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def search(
        self, request: SearchRequest
    ) -> tuple[list[EntityModel], str | None]:
        """Execute a search query with optional blueprint, text, and property filters.

        Returns (entities, next_cursor) tuple with cursor-based pagination.
        """
        stmt = select(EntityModel)

        # Blueprint filter
        if request.blueprint:
            stmt = stmt.where(EntityModel.blueprint_id == request.blueprint)

        # Text search on title/identifier (ILIKE for v1)
        if request.query:
            pattern = f"%{request.query}%"
            stmt = stmt.where(
                or_(
                    EntityModel.title.ilike(pattern),
                    EntityModel.identifier.ilike(pattern),
                )
            )

        # Property filters using JSONB operators
        for f in request.filters:
            if f.operator == "eq":
                stmt = stmt.where(
                    EntityModel.properties[f.field].astext == str(f.value)
                )
            elif f.operator == "neq":
                stmt = stmt.where(
                    EntityModel.properties[f.field].astext != str(f.value)
                )
            elif f.operator == "contains":
                stmt = stmt.where(
                    EntityModel.properties[f.field].astext.ilike(f"%{f.value}%")
                )
            elif f.operator == "gt":
                stmt = stmt.where(
                    EntityModel.properties[f.field].astext > str(f.value)
                )
            elif f.operator == "lt":
                stmt = stmt.where(
                    EntityModel.properties[f.field].astext < str(f.value)
                )
            elif f.operator == "in":
                if isinstance(f.value, list):
                    stmt = stmt.where(
                        EntityModel.properties[f.field].astext.in_(
                            [str(v) for v in f.value]
                        )
                    )

        # Cursor-based pagination (keyset on created_at desc, identifier asc)
        if request.cursor:
            created_at, identifier = decode_cursor(request.cursor)
            stmt = stmt.where(
                or_(
                    EntityModel.created_at < created_at,
                    and_(
                        EntityModel.created_at == created_at,
                        EntityModel.identifier > identifier,
                    ),
                )
            )

        stmt = stmt.order_by(EntityModel.created_at.desc(), EntityModel.identifier)
        stmt = stmt.limit(request.limit + 1)

        result = await self.session.execute(stmt)
        entities = list(result.scalars().all())

        next_cursor = None
        if len(entities) > request.limit:
            entities = entities[: request.limit]
            last = entities[-1]
            next_cursor = encode_cursor(last.created_at, last.identifier)

        return entities, next_cursor


async def get_search_service(
    session: AsyncSession = Depends(get_session),
) -> SearchService:
    """FastAPI dependency that provides a SearchService instance."""
    return SearchService(session)
