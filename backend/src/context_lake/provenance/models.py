"""SQLAlchemy model for per-property provenance tracking."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from context_lake.database import Base


def _utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class PropertyProvenance(Base):
    """Tracks which integration sourced each entity property value.

    Each record represents a single property write event, storing the source
    connector, value written, previous value, and conflict resolution outcome.
    Only one record per (entity_id, property_key) pair has is_current=True.
    """

    __tablename__ = "property_provenance"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_key: Mapped[str] = mapped_column(String(255), nullable=False)
    source_connector_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_connector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_priority: Mapped[int] = mapped_column(
        Integer, default=100, server_default="100"
    )
    sync_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    value_written: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    previous_value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_current: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1"
    )
    conflict_resolution: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    written_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )

    __table_args__ = (
        Index("ix_provenance_entity_current", "entity_id", "is_current"),
        Index("ix_provenance_entity_key", "entity_id", "property_key"),
    )
