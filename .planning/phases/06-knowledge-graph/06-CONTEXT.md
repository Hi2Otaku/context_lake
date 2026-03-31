# Phase 6: Knowledge Graph - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Project all catalog entities and relations into a Neo4j knowledge graph, maintain dual-store consistency via synchronous service-layer hooks, and expose dedicated REST endpoints for multi-hop dependency traversal and blast radius analysis. Does NOT include semantic search/embeddings (Phase 7), UI graph visualization (Phase 8), or temporal graph queries (v2).

</domain>

<decisions>
## Implementation Decisions

### Sync Mechanism
- **D-01:** Service-layer hooks in EntityService and RelationService — after every create/update/delete, synchronously write the corresponding change to Neo4j within the same request.
- **D-02:** Synchronous writes — Neo4j update happens before the API response returns. If Neo4j fails, the request fails. Simple error handling, strong consistency.
- **D-03:** All data paths trigger graph sync — both direct REST API writes and connector syncs (execute_sync). Graph is always complete regardless of data source.

### Graph Data Model
- **D-04:** Dual labels on nodes — every entity gets both `:Entity` AND its blueprint identifier as labels (e.g. `:Entity:GitRepository`, `:Entity:K8sDeployment`). Enables querying across all entities or by type.
- **D-05:** Core fields only projected onto nodes — title, identifier, blueprint_id, owner, created_at, updated_at. Neo4j is for traversal, PostgreSQL is source of truth for full property data.
- **D-06:** Relation identifier as Neo4j edge type — edge type = relation identifier from blueprint definition (e.g. `-[:DEPLOYED_IN]->`, `-[:OWNED_BY]->`). Natural graph semantics.

### Query API Design
- **D-07:** Dedicated REST endpoints, no raw Cypher exposure — `GET /api/v1/graph/traverse/{entity_id}?depth=N`, `GET /api/v1/graph/blast-radius/{entity_id}`. Structured request/response, documented and secured.
- **D-08:** Flat affected list for blast radius — return `[{entity, depth, path}]`. Simple to consume and paginate.
- **D-09:** Traversal queries support filtering by blueprint type and/or relation type — e.g. "show only K8s entities" or "follow only DEPLOYED_IN relations". Query parameters on the endpoints.

### Reconciliation & Availability
- **D-10:** Full rebuild command + health check — CLI/API command to drop and rebuild entire Neo4j graph from PostgreSQL, PLUS a lightweight health endpoint reporting entity/relation count mismatches between stores.
- **D-11:** Neo4j connection is optional — app starts and serves entity/blueprint API without Neo4j. Graph endpoints return 503 when Neo4j unavailable. Sync hooks log warnings but don't fail entity writes.

### Carried from Prior Phases
- PostgreSQL + Neo4j dual store architecture (PROJECT.md constraint)
- Redis available for Celery broker (Phase 3, D-01)
- Entity/relation CRUD in entities/service.py and relations/service.py — integration points for sync hooks
- JWT auth on all endpoints (Phase 2) — graph endpoints require auth
- RFC 7807 error format (Phase 1, D-10) — graph endpoints follow same pattern
- Cursor-based pagination (Phase 1, D-09) — for graph query results

### Claude's Discretion
- Neo4j driver connection pooling and session management details
- Exact Cypher query construction for traversal and blast radius
- Graph rebuild batching strategy (batch size, transaction management)
- Health check diff algorithm (count-based vs checksum-based)
- Docker Compose Neo4j service configuration details

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture & Requirements
- `.planning/REQUIREMENTS.md` -- GRPH-01 through GRPH-04 define the graph requirements
- `.planning/PROJECT.md` -- Core value and dual-store architecture constraint
- `CLAUDE.md` -- Technology stack specifying Neo4j Community 2025.x, neo4j Python driver 6.1.x

### Existing Integration Points
- `backend/src/context_lake/entities/service.py` -- EntityService where sync hooks attach
- `backend/src/context_lake/relations/service.py` -- RelationService where relation sync hooks attach
- `backend/src/context_lake/integrations/service.py` -- execute_sync() where connector sync hooks attach
- `backend/src/context_lake/config.py` -- Settings class needing Neo4j connection config
- `backend/src/context_lake/database.py` -- Database session pattern to follow for Neo4j driver

### Prior Phase Context
- `.planning/phases/03-integration-framework/03-CONTEXT.md` -- Connector execution model, error handling patterns

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `database.py` async session factory pattern — similar pattern needed for Neo4j async driver
- `config.py` Settings class — extend with neo4j_uri, neo4j_user, neo4j_password
- `exceptions.py` — existing error types (NotFound, ValidationError, Conflict) reusable for graph errors

### Established Patterns
- Domain module organization: `blueprints/`, `entities/`, `relations/`, `integrations/` — new `graph/` module follows same pattern
- Service layer with repository pattern — EntityService, RelationService style
- FastAPI router with Depends() for auth — graph router follows same pattern
- Pydantic schemas for request/response validation

### Integration Points
- `EntityService.create()`, `.update()`, `.delete()` — add Neo4j sync calls after PostgreSQL operations
- `RelationService.create_relation()`, `.delete_relation()` — add edge sync calls
- `IntegrationService.execute_sync()` — entities created here must also reach Neo4j
- `main.py` — mount new graph router
- `docker-compose.yml` — add Neo4j service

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

*Phase: 06-knowledge-graph*
*Context gathered: 2026-03-31*
