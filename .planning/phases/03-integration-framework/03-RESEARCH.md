# Phase 3: Integration Framework - Research

**Researched:** 2026-03-30
**Domain:** Plugin-based connector architecture, JQ mapping engine, Celery task queue, credential encryption
**Confidence:** HIGH

## Summary

Phase 3 builds the integration framework that enables external data sources to feed entities into the catalog. The core components are: (1) a connector base class with lifecycle hooks (auth, fetch, normalize, state tracking), (2) a JQ-based mapping engine that transforms raw API responses into catalog entities, (3) Celery + Redis infrastructure for background sync execution, (4) REST API endpoints for managing integrations, mappings, and sync runs, and (5) a mock connector for end-to-end validation.

The existing codebase provides a solid foundation: EntityService.upsert() already handles create-or-update with schema validation, the domain module pattern (models/schemas/repository/service/router) is well-established, and the Settings class extends cleanly with new config fields. The main technical challenges are: (a) Celery tasks need synchronous SQLAlchemy sessions (separate from FastAPI's async sessions), (b) Fernet encryption for stored credentials, and (c) ensuring the JQ mapping engine validates output against target blueprint schemas before entity upsert.

**Primary recommendation:** Build in layers -- database models and Celery infrastructure first, then JQ mapping engine, then connector base class, then REST API, then mock connector for end-to-end validation.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Celery workers with Redis broker for background sync execution. Workers run in Docker containers to avoid Windows compatibility issues. Full Celery setup in this phase.
- **D-02:** REST API endpoints to trigger syncs -- POST /api/v1/integrations/{id}/sync for full sync, POST .../sync/incremental for delta. Returns a sync run ID for status polling.
- **D-03:** Integration configs stored in PostgreSQL table -- connector type, credentials, target blueprint, schedule, enabled/disabled flag. Manageable via REST API.
- **D-04:** Credentials encrypted at rest using application-level encryption (Fernet/AES) before database storage. Decrypted only when running a sync.
- **D-05:** Phase 3 includes a mock/demo connector that generates fake entities to validate the full pipeline end-to-end. Also used for integration tests.
- **D-06:** Mappings stored in PostgreSQL. Editable via API at runtime.
- **D-07:** Per-connector-type default mappings with per-instance overrides.
- **D-08:** Mapping validation on save -- run mapping against sample data and validate output against target blueprint schema before persisting.
- **D-09:** Sync state stored in PostgreSQL -- dedicated sync_runs table. Connector cursor/timestamp state in integration config row.
- **D-10:** Timestamp-based incremental sync -- track 'updated_since' per source kind.
- **D-11:** Partial failure tolerance -- process all entities, collect per-entity errors, commit successful ones.
- **D-12:** Rate limiting via header inspection + exponential backoff with jitter on 429s. Built into connector base class HTTP client.
- **D-13:** REST polling for sync observability -- GET sync-runs/{run_id} for status/progress/errors. No SSE/WebSocket.

### Claude's Discretion
- Celery task routing and queue naming
- Fernet key management approach (env var vs dedicated secrets config)
- Mock connector data generation strategy
- JQ mapping table schema details
- Sync run cleanup/retention policy

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INTG-01 | Connector base class with hooks for auth, fetch, error handling, normalization, and state tracking | Architecture patterns section: BaseConnector ABC with lifecycle hooks, httpx client with rate limiting, sync state management |
| INTG-05 | JQ-based mapping engine transforms raw source data into entities using configurable JQ expressions | Standard stack (jq 1.11.0), JQ mapping engine pattern with compile/execute, validation against blueprint schema |
| INTG-06 | Full sync fetches all data from a source system on initial connection | Connector base class full_sync() method, Celery task orchestration, entity upsert via EntityService |
| INTG-07 | Incremental polling sync fetches only changes since last sync at configurable intervals | Timestamp-based cursor tracking in integration_configs.sync_state JSONB, celery-beat for scheduling |
</phase_requirements>

## Standard Stack

### Core (New Dependencies for Phase 3)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| celery | 5.6.3 | Background task queue | Sync execution, scheduling via celery-beat, retry logic. Latest stable (released Mar 2026). |
| redis (Python) | 7.4.0 | Redis client / Celery broker | Celery message broker, required by celery[redis]. Latest stable. |
| jq | 1.11.0 | JQ expression evaluation | Binds to jq 1.8.1 C library. Windows wheels available since 1.11.0 (Jan 2026). Compile-then-execute pattern. |
| cryptography | 46.0.x | Fernet symmetric encryption | Credential encryption at rest (D-04). Fernet uses AES-128-CBC + HMAC. |
| httpx | 0.28.1 | Async HTTP client | Connector base class HTTP client for API calls. Already in dev deps, promote to main. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| celery[redis] | 5.6.3 | Redis transport for Celery | Install as celery[redis] to get kombu Redis transport |

### Existing (Already in pyproject.toml)
| Library | Version | Purpose | Phase 3 Usage |
|---------|---------|---------|---------------|
| sqlalchemy | 2.0.48 | ORM | New models: IntegrationConfig, MappingConfig, SyncRun |
| alembic | 1.18.x | Migrations | Migration 004 for integration tables |
| pydantic-settings | 2.x | Configuration | Extend Settings with Redis URL, Celery broker, Fernet key |
| fastapi | 0.128.x | REST API | New integration/mapping/sync-run endpoints |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Celery | Dramatiq | Dramatiq simpler but lacks celery-beat for periodic scheduling (needed for incremental sync intervals) |
| Celery | ARQ | ARQ lacks multi-worker support, underperforms in benchmarks |
| Fernet | AES-GCM manual | Fernet is simpler (key gen, encrypt, decrypt) and handles IV/HMAC automatically. No reason to hand-roll AES. |
| jq (Python) | pyjq | pyjq requires build tools on Windows, hasn't been updated. jq 1.11.0 has Windows wheels. |

**Installation (additions to pyproject.toml):**
```toml
dependencies = [
    # ... existing ...
    "celery[redis]>=5.4.0,<6.0.0",
    "cryptography>=44.0.0,<47.0.0",
    "httpx>=0.28.0,<1.0.0",
    "jq>=1.11.0,<2.0.0",
]
```

**Version verification (2026-03-30):**
- celery: 5.6.3 (latest, released Mar 2026)
- redis: 7.4.0 (latest, installed)
- jq: 1.11.0 (latest, released Jan 2026)
- cryptography: 46.0.6 (latest, installed 46.0.5)
- httpx: 0.28.1 (latest, already installed)

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/
  integrations/
    __init__.py
    models.py          # IntegrationConfig, MappingConfig, SyncRun SQLAlchemy models
    schemas.py         # Pydantic request/response schemas
    repository.py      # Data access for integrations, mappings, sync runs
    service.py         # Business logic: trigger sync, validate mappings
    router.py          # REST API endpoints
    encryption.py      # Fernet encrypt/decrypt utilities
    mapping_engine.py  # JQ compile + execute + validate pipeline
    connector/
      __init__.py
      base.py          # BaseConnector ABC with lifecycle hooks
      http_client.py   # Rate-limited httpx wrapper with backoff
      mock.py          # MockConnector for testing
    tasks.py           # Celery task definitions
  celery_app.py        # Celery app instance and configuration
```

### Pattern 1: Connector Base Class (ABC with Lifecycle Hooks)

**What:** Abstract base class defining the connector contract. Follows Port.io Ocean pattern with kind-based resync handlers.

**When to use:** Every connector extends this. The framework calls hooks in order; the connector implements them.

**Example:**
```python
from abc import ABC, abstractmethod
from typing import Any
from datetime import datetime

class BaseConnector(ABC):
    """Base class for all integration connectors.

    Lifecycle: authenticate() -> fetch_all()/fetch_changes() -> normalize() -> upsert entities
    """

    def __init__(self, config: "IntegrationConfig", http_client: "RateLimitedClient"):
        self.config = config
        self.http = http_client
        self._errors: list[dict] = []

    @abstractmethod
    async def authenticate(self) -> None:
        """Validate credentials and establish connection."""
        ...

    @abstractmethod
    async def fetch_all(self) -> list[dict[str, Any]]:
        """Full sync: fetch all raw records from the source system."""
        ...

    @abstractmethod
    async def fetch_changes(self, since: datetime) -> list[dict[str, Any]]:
        """Incremental sync: fetch records changed since timestamp."""
        ...

    @abstractmethod
    def get_kind(self) -> str:
        """Return the connector's 'kind' identifier (e.g., 'gitlab-project')."""
        ...

    def record_error(self, raw_record: dict, error: str) -> None:
        """Record a per-entity error without stopping the sync."""
        self._errors.append({"record": raw_record, "error": error})

    @property
    def errors(self) -> list[dict]:
        return self._errors
```

### Pattern 2: Celery Task with Sync SQLAlchemy Session

**What:** Celery tasks are synchronous. They need their own sync SQLAlchemy engine, separate from FastAPI's async engine. Use NullPool to avoid connection leaking.

**When to use:** Every Celery task that touches the database.

**Example:**
```python
# celery_app.py
from celery import Celery
from context_lake.config import settings

celery_app = Celery("context_lake")
celery_app.config_from_object({
    "broker_url": settings.redis_url,
    "result_backend": settings.redis_url,
    "task_serializer": "json",
    "result_serializer": "json",
    "accept_content": ["json"],
    "task_track_started": True,
    "task_acks_late": True,
    "worker_prefetch_multiplier": 1,
})

# tasks.py -- sync SQLAlchemy session for Celery
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

sync_engine = create_engine(settings.database_sync_url, poolclass=NullPool)
SyncSessionLocal = sessionmaker(bind=sync_engine)

@celery_app.task(bind=True, max_retries=3)
def run_full_sync(self, integration_id: str):
    with SyncSessionLocal() as session:
        # Load integration config
        # Decrypt credentials
        # Instantiate connector
        # connector.authenticate()
        # connector.fetch_all()
        # Apply JQ mappings
        # Upsert entities
        # Record sync run
        session.commit()
```

### Pattern 3: JQ Mapping Engine (Compile-Execute-Validate)

**What:** Three-step pipeline: compile JQ expression, execute against raw data, validate output against target blueprint schema.

**When to use:** Every sync run applies mappings to transform raw source data into catalog entities.

**Example:**
```python
import jq

class MappingEngine:
    """Compile JQ expressions and apply them to raw records."""

    def __init__(self):
        self._cache: dict[str, jq._Program] = {}  # compiled program cache

    def compile(self, expression: str) -> jq._Program:
        """Compile and cache a JQ expression."""
        if expression not in self._cache:
            self._cache[expression] = jq.compile(expression)
        return self._cache[expression]

    def transform(self, expression: str, raw_data: dict) -> list[dict]:
        """Apply a JQ expression to raw data, return all outputs."""
        program = self.compile(expression)
        return program.input(raw_data).all()

    def transform_and_validate(
        self, expression: str, raw_data: dict, blueprint_schema: dict
    ) -> list[dict]:
        """Transform via JQ, then validate each result against blueprint schema."""
        results = self.transform(expression, raw_data)
        validated = []
        for result in results:
            # Use build_validator_model from blueprints.validator
            validator = build_validator_model(blueprint_schema)
            validator(**result.get("properties", {}))
            validated.append(result)
        return validated
```

### Pattern 4: Rate-Limited HTTP Client

**What:** httpx.AsyncClient wrapper that inspects rate-limit headers and applies exponential backoff with jitter on 429 responses.

**When to use:** All connector HTTP calls go through this client.

**Example:**
```python
import httpx
import asyncio
import random

class RateLimitedClient:
    """httpx wrapper with rate limit awareness and retry logic."""

    def __init__(self, base_url: str, headers: dict | None = None):
        self._client = httpx.AsyncClient(
            base_url=base_url,
            headers=headers or {},
            timeout=30.0,
        )
        self._max_retries = 3

    async def get(self, path: str, **kwargs) -> httpx.Response:
        for attempt in range(self._max_retries + 1):
            response = await self._client.get(path, **kwargs)
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 1))
                jitter = random.uniform(0, 1)
                wait = retry_after * (2 ** attempt) + jitter
                await asyncio.sleep(wait)
                continue
            response.raise_for_status()
            return response
        raise httpx.HTTPStatusError("Rate limited after max retries", request=response.request, response=response)

    async def close(self):
        await self._client.aclose()
```

### Pattern 5: Fernet Credential Encryption

**What:** Encrypt connector credentials before database storage, decrypt only during sync execution.

**When to use:** Every integration config write/read involving credentials.

**Example:**
```python
from cryptography.fernet import Fernet
import json

class CredentialEncryptor:
    """Encrypt/decrypt integration credentials using Fernet."""

    def __init__(self, key: str):
        # key should be a URL-safe base64-encoded 32-byte key
        self._fernet = Fernet(key.encode())

    def encrypt(self, credentials: dict) -> str:
        """Encrypt credential dict to a Fernet token string."""
        plaintext = json.dumps(credentials).encode()
        return self._fernet.encrypt(plaintext).decode()

    def decrypt(self, token: str) -> dict:
        """Decrypt Fernet token back to credential dict."""
        plaintext = self._fernet.decrypt(token.encode())
        return json.loads(plaintext)

    @staticmethod
    def generate_key() -> str:
        """Generate a new Fernet key."""
        return Fernet.generate_key().decode()
```

### Anti-Patterns to Avoid
- **Using async SQLAlchemy in Celery tasks:** Celery is synchronous. Create a separate sync engine with NullPool. Do NOT use asyncio.run() inside tasks -- it fights with Celery's event loop.
- **Storing plaintext credentials:** Even in development, use Fernet encryption from day one. The pattern is simple enough to not defer.
- **Compiling JQ on every invocation:** jq.compile() is expensive. Cache compiled programs keyed by expression string.
- **Silently swallowing sync errors:** Use D-11's partial failure pattern: collect errors per entity, mark run as 'completed_with_errors', make errors queryable.
- **Making the connector base class too abstract:** Keep it concrete enough that a mock connector can be written in < 100 lines. Avoid over-engineering the plugin system.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Symmetric encryption | Custom AES encrypt/decrypt | `cryptography.fernet.Fernet` | Handles IV generation, CBC mode, HMAC authentication automatically. Hand-rolling AES is a security risk. |
| JSON transformation | Custom dict manipulation | `jq` Python bindings | JQ is battle-tested, supports complex nested transforms, and is the standard in data pipeline tools (Port.io uses it) |
| Task scheduling | Custom cron/timer loops | Celery Beat | Celery Beat handles periodic task scheduling, timezone awareness, dynamic intervals |
| Retry with backoff | Custom retry loops | Celery's built-in retry (`self.retry(exc=exc, countdown=backoff)`) | Celery tracks retry count, respects max_retries, handles dead letter |
| HTTP client pooling | Manual connection management | httpx.AsyncClient context manager | httpx handles connection pooling, keepalive, timeouts automatically |

**Key insight:** This phase assembles existing, well-tested components (Celery, jq, Fernet, httpx) into a framework. The custom code is the glue (connector ABC, mapping engine, sync orchestration), not the underlying capabilities.

## Common Pitfalls

### Pitfall 1: Celery Windows Incompatibility
**What goes wrong:** Celery's prefork pool does not work on Windows. Starting a Celery worker natively on Windows fails.
**Why it happens:** Celery dropped Windows support years ago. The prefork concurrency model uses Unix-specific forking.
**How to avoid:** D-01 already addresses this -- run Celery workers in Docker containers. The `docker-compose.yml` already has a Redis service under the `full` profile. Add a `celery-worker` service that mounts the backend code and runs `celery -A context_lake.celery_app worker`.
**Warning signs:** ImportError on Windows, worker hangs on startup.

### Pitfall 2: Async/Sync Session Confusion in Celery
**What goes wrong:** Attempting to use FastAPI's async SQLAlchemy session in Celery tasks causes "no running event loop" or "cannot schedule new futures after shutdown" errors.
**Why it happens:** Celery tasks run synchronously in worker processes. The async engine/session from `database.py` cannot be used.
**How to avoid:** Create a dedicated sync SQLAlchemy engine (`create_engine` with `database_sync_url`) with `poolclass=NullPool` for Celery tasks. The `database_sync_url` config already exists in Settings.
**Warning signs:** RuntimeError about event loops, connection pool exhaustion.

### Pitfall 3: JQ Expression Compilation Cost
**What goes wrong:** Sync runs become slow when processing thousands of records because JQ expressions are recompiled for each record.
**Why it happens:** `jq.compile()` invokes the C library's parser on each call.
**How to avoid:** Cache compiled JQ programs. Compile once per expression string, reuse for all records in a sync run.
**Warning signs:** Sync runs that scale linearly with record count when they should be near-constant per-record.

### Pitfall 4: Fernet Key Rotation
**What goes wrong:** Changing the Fernet key makes all existing encrypted credentials undecryptable.
**Why it happens:** Fernet tokens are bound to the key used to create them.
**How to avoid:** For v1, use a single key from environment variable. Document that key rotation requires re-encrypting all stored credentials. Fernet's `MultiFernet` class supports key rotation (decrypt with any of N keys, encrypt with the first) -- can be added later if needed.
**Warning signs:** `InvalidToken` errors after key change.

### Pitfall 5: Partial Sync Failure Transaction Scope
**What goes wrong:** A single failed entity rolls back the entire sync run's database transaction, losing all successfully processed entities.
**Why it happens:** Default behavior in a single transaction -- any exception triggers rollback.
**How to avoid:** Commit per-entity or in batches within the sync run. Use savepoints (`session.begin_nested()`) if batching. Track errors per entity without raising exceptions that abort the outer transaction.
**Warning signs:** Sync runs report 0 entities processed despite most being valid.

### Pitfall 6: Docker Compose Profile Activation
**What goes wrong:** Running `docker compose up` does not start Redis or the Celery worker because they are under the `full` profile.
**Why it happens:** Docker Compose profiles require explicit `--profile full` flag.
**How to avoid:** Either move Redis to the default profile (it's needed for Phase 3+) or document that `docker compose --profile full up` is required from Phase 3 onward. Recommendation: move Redis out of `full` profile since it's a core dependency now.
**Warning signs:** Connection refused errors to Redis on port 6379.

## Code Examples

### Database Models for Integration Framework

```python
# models.py
import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, Boolean, Text, Enum as SAEnum, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB, UUID as PG_UUID
from sqlalchemy.ext.mutable import MutableDict
from sqlalchemy.orm import Mapped, mapped_column
from context_lake.database import Base

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

class IntegrationConfig(Base):
    __tablename__ = "integration_configs"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    identifier: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    connector_type: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., 'gitlab', 'github', 'mock'
    target_blueprint_id: Mapped[str] = mapped_column(String(255), ForeignKey("blueprints.identifier"), nullable=False)
    credentials_encrypted: Mapped[str] = mapped_column(Text, nullable=True)  # Fernet-encrypted JSON
    schedule: Mapped[str | None] = mapped_column(String(100), nullable=True)  # cron expression or interval
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    sync_state: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )  # Stores last_sync_at, cursors, etc.
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

class MappingConfig(Base):
    __tablename__ = "mapping_configs"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("integration_configs.id"), nullable=True
    )  # NULL = default for connector_type
    connector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_kind: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., 'project', 'repository'
    jq_expression: Mapped[str] = mapped_column(Text, nullable=False)
    sample_input: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # For validation
    sample_output: Mapped[dict | None] = mapped_column(JSONB, nullable=True)  # Cached validation result
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

class SyncRun(Base):
    __tablename__ = "sync_runs"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    integration_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("integration_configs.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(50), nullable=False, default="pending"
    )  # pending, running, completed, completed_with_errors, failed
    sync_type: Mapped[str] = mapped_column(String(20), nullable=False)  # full, incremental
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    entities_processed: Mapped[int] = mapped_column(default=0)
    entities_created: Mapped[int] = mapped_column(default=0)
    entities_updated: Mapped[int] = mapped_column(default=0)
    errors: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )  # {"items": [{"record": {...}, "error": "..."}]}
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
```

### Celery Worker Docker Compose Service

```yaml
# Addition to docker-compose.yml
services:
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    # Move OUT of 'full' profile -- now a core dependency
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 5s
      retries: 5

  celery-worker:
    build:
      context: ./backend
      dockerfile: Dockerfile.worker  # or use a shared Dockerfile with different CMD
    command: celery -A context_lake.celery_app worker --loglevel=info --pool=prefork --concurrency=2
    volumes:
      - ./backend/src:/app/src
    environment:
      DATABASE_URL: postgresql+asyncpg://context_lake:dev_password@postgres:5432/context_lake
      DATABASE_SYNC_URL: postgresql://context_lake:dev_password@postgres:5432/context_lake
      REDIS_URL: redis://redis:6379/0
      FERNET_KEY: ${FERNET_KEY:-generate-me-with-Fernet.generate_key()}
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy

  celery-beat:
    build:
      context: ./backend
      dockerfile: Dockerfile.worker
    command: celery -A context_lake.celery_app beat --loglevel=info
    volumes:
      - ./backend/src:/app/src
    environment:
      DATABASE_URL: postgresql+asyncpg://context_lake:dev_password@postgres:5432/context_lake
      DATABASE_SYNC_URL: postgresql://context_lake:dev_password@postgres:5432/context_lake
      REDIS_URL: redis://redis:6379/0
    depends_on:
      redis:
        condition: service_healthy
```

### Settings Extension

```python
# Additions to config.py Settings class
class Settings(BaseSettings):
    # ... existing fields ...

    # Redis / Celery
    redis_url: str = "redis://localhost:6379/0"

    # Credential encryption
    fernet_key: str = "CHANGE-ME-generate-with-Fernet.generate_key()"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Celery 5.4.x | Celery 5.6.3 | Mar 2026 | Latest stable. Use 5.6.x instead of CLAUDE.md's 5.4.x recommendation. Pin to `>=5.4.0,<6.0.0` for flexibility. |
| pyjq | jq 1.11.0 | Jan 2026 | Windows wheels now available. Use `jq` package, not `pyjq`. |
| passlib for encryption | cryptography.fernet | Current | passlib is for password hashing. For symmetric encryption of credentials, use `cryptography.fernet.Fernet`. |

**Deprecated/outdated:**
- Celery 5.4.x: Still works but 5.6.3 is current. No breaking changes between 5.4 and 5.6.
- pyjq: Unmaintained, requires build tools on Windows. Use `jq` package instead.

## Open Questions

1. **Celery task testing strategy**
   - What we know: Celery tasks use sync SQLAlchemy sessions. Current tests use async SQLite.
   - What's unclear: How to test Celery tasks in the existing test infrastructure without Docker/Redis.
   - Recommendation: Test the sync logic (connector + mapping + upsert) as plain Python functions with a sync SQLite session. Test Celery integration separately with `task.apply()` (eager mode) which runs tasks synchronously without a broker.

2. **JQ on Windows for development**
   - What we know: jq 1.11.0 has Windows wheels. It should install via pip on Windows.
   - What's unclear: Whether the C library bindings work correctly on Windows in all edge cases.
   - Recommendation: Validate jq installation on Windows early in Wave 0. If it fails, development uses Docker or WSL for the mapping engine.

3. **Sync session reuse of entity service**
   - What we know: EntityService uses async repositories. Celery tasks need sync sessions.
   - What's unclear: Whether to duplicate upsert logic for sync context or wrap async in sync.
   - Recommendation: Create a thin sync wrapper (`SyncEntityRepository`) that mirrors the async upsert logic but uses sync SQLAlchemy. Keep it minimal -- just upsert and basic queries. Alternatively, use `asyncio.run()` in an isolated event loop per task, but this is fragile.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | All | Yes | 3.12+ | -- |
| Docker | Celery worker, Redis | Yes (assumed) | -- | WSL for Celery, mock Redis for tests |
| Redis (server) | Celery broker | Via Docker | 7-alpine | Celery eager mode for tests |
| PostgreSQL | Data storage | Via Docker | 16-alpine | SQLite for tests (existing pattern) |
| jq (pip) | Mapping engine | Needs install | 1.11.0 | -- |
| celery (pip) | Task queue | Needs install | 5.6.3 | -- |
| cryptography (pip) | Fernet | Installed | 46.0.5 | -- |
| httpx (pip) | HTTP client | Installed (dev) | 0.28.1 | Promote to main deps |

**Missing dependencies with no fallback:**
- jq, celery: Must be pip-installed. Both have Windows wheels.

**Missing dependencies with fallback:**
- Redis server: Not needed for unit tests (Celery eager mode). Needed for integration tests -- use Docker.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 0.24.x |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/test_integrations/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INTG-01 | Connector base class with lifecycle hooks | unit | `pytest tests/test_integrations/test_connector_base.py -x` | Wave 0 |
| INTG-05 | JQ mapping engine transforms data | unit | `pytest tests/test_integrations/test_mapping_engine.py -x` | Wave 0 |
| INTG-06 | Full sync fetches all data and upserts entities | integration | `pytest tests/test_integrations/test_sync_full.py -x` | Wave 0 |
| INTG-07 | Incremental sync fetches changes since last sync | integration | `pytest tests/test_integrations/test_sync_incremental.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_integrations/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_integrations/__init__.py` -- test package
- [ ] `tests/test_integrations/test_connector_base.py` -- covers INTG-01 (mock connector extends base, validates hooks called)
- [ ] `tests/test_integrations/test_mapping_engine.py` -- covers INTG-05 (JQ compile/execute/validate)
- [ ] `tests/test_integrations/test_sync_full.py` -- covers INTG-06 (mock connector full sync creates entities)
- [ ] `tests/test_integrations/test_sync_incremental.py` -- covers INTG-07 (incremental sync with timestamp tracking)
- [ ] `tests/test_integrations/test_encryption.py` -- covers D-04 (Fernet encrypt/decrypt roundtrip)
- [ ] `tests/test_integrations/conftest.py` -- shared fixtures: mock connector, sync DB session, test integration configs
- [ ] Celery eager mode configuration for tests (no broker required)

## Project Constraints (from CLAUDE.md)

- **Database:** PostgreSQL + JSONB for entity/blueprint storage (entities already use this)
- **Connector pattern:** Plugin architecture with base class -- each connector handles auth, fetch, error handling, normalization, state tracking independently (this is exactly what Phase 3 builds)
- **Build system:** Hatchling with src layout
- **Testing:** pytest with pytest-asyncio, asyncio_mode="auto", SQLite+aiosqlite for tests
- **Linting:** ruff with line-length=100, target py312
- **Auth:** All endpoints require JWT (existing pattern with `Depends(get_current_user)`)
- **Error format:** RFC 7807 via ProblemDetail exception classes
- **Pagination:** Cursor-based pagination via existing utilities
- **Domain modules:** models.py, schemas.py, repository.py, service.py, router.py per domain

## Sources

### Primary (HIGH confidence)
- PyPI version checks (celery 5.6.3, jq 1.11.0, cryptography 46.0.6, redis 7.4.0, httpx 0.28.1) -- verified 2026-03-30
- Existing codebase analysis: config.py, database.py, entities/service.py, entities/repository.py, main.py, conftest.py
- Docker-compose.yml analysis for existing service topology

### Secondary (MEDIUM confidence)
- [Celery on Windows](https://celery.school/celery-on-windows) -- confirmed no Windows support, Docker recommended
- [Celery SQLAlchemy session patterns](https://celery.school/sqlalchemy-session-celery-tasks) -- sync engine with NullPool
- [Using Async SQLAlchemy in Sync Celery Tasks](https://dev.to/kevinnadar22/using-async-sqlalchemy-inside-sync-celery-tasks-3eg4) -- NullPool + async_to_sync pattern
- [Fernet encryption docs](https://cryptography.io/en/latest/fernet/) -- Fernet API, key generation, MultiFernet for rotation
- [jq.py GitHub](https://github.com/mwilliamson/jq.py) -- compile/input/all pattern, Windows wheel support
- [Port.io Ocean GitHub](https://github.com/port-labs/ocean) -- connector architecture reference

### Tertiary (LOW confidence)
- None. All findings verified with primary or secondary sources.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all versions verified against PyPI, libraries are well-established
- Architecture: HIGH -- patterns directly from existing codebase + well-documented library patterns
- Pitfalls: HIGH -- Celery/Windows and async/sync session issues are well-documented in community
- JQ Windows: MEDIUM -- wheels exist per PyPI, but runtime validation needed on this specific machine

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable ecosystem, 30-day validity)
