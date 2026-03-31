"""Repository for PropertyProvenance CRUD operations."""

from __future__ import annotations

import uuid

from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.provenance.models import PropertyProvenance


class ProvenanceRepository:
    """Data access layer for property provenance records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_current_for_entity(
        self, entity_id: uuid.UUID
    ) -> list[PropertyProvenance]:
        """Return all current provenance records for an entity."""
        stmt = select(PropertyProvenance).where(
            PropertyProvenance.entity_id == entity_id,
            PropertyProvenance.is_current.is_(True),
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_current_for_property(
        self, entity_id: uuid.UUID, property_key: str
    ) -> PropertyProvenance | None:
        """Return the current provenance record for a specific property.

        Uses SELECT ... FOR UPDATE for row-level locking to prevent
        concurrent conflict resolution races.
        """
        stmt = (
            select(PropertyProvenance)
            .where(
                PropertyProvenance.entity_id == entity_id,
                PropertyProvenance.property_key == property_key,
                PropertyProvenance.is_current.is_(True),
            )
            .with_for_update()
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_history_for_property(
        self, entity_id: uuid.UUID, property_key: str, limit: int = 50
    ) -> list[PropertyProvenance]:
        """Return ordered audit trail for a property (newest first)."""
        stmt = (
            select(PropertyProvenance)
            .where(
                PropertyProvenance.entity_id == entity_id,
                PropertyProvenance.property_key == property_key,
            )
            .order_by(PropertyProvenance.written_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def mark_not_current(
        self, entity_id: uuid.UUID, property_key: str
    ) -> None:
        """Set is_current=False for all current records of a property."""
        stmt = (
            update(PropertyProvenance)
            .where(
                PropertyProvenance.entity_id == entity_id,
                PropertyProvenance.property_key == property_key,
                PropertyProvenance.is_current.is_(True),
            )
            .values(is_current=False)
        )
        await self.session.execute(stmt)

    async def bulk_insert(self, records: list[PropertyProvenance]) -> None:
        """Insert multiple provenance records efficiently."""
        self.session.add_all(records)
        await self.session.flush()

    async def count_conflicts(self, entity_id: uuid.UUID) -> int:
        """Count provenance records that lost conflict resolution."""
        stmt = select(func.count(PropertyProvenance.id)).where(
            PropertyProvenance.entity_id == entity_id,
            PropertyProvenance.conflict_resolution.in_(
                [
                    "conflict_lost",
                    "priority_loss",
                    "timestamp_loss",
                    "existing_manual_priority",
                ]
            ),
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()
