---
phase: 09-entity-provenance
plan: 02
subsystem: api
tags: [provenance, fastapi, entity-service, conflict-resolution, audit-trail]

requires:
  - phase: 09-01
    provides: ProvenanceService, ProvenanceRepository, ProvenanceContext, PropertyProvenance model
provides:
  - ProvenanceService wired into EntityService upsert/update flows
  - ProvenanceContext created during connector sync and manual API edits
  - Provenance REST API endpoints (GET provenance map, audit trail, conflicts count)
  - Entity detail response enriched with conflicts_count field
affects: [09-03, entity-detail-ui, connector-sync]

tech-stack:
  added: []
  patterns:
    - Optional service injection for provenance (same pattern as graph_sync, embedding_service)
    - Per-property diff detection before provenance recording

key-files:
  created:
    - backend/src/context_lake/provenance/router.py
    - backend/tests/test_provenance/test_router.py
  modified:
    - backend/src/context_lake/entities/service.py
    - backend/src/context_lake/entities/schemas.py
    - backend/src/context_lake/entities/router.py
    - backend/src/context_lake/integrations/service.py
    - backend/src/context_lake/main.py
    - backend/tests/test_integrations/test_sync_relations.py

key-decisions:
  - "ProvenanceService always injected (not optional) since it only uses DB session"
  - "Property diff computed at service layer before provenance recording"
  - "Manual edits use priority=0 and connector_id=api-user per D-04"
  - "Conflicts count only computed on single entity GET (not list) to avoid N+1"

patterns-established:
  - "Provenance context flow: router creates context -> service passes to provenance_service"
  - "Per-property diff: compare old_props vs new_props at key level before recording"

requirements-completed: [PROV-01, PROV-02]

duration: 8min
completed: 2026-03-31
---

# Phase 09 Plan 02: Provenance Integration & API Summary

**Wired ProvenanceService into entity write paths (sync and manual) with REST API for provenance queries and audit trails**

## Performance

- **Duration:** 8 min
- **Started:** 2026-03-31T09:09:06Z
- **Completed:** 2026-03-31T09:17:00Z
- **Tasks:** 2/2
- **Files modified:** 8

## Accomplishments

### Task 1: Wire ProvenanceService into EntityService and IntegrationService
- Added `provenance_service` parameter to EntityService constructor (following graph_sync/embedding_service pattern)
- EntityService.upsert() and update() accept optional `provenance_context` parameter
- Per-property diff detection: compares old vs new properties and calls `record_property_write` for each changed key
- IntegrationService.execute_sync() creates ProvenanceContext from integration config (connector_id, connector_type, priority, sync_run_id)
- Entity router update endpoint creates manual ProvenanceContext (source_type="manual", priority=0) per D-04
- EntityResponse schema enriched with `conflicts_count: int = 0` field per D-08
- Entity detail GET endpoint queries ProvenanceService.count_conflicts() and sets conflicts_count on response
- ProvenanceService always injected in get_entity_service dependency (uses DB session, no external service needed)

### Task 2: Provenance API endpoints and integration tests
- Created provenance router at `/api/provenance` with three endpoints:
  - `GET /{entity_id}` - returns property->ProvenanceInfo map (current sources)
  - `GET /{entity_id}/{property_key}/history` - returns ordered audit trail
  - `GET /{entity_id}/conflicts-count` - returns conflict count
- Registered provenance router in main app with JWT auth protection
- Created 5 integration tests: empty provenance, provenance after write, audit trail with conflicts, empty history, conflicts count

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed mock integration missing priority attribute**
- **Found during:** Task 2 (full test suite verification)
- **Issue:** `test_sync_relations.py` used SimpleNamespace mock without `priority` field, causing AttributeError when IntegrationService.execute_sync() accesses `integration.priority` for ProvenanceContext creation
- **Fix:** Added `priority=100` to `_make_integration()` mock helper
- **Files modified:** `backend/tests/test_integrations/test_sync_relations.py`
- **Commit:** 8bf30d6

## Verification

- All 440 tests pass (435 existing + 5 new provenance router tests)
- All acceptance criteria verified via grep

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | 0677b76 | Wire ProvenanceService into EntityService and IntegrationService |
| 2 | 8bf30d6 | Add provenance API endpoints and integration tests |

## Self-Check: PASSED
