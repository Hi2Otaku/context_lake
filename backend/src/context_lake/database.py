from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from context_lake.config import settings


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


engine = create_async_engine(
    settings.database_url,
    pool_size=settings.pool_size,
    max_overflow=settings.max_overflow,
    pool_pre_ping=True,
)

async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


@event.listens_for(engine.sync_engine, "connect")
def _register_vector_type(dbapi_connection, connection_record):
    """Register pgvector type with asyncpg connections."""
    if hasattr(dbapi_connection, "run_async"):
        from pgvector.asyncpg import register_vector

        dbapi_connection.run_async(register_vector)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session within a transaction context."""
    async with async_session_factory() as session:
        async with session.begin():
            yield session
