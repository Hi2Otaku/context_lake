# Project Research Summary

**Project:** Context Lake -- Internal Developer Portal
**Domain:** Internal Developer Portal / Software Catalog with Knowledge Graph
**Researched:** 2026-03-30
**Confidence:** MEDIUM-HIGH

## Executive Summary

Context Lake is an Internal Developer Portal (IDP) in the lineage of Port.io and Backstage, but differentiated by a first-class knowledge graph built on Neo4j. The IDP market is mature enough that clear table-stakes expectations exist: dynamic schema definition (blueprints), entity CRUD with validation, integration-driven data population, and a browsable catalog UI. The recommended approach follows a dual-store architecture -- PostgreSQL (JSONB) as the ACID source of truth for all entity data, Neo4j as a derived read-optimized graph projection for multi-hop traversals and impact analysis. FastAPI provides the async API layer, Celery handles background sync jobs, and a React/Next.js frontend delivers the catalog browser and graph visualization.

The most critical insight from research is that data freshness drives adoption, not UI polish. Backstage deployments consistently fail when organizations ship a catalog UI before building reliable automated sync. The recommended build order therefore front-loads the data model and integration framework, with the knowledge graph layer following once entities and relations flow reliably. The UI comes last as a consumer of stable APIs. Port.io's Ocean framework provides a proven reference architecture for the connector plugin system with JQ-based declarative mappings.

The top risks are: (1) stale catalog data killing adoption before the product proves its value, (2) PostgreSQL-Neo4j consistency drift undermining trust in graph queries, and (3) JSONB performance traps from misused GIN indexes. All three are preventable with patterns documented in the research -- event-driven sync with reconciliation, expression B-tree indexes on hot JSONB paths, and automated connectors as a prerequisite for catalog launch.

## Key Findings

### Recommended Stack

The stack is split between a Python async backend (FastAPI + SQLAlchemy + asyncpg + Neo4j driver) and a TypeScript frontend (Next.js + React + TanStack). Python was chosen because the connector ecosystem (httpx, kubernetes client) and data transformation tooling (jq bindings) are strongest in Python, and FastAPI's async-native design maps well to I/O-heavy integration work. See [STACK.md](./STACK.md) for full version pins.

**Core technologies:**
- **FastAPI 0.128.x**: Async REST API with automatic OpenAPI docs and Pydantic validation -- maps directly to Blueprint schema enforcement
- **PostgreSQL 16+ (JSONB)**: Dynamic entity storage without DDL migrations per blueprint; GIN indexes for flexible querying
- **Neo4j Community 2025.x**: Purpose-built graph traversal for multi-hop dependencies and blast radius -- PostgreSQL recursive CTEs fall apart beyond 3 hops
- **Celery 5.4.x + Redis 7.x**: Background sync scheduling, retry logic, and dead-letter handling for integration connectors; Redis doubles as cache and pub/sub bus
- **Next.js 15.x + React 19**: SSR for catalog pages, shadcn/ui components, react-force-graph for dependency visualization
- **jq 1.11.x (Python bindings)**: JQ expression evaluation for declarative data mapping in connectors; compile-then-execute pattern for performance

**Key stack decisions:**
- Use raw Cypher via the official Neo4j driver, NOT neomodel (dynamic schemas are incompatible with static OGM class mapping)
- Use asyncpg over psycopg3 (5x faster for simple JSONB CRUD patterns)
- Use `uv` as the Python package manager for speed and lockfile support

### Expected Features

See [FEATURES.md](./FEATURES.md) for the complete feature landscape with complexity ratings.

**Must have (table stakes):**
- Dynamic Blueprint CRUD with rich property types (string, number, URL, enum, references, etc.)
- Relations between blueprints (single/many, required/optional, reverse auto-generation)
- Entity CRUD with JSONB storage and schema validation against blueprints
- Ownership tracking (who owns this entity -- the #1 question catalogs answer)
- Plugin-based connector architecture with JQ data mapping
- Git provider connectors (GitLab, GitHub) and Kubernetes connector
- Full sync (initial + periodic) and webhook/event-driven incremental sync
- REST API for all operations with OpenAPI spec
- Catalog browser (table view), entity detail page, and basic search/filtering
- JWT-based authentication

**Should have (differentiators -- the knowledge graph is THE differentiator):**
- Graph construction from entities + relations (auto-built Neo4j mirror)
- Multi-hop dependency traversal and blast radius / impact analysis
- Graph query API endpoint exposing traversal capabilities
- Graph visualization (force-directed, filterable by depth/type)
- Mirror properties (pull data from related entities without duplication)
- Entity provenance tracking (which connector sourced which property)
- JQ mapping playground/tester for integration authoring
- Incremental/delta sync for performance at scale

**Defer (v2+):**
- Scorecards/maturity engine -- needs trusted data first
- Self-service actions (scaffolding, provisioning) -- Layer 5 concern
- Full RBAC with entity-level permissions -- overkill for single-org
- Temporal graph queries -- very high complexity
- Semantic search with vector embeddings -- enhancer, not core
- Dashboard/widget system -- after core UX is solid
- Cloud provider connectors (AWS/GCP/Azure) -- massive scope expansion

### Architecture Approach

The architecture follows a layered design with six engines (Blueprint, Entity, Graph, Integration, Search, REST API) and a clear data flow: all writes go through PostgreSQL first, domain events propagate changes to Neo4j and search indexes asynchronously. The in-process event bus avoids infrastructure complexity at the expected sub-100K entity scale. The connector framework follows Port Ocean's pattern: base class handles auth, scheduling, retry, and upsert; concrete connectors only implement data extraction; JQ mappings in YAML handle transformation declaratively. See [ARCHITECTURE.md](./ARCHITECTURE.md) for component diagrams and data flow details.

**Major components:**
1. **Blueprint Engine** -- Define and validate entity schemas at runtime; manage schema migration and cache invalidation
2. **Entity Engine** -- CRUD with JSONB storage, validate against blueprints, emit change events to downstream consumers
3. **Graph Engine** -- Maintain Neo4j as a derived mirror; execute multi-hop traversals, blast radius queries, impact analysis
4. **Integration Engine** -- Plugin-based connectors with JQ mapping, sync scheduling, state tracking, webhook handling
5. **Search Engine** -- Full-text search over entities (PostgreSQL FTS initially, vector store future)
6. **REST API** -- Stateless HTTP interface with auth, validation, pagination; consumed by Web UI
7. **Web UI** -- Catalog browser, entity detail, graph visualization, blueprint editor; consumes REST API exclusively

### Critical Pitfalls

See [PITFALLS.md](./PITFALLS.md) for the full list of 15 pitfalls with detection signs and prevention strategies.

1. **Stale Catalog Syndrome** -- The #1 adoption killer. Build automated sync connectors BEFORE the catalog UI. Show data freshness indicators on every entity. Never require manual entity registration for auto-discoverable resources.
2. **PostgreSQL-Neo4j Consistency Drift** -- Always write to PostgreSQL first, sync to Neo4j via events. Build a reconciliation job that compares entity counts across stores. Implement a `rebuild_graph()` command from day one.
3. **JSONB GIN Index Performance Trap** -- Default GIN indexes do NOT accelerate `->>` operator queries. Use expression B-tree indexes on frequently queried keys. Use `jsonb_path_ops` operator class for containment queries. Extract high-cardinality filter columns out of JSONB.
4. **Knowledge Graph Supernode Bottleneck** -- Model with intermediate nodes (Service -> Namespace -> Cluster, not Service -> Cluster). Set relationship degree thresholds (500+). Use typed relationships for traversal filtering.
5. **JQ Mapping Complexity Creep** -- Limit expressions to single lines. Build a sandbox/testing UI. Wrap JQ execution with context-aware error handling that annotates mapping name and source field path.

## Implications for Roadmap

Based on combined research, the build order is dictated by strict data dependencies: blueprints must exist before entities, entities before graph, connectors before UI. Six phases are recommended.

### Phase 1: Foundation -- Blueprint and Entity Engine
**Rationale:** Every other component references blueprints. Entities require blueprints for validation. This is the irreducible foundation.
**Delivers:** Blueprint CRUD with rich property types, relation definitions, Entity CRUD with JSONB storage and schema validation, basic REST API endpoints for both, JWT authentication, PostgreSQL schema with proper indexing strategy.
**Features addressed:** Dynamic Blueprint CRUD, rich property types, relations, Entity CRUD, ownership tracking, authentication.
**Pitfalls to avoid:** JSONB validation gaps (Pitfall 3) -- implement validation at both app and DB levels. JSONB index performance (Pitfall 4) -- design expression indexes from the start. Blueprint evolution (Pitfall 7) -- build migration awareness into the schema design.

### Phase 2: Integration Framework and First Connector
**Rationale:** Data freshness is the #1 adoption factor. The connector framework must be proven with real data before building the graph layer or UI. One working connector validates the entire plugin architecture.
**Delivers:** Connector base class with auth/retry/scheduling, JQ mapping engine, GitLab connector (real infrastructure per project context), full sync + incremental polling, sync state tracking, error handling with explicit outcome states.
**Features addressed:** Plugin-based connector architecture, data mapping (JQ), full sync, GitLab connector.
**Pitfalls to avoid:** Stale catalog syndrome (Pitfall 1) -- automated sync is the priority. Error handling swallowing failures (Pitfall 8) -- define FULL_SUCCESS/PARTIAL_SUCCESS/FAILURE in the base class. JQ complexity (Pitfall 5) -- build error wrapping into the mapping engine. Rate limits (Pitfall 15) -- adaptive throttling in the base connector.

### Phase 3: Knowledge Graph Layer
**Rationale:** The graph is the primary differentiator. With entities and relations flowing from Phase 1-2, the graph can now be built as a derived projection. This must work before the UI because graph queries inform UI design.
**Delivers:** Domain event bus (in-process async), Neo4j sync from entity change events, graph model with intermediate nodes and typed relationships, multi-hop dependency traversal, blast radius / impact analysis, graph query API endpoints, reconciliation job for drift detection, `rebuild_graph()` command.
**Features addressed:** Graph construction, multi-hop queries, blast radius analysis, graph query API.
**Pitfalls to avoid:** Dual-store consistency drift (Pitfall 2) -- event-driven sync with reconciliation from day one. Supernode bottleneck (Pitfall 6) -- design intermediate nodes upfront. Relationships as second-class (Pitfall 9) -- properties on all relationships.

### Phase 4: Additional Connectors and Provenance
**Rationale:** With the connector framework proven by GitLab, add GitHub and Kubernetes. Multi-source scenarios require provenance tracking to resolve conflicts.
**Delivers:** GitHub connector, Kubernetes connector, webhook/event-driven sync, entity provenance tracking (property-level source attribution), conflict resolution with priority rules, incremental/delta sync.
**Features addressed:** GitHub connector, K8s connector, webhook sync, entity provenance, incremental sync.
**Pitfalls to avoid:** Webhook ordering/dedup (Pitfall 11) -- idempotent processing with event IDs. Provenance conflicts (Pitfall 12) -- property-level provenance with priority rules designed into storage.

### Phase 5: Web UI and Search
**Rationale:** The UI is purely a consumer of stable APIs. Building it after the API, data, and graph layers ensures the UI reflects real capabilities rather than driving premature API design. Search enhances the browse experience.
**Delivers:** Catalog browser (table/card views with column customization), entity detail pages with relations and provenance, graph visualization (force-directed, 2-hop default, expand-on-click), search and filtering (PostgreSQL FTS), blueprint editor UI.
**Features addressed:** Catalog browser, entity detail, graph visualization, search/filtering.
**Pitfalls to avoid:** Information overload (Pitfall 10) -- progressive disclosure, blueprint-defined primary fields, limited graph render depth.

### Phase 6: Polish and Advanced Features
**Rationale:** With core functionality working end-to-end, add features that improve DX and extend the data model.
**Delivers:** JQ mapping playground/tester, mirror properties, aggregation/calculation properties, sync health dashboard, data freshness indicators, semantic search (if warranted).
**Features addressed:** Mapping playground, mirror properties, aggregation properties.
**Pitfalls to avoid:** Overengineering derived properties (Pitfall 14) -- compute async and cache, limit to one-hop relations.

### Phase Ordering Rationale

- **Blueprints before everything** because the type system is the foundation every other component validates against.
- **Connectors before graph** because graph queries are meaningless without real data, and connector development surfaces schema design issues early.
- **Graph before UI** because the graph query capabilities should inform UI design (what to visualize, what queries to expose).
- **UI last** because it is the thinnest layer -- it consumes APIs that must be stable. Building UI early creates pressure to ship before data quality is proven.
- **Provenance in Phase 4** (not Phase 2) because it only matters with multiple connectors writing to the same entities.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 3 (Knowledge Graph):** Neo4j graph modeling for IDP entities is non-trivial. Supernode prevention, relationship property design, and Cypher query optimization for blast radius need phase-level research. The dual-store sync pattern has multiple valid approaches.
- **Phase 4 (Additional Connectors):** Kubernetes connector needs API research (watch vs. poll, RBAC requirements, resource type mapping). Webhook integration patterns vary significantly between GitHub and GitLab.
- **Phase 6 (Advanced Features):** Semantic search / vector embeddings need research into pgvector vs. dedicated vector store, embedding model selection, and indexing strategy.

Phases with standard, well-documented patterns (skip deep research):
- **Phase 1 (Foundation):** FastAPI + SQLAlchemy + JSONB is extremely well-documented. Blueprint/entity CRUD is standard REST.
- **Phase 2 (First Connector):** Port Ocean's open-source framework provides a direct reference implementation for the connector architecture and JQ mapping.
- **Phase 5 (Web UI):** Next.js + React + TanStack is a standard frontend stack with abundant documentation. Graph viz with react-force-graph has working examples.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All technologies verified against current releases (PyPI/NPM). Version pins are current as of March 2026. FastAPI + SQLAlchemy + Neo4j is a well-proven combination. |
| Features | HIGH | Feature landscape derived from 6+ commercial IDP products (Port.io, Backstage, OpsLevel, Cortex, Datadog, Harness). Table stakes are clear and consistent across products. |
| Architecture | MEDIUM-HIGH | Dual-store pattern (PG source of truth + Neo4j projection) is well-documented. In-process event bus is pragmatic for initial scale but may need upgrade path. Connector architecture directly modeled on Port Ocean (open source). |
| Pitfalls | HIGH | Pitfalls sourced from production failure reports, PostgreSQL performance literature, Neo4j modeling guides, and IDP adoption case studies. JSONB indexing pitfalls are especially well-documented. |

**Overall confidence:** MEDIUM-HIGH

### Gaps to Address

- **jq Python bindings on Windows:** The `jq` package (1.11.x) claims Windows AMD64 wheels but this needs validation in the actual CI/build environment. Fallback to `jqpy` adds subprocess overhead.
- **In-process event bus durability:** The recommended in-process async event bus has no delivery guarantees. If the process crashes between PG commit and Neo4j sync, events are lost. The `rebuild_graph()` command and periodic full-sync mitigate this, but the gap should be acknowledged in Phase 3 planning.
- **Neo4j Community Edition limitations:** Single-node only, no clustering. Sufficient for single-org deployment but worth validating that query performance meets requirements with realistic data volumes (10K-50K entities, 100K+ relationships).
- **Celery on Windows:** Celery does not officially support Windows. Development may require WSL or Docker-based Celery workers. This needs validation early in Phase 2.
- **Semantic search approach:** Deferred to Phase 6, but the decision between pgvector (keep it in PostgreSQL) vs. a dedicated vector store needs research when the time comes. Embedding model selection is also open.

## Sources

### Primary (HIGH confidence)
- [Port.io Documentation](https://docs.port.io/) -- Blueprint/entity model, integration patterns, JQ mapping
- [Port Ocean Framework](https://ocean.port.io/) -- Open-source connector architecture reference
- [FastAPI Official Documentation](https://fastapi.tiangolo.com/) -- Security, async patterns, Pydantic integration
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/) -- Async session, JSONB operators
- [Neo4j Developer Documentation](https://neo4j.com/docs/) -- Graph modeling, Cypher query optimization
- [PostgreSQL JSONB Documentation](https://www.postgresql.org/docs/16/datatype-json.html) -- Indexing strategies, operator classes

### Secondary (MEDIUM confidence)
- [Backstage Architecture Overview](https://backstage.io/docs/overview/architecture-overview/) -- Alternative IDP architecture reference
- [Port vs Backstage comparisons](https://www.opslevel.com/resources/port-vs-backstage-whats-the-best-internal-developer-portal) -- Feature gap analysis
- [2025 State of Internal Developer Portals](https://www.port.io/state-of-internal-developer-portals) -- Industry trends and adoption patterns
- [PostgreSQL JSONB Performance Articles](https://pganalyze.com/blog/gin-index) -- GIN index behavior, expression index patterns
- [Neo4j Supernode Modeling](https://medium.com/neo4j/graph-modeling-all-about-super-nodes-d6ad7e11015b) -- Graph modeling best practices

### Tertiary (LOW confidence)
- asyncpg vs psycopg3 benchmarks -- Performance claims need validation with actual query patterns
- react-force-graph at scale -- Limited documentation on performance beyond 5K nodes; may need Cytoscape.js upgrade

---
*Research completed: 2026-03-30*
*Ready for roadmap: yes*
