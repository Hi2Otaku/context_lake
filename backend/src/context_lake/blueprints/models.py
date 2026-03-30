from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Mapped, mapped_column

from context_lake.database import Base


def _utcnow() -> datetime:
    """Return current UTC time as a timezone-aware datetime."""
    return datetime.now(timezone.utc)


class BlueprintModel(Base):
    """SQLAlchemy model for Blueprint definitions.

    Stores the type system: property schemas, relation metadata,
    mirror properties, and calculation properties as JSONB columns.
    """

    __tablename__ = "blueprints"

    identifier: Mapped[str] = mapped_column(String(255), primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    schema_: Mapped[dict] = mapped_column(
        "schema", MutableDict.as_mutable(JSONB), nullable=False
    )
    relations: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    mirror_properties: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    calculation_properties: Mapped[dict] = mapped_column(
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
