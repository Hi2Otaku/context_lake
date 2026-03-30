"""Celery tasks for integration sync operations.

Wraps async sync execution for use in Celery workers.
"""

from __future__ import annotations

import asyncio
import logging
from uuid import UUID

from context_lake.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=3)
def run_full_sync(self, sync_run_id: str) -> None:
    """Celery task wrapper for full sync execution."""
    logger.info("Starting full sync for run %s", sync_run_id)
    asyncio.run(_execute_sync(sync_run_id))


@celery_app.task(bind=True, max_retries=3)
def run_incremental_sync(self, sync_run_id: str) -> None:
    """Celery task wrapper for incremental sync execution."""
    logger.info("Starting incremental sync for run %s", sync_run_id)
    asyncio.run(_execute_sync(sync_run_id))


async def _execute_sync(sync_run_id: str) -> None:
    """Async helper: creates async session and runs sync."""
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

    from context_lake.blueprints.repository import BlueprintRepository
    from context_lake.config import settings
    from context_lake.entities.repository import EntityRepository
    from context_lake.entities.service import EntityService
    from context_lake.integrations.encryption import CredentialEncryptor
    from context_lake.integrations.repository import IntegrationRepository
    from context_lake.integrations.service import IntegrationService

    engine = create_async_engine(settings.database_url)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        async with session.begin():
            service = IntegrationService(
                repo=IntegrationRepository(session),
                entity_service=EntityService(
                    EntityRepository(session), BlueprintRepository(session)
                ),
                blueprint_repo=BlueprintRepository(session),
                encryptor=CredentialEncryptor(settings.fernet_key),
            )
            await service.execute_sync(UUID(sync_run_id))

    await engine.dispose()
