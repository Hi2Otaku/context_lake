"""Pydantic schemas for entity-to-entity relation operations."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class RelationCreate(BaseModel):
    """Request schema for creating a new entity relation."""

    target_entity_id: uuid.UUID
    relation_id: str = Field(min_length=1, max_length=255)


class RelationResponse(BaseModel):
    """Response schema for entity relation data."""

    id: uuid.UUID
    source_entity_id: uuid.UUID
    target_entity_id: uuid.UUID
    relation_id: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
