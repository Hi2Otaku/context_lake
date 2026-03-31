"""SQLAlchemy models for integration framework: configs, mappings, sync runs."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Mapped, mapped_column

from context_lake.database import Base


def _utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class IntegrationConfig(Base):
    """Configuration for a single integration (e.g., a GitLab connector instance).

    Stores connector type, target blueprint, encrypted credentials,
    schedule, and sync state.
    """

    __tablename__ = "integration_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    identifier: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    connector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_blueprint_id: Mapped[str | None] = mapped_column(
        String(255), ForeignKey("blueprints.identifier"), nullable=True
    )
    credentials_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    schedule: Mapped[str | None] = mapped_column(String(255), nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="1")
    priority: Mapped[int] = mapped_column(
        Integer, default=100, server_default="100"
    )
    sync_state: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, default=dict, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        server_default=func.now(),
        onupdate=_utcnow,
    )


class MappingConfig(Base):
    """JQ mapping configuration for transforming source data to entities.

    Can be linked to an integration or used standalone per connector_type + source_kind.
    """

    __tablename__ = "mapping_configs"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    integration_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("integration_configs.id"), nullable=True
    )
    connector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_kind: Mapped[str] = mapped_column(String(100), nullable=False)
    jq_expression: Mapped[str] = mapped_column(Text, nullable=False)
    target_blueprint_id: Mapped[str | None] = mapped_column(
        String(255), ForeignKey("blueprints.identifier"), nullable=True
    )
    sample_input: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    sample_output: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        server_default=func.now(),
        onupdate=_utcnow,
    )


class SyncRun(Base):
    """Record of a single sync execution against an integration.

    Tracks status, timing, entity counts, and any errors encountered.
    """

    __tablename__ = "sync_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    integration_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("integration_configs.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending", server_default="pending"
    )
    sync_type: Mapped[str] = mapped_column(String(50), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    entities_processed: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    entities_created: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    entities_updated: Mapped[int] = mapped_column(
        Integer, default=0, server_default="0"
    )
    errors: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )
