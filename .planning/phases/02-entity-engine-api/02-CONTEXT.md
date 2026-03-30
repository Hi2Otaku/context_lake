# Phase 2: Entity Engine & API - Context

**Gathered:** 2026-03-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Entity CRUD with schema validation, REST API endpoints for all resources (Blueprints, Entities, Relations, Search), JWT authentication, and owner enforcement. Builds on Phase 1's Blueprint models, EntityRepository, EntityService, and existing API patterns.

</domain>

<decisions>
## Implementation Decisions

### JWT Authentication
- HS256 symmetric JWT — simpler for single-org, secret-based signing
- 24-hour token expiry — balance between security and UX for internal tool
- FastAPI Depends() pattern with a `get_current_user` dependency injected into all routes
- Simple users table with email + bcrypt password hash — minimal for v1

### Entity-Owner Relationship
- Entity creation rejected if no owner specified — owner is a required field
- Owner field is an array of team identifiers (matches architecture doc's `team VARCHAR(255)[]`)
- Teams are entities (blueprint type "team") — the catalog is self-referential, teams live in the same entity system

### Search API Design
- POST /v1/entities/search with JSON filter body — matches architecture doc pattern
- Property-based filters + text search on title/identifier combined
- Cross-blueprint search by default — search across all blueprints, with optional blueprint filter parameter

### Carried from Phase 1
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture Specification
- `idp-architecture.docx` — Sections 2 (Data Model Engine), 7.1 (REST API Design), 7.2 (RBAC) are directly relevant. Contains API endpoint table, entity CRUD patterns, search/filtering spec.

### Existing Codebase (Phase 1 output)
- `backend/src/context_lake/blueprints/router.py` — Existing API pattern to follow for entity routes
- `backend/src/context_lake/blueprints/service.py` — Service layer pattern with repository injection
- `backend/src/context_lake/entities/repository.py` — Entity data access layer (already exists from gap closure)
- `backend/src/context_lake/entities/service.py` — Entity service with cascade deletion (already exists)
- `backend/src/context_lake/pagination.py` — Cursor pagination implementation to reuse
- `backend/src/context_lake/exceptions.py` — RFC 7807 error handling to reuse

### Research
- `.planning/research/STACK.md` — Technology stack (FastAPI, Pydantic 2, asyncpg)
- `.planning/phases/01-data-model-foundation/01-RESEARCH.md` — Phase 1 research with implementation details

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `BlueprintRouter` pattern: FastAPI router with CRUD + upsert, cursor pagination, RFC 7807 errors
- `EntityRepository`: async CRUD already implemented (get_by_id, create, delete, relation queries)
- `EntityService.delete_entity()`: cascade behavior enforcement already implemented
- `BlueprintValidator.build_validator_model()`: dynamic Pydantic model builder for schema validation
- `CursorPagination`: cursor-based pagination utility
- `conftest.py`: test fixtures with async SQLite session

### Established Patterns
- Domain modules: each domain has models.py, schemas.py, repository.py, service.py, router.py
- Dependency injection via FastAPI Depends()
- Async SQLAlchemy sessions via get_session()

### Integration Points
- Entity router registers at /api/v1/blueprints/{blueprint_id}/entities (nested under blueprints)
- Auth middleware wraps all existing and new routes
- Search endpoint at /api/v1/entities/search (cross-blueprint)

</code_context>

<specifics>
## Specific Ideas

- Follow the exact same pattern as BlueprintRouter for EntityRouter — same error handling, same pagination, same OpenAPI docs
- Entity validation should use BlueprintValidator.build_validator_model() to validate entity properties against the blueprint schema

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-entity-engine-api*
*Context gathered: 2026-03-30*
