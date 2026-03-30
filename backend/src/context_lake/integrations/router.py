"""REST API endpoints for integration management, sync triggers, and mapping CRUD."""

from __future__ import annotations

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from context_lake.integrations.schemas import (
    IntegrationConfigCreate,
    IntegrationConfigResponse,
    IntegrationConfigUpdate,
    MappingConfigCreate,
    MappingConfigResponse,
    SyncRunResponse,
    SyncTriggerResponse,
)
from context_lake.integrations.service import IntegrationService, get_integration_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])


# --- Integration CRUD ---


@router.post("", response_model=IntegrationConfigResponse, status_code=201)
async def create_integration(
    data: IntegrationConfigCreate,
    service: IntegrationService = Depends(get_integration_service),
):
    """Create a new integration configuration."""
    return await service.create_integration(data)


@router.get("", response_model=dict)
async def list_integrations(
    cursor: str | None = Query(None),
    limit: int = Query(25, ge=1, le=100),
    service: IntegrationService = Depends(get_integration_service),
):
    """List integration configurations with cursor pagination."""
    items, next_cursor = await service.list_integrations(cursor, limit)
    return {
        "data": [IntegrationConfigResponse.model_validate(i) for i in items],
        "cursor": next_cursor,
    }


@router.get("/{identifier}", response_model=IntegrationConfigResponse)
async def get_integration(
    identifier: str,
    service: IntegrationService = Depends(get_integration_service),
):
    """Get a single integration by identifier."""
    return await service.get_integration(identifier)


@router.patch("/{identifier}", response_model=IntegrationConfigResponse)
async def update_integration(
    identifier: str,
    data: IntegrationConfigUpdate,
    service: IntegrationService = Depends(get_integration_service),
):
    """Update an integration configuration."""
    return await service.update_integration(identifier, data)


@router.delete("/{identifier}", status_code=204)
async def delete_integration(
    identifier: str,
    service: IntegrationService = Depends(get_integration_service),
):
    """Delete an integration configuration."""
    await service.delete_integration(identifier)


# --- Sync Triggers ---


@router.post(
    "/{identifier}/sync",
    response_model=SyncTriggerResponse,
    status_code=202,
)
async def trigger_full_sync(
    identifier: str,
    service: IntegrationService = Depends(get_integration_service),
):
    """Trigger a full sync for the given integration.

    Creates a pending sync run and dispatches a Celery task.
    Falls back to inline execution if Celery/Redis is unavailable.
    """
    integration = await service.get_integration(identifier)
    sync_run = await service.trigger_full_sync(integration.id)

    # Dispatch to Celery, with inline fallback for no-Redis environments
    try:
        from context_lake.integrations.tasks import run_full_sync

        run_full_sync.delay(str(sync_run.id))
    except Exception:
        logger.warning(
            "Celery unavailable, executing sync inline for run %s", sync_run.id
        )
        await service.execute_sync(sync_run.id)

    return SyncTriggerResponse(sync_run_id=sync_run.id, status="pending")


@router.post(
    "/{identifier}/sync/incremental",
    response_model=SyncTriggerResponse,
    status_code=202,
)
async def trigger_incremental_sync(
    identifier: str,
    service: IntegrationService = Depends(get_integration_service),
):
    """Trigger an incremental sync for the given integration.

    Creates a pending sync run and dispatches a Celery task.
    Falls back to inline execution if Celery/Redis is unavailable.
    """
    integration = await service.get_integration(identifier)
    sync_run = await service.trigger_incremental_sync(integration.id)

    # Dispatch to Celery, with inline fallback for no-Redis environments
    try:
        from context_lake.integrations.tasks import run_incremental_sync

        run_incremental_sync.delay(str(sync_run.id))
    except Exception:
        logger.warning(
            "Celery unavailable, executing sync inline for run %s", sync_run.id
        )
        await service.execute_sync(sync_run.id)

    return SyncTriggerResponse(sync_run_id=sync_run.id, status="pending")


# --- Sync Run Status ---


@router.get("/{identifier}/sync-runs", response_model=dict)
async def list_sync_runs(
    identifier: str,
    cursor: str | None = Query(None),
    limit: int = Query(25, ge=1, le=100),
    service: IntegrationService = Depends(get_integration_service),
):
    """List sync runs for an integration with cursor pagination."""
    integration = await service.get_integration(identifier)
    items, next_cursor = await service.repo.list_sync_runs(
        integration.id, cursor, limit
    )
    return {
        "data": [SyncRunResponse.model_validate(i) for i in items],
        "cursor": next_cursor,
    }


@router.get(
    "/{identifier}/sync-runs/{run_id}", response_model=SyncRunResponse
)
async def get_sync_run(
    identifier: str,
    run_id: UUID,
    service: IntegrationService = Depends(get_integration_service),
):
    """Get a single sync run by ID."""
    # Verify integration exists
    await service.get_integration(identifier)
    sync_run = await service.repo.get_sync_run(run_id)
    if sync_run is None:
        from context_lake.exceptions import NotFound

        raise NotFound(detail=f"SyncRun '{run_id}' not found")
    return sync_run


# --- Mapping CRUD ---


@router.post("/mappings", response_model=MappingConfigResponse, status_code=201)
async def create_mapping(
    data: MappingConfigCreate,
    service: IntegrationService = Depends(get_integration_service),
):
    """Create a mapping configuration.

    If sample_input is provided, validates the JQ expression against it.
    """
    # Validate JQ expression if sample_input provided
    if data.sample_input is not None:
        service.mapping_engine.transform(data.jq_expression, data.sample_input)

    return await service.repo.create_mapping(
        integration_id=data.integration_id,
        connector_type=data.connector_type,
        source_kind=data.source_kind,
        jq_expression=data.jq_expression,
        sample_input=data.sample_input,
    )


@router.get(
    "/{identifier}/mappings", response_model=list[MappingConfigResponse]
)
async def list_mappings(
    identifier: str,
    service: IntegrationService = Depends(get_integration_service),
):
    """List mappings for an integration."""
    integration = await service.get_integration(identifier)
    return await service.repo.get_mappings_for_integration(integration.id)


@router.delete("/mappings/{mapping_id}", status_code=204)
async def delete_mapping(
    mapping_id: UUID,
    service: IntegrationService = Depends(get_integration_service),
):
    """Delete a mapping configuration."""
    await service.repo.delete_mapping(mapping_id)
