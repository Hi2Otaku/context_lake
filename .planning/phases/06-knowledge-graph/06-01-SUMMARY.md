---
phase: 06-knowledge-graph
plan: 01
subsystem: database
tags: [neo4j, graph, cypher, async-driver, dual-store, knowledge-graph]

# Dependency graph
requires:
  - phase: 02-entity-api
    provides: EntityService, RelationService, EntityModel, EntityRelationModel
  - phase: 03-integration-engine
    provides: IntegrationService with execute_sync orchestration
provides:
  - Neo4jClient singleton for async Neo4j driver lifecycle
  - GraphSyncService for entity/relation projection to Neo4j
  - Graph sync hooks in EntityService, RelationService, IntegrationService
  - ServiceUnavailable exception for graceful degradation
  - Pydantic schemas for traversal, blast radius, and graph health responses
affects: [06-02-graph-queries, knowledge-graph, graph-api]

# Tech tracking
tech-stack:
  added: [neo4j>=6.1.0]
  patterns: [dual-store sync via service hooks, optional Neo4j with graceful degradation, dual-label nodes (Entity + blueprint_id), backtick-quoted Cypher labels]

key-files:
  created:
    - backend/src/context_lake/graph/__init__.py
    - backend/src/context_lake/graph/client.py
    - backend/src/context_lake/graph/service.py
    - backend/src/context_lake/graph/schemas.py
    - backend/tests/test_graph/conftest.py
    - backend/tests/test_graph/test_sync.py
    - backend/tests/test_graph/test_optional.py
  modified:
    - backend/pyproject.toml
    - backend/src/context_lake/config.py
    - backend/src/context_lake/exceptions.py
    - backend/src/context_lake/entities/service.py
    - backend/src/context_lake/relations/service.py
    - backend/src/context_lake/integrations/service.py
    - backend/src/context_lake/main.py
    - docker-compose.yml

key-decisions:
  - "Neo4j driver as optional dependency with graceful degradation -- app starts without Neo4j"
  - "Dual-label nodes (:Entity:`blueprint_id`) for type-specific graph queries"
  - "Synchronous graph sync in service layer (not event-driven) for strong consistency"

patterns-established:
  - "GraphSyncService injected via optional parameter -- services work with or without Neo4j"
  - "Neo4jClient singleton with classmethod pattern -- no instantiation, global state"
  - "Backtick-quoted Cypher labels for hyphenated blueprint identifiers"

requirements-completed: [GRPH-01, GRPH-04]

# Metrics
duration: 6min
completed: 2026-03-31
---

# Phase 6 Plan 1: Neo4j Graph Sync Infrastructure Summary

**Neo4j async client with dual-label entity nodes, typed relation edges, and service-layer sync hooks for PostgreSQL-to-Neo4j projection**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-31T03:52:30Z
- **Completed:** 2026-03-31T03:58:48Z
- **Tasks:** 2
- **Files modified:** 15

## Accomplishments
- Neo4jClient singleton managing async driver lifecycle with schema initialization (constraints + indexes)
- GraphSyncService projecting entities as dual-labeled nodes and relations as typed edges via MERGE/DETACH DELETE
- Service-layer hooks in EntityService (create/update/upsert/delete), RelationService (create/delete), and IntegrationService (owner_ref + namespace relations)
- App lifespan connects/disconnects Neo4j with graceful failure handling
- 14 tests covering sync operations, optional connectivity, and service hook wiring

## Task Commits

Each task was committed atomically:

1. **Task 1: Neo4j client, config, graph sync service, schemas, Docker Compose, and test infrastructure** - `4f69b3b` (feat)
2. **Task 2: Wire graph sync hooks into EntityService, RelationService, IntegrationService, and app lifespan** - `5cee1f9` (feat)

## Files Created/Modified
- `backend/src/context_lake/graph/client.py` - Neo4jClient singleton with async driver, schema init
- `backend/src/context_lake/graph/service.py` - GraphSyncService with sync_entity, delete_entity, sync_relation, delete_relation
- `backend/src/context_lake/graph/schemas.py` - Pydantic response schemas for traversal, blast radius, health
- `backend/src/context_lake/config.py` - Neo4j config fields (uri, user, password, enabled)
- `backend/src/context_lake/exceptions.py` - ServiceUnavailable exception
- `backend/src/context_lake/entities/service.py` - Graph sync hooks on create/update/upsert/delete
- `backend/src/context_lake/relations/service.py` - Graph sync hooks on create/delete
- `backend/src/context_lake/integrations/service.py` - Graph sync for owner_ref and namespace relations
- `backend/src/context_lake/main.py` - Neo4j connect/disconnect in lifespan
- `docker-compose.yml` - Neo4j moved to default profile with healthcheck
- `backend/pyproject.toml` - Added neo4j>=6.1.0,<7.0.0

## Decisions Made
- Neo4j driver as optional dependency with graceful degradation -- app starts and serves API without Neo4j running
- Dual-label nodes (:Entity:`blueprint_id`) for type-specific graph queries using backtick-quoted labels
- Synchronous graph sync in service layer (not event-driven) for strong consistency when Neo4j is connected
- GraphSyncService injected as optional parameter -- all services work with graph_sync=None

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed mock_neo4j_driver fixture for async context manager**
- **Found during:** Task 1 (test infrastructure)
- **Issue:** AsyncMock for driver.session() returned a coroutine instead of an async context manager, causing TypeError
- **Fix:** Created _AsyncContextManager helper class wrapping mock session, used MagicMock for driver instead of AsyncMock
- **Files modified:** backend/tests/test_graph/conftest.py
- **Verification:** All 8 graph tests pass

**2. [Rule 1 - Bug] Fixed AsyncMock for transaction functions in tests**
- **Found during:** Task 1 (test_sync.py)
- **Issue:** Tests used MagicMock for tx.run but _merge_entity_node uses await tx.run() -- TypeError: MagicMock can't be awaited
- **Fix:** Changed mock_tx from MagicMock to AsyncMock in all transaction function tests
- **Files modified:** backend/tests/test_graph/test_sync.py

**3. [Rule 1 - Bug] Fixed self-referencing blueprint creation in wiring tests**
- **Found during:** Task 2 (service hook wiring tests)
- **Issue:** Blueprint with self-referencing relation (depends_on -> test-bp) failed validation because blueprint doesn't exist yet at creation time
- **Fix:** Create blueprint without relations first, then update with self-referencing relation
- **Files modified:** backend/tests/test_graph/test_sync.py

---

**Total deviations:** 3 auto-fixed (3 bugs)
**Impact on plan:** All auto-fixes were test infrastructure corrections. No scope creep.

## Issues Encountered
None beyond the auto-fixed test issues above.

## User Setup Required
None - no external service configuration required. Neo4j is included in docker-compose default profile.

## Known Stubs
None - all data flows are wired end-to-end.

## Next Phase Readiness
- Graph sync infrastructure complete, ready for graph query API endpoints (Plan 02)
- Neo4j schema constraints and indexes are created on startup
- Pydantic schemas for traversal/blast radius responses are ready for router implementation

---
## Self-Check: PASSED

All 7 key files verified present. Both task commits (4f69b3b, 5cee1f9) verified in git log.

---
*Phase: 06-knowledge-graph*
*Completed: 2026-03-31*
