"""Data access layer for integration configs, mapping configs, and sync runs."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from context_lake.integrations.models import IntegrationConfig, MappingConfig, SyncRun
from context_lake.pagination import decode_cursor, encode_cursor


class IntegrationRepository:
    """Async data access layer for integration-related CRUD operations.

    Follows the same patterns as EntityRepository: select/where, session.add,
    flush/refresh, keyset cursor pagination.
    """

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    # --- IntegrationConfig CRUD ---

    async def create_integration(self, **kwargs: Any) -> IntegrationConfig:
        """Create a new IntegrationConfig and return it."""
        integration = IntegrationConfig(**kwargs)
        self._session.add(integration)
        await self._session.flush()
        await self._session.refresh(integration)
        return integration

    async def get_integration_by_id(
        self, id: uuid.UUID
    ) -> IntegrationConfig | None:
        """Fetch an IntegrationConfig by primary key."""
        stmt = select(IntegrationConfig).where(IntegrationConfig.id == id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_integration_by_identifier(
        self, identifier: str
    ) -> IntegrationConfig | None:
        """Fetch an IntegrationConfig by unique identifier."""
        stmt = select(IntegrationConfig).where(
            IntegrationConfig.identifier == identifier
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_integrations(
        self, cursor: str | None = None, limit: int = 25
    ) -> tuple[list[IntegrationConfig], str | None]:
        """List integrations with keyset pagination on (created_at, identifier)."""
        stmt = select(IntegrationConfig).order_by(
            IntegrationConfig.created_at, IntegrationConfig.identifier
        )
        if cursor:
            cursor_created_at, cursor_id = decode_cursor(cursor)
            stmt = stmt.where(
                (IntegrationConfig.created_at > cursor_created_at)
                | (
                    (IntegrationConfig.created_at == cursor_created_at)
                    & (IntegrationConfig.identifier > cursor_id)
                )
            )
        stmt = stmt.limit(limit + 1)
        result = await self._session.execute(stmt)
        items = list(result.scalars().all())

        next_cursor = None
        if len(items) > limit:
            items = items[:limit]
            last = items[-1]
            next_cursor = encode_cursor(last.created_at, last.identifier)

        return items, next_cursor

    async def update_integration(
        self, id: uuid.UUID, **kwargs: Any
    ) -> IntegrationConfig:
        """Update provided fields on an IntegrationConfig."""
        integration = await self.get_integration_by_id(id)
        if integration is None:
            raise ValueError(f"IntegrationConfig '{id}' not found")
        for field, value in kwargs.items():
            setattr(integration, field, value)
        await self._session.flush()
        await self._session.refresh(integration)
        return integration

    async def delete_integration(self, id: uuid.UUID) -> None:
        """Delete an IntegrationConfig by primary key."""
        integration = await self.get_integration_by_id(id)
        if integration is None:
            raise ValueError(f"IntegrationConfig '{id}' not found")
        await self._session.delete(integration)
        await self._session.flush()

    # --- MappingConfig CRUD ---

    async def create_mapping(self, **kwargs: Any) -> MappingConfig:
        """Create a new MappingConfig and return it."""
        mapping = MappingConfig(**kwargs)
        self._session.add(mapping)
        await self._session.flush()
        await self._session.refresh(mapping)
        return mapping

    async def get_mapping_by_id(self, id: uuid.UUID) -> MappingConfig | None:
        """Fetch a MappingConfig by primary key."""
        stmt = select(MappingConfig).where(MappingConfig.id == id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_mappings_for_integration(
        self, integration_id: uuid.UUID
    ) -> list[MappingConfig]:
        """Get all mapping configs linked to a specific integration."""
        stmt = select(MappingConfig).where(
            MappingConfig.integration_id == integration_id
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_default_mappings(
        self, connector_type: str
    ) -> list[MappingConfig]:
        """Get default mappings (no integration_id) for a connector type."""
        stmt = select(MappingConfig).where(
            MappingConfig.connector_type == connector_type,
            MappingConfig.integration_id.is_(None),
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def update_mapping(self, id: uuid.UUID, **kwargs: Any) -> MappingConfig:
        """Update provided fields on a MappingConfig."""
        mapping = await self.get_mapping_by_id(id)
        if mapping is None:
            raise ValueError(f"MappingConfig '{id}' not found")
        for field, value in kwargs.items():
            setattr(mapping, field, value)
        await self._session.flush()
        await self._session.refresh(mapping)
        return mapping

    async def delete_mapping(self, id: uuid.UUID) -> None:
        """Delete a MappingConfig by primary key."""
        mapping = await self.get_mapping_by_id(id)
        if mapping is None:
            raise ValueError(f"MappingConfig '{id}' not found")
        await self._session.delete(mapping)
        await self._session.flush()

    # --- SyncRun CRUD ---

    async def create_sync_run(
        self, integration_id: uuid.UUID, sync_type: str
    ) -> SyncRun:
        """Create a new SyncRun with status 'pending'."""
        sync_run = SyncRun(
            integration_id=integration_id,
            sync_type=sync_type,
            status="pending",
        )
        self._session.add(sync_run)
        await self._session.flush()
        await self._session.refresh(sync_run)
        return sync_run

    async def get_sync_run(self, id: uuid.UUID) -> SyncRun | None:
        """Fetch a SyncRun by primary key."""
        stmt = select(SyncRun).where(SyncRun.id == id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_sync_runs(
        self,
        integration_id: uuid.UUID,
        cursor: str | None = None,
        limit: int = 25,
    ) -> tuple[list[SyncRun], str | None]:
        """List sync runs for an integration with keyset pagination."""
        stmt = (
            select(SyncRun)
            .where(SyncRun.integration_id == integration_id)
            .order_by(SyncRun.created_at.desc())
        )
        if cursor:
            cursor_created_at, cursor_id = decode_cursor(cursor)
            stmt = stmt.where(
                (SyncRun.created_at < cursor_created_at)
                | (
                    (SyncRun.created_at == cursor_created_at)
                    & (SyncRun.id < cursor_id)
                )
            )
        stmt = stmt.limit(limit + 1)
        result = await self._session.execute(stmt)
        items = list(result.scalars().all())

        next_cursor = None
        if len(items) > limit:
            items = items[:limit]
            last = items[-1]
            next_cursor = encode_cursor(last.created_at, str(last.id))

        return items, next_cursor

    async def update_sync_run(self, id: uuid.UUID, **kwargs: Any) -> SyncRun:
        """Update provided fields on a SyncRun."""
        sync_run = await self.get_sync_run(id)
        if sync_run is None:
            raise ValueError(f"SyncRun '{id}' not found")
        for field, value in kwargs.items():
            setattr(sync_run, field, value)
        await self._session.flush()
        await self._session.refresh(sync_run)
        return sync_run
