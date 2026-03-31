---
phase: 09-entity-provenance
plan: 01
subsystem: database
tags: [provenance, conflict-resolution, sqlalchemy, pydantic, alembic]

# Dependency graph
requires:
  - phase: 01-data-model-foundation
    provides: Base model, EntityModel, database session
  - phase: 03-integration-framework
    provides: IntegrationConfig model, sync infrastructure
provides:
  - PropertyProvenance SQLAlchemy model with per-property source tracking
  - ProvenanceService with priority-based conflict resolution
  - ProvenanceRepository with CRUD and row-level locking
  - ProvenanceContext/ProvenanceInfo/ProvenanceWriteResult schemas
  - IntegrationConfig.priority column
  - Alembic migration 007
affects: [09-entity-provenance, entity-service, integration-connectors]

# Tech tracking
tech-stack:
  added: []
  patterns: [source_priority stored on provenance record for self-contained conflict resolution, manual > priority > timestamp resolution chain]

key-files:
  created:
    - backend/src/context_lake/provenance/__init__.py
    - backend/src/context_lake/provenance/models.py
    - backend/src/context_lake/provenance/schemas.py
    - backend/src/context_lake/provenance/repository.py
    - backend/src/context_lake/provenance/service.py
    - backend/alembic/versions/007_add_provenance_table.py
    - backend/tests/test_provenance/__init__.py
    - backend/tests/test_provenance/test_service.py
  modified:
    - backend/src/context_lake/integrations/models.py
    - backend/src/context_lake/integrations/schemas.py
    - backend/tests/conftest.py

key-decisions:
  - "source_priority column on PropertyProvenance for self-contained conflict resolution without IntegrationConfig lookup"
  - "Timezone-naive datetime normalization in timestamp tiebreaker for SQLite test compatibility"

patterns-established:
  - "Provenance conflict resolution: manual > connector priority (lower number wins) > timestamp (newer wins)"
  - "source_priority stored at write time on provenance records for deterministic conflict replay"

requirements-completed: [PROV-01, PROV-02]

# Metrics
duration: 7min
completed: 2026-03-31
---

# Phase 09 Plan 01: Provenance Data Layer Summary

**PropertyProvenance model with priority-based conflict resolution service tracking per-property source ownership across connectors**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-31T08:58:14Z
- **Completed:** 2026-03-31T09:05:33Z
- **Tasks:** 2
- **Files modified:** 11

## Accomplishments
- PropertyProvenance model with entity_id FK, property_key, source tracking columns, and two indexes
- ProvenanceService with full conflict resolution: manual override > priority (lower number wins) > timestamp tiebreaker
- ProvenanceRepository with row-level locking (FOR UPDATE) for concurrent conflict resolution safety
- IntegrationConfig.priority column (server_default=100) for connector precedence ordering
- 10 unit tests covering all conflict resolution paths

## Task Commits

Each task was committed atomically:

1. **Task 1: Provenance model, schemas, repository, migration, and IntegrationConfig priority column** - `fc56e23` (feat)
2. **Task 2: ProvenanceService with conflict resolution and unit tests** - `027dd1e` (feat)

## Files Created/Modified
- `backend/src/context_lake/provenance/models.py` - PropertyProvenance SQLAlchemy model with source_priority, indexes
- `backend/src/context_lake/provenance/schemas.py` - ProvenanceContext, ProvenanceInfo, ProvenanceRecord, ProvenanceWriteResult
- `backend/src/context_lake/provenance/repository.py` - CRUD with FOR UPDATE locking, bulk insert, conflict counting
- `backend/src/context_lake/provenance/service.py` - ProvenanceService with record_property_write conflict resolution
- `backend/alembic/versions/007_add_provenance_table.py` - Migration 007: property_provenance table + priority column
- `backend/src/context_lake/integrations/models.py` - Added priority column to IntegrationConfig
- `backend/src/context_lake/integrations/schemas.py` - Added priority field to create/response schemas
- `backend/tests/test_provenance/test_service.py` - 10 tests covering all conflict resolution paths
- `backend/tests/conftest.py` - PropertyProvenance model import for test table creation

## Decisions Made
- Added `source_priority` column to PropertyProvenance model (not in original plan) to store priority at write time, enabling self-contained conflict resolution without requiring IntegrationConfig lookups during conflict comparison
- Normalized timezone-naive datetimes in timestamp tiebreaker comparison for SQLite test backend compatibility

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Added source_priority column for correct conflict resolution**
- **Found during:** Task 2 (ProvenanceService tests)
- **Issue:** Original design used `getattr(existing, "_priority", 100)` which lost priority info when ORM objects were re-fetched from DB
- **Fix:** Added `source_priority` Integer column to PropertyProvenance model, stored at write time from ProvenanceContext.priority
- **Files modified:** backend/src/context_lake/provenance/models.py, service.py, schemas.py, 007 migration
- **Verification:** All 10 tests pass including priority_conflict_lower_loses
- **Committed in:** 027dd1e (Task 2 commit)

**2. [Rule 1 - Bug] Fixed timezone comparison in timestamp tiebreaker**
- **Found during:** Task 2 (test_timestamp_tiebreaker)
- **Issue:** SQLite stores naive datetimes, causing TypeError when comparing with timezone-aware now()
- **Fix:** Added tzinfo normalization before comparison
- **Files modified:** backend/src/context_lake/provenance/service.py
- **Verification:** test_timestamp_tiebreaker passes
- **Committed in:** 027dd1e (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 bugs)
**Impact on plan:** Both fixes necessary for correctness. source_priority column is a minor schema addition that improves conflict resolution reliability.

## Issues Encountered
None beyond the auto-fixed deviations above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Provenance data layer complete, ready for Plan 02 to wire into EntityService and API routes
- ProvenanceService.record_property_write ready to be called from EntityService.create/update
- IntegrationConfig.priority available for connector configuration

## Known Stubs
None - all data paths are fully wired within the provenance module.

## Self-Check: PASSED

- All 8 created files verified present on disk
- Commit fc56e23 (Task 1) verified in git log
- Commit 027dd1e (Task 2) verified in git log
- All 10 provenance tests pass

---
*Phase: 09-entity-provenance*
*Completed: 2026-03-31*
