import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.mutable import MutableDict, MutableList
from sqlalchemy.orm import Mapped, mapped_column

from context_lake.database import Base


def _utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class EntityModel(Base):
    """SQLAlchemy model for entities conforming to a Blueprint.

    Properties are stored as JSONB and validated at the application layer
    against the Blueprint's schema definition.
    """

    __tablename__ = "entities"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    blueprint_id: Mapped[str] = mapped_column(
        String(255), ForeignKey("blueprints.identifier"), nullable=False
    )
    identifier: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    owner: Mapped[list] = mapped_column(
        MutableList.as_mutable(JSONB), nullable=False, server_default="[]"
    )
    properties: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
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

    __table_args__ = (
        UniqueConstraint(
            "blueprint_id", "identifier", name="uq_entity_blueprint_identifier"
        ),
    )
