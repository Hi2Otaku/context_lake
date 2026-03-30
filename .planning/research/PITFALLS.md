# Domain Pitfalls

**Domain:** Internal Developer Portal / Software Catalog with Knowledge Graph
**Researched:** 2026-03-30

## Critical Pitfalls

Mistakes that cause rewrites, adoption failure, or major architectural rework.

---

### Pitfall 1: Stale Catalog Syndrome — The Silent Adoption Killer

**What goes wrong:** The catalog data becomes outdated within days or weeks. Developers check the portal once, find incorrect ownership, missing services, or stale metadata, and never return. Adoption stalls below 10% (a pattern observed repeatedly in Backstage deployments outside Spotify).

**Why it happens:** Over-reliance on manual data entry or YAML-file-based registration. Sync connectors are built as afterthoughts rather than first-class citizens. Initial data load succeeds but incremental sync breaks silently.

**Consequences:** The portal becomes "that thing nobody trusts." Leadership questions the investment. Developers build their own tribal knowledge systems. The knowledge graph is useless because it reflects a months-old reality.

**Prevention:**
- Build automated sync connectors (GitLab, GitHub, Kubernetes) BEFORE building the catalog UI. Data quality drives adoption, not UI polish.
- Implement "data freshness" indicators on every entity — show when it was last synced and from which source.
- Build sync health dashboards from day one: last sync time, error count, entity drift detection.
- Never require developers to manually register entities that can be auto-discovered.

**Detection (warning signs):**
- Sync jobs fail silently with no alerting
- Entity counts plateau while actual infrastructure grows
- Users report incorrect data within first month of launch

**Phase relevance:** Must be addressed in the Integration/Connector phase. Do NOT ship the catalog UI until at least one connector produces reliable, auto-refreshing data.

---

### Pitfall 2: PostgreSQL-Neo4j Dual Store Consistency Drift

**What goes wrong:** Entities exist in PostgreSQL but not in Neo4j (or vice versa). Relationships in the graph become stale or orphaned. The catalog shows one reality, the knowledge graph shows another. Users lose trust in graph query results.

**Why it happens:** Traditional ACID transactions cannot span PostgreSQL and Neo4j. Developers underestimate the complexity of eventual consistency between two databases. Failure paths in sync logic are incomplete — the happy path works, but partial failures (Neo4j write succeeds, PostgreSQL commit fails) corrupt state.

**Consequences:** Graph queries return incorrect blast radius analysis. Impact assessments miss critical dependencies. Orphaned nodes accumulate and degrade Neo4j query performance. Debugging cross-database inconsistencies is extremely time-consuming.

**Prevention:**
- PostgreSQL is the source of truth, always. Neo4j is a read-optimized projection.
- Use an event-driven sync pattern: all mutations go to PostgreSQL first, then emit events (via an outbox table or CDC) that asynchronously update Neo4j.
- Build a reconciliation job that periodically compares entity/relationship counts and flags drift.
- Implement compensating actions (Saga pattern): if the Neo4j write fails, queue it for retry rather than rolling back PostgreSQL.
- Never allow direct writes to Neo4j — all data flows through PostgreSQL.

**Detection (warning signs):**
- Entity counts differ between PostgreSQL and Neo4j
- Graph queries return entities that no longer exist in the catalog
- Relationship counts in Neo4j exceed what PostgreSQL relations define

**Phase relevance:** Address in the Data Layer phase. The sync mechanism must be designed and tested before any graph query features are built. The reconciliation job should be one of the first operational tools built.

---

### Pitfall 3: JSONB Schema Validation Gaps

**What goes wrong:** Invalid entity data enters PostgreSQL because JSONB has no built-in schema enforcement. A connector pushes an entity with a string where a number is expected. A blueprint change makes existing data invalid. The application layer validates on write but not on migration, import, or direct database operations.

**Why it happens:** JSONB is schema-flexible by design. Application-level validation is bypass-able (manual SQL, migration scripts, bulk imports). Blueprint schema evolution creates a disconnect between the validation rules and existing stored data.

**Consequences:** API returns unexpected data types, crashing UI components. Graph sync breaks because it expects consistent property types. Search indexes produce wrong results. Debugging data corruption across thousands of entities is painful.

**Prevention:**
- Implement validation at the database level using PostgreSQL CHECK constraints or `pg_jsonschema` extension — do NOT rely solely on application-level validation.
- Store the blueprint version with each entity. When blueprints change, run a migration check that identifies non-conforming entities.
- Build a "schema compliance" background job that periodically validates all entities against their current blueprint.
- For bulk imports and connector syncs, validate BEFORE inserting — never trust external data.
- Treat blueprint schema changes as migrations: require explicit "migrate existing entities" steps.

**Detection (warning signs):**
- API responses contain unexpected `null` values or wrong types
- Frontend crashes on specific entity detail pages
- Graph sync errors mentioning type mismatches

**Phase relevance:** Must be designed into the Blueprint/Schema phase. The validation pipeline should be built and tested before any connector writes data.

---

### Pitfall 4: GIN Index Performance Trap on JSONB

**What goes wrong:** Developers create a default GIN index on the entire JSONB column expecting fast queries. Queries using the `->>` operator (the most common one) bypass the GIN index entirely, causing sequential scans on tables with hundreds of thousands of entities. Performance degrades silently as data grows.

**Why it happens:** PostgreSQL's JSONB GIN indexes only support containment operators (`@>`, `?`, `?|`, `?&`). The `->>` text extraction operator, which is what most developers naturally reach for (e.g., `WHERE properties->>'language' = 'Python'`), cannot use GIN indexes. The query planner has no statistics for JSONB internals, so it makes poor decisions.

**Consequences:** Catalog listing pages slow to multi-second load times at a few thousand entities. Search becomes unusable. Developers blame PostgreSQL and consider migrating to a different database when the fix is straightforward.

**Prevention:**
- Do NOT create a blanket GIN index on the properties JSONB column.
- Create expression B-tree indexes on frequently queried keys: `CREATE INDEX idx_entity_language ON entities ((properties->>'language'))`.
- Use containment queries (`WHERE properties @> '{"language": "Python"}'`) with `jsonb_path_ops` GIN operator class when you need flexible querying — this is 5x faster than the default `jsonb_ops` class.
- Run `EXPLAIN (ANALYZE, BUFFERS)` on every query pattern during development. Make this a code review requirement.
- Extract high-cardinality, frequently-filtered properties into dedicated columns (hybrid approach). Blueprint identifier, entity type, and status should be first-class columns, not buried in JSONB.

**Detection (warning signs):**
- `EXPLAIN` shows sequential scans on entity tables
- Query times increase linearly with row count
- GIN index size grows disproportionately large relative to data

**Phase relevance:** Address in the Data Layer phase when designing the entity storage schema. Must be validated with realistic data volumes (10K+ entities) before considering the schema "done."

---

### Pitfall 5: JQ Mapping Expressions Become Unmaintainable

**What goes wrong:** Integration mappings start simple (`.name`, `.id`) but grow into multi-line JQ expressions with nested conditionals, array manipulations, `reduce` operations, and error handling. Nobody can debug them. A small change to the source API breaks mappings silently. When a connector sync fails, the error message is "jq: error (at <stdin>:0): null is not iterable" with no context about which mapping or which source field caused it.

**Why it happens:** JQ is a pure-functional concatenative language that looks deceptively simple. Its implicit output flattening, branching semantics, and `reduce` gotchas catch even experienced users. There is no IDE support, no type checking, and minimal debugging capability. Error messages reference stream positions, not field names.

**Consequences:** Only the original author can modify mappings. Connector maintenance becomes a bottleneck. Failed syncs produce cryptic errors that take hours to diagnose. Organizations avoid writing new connectors because the mapping layer is intimidating.

**Prevention:**
- Limit JQ expression complexity: if a mapping needs more than a single-line expression, decompose it into named intermediate steps or handle the transformation in Python code instead.
- Build a JQ sandbox/testing UI where users can paste sample source data and see the transformation result live, with clear error highlighting.
- Wrap JQ execution with context-aware error handling: catch JQ errors and annotate them with the mapping name, entity type, and source field path.
- Store sample payloads alongside each mapping for regression testing. When source APIs change, tests break before production does.
- Validate mapping outputs against the target blueprint schema before persisting — catch type mismatches at the mapping layer, not at storage time.

**Detection (warning signs):**
- JQ expressions exceeding 3 lines or containing `reduce`/`group_by`
- Connector sync failures with opaque JQ error messages
- Team members avoiding mapping modifications

**Phase relevance:** Address in the Integration/Connector phase. The JQ execution wrapper with enhanced error reporting should be built before any production connectors.

---

### Pitfall 6: Knowledge Graph Supernode Bottleneck

**What goes wrong:** Certain entity types (e.g., a "Production" environment node, a "Platform" team node, or a "Kubernetes" cluster node) accumulate thousands of relationships. Any graph traversal that touches these nodes explodes in cost. A "blast radius" query that should take milliseconds takes 30+ seconds because it traverses through a supernode.

**Why it happens:** The graph model naively connects all entities to shared resources without intermediate categorization. In an IDP context, this is almost guaranteed: one Kubernetes cluster may host hundreds of services, one team may own dozens of components, one environment connects to everything.

**Consequences:** Graph queries become unusable for the most valuable use cases (impact analysis, dependency traversal). Users avoid the knowledge graph. The core differentiator of the product fails to deliver.

**Prevention:**
- Model with intermediate nodes from day one: instead of `Service -[:DEPLOYED_TO]-> Cluster`, use `Service -[:DEPLOYED_TO]-> Namespace -[:IN_CLUSTER]-> Cluster`.
- Set relationship degree thresholds: if a node exceeds 500 relationships of the same type, the model needs redesign.
- Use relationship type specificity: instead of generic `RELATES_TO`, use typed relationships (`OWNS`, `DEPLOYS_TO`, `DEPENDS_ON`) so traversals can filter at the relationship level.
- For common queries (blast radius, dependency chain), pre-compute results or use materialized subgraphs rather than real-time traversal.
- Profile queries with `EXPLAIN` and `PROFILE` in Cypher during development.

**Detection (warning signs):**
- Any single node with 500+ relationships of the same type
- Graph queries taking more than 2 seconds
- `PROFILE` showing AllNodesScan or full relationship expansion

**Phase relevance:** Address in the Knowledge Graph phase. The graph model should be designed with known supernode candidates identified upfront (environments, clusters, teams, organizations).

---

## Moderate Pitfalls

---

### Pitfall 7: Blueprint Evolution Without Migration Strategy

**What goes wrong:** Blueprints (dynamic schemas) are created and modified freely. Adding a required property to a blueprint instantly invalidates all existing entities. Removing a property orphans data in JSONB that still occupies storage and confuses search. Renaming a property loses historical data.

**Prevention:**
- Treat blueprint changes like database migrations: require explicit migration plans for breaking changes.
- Distinguish between additive changes (new optional property — safe) and breaking changes (new required property, type change, removal — requires migration).
- Implement a "blueprint version" field on entities. Allow old entities to coexist with new schema until migrated.
- Build a "migration dry-run" that reports how many entities would be affected by a blueprint change before applying it.

**Detection (warning signs):**
- Entities failing validation after a blueprint update
- Users complaining about "missing" data after schema changes
- Increasing number of `null` properties across entities

**Phase relevance:** Blueprint/Schema phase. Migration tooling should exist before blueprints are exposed to users.

---

### Pitfall 8: Connector Error Handling Swallows Failures

**What goes wrong:** A connector fails to fetch data from GitLab (rate limit, network timeout, auth token expired). The error is logged but the sync reports "success" because it synced the entities it could reach. The catalog silently loses entities or shows stale data for the entities that failed to sync.

**Prevention:**
- Define sync outcomes explicitly: FULL_SUCCESS, PARTIAL_SUCCESS, FAILURE. Never report PARTIAL_SUCCESS as SUCCESS.
- Track expected entity counts from the source and compare with actual synced counts. Flag large discrepancies.
- Implement per-entity sync status: track last successful sync time per entity, not just per connector run.
- Build dead-letter queues for failed entity syncs — retry individually rather than re-running the entire sync.
- Alert on auth token expiration BEFORE it happens (check token expiry timestamps proactively).

**Detection (warning signs):**
- Entity counts drop after a sync run
- Connector logs show warnings but sync status shows success
- Sporadic "entity not found" errors in the API

**Phase relevance:** Integration/Connector phase. Error handling contracts must be defined in the base connector class.

---

### Pitfall 9: Graph Model Treats Relationships as Second-Class

**What goes wrong:** The graph is built by dumping entities as nodes and drawing edges between them based on foreign-key-style references. Relationships carry no properties, no timestamps, no provenance. The graph becomes a relational database with extra steps rather than a proper knowledge graph.

**Prevention:**
- Model relationships with properties: `DEPENDS_ON` should carry `since`, `confidence`, `source` (which connector discovered it), `strength`.
- Use intermediate nodes for complex relationships: instead of `Service -[:USES {config: "..."}]-> Database`, model `Service -[:CONNECTS_VIA]-> Connection -[:TARGETS]-> Database` when connections have their own lifecycle.
- Store temporal data on relationships: when was this relationship discovered, when was it last confirmed, has it been removed from the source?
- Distinguish between declared relationships (from blueprints) and discovered relationships (from connectors).

**Detection (warning signs):**
- All relationships are bare (no properties)
- Cannot answer "when did this dependency appear?" or "which connector discovered this?"
- Graph queries return technically correct but contextually useless results

**Phase relevance:** Knowledge Graph phase. Relationship model design should happen before the first graph data is written.

---

### Pitfall 10: Catalog UI Information Overload

**What goes wrong:** The catalog browser shows every property of every entity in dense table views. Entity detail pages display 30+ fields with no hierarchy. The graph visualization renders hundreds of nodes as an unreadable hairball. Developers cannot find what they need and abandon the portal.

**Prevention:**
- Design entity views with progressive disclosure: summary (3-5 key properties) -> detail -> raw data. Never show everything at once.
- Let blueprints define which properties are "primary" (shown in listings) vs. "detail" (shown on entity pages) vs. "advanced" (collapsed by default).
- For graph visualization, limit default render to 2 hops and the immediate neighborhood. Provide expand-on-click rather than rendering the full graph.
- Build the search experience first: if developers can find what they need in 2 seconds, they will use the portal. Catalog browsing is a fallback.
- Show data provenance inline: "Last synced from GitLab 2 hours ago" builds trust.

**Detection (warning signs):**
- Entity listing pages show more than 8 columns
- Graph visualization takes more than 3 seconds to render
- Users use browser Ctrl+F instead of the portal's search

**Phase relevance:** Web UI phase. UX wireframes should be validated against real entity data (not lorem ipsum) before building.

---

### Pitfall 11: Webhook Delivery Guarantees and Ordering

**What goes wrong:** Webhooks from GitHub/GitLab arrive out of order, are delivered multiple times, or are lost entirely. A "repository deleted" webhook arrives before the "repository created" webhook. The connector creates a ghost entity. Duplicate webhooks create duplicate entities or trigger redundant processing.

**Prevention:**
- Implement idempotent webhook processing: use source event IDs to deduplicate. Never process the same event twice.
- Do not rely solely on webhooks for data integrity — always pair with periodic full sync (reconciliation).
- Handle out-of-order events by comparing timestamps: if the incoming event is older than the last processed event for that entity, skip it.
- Use a webhook ingestion queue (even a simple database table) rather than processing webhooks synchronously. This prevents data loss if processing fails.
- Validate webhook signatures to prevent spoofed events.

**Detection (warning signs):**
- Duplicate entities appearing in the catalog
- Entities that were deleted in the source still present in the catalog
- Webhook processing errors during high-activity periods

**Phase relevance:** Integration/Connector phase. Webhook infrastructure should be tested with chaos scenarios (duplicate delivery, out-of-order, delayed) before going live.

---

### Pitfall 12: Entity Provenance Conflicts Across Connectors

**What goes wrong:** Multiple connectors sync data about the same entity (e.g., GitHub provides the repo, Kubernetes provides deployment status, and a manually registered entry provides ownership). When connectors disagree on a property value, the last-write-wins strategy produces flickering data — the value changes every sync cycle depending on which connector runs last.

**Prevention:**
- Define a property-level provenance model: each property tracks which source set it and when.
- Implement priority rules per property per source: e.g., "team ownership comes from GitLab CODEOWNERS, not Kubernetes labels."
- Allow manual overrides that are explicitly protected from connector overwrites (a "pinned" flag).
- Display provenance in the UI: "Owner: Platform Team (source: GitLab, last synced 1h ago)" builds transparency and trust.

**Detection (warning signs):**
- Property values oscillating between two values across sync runs
- Users complaining that their manual edits keep getting overwritten
- Ownership or status fields showing incorrect data after sync

**Phase relevance:** Integration/Connector phase. Provenance model must be designed into the entity storage schema, not bolted on later.

---

## Minor Pitfalls

---

### Pitfall 13: Neo4j Memory Configuration Defaults Are Wrong

**What goes wrong:** Neo4j is deployed with default memory settings. The page cache is too small for the graph, causing disk I/O on every traversal. The heap is undersized, causing GC pauses during complex queries.

**Prevention:**
- Use `neo4j-admin server memory-recommendation` to size heap and page cache based on actual data volume.
- Page cache should be large enough to hold the entire graph in memory for an IDP-scale deployment (typically a few GB).
- Monitor GC pause times and page cache hit ratios from day one.

**Phase relevance:** Infrastructure/deployment phase.

---

### Pitfall 14: Overengineering Derived Properties

**What goes wrong:** Derived/calculated properties (count of dependencies, average uptime, etc.) are computed on every read. With complex blueprints referencing other blueprints, a single entity detail page triggers dozens of cascading queries.

**Prevention:**
- Compute derived properties asynchronously and cache them. Update on entity change events, not on read.
- Set clear limits: derived properties can reference immediate relations only (one hop), not transitive relations.
- Include a "computed at" timestamp so users know how fresh the derived value is.

**Phase relevance:** Blueprint/Schema phase. Derived property computation strategy should be designed before implementation.

---

### Pitfall 15: Ignoring Connector Rate Limits

**What goes wrong:** A full sync of a GitHub organization with 500+ repos hits API rate limits within minutes. The connector either crashes or silently skips remaining entities.

**Prevention:**
- Implement adaptive rate limiting: read `X-RateLimit-Remaining` headers and throttle proactively.
- Use conditional requests (ETags, `If-Modified-Since`) to reduce API calls during incremental sync.
- Cache API responses with appropriate TTLs.
- Implement exponential backoff with jitter on 429 responses.

**Phase relevance:** Integration/Connector phase. Rate limit handling should be in the base connector class.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Blueprint/Schema Design | Schema evolution breaks existing entities (Pitfall 7) | Build migration tooling alongside blueprint CRUD |
| Data Layer (PostgreSQL + Neo4j) | JSONB index misuse causes slow queries (Pitfall 4) | Test with 10K+ entities; use expression indexes |
| Data Layer (PostgreSQL + Neo4j) | Dual store consistency drift (Pitfall 2) | Event-driven sync with reconciliation job |
| Data Layer (PostgreSQL + Neo4j) | JSONB validation gaps (Pitfall 3) | Database-level constraints + periodic compliance checks |
| Integration/Connector | Stale data kills adoption (Pitfall 1) | Automated sync before manual UI; freshness indicators |
| Integration/Connector | Error handling swallows failures (Pitfall 8) | Explicit sync outcome states; per-entity tracking |
| Integration/Connector | JQ mappings become unmaintainable (Pitfall 5) | Complexity limits; sandbox UI; context-aware errors |
| Integration/Connector | Webhook ordering/dedup issues (Pitfall 11) | Idempotent processing; periodic full reconciliation |
| Integration/Connector | Multi-source provenance conflicts (Pitfall 12) | Property-level provenance with priority rules |
| Integration/Connector | API rate limit exhaustion (Pitfall 15) | Adaptive throttling in base connector class |
| Knowledge Graph | Supernode bottleneck (Pitfall 6) | Intermediate nodes; relationship type specificity |
| Knowledge Graph | Relationships as second-class (Pitfall 9) | Properties on relationships; temporal tracking |
| Web UI | Information overload (Pitfall 10) | Progressive disclosure; blueprint-defined primary fields |
| Infrastructure | Neo4j memory misconfiguration (Pitfall 13) | Use memory recommendation tool; monitor from day one |

## Sources

- [Building an Internal Developer Portal? Avoid These Costly Mistakes](https://www.agileanalytics.cloud/blog/building-an-internal-developer-portal-avoid-these-common-mistakes)
- [2025 State of Internal Developer Portals (Port.io)](https://www.port.io/state-of-internal-developer-portals)
- [What are Internal Developer Portals? Use Cases & Common Pitfalls (Port.io)](https://www.port.io/glossary/internal-developer-portals)
- [When To Avoid JSONB In A PostgreSQL Schema (Heap)](https://www.heap.io/blog/when-to-avoid-jsonb-in-a-postgresql-schema)
- [PostgreSQL JSONB GIN Indexes: Why Your Queries Are Slow](https://dev.to/polliog/postgresql-jsonb-gin-indexes-why-your-queries-are-slow-and-how-to-fix-them-12a0)
- [Pitfalls of JSONB indexes in PostgreSQL](https://vsevolod.net/postgresql-jsonb-index/)
- [Understanding Postgres GIN Indexes: The Good and the Bad](https://pganalyze.com/blog/gin-index)
- [How to avoid performance bottlenecks when using JSONB in PostgreSQL](https://www.metisdata.io/blog/how-to-avoid-performance-bottlenecks-when-using-jsonb-in-postgresql)
- [Data Modeling Design Mistakes to Avoid in Graph Databases (Neo4j)](https://neo4j.com/blog/graph-data-science/data-modeling-pitfalls/)
- [Neo4j Super Node Performance Issues](https://jboylantoomey.com/post/neo4j-super-node-performance-issues)
- [Graph Modeling: All About Super Nodes (Neo4j)](https://medium.com/neo4j/graph-modeling-all-about-super-nodes-d6ad7e11015b)
- [Polyglot Persistence: Database Per Service Pattern](https://www.dataexpert.io/blog/polyglot-persistence-database-per-service-pattern)
- [graph-sync: Keep PostgreSQL and Neo4j in sync using Kafka Connector (GitHub)](https://github.com/ww-tech/graph-sync)
- [What is JQ? Why Use it? (Port.io)](https://www.port.io/glossary/jq)
- [Branching Compositional Data Transformations in jq (ACM)](https://dl.acm.org/doi/10.1145/3623504.3623567)
- [What are the technical disadvantages of Backstage? (Port.io)](https://www.port.io/blog/what-are-the-technical-disadvantages-of-backstage)
- [3 Strategies for a Complete Software Catalog (Roadie)](https://roadie.io/blog/3-strategies-for-a-complete-software-catalog/)
- [Spotify Backstage: Features, Benefits & Challenges in 2025 (Cortex)](https://www.cortex.io/post/an-overview-of-spotify-backstage)
- [Port.io Webhook Integration Docs](https://docs.port.io/build-your-software-catalog/custom-integration/webhook/)
- [Port Ocean Framework](https://ocean.port.io/)
