"""Pydantic request/response schemas for integration CRUD operations."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# --- IntegrationConfig schemas ---


class IntegrationConfigCreate(BaseModel):
    """Request schema for creating a new integration configuration."""

    identifier: str = Field(
        pattern=r"^[a-z][a-z0-9-]*$", min_length=1, max_length=255
    )
    title: str = Field(min_length=1, max_length=500)
    connector_type: str = Field(min_length=1, max_length=100)
    target_blueprint_id: str | None = None
    credentials: dict[str, Any] | None = None  # Plain dict, encrypted before storage
    schedule: str | None = None
    enabled: bool = True
    priority: int = 100


class IntegrationConfigUpdate(BaseModel):
    """Request schema for updating an integration configuration. Partial updates."""

    title: str | None = Field(None, min_length=1, max_length=500)
    credentials: dict[str, Any] | None = None
    schedule: str | None = None
    enabled: bool | None = None


class IntegrationConfigResponse(BaseModel):
    """Response schema for integration configuration. Excludes credentials."""

    id: uuid.UUID
    identifier: str
    title: str
    connector_type: str
    target_blueprint_id: str | None
    schedule: str | None
    enabled: bool
    priority: int = 100
    sync_state: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- MappingConfig schemas ---


class MappingConfigCreate(BaseModel):
    """Request schema for creating a mapping configuration."""

    connector_type: str = Field(min_length=1, max_length=100)
    source_kind: str = Field(min_length=1, max_length=100)
    jq_expression: str = Field(min_length=1)
    integration_id: uuid.UUID | None = None
    target_blueprint_id: str | None = None
    sample_input: dict[str, Any] | None = None


class MappingConfigUpdate(BaseModel):
    """Request schema for updating a mapping configuration."""

    jq_expression: str | None = Field(None, min_length=1)
    sample_input: dict[str, Any] | None = None
    sample_output: dict[str, Any] | None = None


class MappingConfigResponse(BaseModel):
    """Response schema for mapping configuration."""

    id: uuid.UUID
    integration_id: uuid.UUID | None
    connector_type: str
    source_kind: str
    jq_expression: str
    target_blueprint_id: str | None
    sample_input: dict[str, Any] | None
    sample_output: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- SyncRun schemas ---


class SyncRunResponse(BaseModel):
    """Response schema for sync run records."""

    id: uuid.UUID
    integration_id: uuid.UUID
    status: str
    sync_type: str
    started_at: datetime | None
    completed_at: datetime | None
    entities_processed: int
    entities_created: int
    entities_updated: int
    errors: dict[str, Any]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SyncTriggerResponse(BaseModel):
    """Response schema when triggering a new sync."""

    sync_run_id: uuid.UUID
    status: str = "pending"
