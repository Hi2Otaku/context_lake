"""ProvenanceService: conflict resolution and provenance tracking for entity properties."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.provenance.models import PropertyProvenance
from context_lake.provenance.repository import ProvenanceRepository
from context_lake.provenance.schemas import (
    ProvenanceContext,
    ProvenanceInfo,
    ProvenanceRecord,
    ProvenanceWriteResult,
)


class ProvenanceService:
    """Manages per-property provenance tracking with priority-based conflict resolution.

    Conflict resolution priority (D-05):
    1. Manual source always wins over connector
    2. Lower priority number wins (higher priority)
    3. Newer timestamp wins as tiebreaker
    """

    def __init__(self, session: AsyncSession) -> None:
        self.repo = ProvenanceRepository(session)
        self.session = session

    async def record_property_write(
        self,
        entity_id: uuid.UUID,
        property_key: str,
        new_value: Any,
        old_value: Any,
        context: ProvenanceContext,
    ) -> ProvenanceWriteResult:
        """Record a property write and resolve conflicts with existing provenance.

        Returns ProvenanceWriteResult indicating whether the write was accepted
        and the resolution reason.
        """
        existing = await self.repo.get_current_for_property(entity_id, property_key)

        if existing is None:
            # First write for this property -- always accepted
            record = PropertyProvenance(
                entity_id=entity_id,
                property_key=property_key,
                source_connector_id=context.connector_id,
                source_connector_type=context.connector_type,
                source_priority=context.priority,
                sync_run_id=context.sync_run_id,
                value_written=new_value,
                previous_value=old_value,
                is_current=True,
                conflict_resolution="first_write",
                written_at=datetime.now(timezone.utc),
            )
            self.session.add(record)
            await self.session.flush()
            return ProvenanceWriteResult(accepted=True, resolution="first_write")

        # Same source -- update in place (no conflict)
        if (
            existing.source_connector_id == context.connector_id
            and existing.source_connector_type == context.connector_type
        ):
            await self.repo.mark_not_current(entity_id, property_key)
            record = PropertyProvenance(
                entity_id=entity_id,
                property_key=property_key,
                source_connector_id=context.connector_id,
                source_connector_type=context.connector_type,
                source_priority=context.priority,
                sync_run_id=context.sync_run_id,
                value_written=new_value,
                previous_value=old_value,
                is_current=True,
                conflict_resolution="same_source_update",
                written_at=datetime.now(timezone.utc),
            )
            self.session.add(record)
            await self.session.flush()
            return ProvenanceWriteResult(
                accepted=True, resolution="same_source_update"
            )

        # Different source -- resolve conflict
        new_wins, winner_reason, loser_reason = self._resolve_conflict(
            existing, context
        )

        if new_wins:
            # New source wins: mark old as not current with loss reason
            existing.is_current = False
            existing.conflict_resolution = loser_reason
            await self.session.flush()

            record = PropertyProvenance(
                entity_id=entity_id,
                property_key=property_key,
                source_connector_id=context.connector_id,
                source_connector_type=context.connector_type,
                source_priority=context.priority,
                sync_run_id=context.sync_run_id,
                value_written=new_value,
                previous_value=old_value,
                is_current=True,
                conflict_resolution=winner_reason,
                written_at=datetime.now(timezone.utc),
            )
            self.session.add(record)
            await self.session.flush()
            return ProvenanceWriteResult(accepted=True, resolution=winner_reason)
        else:
            # Existing source wins: store new as audit trail entry
            record = PropertyProvenance(
                entity_id=entity_id,
                property_key=property_key,
                source_connector_id=context.connector_id,
                source_connector_type=context.connector_type,
                source_priority=context.priority,
                sync_run_id=context.sync_run_id,
                value_written=new_value,
                previous_value=old_value,
                is_current=False,
                conflict_resolution=loser_reason,
                written_at=datetime.now(timezone.utc),
            )
            self.session.add(record)
            await self.session.flush()
            return ProvenanceWriteResult(accepted=False, resolution=loser_reason)

    def _resolve_conflict(
        self, existing: PropertyProvenance, new_context: ProvenanceContext
    ) -> tuple[bool, str, str]:
        """Determine conflict winner between existing record and new write.

        Returns (new_wins, winner_reason, loser_reason).

        Priority rules (D-05):
        1. Manual source always wins
        2. If existing is manual, new connector loses
        3. Lower priority number wins (higher priority)
        4. Same priority: newer timestamp wins
        """
        # Manual source always wins
        if new_context.source_type == "manual":
            return (True, "manual_override", "conflict_lost")

        # Existing is manual -- new connector loses
        if existing.source_connector_type == "manual":
            return (False, "existing_manual_priority", "existing_manual_priority")

        # Priority comparison (lower number = higher priority)
        # source_priority is stored on the provenance record at write time
        existing_priority = existing.source_priority

        if new_context.priority < existing_priority:
            return (True, "priority_win", "priority_loss")
        if new_context.priority > existing_priority:
            return (False, "priority_win", "priority_loss")

        # Same priority: timestamp tiebreaker (newer write wins)
        # The new write is happening now, so it is always newer than the existing
        # record's written_at timestamp. This avoids timezone-aware/naive comparison
        # issues across database backends.
        if existing.written_at is None:
            return (True, "timestamp_win", "timestamp_loss")

        now = datetime.now(timezone.utc)
        # Normalize: if existing.written_at is naive, assume UTC
        existing_ts = existing.written_at
        if existing_ts.tzinfo is None:
            existing_ts = existing_ts.replace(tzinfo=timezone.utc)

        if now >= existing_ts:
            return (True, "timestamp_win", "timestamp_loss")
        return (False, "timestamp_win", "timestamp_loss")

    async def get_provenance_for_entity(
        self, entity_id: uuid.UUID
    ) -> dict[str, ProvenanceInfo]:
        """Return a map of property_key -> ProvenanceInfo for current sources."""
        records = await self.repo.get_current_for_entity(entity_id)
        result: dict[str, ProvenanceInfo] = {}
        for rec in records:
            has_conflicts = bool(
                rec.conflict_resolution
                and (
                    "win" in rec.conflict_resolution
                    or "override" in rec.conflict_resolution
                )
            )
            result[rec.property_key] = ProvenanceInfo(
                source_connector_id=rec.source_connector_id,
                source_connector_type=rec.source_connector_type,
                written_at=rec.written_at,
                has_conflicts=has_conflicts,
            )
        return result

    async def get_audit_trail(
        self, entity_id: uuid.UUID, property_key: str
    ) -> list[ProvenanceRecord]:
        """Return ordered audit trail for a property."""
        records = await self.repo.get_history_for_property(entity_id, property_key)
        return [ProvenanceRecord.model_validate(r) for r in records]

    async def count_conflicts(self, entity_id: uuid.UUID) -> int:
        """Count provenance records that lost conflict resolution."""
        return await self.repo.count_conflicts(entity_id)
