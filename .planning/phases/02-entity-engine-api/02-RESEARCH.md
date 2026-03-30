# Phase 2: Entity Engine & API - Research

**Researched:** 2026-03-30
**Domain:** Entity CRUD with schema validation, REST API, JWT authentication, search
**Confidence:** HIGH

## Summary

Phase 2 builds the entity layer on top of Phase 1's blueprint foundation. The core work is: (1) Entity CRUD with dynamic schema validation against blueprints, (2) REST API endpoints for entities, relations, and search, (3) JWT authentication protecting all endpoints, and (4) owner enforcement as a required relation on every entity.

The existing codebase provides strong patterns to follow. Phase 1 established the domain module structure (models/schemas/repository/service/router), dependency injection via FastAPI Depends(), cursor-based pagination, RFC 7807 errors, and the `BlueprintValidator.build_validator_model()` function that was explicitly built for Phase 2's entity validation. The EntityRepository and EntityService already exist with CRUD and cascade deletion logic -- Phase 2 extends them with list/update/search operations, schemas, and the router layer.

A significant finding: the STACK.md recommends `python-jose[cryptography]` + `passlib[bcrypt]` for auth, but both packages are effectively unmaintained. FastAPI's official documentation has been updated (PR #11589) to recommend `PyJWT` + `pwdlib[argon2]` instead. This research recommends the modern stack since we are greenfield.

**Primary recommendation:** Follow the exact BlueprintRouter pattern for EntityRouter, use `build_validator_model()` for property validation on writes, add JWT auth as a FastAPI dependency that wraps all routes, and use `PyJWT` + `pwdlib[argon2]` instead of the stale packages in STACK.md.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- HS256 symmetric JWT -- simpler for single-org, secret-based signing
- 24-hour token expiry -- balance between security and UX for internal tool
- FastAPI Depends() pattern with a `get_current_user` dependency injected into all routes
- Simple users table with email + bcrypt password hash -- minimal for v1
- Entity creation rejected if no owner specified -- owner is a required field
- Owner field is an array of team identifiers (matches architecture doc's `team VARCHAR(255)[]`)
- Teams are entities (blueprint type "team") -- the catalog is self-referential, teams live in the same entity system
- POST /v1/entities/search with JSON filter body -- matches architecture doc pattern
- Property-based filters + text search on title/identifier combined
- Cross-blueprint search by default -- search across all blueprints, with optional blueprint filter parameter
- Cursor-based pagination (D-09)
- RFC 7807 error format (D-10)
- Upsert pattern with ?upsert=true (D-11)
- Auto-generated OpenAPI docs (D-12)
- Strict validation with type coercion (D-02)
- Domain-based module organization (D-13)

### Claude's Discretion
- JWT secret key management (env var vs config)
- Password hashing rounds
- Search result scoring/ranking approach
- Entity update merge strategy (partial vs full replace)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| DMOD-06 | User can create, read, update, and delete entities conforming to blueprint schemas | EntityRepository already has create/get_by_id/delete; needs list, update, get_by_identifier, upsert. EntityService needs CRUD orchestration. EntityRouter follows BlueprintRouter pattern. |
| DMOD-07 | System validates entity properties against blueprint schema on every write | `build_validator_model()` in `blueprints/validator.py` already converts blueprint schemas to Pydantic models. Call on create and update. |
| DMOD-08 | Every entity has an owner (team or user) as a required relation | Owner is an array of team identifiers on the entity. Service layer rejects creates/updates without owner. Teams are entities of blueprint type "team" -- self-referential catalog. |
| APUI-01 | REST API exposes endpoints for Blueprint CRUD, Entity CRUD, Relations, and Search | Blueprint CRUD exists. Add Entity CRUD router, Relations management endpoints, and POST /v1/entities/search. |
| APUI-02 | JWT-based authentication protects all API endpoints | New auth module with PyJWT + pwdlib, users table, token endpoint, get_current_user dependency on all routes. |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

- GSD Workflow Enforcement: Before using Edit, Write, or other file-changing tools, start work through a GSD command
- Database: PostgreSQL + JSONB for entity/blueprint storage, Neo4j for graph traversal -- dual store architecture
- Connector pattern: Plugin architecture with base class
- Use `/gsd:quick` for small fixes, `/gsd:debug` for bugs, `/gsd:execute-phase` for planned phase work

## Standard Stack

### Core (existing from Phase 1)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.135.1+ | REST API framework | Already installed, async-native, auto OpenAPI docs |
| Pydantic | 2.12.x | Schema validation, request/response models | Already installed, `create_model()` for dynamic validation |
| SQLAlchemy | 2.0.48 | ORM / async query builder | Already installed, JSONB operators, AsyncSession |
| asyncpg | 0.31.x | Async PostgreSQL driver | Already installed via `postgresql+asyncpg` |

### New for Phase 2
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyJWT | 2.12.x | JWT token creation and verification | Actively maintained, FastAPI official recommendation (replaces python-jose). HS256 signing for symmetric JWT. |
| pwdlib[argon2] | 0.3.x | Password hashing | FastAPI official recommendation (replaces passlib). Supports Argon2 (recommended), bcrypt, scrypt. Modern, maintained. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| PyJWT | python-jose[cryptography] | python-jose last released 2021, effectively abandoned. STACK.md recommends it but FastAPI docs moved away. PyJWT is actively maintained (2.12.1, March 2026). |
| pwdlib[argon2] | passlib[bcrypt] | passlib last released 2020, has compatibility issues with bcrypt 5.0. STACK.md recommends it but it is unmaintained. pwdlib is the modern replacement recommended by FastAPI. |
| Argon2 (hashing algorithm) | bcrypt | CONTEXT.md says "bcrypt password hash" but Argon2 is the recommended modern algorithm. Since CONTEXT.md says "simple users table with email + bcrypt password hash" this is a locked decision -- use pwdlib with bcrypt backend: `pwdlib[bcrypt]` instead of `pwdlib[argon2]`. |

**IMPORTANT NOTE on password hashing:** The user locked "bcrypt password hash" in CONTEXT.md decisions. Use `pwdlib[bcrypt]` (not argon2) to honor this constraint while still using the modern pwdlib library instead of unmaintained passlib.

**Installation:**
```bash
pip install pyjwt "pwdlib[bcrypt]"
```

Or add to pyproject.toml:
```toml
"pyjwt>=2.12.0,<3.0.0",
"pwdlib[bcrypt]>=0.3.0,<1.0.0",
```

## Architecture Patterns

### New Module Structure
```
backend/src/context_lake/
  auth/
    __init__.py
    models.py          # UserModel (SQLAlchemy)
    schemas.py         # Token, TokenData, UserCreate, UserResponse
    service.py         # AuthService (password verify, token create)
    router.py          # POST /v1/auth/token
    dependencies.py    # get_current_user dependency
  entities/
    __init__.py
    models.py          # EntityModel (exists)
    schemas.py         # EntityCreate, EntityUpdate, EntityResponse, SearchRequest (NEW)
    repository.py      # EntityRepository (exists, needs list/update/search)
    service.py         # EntityService (exists, needs full CRUD + validation)
    router.py          # EntityRouter (NEW)
  relations/
    __init__.py
    models.py          # EntityRelationModel (exists)
    schemas.py         # RelationCreate, RelationResponse (NEW)
    router.py          # RelationRouter (NEW)
  search/
    __init__.py
    schemas.py         # SearchRequest, SearchFilter (NEW)
    service.py         # SearchService (NEW)
    router.py          # POST /v1/entities/search (NEW)
```

### Pattern 1: JWT Authentication Dependency
**What:** A `get_current_user` FastAPI dependency that extracts and validates JWT from Bearer token
**When to use:** Every protected endpoint (all endpoints in this phase)
**Example:**
```python
# auth/dependencies.py
# Source: FastAPI official docs (https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
import jwt
from jwt.exceptions import InvalidTokenError
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

from context_lake.auth.service import AuthService
from context_lake.config import settings

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

async def get_current_user(
    token: str = Depends(oauth2_scheme),
    auth_service: AuthService = Depends(get_auth_service),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])
        email: str | None = payload.get("sub")
        if email is None:
            raise credentials_exception
    except InvalidTokenError:
        raise credentials_exception
    user = await auth_service.get_user_by_email(email)
    if user is None:
        raise credentials_exception
    return user
```

### Pattern 2: Entity Schema Validation on Write
**What:** Use `build_validator_model()` to validate entity properties against blueprint schema
**When to use:** On entity create and update
**Example:**
```python
# entities/service.py
from context_lake.blueprints.validator import build_validator_model

async def _validate_properties(self, blueprint_id: str, properties: dict) -> dict:
    """Validate entity properties against blueprint schema (DMOD-07)."""
    blueprint = await self.blueprint_repo.get_by_identifier(blueprint_id)
    if blueprint is None:
        raise NotFound(detail=f"Blueprint '{blueprint_id}' not found")

    validator_model = build_validator_model(blueprint.schema_)
    try:
        validated = validator_model(**properties)
        return validated.model_dump()  # Returns coerced values (D-02)
    except PydanticValidationError as e:
        raise ValidationError(detail=str(e))
```

### Pattern 3: Entity Router Following Blueprint Pattern
**What:** Entity CRUD endpoints nested under blueprints, same pagination/error patterns
**When to use:** All entity endpoints
**Example:**
```python
# entities/router.py
router = APIRouter(
    prefix="/api/v1/blueprints/{blueprint_id}/entities",
    tags=["entities"],
)

@router.post("", response_model=EntityResponse, status_code=201)
async def create_entity(
    blueprint_id: str,
    data: EntityCreate,
    response: Response,
    upsert: bool = Query(False),
    current_user: UserModel = Depends(get_current_user),
    service: EntityService = Depends(get_entity_service),
):
    ...
```

### Pattern 4: Search Endpoint
**What:** POST /v1/entities/search with JSON filter body for cross-blueprint search
**When to use:** Search across entities
**Example:**
```python
# search/router.py
router = APIRouter(prefix="/api/v1/entities", tags=["search"])

@router.post("/search", response_model=PaginatedResponse[EntityResponse])
async def search_entities(
    filters: SearchRequest,
    current_user: UserModel = Depends(get_current_user),
    service: SearchService = Depends(get_search_service),
):
    ...

# search/schemas.py
class PropertyFilter(BaseModel):
    field: str
    operator: str = "eq"  # eq, neq, contains, gt, lt, in
    value: Any

class SearchRequest(BaseModel):
    query: str | None = None  # text search on title/identifier
    blueprint: str | None = None  # optional blueprint filter
    filters: list[PropertyFilter] = []
    cursor: str | None = None
    limit: int = Field(25, ge=1, le=100)
```

### Pattern 5: Owner Enforcement
**What:** Reject entity creation/update without owner
**When to use:** Every entity write
**Example:**
```python
# In EntityService.create()
if not data.owner or len(data.owner) == 0:
    raise ValidationError(detail="Entity must have at least one owner (DMOD-08)")
```

### Anti-Patterns to Avoid
- **Middleware-based auth instead of dependency injection:** FastAPI Depends() is more testable and provides better OpenAPI docs. CONTEXT.md locks this pattern.
- **Validating properties in the repository layer:** Validation belongs in the service layer where blueprint lookups happen. Repository is pure data access.
- **Storing owner as a separate column vs using the relation system:** CONTEXT.md says owner is an array of team identifiers on the entity. The EntityModel already has a `team` column (String(255), nullable). This needs to be changed to support arrays -- or owner can be stored in properties/relations. Need to align with the architecture doc's `team VARCHAR(255)[]` pattern.
- **Global middleware blocking unauthenticated requests:** Use per-route dependency injection. The `/api/v1/auth/token` endpoint must remain public.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT token creation/verification | Custom crypto | PyJWT `jwt.encode()` / `jwt.decode()` | Timing attacks, algorithm confusion attacks, claim validation edge cases |
| Password hashing | Manual bcrypt calls | pwdlib `PasswordHash(schemes=["bcrypt"])` | Salt management, timing-safe comparison, version migration support |
| OAuth2 Bearer scheme extraction | Manual header parsing | FastAPI's `OAuth2PasswordBearer` | Handles missing/malformed headers, integrates with OpenAPI docs |
| Request validation | Manual dict checking | Pydantic BaseModel + `build_validator_model()` | Type coercion (D-02), detailed error messages, nested validation |
| JSONB property filtering | Raw SQL string concatenation | SQLAlchemy JSONB operators (`col["key"].astext`, `.contains()`) | SQL injection prevention, dialect-aware rendering |

**Key insight:** The auth layer has subtle security requirements (timing-safe comparison, algorithm verification, proper error handling) that are easy to get wrong. Use established libraries and follow FastAPI's official patterns exactly.

## Common Pitfalls

### Pitfall 1: EntityModel.team Column Is String, Not Array
**What goes wrong:** CONTEXT.md says owner is `team VARCHAR(255)[]` (array), but the existing EntityModel has `team: Mapped[str | None] = mapped_column(String(255), nullable=True)` -- a single nullable string, not an array.
**Why it happens:** Phase 1 created a minimal entity model for cascade testing. The owner-as-array requirement was not yet in scope.
**How to avoid:** Add an Alembic migration to change the `team` column. For PostgreSQL, use `ARRAY(String(255))`. For SQLite test compatibility, consider storing as JSON array or handling differently in tests.
**Warning signs:** Entity creation succeeds but only stores one owner instead of multiple.

### Pitfall 2: SQLite Test Incompatibility with PostgreSQL ARRAY Type
**What goes wrong:** Tests use SQLite via aiosqlite. PostgreSQL ARRAY type has no SQLite equivalent. The existing conftest.py already handles JSONB->JSON and UUID->VARCHAR(36) compilation, but ARRAY needs similar treatment.
**Why it happens:** SQLite is used for tests to avoid Docker dependency (Phase 1 decision D-16 establishes Docker for dev, not tests).
**How to avoid:** Either (a) add a SQLite compiler for ARRAY that renders as JSON, or (b) store owner as JSONB array instead of PostgreSQL ARRAY. Option (b) is simpler and avoids the type mismatch entirely -- use `MutableList.as_mutable(JSONB)` for the owner column.
**Warning signs:** Tests fail with "ARRAY type not supported" errors.

### Pitfall 3: Circular Import with Auth Dependencies
**What goes wrong:** `get_current_user` needs `AuthService` which needs `get_session` from database.py. If auth module imports from entities or blueprints at module level, circular imports occur.
**Why it happens:** FastAPI dependency injection resolves at request time, but Python imports happen at module load time.
**How to avoid:** Keep auth module self-contained. Use FastAPI's Depends() for cross-module dependencies. Import services inside dependency functions, not at module top level.
**Warning signs:** `ImportError: cannot import name 'X' from partially initialized module`.

### Pitfall 4: Unauthenticated Token Endpoint
**What goes wrong:** The `/api/v1/auth/token` endpoint must be publicly accessible (no JWT required), but if auth is applied globally, it blocks login.
**Why it happens:** Over-eager auth implementation.
**How to avoid:** Auth is applied per-route via `Depends(get_current_user)`, not as middleware. The token endpoint simply does not include this dependency.
**Warning signs:** 401 on the login endpoint itself.

### Pitfall 5: Search on JSONB Without Indexes
**What goes wrong:** Property-based search on JSONB fields is slow without GIN indexes.
**Why it happens:** JSONB is flexible but requires explicit indexing for query performance.
**How to avoid:** Add GIN index on `entities.properties` column: `Index('ix_entity_properties_gin', EntityModel.properties, postgresql_using='gin')`. Also add indexes on `entities.title` and `entities.identifier` for text search.
**Warning signs:** Search queries are slow (>100ms) even with small datasets.

### Pitfall 6: build_validator_model() With Enum Returns Enum Objects
**What goes wrong:** When validating properties with enum constraints, the Pydantic model returns Python Enum objects, not plain strings. Storing these in JSONB fails or produces unexpected results.
**Why it happens:** `build_validator_model()` creates a Python Enum class for enum-constrained fields. Pydantic validates input against the enum but returns the Enum member, not its `.value`.
**How to avoid:** After validation, call `model_dump(mode='json')` on the validated model to serialize enum values back to plain strings before storing in JSONB.
**Warning signs:** Entity properties contain `{"status": "StatusEnum.active"}` instead of `{"status": "active"}`.

## Code Examples

### JWT Secret Key Configuration
```python
# config.py -- add to existing Settings class
# Source: FastAPI official JWT tutorial pattern
class Settings(BaseSettings):
    # ... existing settings ...
    jwt_secret_key: str = "CHANGE-ME-IN-PRODUCTION"  # env: JWT_SECRET_KEY
    jwt_algorithm: str = "HS256"
    jwt_expire_hours: int = 24

    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8")
```

### User Model
```python
# auth/models.py
import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, String, Boolean, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column
from context_lake.database import Base

def _utcnow() -> datetime:
    return datetime.now(timezone.utc)

class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, server_default=func.now())
```

### Password Hashing with pwdlib (bcrypt backend)
```python
# auth/service.py
# Source: FastAPI official JWT tutorial, adapted for bcrypt per CONTEXT.md
from pwdlib import PasswordHash

password_hash = PasswordHash((PasswordHash.recommended().schemes[0],))
# Or explicitly for bcrypt:
from pwdlib.hashers.bcrypt import BcryptHasher
password_hash = PasswordHash((BcryptHasher(),))

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)

def hash_password(password: str) -> str:
    return password_hash.hash(password)
```

### Search Query Building with JSONB Operators
```python
# search/service.py
from sqlalchemy import or_, cast, String
from sqlalchemy.dialects.postgresql import JSONB

def _build_search_query(self, base_query, filters: SearchRequest):
    stmt = base_query

    # Blueprint filter
    if filters.blueprint:
        stmt = stmt.where(EntityModel.blueprint_id == filters.blueprint)

    # Text search on title/identifier
    if filters.query:
        pattern = f"%{filters.query}%"
        stmt = stmt.where(
            or_(
                EntityModel.title.ilike(pattern),
                EntityModel.identifier.ilike(pattern),
            )
        )

    # Property filters
    for f in filters.filters:
        if f.operator == "eq":
            stmt = stmt.where(
                EntityModel.properties[f.field].astext == str(f.value)
            )
        elif f.operator == "contains":
            stmt = stmt.where(
                EntityModel.properties[f.field].astext.ilike(f"%{f.value}%")
            )
        # ... other operators

    return stmt
```

### Entity Owner as JSONB Array (Recommended Over PostgreSQL ARRAY)
```python
# Modify entities/models.py -- change team column
# Use JSONB instead of ARRAY for SQLite test compatibility
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.mutable import MutableList

class EntityModel(Base):
    __tablename__ = "entities"
    # ... existing fields ...
    # CHANGED: from String(255) nullable to JSONB array, required
    owner: Mapped[list] = mapped_column(
        MutableList.as_mutable(JSONB),
        nullable=False,
        server_default="[]",
    )
```

### Registering Auth Dependency on Existing Blueprint Routes
```python
# main.py -- updated create_app()
from context_lake.auth.dependencies import get_current_user

def create_app() -> FastAPI:
    app = FastAPI(...)
    app.add_exception_handler(ProblemDetail, problem_detail_handler)

    # Auth routes (public)
    from context_lake.auth.router import router as auth_router
    app.include_router(auth_router)

    # Protected routes -- add auth dependency at router level
    from context_lake.blueprints.router import router as blueprint_router
    from context_lake.entities.router import router as entity_router
    from context_lake.search.router import router as search_router

    # Option 1: Add dependency to each router
    app.include_router(blueprint_router, dependencies=[Depends(get_current_user)])
    app.include_router(entity_router, dependencies=[Depends(get_current_user)])
    app.include_router(search_router, dependencies=[Depends(get_current_user)])

    return app
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| python-jose[cryptography] 3.3.x | PyJWT 2.12.x | FastAPI docs PR #11589 (2025) | python-jose abandoned since 2021, use PyJWT for JWT |
| passlib[bcrypt] 1.7.x | pwdlib 0.3.x | FastAPI docs update 2025 | passlib unmaintained since 2020, incompatible with bcrypt 5.0 |
| OAuth2PasswordRequestForm only | OAuth2PasswordBearer + custom scheme | Ongoing | Bearer token pattern is standard for API auth |

**Deprecated/outdated:**
- `python-jose`: Last release 2021, known security advisory, FastAPI docs moved away
- `passlib`: Last release 2020, compatibility issues with modern bcrypt, no Python 3.12+ testing

## Open Questions

1. **Owner column migration strategy**
   - What we know: EntityModel.team is currently `String(255), nullable=True`. Needs to become a non-nullable array of team identifiers.
   - What's unclear: Whether to rename `team` to `owner` or keep `team`. Whether to use JSONB array (SQLite compatible) or PostgreSQL ARRAY (requires test workaround).
   - Recommendation: Rename to `owner`, use JSONB array for SQLite test compatibility. Add Alembic migration.

2. **Existing blueprint routes need auth retrofit**
   - What we know: Blueprint CRUD routes from Phase 1 have no auth. All endpoints need JWT protection per APUI-02.
   - What's unclear: Whether to modify existing router.py or wrap at app level via `dependencies=[Depends(get_current_user)]`.
   - Recommendation: Use `app.include_router(router, dependencies=[Depends(get_current_user)])` in main.py to add auth without modifying existing route code.

3. **Search ranking/scoring**
   - What we know: CONTEXT.md puts this in "Claude's Discretion". Need text search on title/identifier + property filters.
   - What's unclear: Whether simple ILIKE is sufficient or if full-text search (tsvector) is needed.
   - Recommendation: Start with ILIKE for v1. Simple, works with SQLite tests. Upgrade to tsvector later if performance requires it.

4. **Entity update merge strategy**
   - What we know: CONTEXT.md puts this in "Claude's Discretion". PUT vs PATCH semantics.
   - What's unclear: Whether properties should be fully replaced or merged on update.
   - Recommendation: Use PUT semantics (full replace of provided fields, null fields unchanged) matching the existing BlueprintUpdate pattern. This is the established codebase convention.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 0.24.x |
| Config file | `backend/pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `cd backend && python -m pytest tests/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DMOD-06 | Entity CRUD (create, read, update, delete) | integration | `python -m pytest tests/test_entities/test_api.py -x` | No -- Wave 0 |
| DMOD-07 | Schema validation on entity write | unit + integration | `python -m pytest tests/test_entities/test_validation.py -x` | No -- Wave 0 |
| DMOD-08 | Owner required on entity | integration | `python -m pytest tests/test_entities/test_owner.py -x` | No -- Wave 0 |
| APUI-01 | REST API endpoints (Blueprint+Entity+Relation+Search) | integration | `python -m pytest tests/test_entities/test_api.py tests/test_search/test_api.py -x` | No -- Wave 0 |
| APUI-02 | JWT auth on all endpoints, 401 for unauthenticated | integration | `python -m pytest tests/test_auth/ -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -v`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_auth/__init__.py` + `tests/test_auth/test_api.py` -- covers APUI-02 (JWT token endpoint, 401 rejection)
- [ ] `tests/test_entities/test_api.py` -- covers DMOD-06, APUI-01 (entity CRUD endpoints)
- [ ] `tests/test_entities/test_validation.py` -- covers DMOD-07 (schema validation)
- [ ] `tests/test_entities/test_owner.py` -- covers DMOD-08 (owner enforcement)
- [ ] `tests/test_search/__init__.py` + `tests/test_search/test_api.py` -- covers APUI-01 (search endpoint)
- [ ] `tests/conftest.py` update -- add auth fixtures (test user, auth headers, authenticated client)
- [ ] New dependencies: `pip install pyjwt "pwdlib[bcrypt]"` -- add to pyproject.toml

## Sources

### Primary (HIGH confidence)
- FastAPI official JWT tutorial: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/ -- PyJWT + pwdlib pattern, get_current_user dependency
- Existing codebase: `backend/src/context_lake/blueprints/router.py` -- established CRUD pattern
- Existing codebase: `backend/src/context_lake/blueprints/validator.py` -- build_validator_model() for entity validation
- Existing codebase: `backend/src/context_lake/entities/repository.py` -- EntityRepository with CRUD operations
- Existing codebase: `backend/src/context_lake/entities/service.py` -- EntityService with cascade deletion

### Secondary (MEDIUM confidence)
- PyJWT PyPI: https://pypi.org/project/PyJWT/ -- version 2.12.1 (March 2026)
- pwdlib PyPI: https://pypi.org/project/pwdlib/ -- version 0.3.0
- FastAPI docs PR #11589: https://github.com/fastapi/fastapi/pull/11589 -- updated JWT tutorial to use PyJWT
- Architecture document (idp-architecture.docx) -- sections 2 (Data Model Engine), 7.1 (REST API Design)

### Tertiary (LOW confidence)
- passlib/bcrypt compatibility: https://github.com/pypi/warehouse/issues/15454 -- passlib maintenance concerns
- python-jose maintenance: https://github.com/fastapi/fastapi/discussions/9587 -- community discussion on abandonment

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- existing codebase patterns are clear, new libraries verified against official docs
- Architecture: HIGH -- follows established Phase 1 patterns exactly, well-documented codebase
- Pitfalls: HIGH -- identified from direct codebase analysis (EntityModel.team type mismatch, SQLite ARRAY issue)
- Auth stack: MEDIUM -- PyJWT + pwdlib are current recommendations but diverge from STACK.md; verified against FastAPI official docs

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable domain, no fast-moving dependencies)
