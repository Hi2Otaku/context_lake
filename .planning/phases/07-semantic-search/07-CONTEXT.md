# Phase 7: Semantic Search - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Add vector embeddings for entity metadata and a semantic search endpoint that finds entities by natural language similarity. Uses a local embedding model (sentence-transformers) with pgvector for storage. Does NOT modify the existing structured search (POST /api/v1/entities/search) — adds a new dedicated semantic endpoint alongside it. Does NOT include UI search interface (Phase 8).

</domain>

<decisions>
## Implementation Decisions

### Embedding Model
- **D-01:** Local sentence-transformers model (all-MiniLM-L6-v2 or similar). No API keys, no external dependency, ~5ms per embedding, 384-dimensional vectors. Free to run.

### Storage & Indexing
- **D-02:** pgvector PostgreSQL extension for embedding storage. Vector column on an embeddings table (or on the entities table). Cosine similarity via `<=>` operator. No additional infrastructure beyond existing PostgreSQL.
- **D-03:** Alembic migration to enable pgvector extension and add the vector column/table.

### Embedding Lifecycle
- **D-04:** Generate embeddings synchronously on entity create/update — same pattern as Neo4j sync hooks. ~5ms overhead with local model is negligible.
- **D-05:** Embed title + blueprint identifier concatenated (e.g. "payment-service GitRepository"). Lightweight, captures the most searchable info. Properties too varied to embed reliably.

### Search API Design
- **D-06:** New dedicated endpoint: `POST /api/v1/entities/semantic-search` with a natural language query string. Returns ranked results with similarity scores. Existing structured search unchanged.
- **D-07:** Optional `blueprint_id` filter parameter on semantic search to narrow results by entity type.

### Carried from Prior Phases
- Existing search at POST /api/v1/entities/search (ILIKE on title/identifier) — unchanged
- JWT auth on all endpoints (Phase 2) — semantic search endpoint requires auth
- RFC 7807 error format (Phase 1, D-10) — new endpoints follow same pattern
- Cursor-based pagination (Phase 1, D-09) — semantic results paginated same way
- Domain module organization — extend existing `search/` module
- Service-layer hook pattern (Phase 6) — same pattern for embedding generation

### Claude's Discretion
- Exact sentence-transformers model selection (MiniLM-L6-v2 vs alternatives)
- pgvector index type (IVFFlat vs HNSW) and parameters
- Embedding table schema (separate table vs column on entities)
- Similarity score threshold for result inclusion
- Model loading strategy (singleton, lazy init, etc.)
- Batch re-embed command for backfill (nice-to-have, not required)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture & Requirements
- `.planning/REQUIREMENTS.md` — GRPH-05, GRPH-06 define semantic search requirements
- `.planning/PROJECT.md` — Core value and technology stack
- `CLAUDE.md` — Recommended stack (sentence-transformers not listed but compatible with Python 3.12+ stack)

### Existing Search Implementation
- `backend/src/context_lake/search/service.py` — Current SearchService with ILIKE search
- `backend/src/context_lake/search/router.py` — Current search endpoint at /api/v1/entities/search
- `backend/src/context_lake/search/schemas.py` — Search request/response schemas

### Integration Points
- `backend/src/context_lake/entities/service.py` — EntityService where embedding hooks attach (same pattern as graph sync)
- `backend/src/context_lake/integrations/service.py` — execute_sync() where connector-created entities need embeddings
- `backend/src/context_lake/config.py` — Settings class for embedding config
- `backend/src/context_lake/database.py` — Database engine/session for pgvector support

### Prior Phase Context
- `.planning/phases/06-knowledge-graph/06-CONTEXT.md` — Service-layer hook pattern for sync writes

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `search/` module — extend with semantic search service and endpoint
- `entities/service.py` — hook pattern from Phase 6 graph sync reusable for embedding generation
- `config.py` Settings — extend with embedding model config
- `pagination.py` — cursor-based pagination reusable for semantic results
- `exceptions.py` — error types reusable

### Established Patterns
- Service layer with Depends() injection
- Pydantic schemas for request/response validation
- Alembic migrations for schema changes
- Docker Compose for dev infrastructure (PostgreSQL already runs pgvector-capable image)

### Integration Points
- `EntityService` create/update methods — add embedding generation hooks
- `IntegrationService.execute_sync()` — entities created here need embeddings too
- `main.py` — model loading in lifespan (same as Neo4j connect pattern)
- `docker-compose.yml` — may need pgvector-enabled PostgreSQL image (ankane/pgvector or pgvector/pgvector)

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-semantic-search*
*Context gathered: 2026-03-31*
