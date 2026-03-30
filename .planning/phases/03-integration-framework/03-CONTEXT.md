# Phase 3: Integration Framework - Context

**Gathered:** 2026-03-30
**Status:** Ready for planning

<domain>
## Phase Boundary

Plugin-based connector architecture that fetches data from external systems, transforms it via JQ mappings, and upserts entities into the catalog. Includes: connector base class with lifecycle hooks, JQ mapping engine, full sync mode, incremental polling mode, Celery + Redis infrastructure, integration/mapping CRUD API, and a mock connector for end-to-end validation. Does NOT include specific real connectors (GitLab, GitHub, K8s — those are Phases 4-5).

</domain>

<decisions>
## Implementation Decisions

### Connector Execution Model
- **D-01:** Celery workers with Redis broker for background sync execution. Workers run in Docker containers to avoid Windows compatibility issues. Full Celery setup in this phase (not deferred).
- **D-02:** REST API endpoints to trigger syncs — POST /api/v1/integrations/{id}/sync for full sync, POST .../sync/incremental for delta. Returns a sync run ID for status polling.
- **D-03:** Integration configs stored in PostgreSQL table — connector type, credentials, target blueprint, schedule, enabled/disabled flag. Manageable via REST API.
- **D-04:** Credentials encrypted at rest using application-level encryption (Fernet/AES) before database storage. Decrypted only when running a sync.
- **D-05:** Phase 3 includes a mock/demo connector that generates fake entities to validate the full pipeline (fetch -> map -> upsert) end-to-end. Also used for integration tests.

### JQ Mapping Configuration
- **D-06:** Mappings stored in PostgreSQL (consistent with DB-stored connector configs). Editable via API at runtime.
- **D-07:** Per-connector-type default mappings with per-instance overrides. Reduces duplication while allowing customization for different orgs/environments.
- **D-08:** Mapping validation on save — run mapping against sample data and validate output against target blueprint schema before persisting. Catches errors before sync runs.

### Sync State & Incremental Tracking
- **D-09:** Sync state stored in PostgreSQL — dedicated sync_runs table tracking each run's status, start/end time, entities processed, errors. Connector cursor/timestamp state stored in the integration config row.
- **D-10:** Timestamp-based incremental sync — track 'updated_since' per source kind. Connector base class manages last successful sync time. Works with GitLab, GitHub, K8s APIs.

### Error Handling & Resilience
- **D-11:** Partial failure tolerance — process all entities, collect per-entity errors, commit successful ones. Sync run marked 'completed_with_errors' with error details queryable from sync_runs.
- **D-12:** Rate limiting via header inspection (X-RateLimit-Remaining, Retry-After) + exponential backoff with jitter on 429 responses. Built into the connector base class HTTP client.
- **D-13:** REST polling for sync observability — GET /api/v1/integrations/{id}/sync-runs/{run_id} for status/progress/errors. No SSE/WebSocket in this phase.

### Carried from Prior Phases
- Upsert pattern with ?upsert=true (Phase 1, D-11) — connectors use existing entity upsert
- Domain-based module organization (Phase 1, D-13) — integrations/ module
- Strict validation with type coercion (Phase 1, D-02) — connector-produced entities validated like any other
- Cursor-based pagination (Phase 1, D-09) — for listing integrations, sync runs, mappings
- RFC 7807 error format (Phase 1, D-10) — all new endpoints follow same pattern
- JWT auth on all endpoints (Phase 2) — integration management endpoints require auth

### Claude's Discretion
- Celery task routing and queue naming
- Fernet key management approach (env var vs dedicated secrets config)
- Mock connector data generation strategy
- JQ mapping table schema details
- Sync run cleanup/retention policy

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture Specification
- `idp-architecture.docx` — Sections 3 (Integration Framework), 3.1 (Connector Architecture), 3.2 (JQ Mapping Engine), 3.3 (Sync Mechanisms) contain connector base class interface, mapping examples, sync flow diagrams, and state tracking patterns.

### Existing Codebase (Phase 1-2 output)
- `backend/src/context_lake/entities/service.py` — EntityService with upsert capability that connectors will call
- `backend/src/context_lake/entities/repository.py` — Entity data access layer
- `backend/src/context_lake/config.py` — Settings pattern (pydantic-settings) to extend with Redis/Celery config
- `backend/src/context_lake/database.py` — Async SQLAlchemy session pattern to reuse
- `backend/src/context_lake/blueprints/service.py` — Service layer pattern with repository injection
- `backend/src/context_lake/exceptions.py` — RFC 7807 error handling to reuse
- `backend/src/context_lake/pagination.py` — Cursor pagination to reuse for listing endpoints

### Research
- `.planning/research/STACK.md` — Technology decisions: Celery 5.4.x, Redis 7.x, httpx 0.28.x, jq 1.11.x
- `.planning/research/ARCHITECTURE.md` — Component boundaries and data flow
- `.planning/research/PITFALLS.md` — jq Windows bindings concern, Celery Windows limitation

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `EntityService`: async CRUD with upsert, validation, cascade — connectors feed entities through this
- `BlueprintValidator.build_validator_model()`: dynamic Pydantic model builder — used for mapping output validation
- `CursorPagination`: cursor pagination utility for listing endpoints
- `conftest.py` test fixtures: async SQLite session pattern for integration tests
- `Settings` (pydantic-settings): extend for Redis URL, Celery broker, encryption key

### Established Patterns
- Domain modules: models.py, schemas.py, repository.py, service.py, router.py per domain
- Dependency injection via FastAPI Depends()
- Async SQLAlchemy sessions via get_session()
- Router registration in main.py with prefix and tags

### Integration Points
- New `integrations/` module following existing domain pattern
- Docker Compose extended with Redis service
- Celery worker as separate Docker Compose service
- Alembic migration for integration_configs, mappings, sync_runs tables
- Main.py router registration for integration endpoints

</code_context>

<specifics>
## Specific Ideas

- Follow Port.io Ocean's connector pattern — base class with hooks for auth, fetch, normalize, state
- The architecture doc (section 3) has the connector interface definition — follow it closely
- Mock connector should produce realistic-looking entities (e.g., fake microservice blueprints) to validate the full pipeline

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-integration-framework*
*Context gathered: 2026-03-30*
