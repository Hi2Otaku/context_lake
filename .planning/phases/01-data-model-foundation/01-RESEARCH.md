# Phase 1: Data Model Foundation - Research

**Researched:** 2026-03-30
**Domain:** Dynamic Schema Registry, Relation Engine, PostgreSQL JSONB storage
**Confidence:** HIGH

## Summary

Phase 1 establishes the type system (Blueprints) that every subsequent phase depends on. The core task is building a Dynamic Schema Registry that stores Blueprint definitions in PostgreSQL, validates property types at the application layer using Pydantic v2, manages relations between blueprints with automatic reverse relation creation, and enforces cascade behaviors on entity deletion. This is a greenfield project with no existing code.

The architecture document (in Vietnamese) provides exact PostgreSQL DDL, Blueprint JSON structure, property type table, relation types, and cascade behaviors. The CONTEXT.md locks 16 specific implementation decisions covering schema design, relation modeling, API conventions, and project structure. Research confirms the chosen stack (FastAPI + SQLAlchemy 2.0 async + asyncpg + Pydantic v2 + Alembic + PostgreSQL JSONB) is current, well-documented, and appropriate for this domain.

**Primary recommendation:** Follow the architecture document's DDL (section 2.4.1) as the starting schema, use Pydantic v2 `create_model()` for dynamic Blueprint validation, and implement the layered architecture pattern (API handler -> Service/Engine -> Repository -> Database) from day one.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Port.io-style custom JSON format for Blueprint definitions -- properties section with type/title/enum, relations as separate section, mirrorProperties and calculationProperties as separate sections (empty for Phase 1)
- **D-02:** Strict validation with type coercion on entity writes -- validate every property, attempt coercion (e.g., string "42" to number 42) before rejecting
- **D-03:** Schema changes allowed even when existing entities don't comply -- mark non-compliant entities with a flag, don't block the schema update (matches Port.io approach)
- **D-04:** Blueprint identifiers are immutable after creation -- set once, never renamed. Title is mutable.
- **D-05:** Relation metadata (cascade behavior, required/optional, single/many) is stored in the Blueprint definition -- the junction table (entity_relations) holds only the link between entities
- **D-06:** Reverse relations: user can optionally provide a custom name when defining a forward relation. If not provided, system auto-generates a name.
- **D-07:** Default cascade behavior is RESTRICT (block deletion if dependents exist) when not explicitly specified
- **D-08:** Circular mandatory relations (A requires B, B requires A) are allowed at schema definition time but the system warns about them
- **D-09:** Cursor-based pagination for all list endpoints -- opaque cursor token, stable under concurrent writes
- **D-10:** RFC 7807 Problem Details format for all error responses -- {type, title, status, detail, instance}
- **D-11:** Upsert pattern included from Phase 1 -- POST with ?upsert=true for create-or-update in one call
- **D-12:** Auto-generated OpenAPI/Swagger documentation via FastAPI's built-in /docs endpoint
- **D-13:** Monorepo with domain-based organization -- each domain (blueprints/, entities/, integrations/, knowledge_graph/) has its own models, API routes, and service logic
- **D-14:** uv for Python package/dependency management
- **D-15:** Frontend (Next.js, Phase 8) lives in same repo -- backend/ and frontend/ directories at root level
- **D-16:** Docker Compose for local development -- PostgreSQL, Neo4j, Redis as containerized services

### Claude's Discretion
- Exact Pydantic model structure for Blueprint validation
- Database migration tool choice (Alembic or alternatives)
- Blueprint schema caching strategy
- Auto-generated reverse relation naming convention

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DMOD-01 | User can create, read, update, and delete Blueprint definitions at runtime via API | FastAPI CRUD patterns, SQLAlchemy async repository, Pydantic models for request/response validation |
| DMOD-02 | Blueprints support property types: string, number, boolean, array, object, and format variants (url, email, datetime, markdown, user, team, enum) | Architecture doc section 2.1.2 defines all types; Pydantic v2 field types and custom validators map directly |
| DMOD-03 | User can define relations between blueprints (single/many, required/optional) | Architecture doc section 2.2.1 defines relation types; relation metadata stored in Blueprint JSON (D-05) |
| DMOD-04 | System auto-generates reverse relations when a forward relation is defined | Architecture doc section 2.2.2; service layer logic to create reverse entry in target blueprint |
| DMOD-05 | System enforces cascade behaviors on entity deletion (CASCADE, SET NULL, RESTRICT, DETACH) | Architecture doc section 2.2.3 defines behaviors; RESTRICT is default (D-07); enforcement logic in service layer |
| DMOD-09 | System stores entities in PostgreSQL with JSONB properties column | Architecture doc section 2.4.1 provides DDL; SQLAlchemy JSONB type with GIN indexing |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- GSD Workflow Enforcement: Before using Edit, Write, or other file-changing tools, start work through a GSD command
- Database: PostgreSQL + JSONB for entity/blueprint storage, Neo4j for graph traversal -- dual store architecture
- Connector pattern: Plugin architecture with base class
- Use `/gsd:quick` for small fixes, `/gsd:debug` for bugs, `/gsd:execute-phase` for planned phase work

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.135.1 (installed) | REST API framework | Async-native, auto OpenAPI docs (D-12), Pydantic integration |
| Pydantic | 2.12.5 (installed) | Data validation, Blueprint schema validation | `create_model()` for dynamic models, 5-50x faster than v1 |
| SQLAlchemy | 2.0.48 (installed) | ORM / async query builder | First-class JSONB operators, `AsyncSession`, mature ecosystem |
| asyncpg | 0.31.0 (installed) | Async PostgreSQL driver | 5x faster than psycopg3 for CRUD patterns, used via `postgresql+asyncpg` dialect |
| Alembic | 1.18.4 (installed) | Database migrations | Standard SQLAlchemy migration tool, async template support |
| Uvicorn | 0.42.0 (installed) | ASGI server | Standard FastAPI deployment server |
| PostgreSQL | 16+ (via Docker) | Primary data store | JSONB for dynamic properties, GIN indexes, ACID guarantees |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pydantic-settings | 2.13.1 (installed) | Configuration management | Database URLs, app settings from env vars / .env files |
| structlog | 24.x (install needed) | Structured logging | JSON-formatted logs, request context tracking |
| pytest | 9.0.2 (installed) | Test framework | Unit and integration tests |
| pytest-asyncio | latest (upgrade needed, 1.3.0 is very old) | Async test support | Testing async endpoints and DB operations |
| testcontainers | 4.x (install needed) | Integration testing | Spin up PostgreSQL containers for tests |
| ruff | 0.9.x (install needed) | Linting + formatting | Replaces flake8+isort+black |
| fastapi-rfc7807 | 0.5.0 or custom | RFC 7807 error responses | Middleware for Problem Details format (D-10) |
| httptools | latest | Uvicorn performance | HTTP parsing acceleration |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Alembic | Manual SQL migrations | Alembic gives auto-generation, rollback, and version tracking. Use Alembic. |
| `create_model()` | Manual dict validation | `create_model()` gives Pydantic's full validation pipeline dynamically. Use it. |
| fastapi-rfc7807 | Custom exception handlers | Library handles middleware setup, content-type negotiation. Custom is fine too -- simple enough. |
| fastapi-pagination | Custom cursor pagination | Library supports cursor mode but adds dependency. Custom gives more control for opaque cursors (D-09). Recommend custom. |

**Installation (project-level with uv):**
```bash
uv init backend
cd backend
uv add fastapi[standard] sqlalchemy[asyncio] asyncpg alembic pydantic-settings structlog
uv add --dev pytest pytest-asyncio testcontainers ruff httpx
```

## Architecture Patterns

### Recommended Project Structure
```
backend/
├── pyproject.toml
├── alembic.ini
├── alembic/
│   ├── env.py                    # async migration environment
│   └── versions/                 # migration scripts
├── src/
│   └── context_lake/
│       ├── __init__.py
│       ├── main.py               # FastAPI app factory
│       ├── config.py             # pydantic-settings configuration
│       ├── database.py           # async engine, session factory
│       ├── exceptions.py         # RFC 7807 Problem Details
│       ├── pagination.py         # cursor-based pagination utils
│       ├── blueprints/
│       │   ├── __init__.py
│       │   ├── models.py         # SQLAlchemy models (Blueprint table)
│       │   ├── schemas.py        # Pydantic request/response schemas
│       │   ├── repository.py     # Database access layer (async)
│       │   ├── service.py        # Business logic (validation, relations)
│       │   └── router.py         # FastAPI router (thin handlers)
│       └── relations/
│           ├── __init__.py
│           ├── models.py         # entity_relations table model
│           ├── schemas.py        # relation Pydantic schemas
│           ├── service.py        # reverse relation, cascade logic
│           └── router.py         # relation API endpoints
├── tests/
│   ├── conftest.py               # fixtures: async DB, test client
│   ├── test_blueprints/
│   │   ├── test_models.py
│   │   ├── test_service.py
│   │   └── test_api.py
│   └── test_relations/
│       ├── test_service.py
│       └── test_api.py
├── docker-compose.yml            # PostgreSQL (+ Neo4j, Redis for later)
└── Dockerfile
frontend/                         # Phase 8 -- empty for now
```

### Pattern 1: Layered Architecture (API -> Service -> Repository)
**What:** Thin API handlers delegate to service layer (business logic, validation) which calls repository layer (data access). No business logic in handlers, no SQL in services.
**When to use:** Every endpoint.
**Example:**
```python
# router.py (thin handler)
@router.post("/blueprints", response_model=BlueprintResponse, status_code=201)
async def create_blueprint(
    data: BlueprintCreate,
    service: BlueprintService = Depends(get_blueprint_service),
):
    return await service.create(data)

# service.py (business logic)
class BlueprintService:
    def __init__(self, repo: BlueprintRepository):
        self.repo = repo

    async def create(self, data: BlueprintCreate) -> Blueprint:
        # Validate identifier format
        self._validate_identifier(data.identifier)
        # Validate property type definitions
        self._validate_schema(data.schema)
        # Validate relation targets exist
        await self._validate_relations(data.relations)
        # Auto-generate reverse relations on target blueprints
        await self._create_reverse_relations(data)
        # Persist
        return await self.repo.create(data)

# repository.py (data access)
class BlueprintRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: BlueprintCreate) -> Blueprint:
        blueprint = BlueprintModel(**data.model_dump())
        self.session.add(blueprint)
        await self.session.flush()
        return blueprint
```

### Pattern 2: Dynamic Blueprint Validation with Pydantic create_model
**What:** At runtime, convert a Blueprint's property definitions into a Pydantic model using `create_model()`. Cache the generated model keyed by blueprint identifier + version hash.
**When to use:** When validating entity data against a Blueprint schema (Phase 2 primarily, but the validation infrastructure belongs in Phase 1).
**Example:**
```python
from pydantic import create_model, Field
from typing import Optional

# Blueprint property type -> Pydantic field type mapping
PROPERTY_TYPE_MAP = {
    "string": (str, ...),
    "number": (float, ...),
    "boolean": (bool, ...),
    "array": (list, ...),
    "object": (dict, ...),
}

FORMAT_TYPE_MAP = {
    "url": (str, Field(pattern=r"^https?://.*")),
    "email": (str, Field(pattern=r"^[^@]+@[^@]+\.[^@]+$")),
    "datetime": (str, ...),  # ISO 8601 validated separately
    "markdown": (str, ...),
    "user": (str, ...),
    "team": (str, ...),
}

def build_validator_model(blueprint_schema: dict) -> type:
    """Convert Blueprint property defs to a Pydantic model."""
    fields = {}
    required = set(blueprint_schema.get("required", []))
    for prop_name, prop_def in blueprint_schema.get("properties", {}).items():
        prop_type = prop_def["type"]
        fmt = prop_def.get("format")
        if fmt and fmt in FORMAT_TYPE_MAP:
            field_type, field_info = FORMAT_TYPE_MAP[fmt]
        else:
            field_type, field_info = PROPERTY_TYPE_MAP.get(prop_type, (str, ...))
        if prop_name not in required:
            field_type = Optional[field_type]
            field_info = None  # default to None
        fields[prop_name] = (field_type, field_info)
    return create_model("DynamicBlueprint", **fields)
```

### Pattern 3: Async Database Session Management
**What:** Create a single `AsyncEngine` per process. Use short-lived `AsyncSession` per request via FastAPI dependency injection.
**When to use:** Every database operation.
**Example:**
```python
# database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

engine = create_async_engine(
    "postgresql+asyncpg://user:pass@localhost:5432/context_lake",
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncSession:
    async with async_session_factory() as session:
        async with session.begin():
            yield session
```

### Pattern 4: Blueprint JSON Structure (Port.io style, per D-01)
**What:** The exact JSON format stored in the `schema` JSONB column of the blueprints table.
**Example:**
```json
{
    "identifier": "microservice",
    "title": "Microservice",
    "icon": "Microservice",
    "description": "A backend microservice",
    "schema": {
        "properties": {
            "language": {
                "type": "string",
                "title": "Language",
                "enum": ["Go", "Python", "Node.js", "Java"]
            },
            "code_coverage": {
                "type": "number",
                "title": "Code coverage %"
            },
            "repo_url": {
                "type": "string",
                "format": "url",
                "title": "Repository URL"
            },
            "last_deploy": {
                "type": "string",
                "format": "date-time",
                "title": "Last Deployment"
            }
        },
        "required": ["language"]
    },
    "relations": {
        "deployed_in": {
            "target": "environment",
            "many": true,
            "required": false,
            "title": "Deployed In",
            "on_delete": "DETACH"
        },
        "owned_by": {
            "target": "team",
            "many": false,
            "required": true,
            "title": "Owned By",
            "on_delete": "RESTRICT"
        }
    },
    "mirrorProperties": {},
    "calculationProperties": {}
}
```

### Pattern 5: Cursor-Based Pagination (per D-09)
**What:** Opaque base64-encoded cursor tokens for stable pagination under concurrent writes. Use keyset pagination on (created_at, id) for deterministic ordering.
**Example:**
```python
import base64, json
from uuid import UUID
from datetime import datetime

def encode_cursor(created_at: datetime, id: UUID) -> str:
    payload = json.dumps({"c": created_at.isoformat(), "i": str(id)})
    return base64.urlsafe_b64encode(payload.encode()).decode()

def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    payload = json.loads(base64.urlsafe_b64decode(cursor.encode()))
    return datetime.fromisoformat(payload["c"]), UUID(payload["i"])

# SQLAlchemy query with cursor
async def list_blueprints(cursor: str | None, limit: int = 25):
    stmt = select(BlueprintModel).order_by(
        BlueprintModel.created_at.desc(), BlueprintModel.identifier
    )
    if cursor:
        created_at, id_ = decode_cursor(cursor)
        stmt = stmt.where(
            or_(
                BlueprintModel.created_at < created_at,
                and_(
                    BlueprintModel.created_at == created_at,
                    BlueprintModel.identifier > str(id_),
                ),
            )
        )
    stmt = stmt.limit(limit + 1)  # fetch one extra to detect next page
    results = (await session.execute(stmt)).scalars().all()
    has_next = len(results) > limit
    items = results[:limit]
    next_cursor = encode_cursor(items[-1].created_at, items[-1].identifier) if has_next else None
    return items, next_cursor
```

### Pattern 6: RFC 7807 Problem Details (per D-10)
**What:** All error responses follow RFC 7807 format with content-type `application/problem+json`.
**Example:**
```python
from fastapi import Request
from fastapi.responses import JSONResponse

class ProblemDetail(Exception):
    def __init__(self, status: int, title: str, detail: str,
                 type_uri: str = "about:blank", instance: str | None = None):
        self.status = status
        self.title = title
        self.detail = detail
        self.type_uri = type_uri
        self.instance = instance

async def problem_detail_handler(request: Request, exc: ProblemDetail):
    return JSONResponse(
        status_code=exc.status,
        content={
            "type": exc.type_uri,
            "title": exc.title,
            "status": exc.status,
            "detail": exc.detail,
            "instance": exc.instance or str(request.url),
        },
        media_type="application/problem+json",
    )

# Registration in app factory
app.add_exception_handler(ProblemDetail, problem_detail_handler)
```

### Anti-Patterns to Avoid
- **Fat API handlers:** Do NOT put validation, relation logic, or DB calls directly in route handlers. Use the service layer.
- **Blanket GIN index on JSONB:** Do NOT create `CREATE INDEX ... USING GIN (properties)` on the entities table. Use expression B-tree indexes on specific keys or `jsonb_path_ops` GIN for containment queries (see Pitfalls).
- **Synchronous database calls:** Do NOT use synchronous SQLAlchemy patterns. Always use `AsyncSession` and `await`.
- **Mutable Blueprint identifiers:** Identifiers are immutable after creation (D-04). Never allow renaming.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Database migrations | Manual SQL scripts | Alembic with async template | Auto-generation, rollback, version tracking, team-safe |
| Data validation | Custom dict validators | Pydantic v2 `create_model()` | Type coercion (D-02), nested validation, error messages |
| ASGI server | Custom server setup | Uvicorn | Production-proven, handles signals, reloading |
| OpenAPI docs | Manual spec writing | FastAPI's built-in `/docs` | Auto-generated from type hints (D-12) |
| Connection pooling | Manual connection management | SQLAlchemy's built-in pool | Handles recycling, overflow, pre-ping |
| JSON serialization | Custom encoders | Pydantic v2 `.model_dump(mode="json")` | Handles datetime, UUID, nested models |
| Environment config | Manual env parsing | pydantic-settings | Typed, validated, .env file support |

**Key insight:** The entire validation pipeline for dynamic Blueprint schemas maps directly to Pydantic v2's `create_model()` + custom validators. Do not build a custom JSON Schema validator -- Pydantic handles type coercion (D-02), required/optional fields, enum constraints, and format validation natively.

## Common Pitfalls

### Pitfall 1: JSONB GIN Index Misuse
**What goes wrong:** Creating a default GIN index on the properties JSONB column. The `->>` operator (most common query pattern) bypasses GIN indexes entirely, causing sequential scans.
**Why it happens:** Developers assume GIN indexes accelerate all JSONB queries. They only support containment operators (`@>`, `?`, `?|`, `?&`).
**How to avoid:** For Phase 1 (blueprints table), this is less critical since blueprint count is small. For future entity tables: use expression B-tree indexes on frequently queried keys, or `jsonb_path_ops` GIN with containment queries.
**Warning signs:** `EXPLAIN` shows sequential scans on JSONB queries.

### Pitfall 2: Blueprint Schema Evolution Breaking Entities
**What goes wrong:** Adding a required property to a blueprint invalidates all existing entities silently.
**Why it happens:** No migration strategy between schema versions.
**How to avoid:** Decision D-03 already addresses this -- allow schema changes, mark non-compliant entities with a flag. Implement this from day one: when a blueprint schema changes, the system does NOT retroactively validate existing entities but flags them.
**Warning signs:** Entities failing validation after blueprint updates.

### Pitfall 3: Reverse Relation Consistency
**What goes wrong:** Forward relation is created but reverse relation creation fails (e.g., target blueprint doesn't exist yet). System ends up with orphaned one-directional relations.
**Why it happens:** Relation creation is not atomic across both blueprints.
**How to avoid:** Wrap forward + reverse relation creation in a single database transaction. Validate target blueprint existence before creating the relation. For D-08 (circular mandatory relations), issue a warning but allow it.
**Warning signs:** Querying reverse relations returns empty results when forward relations exist.

### Pitfall 4: SQLAlchemy JSONB Mutation Tracking
**What goes wrong:** Modifying a JSONB field in-place (e.g., `blueprint.schema["properties"]["new_field"] = {...}`) does not trigger SQLAlchemy's change detection. The update is silently lost.
**Why it happens:** SQLAlchemy tracks column-level changes, not nested dict mutations.
**How to avoid:** Use `MutableDict.as_mutable(JSONB)` on JSONB columns, OR explicitly flag the column as modified: `flag_modified(blueprint, "schema")`. Alternatively, always replace the entire JSONB value rather than mutating in place.
**Warning signs:** Blueprint updates appear to succeed but changes are not persisted.

### Pitfall 5: Cascade Behavior Tested Only at Schema Level
**What goes wrong:** Cascade behaviors (D-05, D-07) are defined in Blueprint metadata but never actually enforced because the enforcement code is missing or only partially implemented.
**Why it happens:** Phase 1 defines the schema for cascade behaviors but entity deletion (where enforcement happens) is Phase 2. The planner must ensure Phase 1 builds the enforcement infrastructure even if entities don't exist yet.
**How to avoid:** Build the cascade enforcement logic as a service-layer function in Phase 1, tested with mock entities. Phase 2 integrates it into the entity deletion flow.
**Warning signs:** Entity deletion succeeds when RESTRICT should block it.

## Code Examples

### SQLAlchemy Blueprint Model
```python
# Source: Architecture doc section 2.4.1 + SQLAlchemy 2.0 patterns
from sqlalchemy import Column, String, Text, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass, Mapped, mapped_column
from sqlalchemy.ext.mutable import MutableDict
from datetime import datetime

class Base(DeclarativeBase):
    pass

class BlueprintModel(Base):
    __tablename__ = "blueprints"

    identifier: Mapped[str] = mapped_column(String(255), primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    schema_: Mapped[dict] = mapped_column(
        "schema", MutableDict.as_mutable(JSONB), nullable=False
    )
    relations: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    mirror_props: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    calc_props: Mapped[dict] = mapped_column(
        MutableDict.as_mutable(JSONB), nullable=False, server_default="{}"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
```

### Entity Relations Table (Junction Table)
```python
# Source: Architecture doc section 2.4.1
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
import uuid

class EntityRelationModel(Base):
    __tablename__ = "entity_relations"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    source_entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("entities.id", ondelete="CASCADE")
    )
    target_entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("entities.id", ondelete="CASCADE")
    )
    relation_id: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "source_entity_id", "target_entity_id", "relation_id",
            name="uq_entity_relation"
        ),
    )
```

### Alembic Async Setup
```python
# alembic/env.py -- async template
from alembic import context
from sqlalchemy.ext.asyncio import async_engine_from_config
import asyncio

def run_migrations_online():
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
    )
    async def do_run_migrations(connection):
        await connection.run_sync(do_run_migrations_sync)

    def do_run_migrations_sync(connection):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()

    async def run_async_migrations():
        async with connectable.connect() as connection:
            await do_run_migrations(connection)
        await connectable.dispose()

    asyncio.run(run_async_migrations())
```

### Reverse Relation Auto-Generation (per D-06)
```python
# Naming convention for auto-generated reverse relations
def generate_reverse_relation_name(
    source_blueprint: str,
    forward_relation_name: str,
    custom_reverse_name: str | None = None,
) -> str:
    """Generate reverse relation identifier.

    If custom name provided, use it. Otherwise auto-generate
    from source blueprint identifier.
    """
    if custom_reverse_name:
        return custom_reverse_name
    # Convention: "{source_blueprint}" as reverse name
    # e.g., microservice.deployed_in -> environment gets "microservice" reverse
    # If collision, append "_via_{forward_relation_name}"
    return source_blueprint
```

### Docker Compose (Phase 1 services)
```yaml
# docker-compose.yml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: context_lake
      POSTGRES_USER: context_lake
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U context_lake"]
      interval: 5s
      timeout: 5s
      retries: 5

  # Neo4j and Redis included for future phases but not required for Phase 1
  neo4j:
    image: neo4j:2025-community
    environment:
      NEO4J_AUTH: neo4j/dev_password
    ports:
      - "7474:7474"
      - "7687:7687"
    volumes:
      - neo4jdata:/data
    profiles: ["full"]  # only starts with --profile full

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    profiles: ["full"]

volumes:
  pgdata:
  neo4jdata:
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| SQLAlchemy 1.x sync sessions | SQLAlchemy 2.0 `AsyncSession` + `mapped_column` | 2023 (SA 2.0 release) | Use 2.0-style declarative, NOT legacy `Column()` |
| Pydantic v1 `create_model` | Pydantic v2 `create_model` with `ConfigDict` | 2023 (Pydantic v2) | 5-50x faster validation, different API |
| Alembic sync only | Alembic async template (`-t async`) | 2022 | Use `async_engine_from_config`, `connection.run_sync()` |
| `psycopg2` | `asyncpg` via `postgresql+asyncpg` | 2020+ | Fully async, 5x faster for simple queries |
| Manual JSONB dict tracking | `MutableDict.as_mutable(JSONB)` | Long-standing | Prevents silent update loss |

**Deprecated/outdated:**
- `Column()` declaration style: Use `mapped_column()` instead (SQLAlchemy 2.0)
- `declarative_base()`: Use `class Base(DeclarativeBase)` instead
- Pydantic v1 `validator` decorator: Use `field_validator` in v2
- Pydantic v1 `Config` inner class: Use `model_config = ConfigDict(...)` in v2

## Open Questions

1. **Entities table in Phase 1 scope?**
   - What we know: DMOD-09 says "System stores entities in PostgreSQL with JSONB properties column." The architecture doc includes the entities table DDL. But Phase 2 is "Entity Engine & API."
   - What's unclear: Should Phase 1 create the entities table via Alembic migration even though entity CRUD is Phase 2?
   - Recommendation: YES -- create the entities table and entity_relations junction table in Phase 1 migrations. The Blueprint relation and cascade logic needs these tables to reference. Phase 2 adds the CRUD API on top.

2. **Blueprint schema caching strategy (Claude's Discretion)**
   - What we know: Blueprints are read frequently (every entity validation). Blueprint count is expected to be small (10-100).
   - Recommendation: Use a simple in-process `dict` cache with TTL-based invalidation (60 seconds). No Redis needed for Phase 1. Invalidate on blueprint update/delete.

3. **Auto-generated reverse relation naming convention (Claude's Discretion)**
   - What we know: User can optionally provide a custom reverse name (D-06). System needs a default.
   - Recommendation: Default reverse relation name = source blueprint identifier. If collision, append `_via_{forward_relation_name}`. Example: `microservice.deployed_in -> environment` generates reverse `environment.microservice`. If `environment` already has a `microservice` reverse, name it `environment.microservice_via_deployed_in`.

4. **Python 3.14 compatibility**
   - What we know: The system has Python 3.14.3 installed. Stack research recommended 3.12+.
   - What's unclear: Whether all dependencies (asyncpg, SQLAlchemy, Pydantic) fully support 3.14.
   - Recommendation: Pin to Python 3.12 in pyproject.toml for safety. The system can run 3.14 but lock the project to a tested version. Use `uv python install 3.12` if needed.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python | Runtime | Yes | 3.14.3 | Pin to 3.12 in pyproject.toml |
| uv | Package management (D-14) | Yes | 0.10.9 | -- |
| Docker | PostgreSQL container (D-16) | Yes | 29.2.1 | -- |
| PostgreSQL | Data store | No (via Docker) | -- | docker compose up |
| Node.js | Frontend (Phase 8 only) | Yes | 25.8.0 | Not needed for Phase 1 |
| FastAPI | API framework | Yes (global) | 0.135.1 | Install in project venv |
| SQLAlchemy | ORM | Yes (global) | 2.0.48 | Install in project venv |
| asyncpg | DB driver | Yes (global) | 0.31.0 | Install in project venv |
| Alembic | Migrations | Yes (global) | 1.18.4 | Install in project venv |
| pytest | Testing | Yes (global) | 9.0.2 | Install in project venv |
| pytest-asyncio | Async tests | Yes (global, OLD) | 1.3.0 | Install latest in project venv |
| structlog | Logging | No | -- | Install in project venv |
| testcontainers | Integration tests | No | -- | Install in project venv |
| ruff | Linting | No | -- | Install in project venv |

**Missing dependencies with no fallback:**
- PostgreSQL must be available via Docker (`docker compose up postgres`). No local install detected.

**Missing dependencies with fallback:**
- structlog, testcontainers, ruff: Install via `uv add` during project setup

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio (latest) |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] (Wave 0) |
| Quick run command | `cd backend && uv run pytest tests/ -x --tb=short -q` |
| Full suite command | `cd backend && uv run pytest tests/ -v --tb=long` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DMOD-01 | Blueprint CRUD via API | integration | `uv run pytest tests/test_blueprints/test_api.py -x` | No -- Wave 0 |
| DMOD-02 | Property types (string, number, bool, array, object, url, email, datetime, markdown, user, team, enum) | unit | `uv run pytest tests/test_blueprints/test_service.py::test_property_types -x` | No -- Wave 0 |
| DMOD-03 | Relations (single/many, required/optional) | unit + integration | `uv run pytest tests/test_relations/test_service.py -x` | No -- Wave 0 |
| DMOD-04 | Auto-generated reverse relations | unit | `uv run pytest tests/test_relations/test_service.py::test_reverse_relations -x` | No -- Wave 0 |
| DMOD-05 | Cascade behavior enforcement (CASCADE, SET NULL, RESTRICT, DETACH) | integration | `uv run pytest tests/test_relations/test_service.py::test_cascade -x` | No -- Wave 0 |
| DMOD-09 | PostgreSQL JSONB persistence | integration | `uv run pytest tests/test_blueprints/test_models.py -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && uv run pytest tests/ -x --tb=short -q`
- **Per wave merge:** `cd backend && uv run pytest tests/ -v --tb=long`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `backend/pyproject.toml` -- project setup with pytest config section
- [ ] `backend/tests/conftest.py` -- async DB fixtures (testcontainers PostgreSQL), HTTPX async test client
- [ ] `backend/tests/test_blueprints/test_api.py` -- covers DMOD-01
- [ ] `backend/tests/test_blueprints/test_service.py` -- covers DMOD-02
- [ ] `backend/tests/test_blueprints/test_models.py` -- covers DMOD-09
- [ ] `backend/tests/test_relations/test_service.py` -- covers DMOD-03, DMOD-04, DMOD-05
- [ ] Framework install: `uv add --dev pytest pytest-asyncio httpx testcontainers`

## Sources

### Primary (HIGH confidence)
- Architecture document (`idp-architecture.docx`) -- Sections 2.1 (Dynamic Schema Registry), 2.2 (Relation Engine), 2.4.1 (PostgreSQL DDL) -- direct source for table schemas, property types, relation types, cascade behaviors
- `.planning/research/STACK.md` -- Technology stack decisions with version pinning
- `.planning/research/ARCHITECTURE.md` -- Component boundaries, layered architecture pattern
- `.planning/research/PITFALLS.md` -- JSONB GIN index traps, schema validation gaps
- [Pydantic v2 Dynamic Models](https://docs.pydantic.dev/latest/examples/dynamic_models/) -- `create_model()` API
- [SQLAlchemy 2.0 PostgreSQL JSONB](https://docs.sqlalchemy.org/en/21/dialects/postgresql.html) -- JSONB column types, GIN indexes
- [Alembic Cookbook - Async](https://alembic.sqlalchemy.org/en/latest/cookbook.html) -- Async migration template

### Secondary (MEDIUM confidence)
- [FastAPI cursor-based pagination with SQLAlchemy](https://www.slingacademy.com/article/fastapi-sqlalchemy-using-cursor-based-pagination/) -- keyset pagination patterns
- [fastapi-rfc7807 GitHub](https://github.com/vapor-ware/fastapi-rfc7807) -- RFC 7807 middleware for FastAPI
- [Async SQLAlchemy best practices](https://medium.com/@Nexumo_/async-sqlalchemy-without-the-mess-b7bedc92e95d) -- session management patterns
- [JSONB GIN index performance](https://dev.to/polliog/postgresql-jsonb-gin-indexes-why-your-queries-are-slow-and-how-to-fix-them-12a0) -- operator compatibility

### Tertiary (LOW confidence)
- Python 3.14 compatibility with asyncpg/SQLAlchemy -- not verified against official support matrices; recommend pinning to 3.12

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all packages verified installed, versions confirmed against PyPI, architecture doc and stack research align
- Architecture: HIGH -- architecture doc provides exact DDL and JSON structures; layered pattern is well-established
- Pitfalls: HIGH -- JSONB indexing, mutation tracking, and schema evolution pitfalls are well-documented across multiple sources
- Dynamic validation: HIGH -- Pydantic v2 `create_model()` is official API, documented with examples

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable domain, no fast-moving dependencies)
