"""Pydantic schemas for cross-entity search requests."""

from typing import Any

from pydantic import BaseModel, Field, field_validator


class PropertyFilter(BaseModel):
    """A single filter condition on an entity's JSONB properties."""

    field: str
    operator: str = "eq"  # eq, neq, contains, gt, lt, in
    value: Any

    @field_validator("operator")
    @classmethod
    def validate_operator(cls, v: str) -> str:
        allowed = {"eq", "neq", "contains", "gt", "lt", "in"}
        if v not in allowed:
            raise ValueError(f"operator must be one of: {allowed}")
        return v


class SearchRequest(BaseModel):
    """Request body for POST /api/v1/entities/search."""

    query: str | None = None  # text search on title/identifier
    blueprint: str | None = None  # optional blueprint filter
    filters: list[PropertyFilter] = []
    cursor: str | None = None
    limit: int = Field(25, ge=1, le=100)
