"""Pydantic schemas and dataclasses for provenance API responses."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


@dataclass
class ProvenanceContext:
    """Context for a property write operation, identifying the source."""

    source_type: str  # "manual" or "connector"
    connector_id: str
    connector_type: str
    sync_run_id: uuid.UUID | None = None
    priority: int = 100


@dataclass
class ProvenanceWriteResult:
    """Result of a property write attempt through provenance resolution."""

    accepted: bool
    resolution: str


class ProvenanceInfo(BaseModel):
    """Summary provenance info for a single property (current source)."""

    source_connector_id: str
    source_connector_type: str
    written_at: datetime
    has_conflicts: bool = False


class ProvenanceRecord(BaseModel):
    """Full provenance record for audit trail display."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    entity_id: uuid.UUID
    property_key: str
    source_connector_id: str
    source_connector_type: str
    source_priority: int = 100
    sync_run_id: uuid.UUID | None
    value_written: Any | None
    previous_value: Any | None
    is_current: bool
    conflict_resolution: str | None
    written_at: datetime


class PropertyAuditTrail(BaseModel):
    """Audit trail for a single property across all write events."""

    property_key: str
    records: list[ProvenanceRecord]
