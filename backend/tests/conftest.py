import asyncio
from collections.abc import AsyncGenerator

import httpx
import pytest
from cryptography.fernet import Fernet
from sqlalchemy import event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.ext.compiler import compiles

from pgvector.sqlalchemy import Vector

from context_lake.celery_app import celery_app as _celery_app
from context_lake.config import settings
from context_lake.database import Base, get_session
from context_lake.main import app

# Set a valid Fernet key for tests (generated via Fernet.generate_key())
settings.fernet_key = Fernet.generate_key().decode()

# Configure Celery with in-memory broker (no Redis needed)
_celery_app.conf.update(
    broker_url="memory://",
    result_backend="cache+memory://",
)

# Use in-memory SQLite for tests (no Docker dependency required).
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# Teach SQLite compiler to render PostgreSQL-specific types
@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"


@compiles(PG_UUID, "sqlite")
def compile_uuid_sqlite(type_, compiler, **kw):
    return "VARCHAR(36)"


@compiles(Vector, "sqlite")
def compile_vector_sqlite(type_, compiler, **kw):
    return f"VARCHAR({type_.dim})"


@pytest.fixture(scope="session")
def event_loop():
    """Create a session-scoped event loop for async tests."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def async_engine():
    """Create an async engine connected to an in-memory SQLite database."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    @event.listens_for(engine.sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


@pytest.fixture(scope="session", autouse=True)
async def create_tables(async_engine):
    """Create all database tables in the test database."""
    from context_lake.auth.models import UserModel  # noqa: F401
    from context_lake.blueprints.models import BlueprintModel  # noqa: F401
    from context_lake.entities.models import EntityModel  # noqa: F401
    from context_lake.integrations.models import IntegrationConfig, MappingConfig, SyncRun  # noqa: F401
    from context_lake.embeddings.models import EntityEmbedding  # noqa: F401
    from context_lake.relations.models import EntityRelationModel  # noqa: F401
    from context_lake.provenance.models import PropertyProvenance  # noqa: F401

    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def db_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session for each test, rolled back after use."""
    session_factory = async_sessionmaker(async_engine, expire_on_commit=False)
    async with session_factory() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[httpx.AsyncClient, None]:
    """Provide an async HTTP client with the test database session."""

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(db_session: AsyncSession):
    """Create a test user for authentication."""
    from context_lake.auth.schemas import UserCreate
    from context_lake.auth.service import AuthService

    service = AuthService(db_session)
    user = await service.create_user(
        UserCreate(
            email="test@example.com",
            password="testpassword123",
            full_name="Test User",
        )
    )
    return user


@pytest.fixture
async def auth_headers(test_user) -> dict[str, str]:
    """Return Authorization headers with a valid JWT for test_user."""
    from context_lake.auth.service import AuthService

    token = AuthService.create_access_token(data={"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def authenticated_client(
    db_session: AsyncSession, test_user
) -> AsyncGenerator[httpx.AsyncClient, None]:
    """HTTP client with valid auth headers pre-configured."""
    from context_lake.auth.service import AuthService

    token = AuthService.create_access_token(data={"sub": test_user.email})

    async def override_get_session() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
        headers={"Authorization": f"Bearer {token}"},
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
