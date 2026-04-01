---
gsd_state_version: 1.0
milestone: v1.3
milestone_name: Self-Service Portal
status: roadmap-complete
stopped_at: Roadmap created, ready for Phase 16 planning
last_updated: "2026-04-01T00:00:00.000Z"
last_activity: 2026-04-01
progress:
  total_phases: 6
  completed_phases: 0
  total_plans: 0
  completed_plans: 0
  percent: 0
---

# Project State

## Project Reference

See: .planning/PROJECT.md (updated 2026-04-01)

**Core value:** A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.
**Current focus:** v1.3 Self-Service Portal -- Phase 16 (Form Foundation & API Layer)

## Current Position

Phase: 16 of 21 (Form Foundation & API Layer)
Plan: Not started
Status: Roadmap complete, ready for phase planning
Last activity: 2026-04-01

Progress: [______________________________] 0/6 phases (0%)

## Phase Overview

| Phase | Name | Requirements | Status |
|-------|------|--------------|--------|
| 16 | Form Foundation & API Layer | (infrastructure) | Not started |
| 17 | Dashboard Home | DASH-01..05 | Not started |
| 18 | Search Page | SRCH-01..05 | Not started |
| 19 | Blueprint Management | BPMG-01..07 | Not started |
| 20 | Entity Management | ENTM-01..05 | Not started |
| 21 | Integration Management | INTG-01..08 | Not started |

## Performance Metrics

**Velocity:**

- Total plans completed: 0
- Average duration: -
- Total execution time: 0 hours

**By Phase:**

| Phase | Plans | Total | Avg/Plan |
|-------|-------|-------|----------|
| - | - | - | - |

**Recent Trend (from v1.0-v1.2):**

| Phase P# | Duration | Tasks | Files |
|-----------|----------|-------|-------|
| Phase 01 P01 | 5min | 2 tasks | 26 files |
| Phase 01 P02 | 10min | 2 tasks | 15 files |
| Phase 01 P03 | 5min | 1 tasks | 6 files |
| Phase 02 P02 | 4min | 2 tasks | 9 files |
| Phase 02 P01 | 5min | 2 tasks | 15 files |
| Phase 02 P03 | 6min | 2 tasks | 9 files |
| Phase 02 P04 | 4min | 3 tasks | 6 files |
| Phase 03 P02 | 4min | 2 tasks | 9 files |
| Phase 03 P03 | 24min | 2 tasks | 7 files |
| Phase 04 P03 | 5min | 2 tasks | 10 files |
| Phase 05 P02 | 7min | 3 tasks | 4 files |
| Phase 06 P01 | 6min | 2 tasks | 15 files |
| Phase 06 P02 | 5min | 2 tasks | 8 files |
| Phase 07 P01 | 8min | 2 tasks | 11 files |
| Phase 07 P02 | 6min | 2 tasks | 7 files |
| Phase 08 P01 | 10min | 2 tasks | 64 files |
| Phase 08 P02 | 10min | 2 tasks | 11 files |
| Phase 10 P02 | 4min | 2 tasks | 6 files |
| Phase 11 P01 | 3min | 2 tasks | 3 files |
| Phase 12 P01 | 3min | 2 tasks | 7 files |
| Phase 13 P02 | 2min | 1 tasks | 2 files |
| Phase 15 P01 | 3min | 1 tasks | 2 files |

## Accumulated Context

### Decisions

Decisions are logged in PROJECT.md Key Decisions table.
Recent decisions affecting current work:

**v1.3 Roadmap Decisions:**
- 6-phase structure derived from requirement categories and dependency analysis
- Phase numbering continues from v1.2 (15) -> v1.3 starts at Phase 16
- Only 3 new npm deps: react-hook-form, zod, @hookform/resolvers (recharts transitive via shadcn chart)
- 13 new shadcn/ui components needed for form infrastructure
- Entity management (Phase 20) depends on Blueprint management (Phase 19) -- entity forms are schema-driven
- Foundation phase (Phase 16) has no requirements but is infrastructure enabling all other phases
- Integration management (Phase 21) last -- most isolated, benefits from patterns in Phases 19-20

**v1.2 Decisions:**
- React Flow (`@xyflow/react`) for blueprint graph, keeping `react-force-graph-2d` for entity graph
- Dagre for deterministic hierarchical layout (no force simulation)
- Server-side aggregation endpoint to prevent N+1 entity count queries
- Client-side deterministic color palette (no backend color storage)
- Side panel as conditional div, not shadcn Sheet (avoids portal click interception)
- PostgreSQL only for graph endpoint (blueprint schema data, not Neo4j)

Historical decisions (v1.0-v1.1):

- PostgreSQL + Neo4j dual store from day one (graph is core scope)
- JQ for mapping engine (Port.io pattern)
- FastAPI + SQLAlchemy + asyncpg for backend (research recommendation)
- Next.js + React for frontend (research recommendation)
- [Phase 01]: Hatchling build with src layout for clean package imports
- [Phase 01]: MutableDict.as_mutable(JSONB) on all JSONB columns to prevent silent mutation loss
- [Phase 01]: update_relations_raw() to preserve reverse relation metadata bypassing Pydantic
- [Phase 01]: SQLite with aiosqlite for tests instead of Docker-dependent testcontainers
- [Phase 01]: Python-side _utcnow defaults on datetime columns for cross-DB compatibility
- [Phase 01]: Incoming relations check source blueprint for on_delete; outgoing RESTRICT only blocks if required
- [Phase 02]: MutableList.as_mutable(JSONB) for owner column to track in-place list mutations
- [Phase 02]: Defense-in-depth owner enforcement: Pydantic min_length=1 + service-layer check
- [Phase 02]: HS256 symmetric JWT with 24-hour expiry via PyJWT
- [Phase 02]: bcrypt via pwdlib for password hashing (replaces passlib)
- [Phase 02]: Router-level Depends(get_current_user) for protecting routes
- [Phase 02]: Nested entity router under /api/v1/blueprints/{blueprint_id}/entities
- [Phase 02]: ILIKE text search on title/identifier for v1, JSONB astext property filters for cross-DB compat
- [Phase 02]: Relations endpoints use entity UUID path param, not blueprint-scoped identifiers
- [Phase 03]: JQ compile cache uses expression string as dict key for memoization
- [Phase 03]: MockConnector uses fixed random seed (42) for reproducible test data
- [Phase 03]: Celery in-memory broker for tests instead of eager mode to avoid asyncio conflict
- [Phase 03]: Inline sync execution fallback when Redis unavailable for dev/test
- [Phase 04]: Language records use __language_name key for JQ mapping input
- [Phase 04]: Client-side ISO string comparison for GitHub incremental sync filtering
- [Phase 04]: 150ms delay between per-repo GitHub API calls for secondary rate limit avoidance
- [Phase 05]: asyncio.to_thread wraps synchronous K8s client calls for async compatibility
- [Phase 05]: Two-pass sync: entities first, then relations from __owner_refs (extensible to any connector)
- [Phase 06]: Synchronous graph sync in service layer for strong consistency when Neo4j is connected
- [Phase 06]: Dual-label Neo4j nodes (:Entity:`blueprint_id`) for type-specific graph queries
- [Phase 06]: Neo4j optional with graceful degradation -- app starts without Neo4j
- [Phase 06]: require_neo4j FastAPI dependency returns 503 for traverse/blast-radius/rebuild but health endpoint works without Neo4j
- [Phase 06]: Cypher query functions as standalone async transaction functions passed to session.execute_read/write
- [Phase 07]: EmbeddingClient follows Neo4jClient singleton classmethod pattern for consistency
- [Phase 07]: Graceful degradation: app starts without embedding model, semantic search disabled
- [Phase 07]: pgvector HNSW index with vector_cosine_ops for fast approximate nearest neighbor
- [Phase 07]: ON CONFLICT upsert in EmbeddingService for idempotent embedding updates
- [Phase 07]: Semantic search uses limit parameter not cursor-based pagination for similarity-ranked results
- [Phase 07]: Embedding hooks follow same optional injection pattern as graph_sync in EntityService
- [Phase 08]: shadcn/ui v4 uses base-ui render prop pattern instead of Radix asChild for component composition
- [Phase 08]: Cursor-based pagination mapped to page index via cursors array tracking
- [Phase 08]: base-ui render prop instead of Radix asChild for shadcn v4 component composition
- [Phase 08]: External open state pattern for SearchCommand to support both Cmd+K and click triggers
- [Phase 10]: JSON-serialized schema with sort_keys=True as deterministic validator cache key
- [Phase 10]: Union return type (BlueprintModel | SchemaChangeResult) on service.update() for dry-run
- [Phase 10]: response_model=None on PUT endpoint for polymorphic response support
- [Phase 11]: Route /graph placed before /{identifier} to avoid FastAPI path parameter collision
- [Phase 11]: Single GROUP BY query for batch entity counts (not N+1)
- [Phase 12]: 30s staleTime for data model graph query (blueprints change infrequently)
- [Phase 13]: Module-scope nodeTypes to prevent React Flow remount anti-pattern
- [Phase 13]: Full-bleed breakout via negative margins for graph viewport
- [Phase 15]: Type assertion in MiniMap nodeColor callback for custom node data access

### Research Flags

- **Phase 17 (Dashboard):** Confirm `/api/v1/blueprints/graph` response shape covers all dashboard widget data needs. Recent activity endpoint may need a new lightweight backend endpoint.
- **Phase 20 (Entity Management):** user/team format entity-reference pickers need design before implementation. Existing Cmd+K component is closest reference pattern.

### Pending Todos

None yet.

### Blockers/Concerns

- jq Python bindings on Windows need validation (research flag)
- Celery does not officially support Windows -- may need WSL or Docker workers (research flag)
- In-process event bus has no delivery guarantees -- rebuild_graph() command mitigates

## Session Continuity

Last session: 2026-04-01
Stopped at: Roadmap created for v1.3 Self-Service Portal
Resume file: None
Next action: Plan Phase 16 (Form Foundation & API Layer)
