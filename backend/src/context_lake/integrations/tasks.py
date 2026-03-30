"""Celery tasks and sync session factory for integration sync operations."""

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from context_lake.config import settings

# Synchronous engine for Celery workers (async not supported in Celery tasks).
# NullPool prevents connection leaks across forked worker processes.
sync_engine = create_engine(settings.database_sync_url, poolclass=NullPool)
SyncSessionLocal = sessionmaker(bind=sync_engine)


def get_sync_session() -> Session:
    """Create a new synchronous database session for use in Celery tasks."""
    return SyncSessionLocal()


# Placeholder tasks -- will be fleshed out in Plan 03
# from context_lake.celery_app import celery_app
#
# @celery_app.task(bind=True)
# def run_full_sync(self, integration_id: str):
#     """Execute a full sync for the given integration."""
#     pass
#
# @celery_app.task(bind=True)
# def run_incremental_sync(self, integration_id: str):
#     """Execute an incremental sync for the given integration."""
#     pass
