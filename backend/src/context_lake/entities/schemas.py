"""Pydantic schemas for Entity CRUD operations."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class EntityCreate(BaseModel):
    """Request schema for creating a new Entity."""

    identifier: str = Field(
        pattern=r"^[a-z][a-z0-9-]*$", min_length=1, max_length=500
    )
    title: str = Field(min_length=1, max_length=500)
    owner: list[str] = Field(..., min_length=1)  # Required, at least one owner (DMOD-08)
    properties: dict[str, Any] = {}


class EntityUpdate(BaseModel):
    """Request schema for updating an Entity. Partial updates supported."""

    title: str | None = Field(None, min_length=1, max_length=500)
    owner: list[str] | None = None
    properties: dict[str, Any] | None = None

    @field_validator("owner")
    @classmethod
    def validate_owner_not_empty(cls, v: list[str] | None) -> list[str] | None:
        """If owner is provided, it must have at least one element."""
        if v is not None and len(v) == 0:
            raise ValueError("owner must have at least one element")
        return v


class EntityResponse(BaseModel):
    """Response schema for Entity data."""

    id: uuid.UUID
    blueprint_id: str
    identifier: str
    title: str
    owner: list[str]
    properties: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    conflicts_count: int = 0

    model_config = ConfigDict(from_attributes=True)
