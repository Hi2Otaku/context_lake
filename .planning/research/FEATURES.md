# Feature Landscape

**Domain:** Internal Developer Portal / Software Catalog with Knowledge Graph
**Researched:** 2026-03-30
**Reference products:** Port.io, Backstage (Spotify/CNCF), OpsLevel, Cortex, Datadog IDP, Harness IDP

## Table Stakes

Features users expect from an IDP software catalog. Missing any of these means the product feels incomplete or unusable for its core purpose.

### Layer 1: Data Model Engine

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Dynamic Blueprint CRUD | Port, OpsLevel, Backstage all let you define entity types at runtime or via config. A fixed schema is a dealbreaker -- every org's software model is different. | Medium | Must support create/update/delete of blueprints without redeployment. Port uses API + UI; Backstage uses YAML descriptors. |
| Rich property types | Users need string, number, boolean, array, object, URL, email, datetime, markdown, enum, user/team references. Port supports ~20 property types. | Medium | Format variants (url, email, etc.) are essential for UI rendering and validation. |
| Relations between blueprints | The entire value of a catalog is showing how things connect. Single-relation (service -> team) and many-relation (service -> [packages]) are both required. Port and Backstage both treat relations as first-class. | Medium | Must support required/optional, and ideally reverse-relation auto-generation. |
| Entity CRUD with validation | Create, read, update, delete entities that conform to blueprint schemas. Backstage ingests YAML; Port supports API + UI + integration-driven creation. | Medium | Schema validation on write is non-negotiable. JSONB storage gives flexibility. |
| Ownership tracking | Every entity must have an owner (team or user). This is the #1 question catalogs answer: "who owns this?" All IDP products enforce this. | Low | Should be a built-in relation pattern, not just a property. |
| Search and filtering | Faceted search across entities by type, property values, ownership, tags. Every catalog product has this. Backstage has global search; Port has filter builder UI. | Medium | Must support text search + structured filters. Semantic search is a differentiator (see below). |

### Layer 2: Integration Framework

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Plugin-based connector architecture | Port Ocean, Backstage plugins, OpsLevel integrations -- all use a pluggable model. Must be extensible without core changes. | High | Base class with auth, fetch, error handling, normalization hooks. Port Ocean is async Python with kind-based handlers. |
| Git provider connectors (GitHub/GitLab) | Table stakes for any engineering org. Repos, teams, languages, CI status. Port and Backstage both ship with these on day one. | Medium | Must map repos to service entities, extract metadata (languages, README, ownership files). |
| Kubernetes connector | K8s is the runtime for most modern services. Namespaces, deployments, pods, services, health status. Port, Backstage, OpsLevel all have K8s integration. | Medium | Needs both cluster-level and namespace-level entity creation. |
| Data mapping/transformation | JQ-based mapping (Port) or YAML templates (Backstage) to transform raw API responses into catalog entities. Without this, every connector is hardcoded. | High | JQ is the right choice -- powerful, standardized, developer-familiar. Port's JQ playground for testing is a great UX pattern. |
| Full sync (initial + periodic) | Bulk import all data from a source. Every integration product supports this. Without it, catalog starts empty. | Medium | Must handle large datasets without timeout. Pagination support required. |
| Webhook/event-driven sync | Real-time updates when things change in source systems. Port Ocean subscribes to webhooks (e.g., PagerDuty incident.created). Backstage uses polling by default but supports event-driven. | Medium | Falls back to polling if webhooks unavailable. |

### Layer 6: API + Web UI

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| REST API for all operations | Blueprint CRUD, Entity CRUD, Relations, Search. Every IDP product is API-first. | Medium | OpenAPI spec recommended. Consistent pagination, filtering, error responses. |
| Catalog browser (list/table view) | The primary UI -- browse entities by type, filter, sort. Port has table + card views; Backstage has a catalog page with filters. | Medium | Must support column customization, sorting, pagination, quick filters by type/owner. |
| Entity detail page | Click an entity, see all its properties, relations, provenance. Every IDP has this. Port shows properties + related entities + scorecards on one page. | Medium | Related entities should be clickable (navigate the graph via UI). |
| Authentication | JWT-based API auth is minimum. Every production IDP requires auth. | Low | Basic JWT auth is sufficient for v1 per project constraints. |

## Differentiators

Features that set this product apart. Not universally expected, but provide competitive advantage. The Knowledge Graph / Context Lake is the primary differentiator.

### Layer 1: Data Model (Advanced)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Mirror properties | Enrich entity data by pulling properties from related entities. Port calls these "mirror properties" -- e.g., show the owning team's Slack channel on a service entity without duplicating data. | Medium | Requires relation traversal at read time. Enables richer entity detail pages without data duplication. |
| Aggregation/calculation properties | Computed properties: count, avg, sum, min, max across related entities. Port calls these "aggregation properties" -- e.g., count of open incidents for a service. | Medium | Must recompute on relation/entity changes. Enables scorecards-like functionality at the data model level. |
| Schema migration engine | When a blueprint changes, validate impact on existing entities and migrate gracefully. Most IDPs handle this poorly or require manual cleanup. | High | Cache invalidation, relation validation, property coercion. A robust migration engine is rare and valuable. |
| Blueprint versioning | Track blueprint schema changes over time. Enables audit trails and rollback. Port does not expose this prominently; it would be differentiating. | Medium | Git-like history of schema evolution. |

### Layer 2: Integration (Advanced)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Entity provenance tracking | Know which integration sourced which properties, with timestamps and conflict resolution. Most IDPs show "last synced" but not property-level provenance. | High | Critical for trust in multi-source environments. When GitLab and K8s both report on a service, users need to know which value is authoritative. |
| Incremental/delta sync | Only sync changes since last sync, not full re-import. Port Ocean supports this but many connectors fall back to full sync. | Medium | Requires state tracking per connector. Major performance benefit at scale. |
| Mapping playground/tester | Interactive JQ testing against real or sample data before deploying a mapping. Port has this in their UI. | Medium | Dramatically improves integration authoring DX. Reduces trial-and-error cycles. |

### Layer 3: Knowledge Graph / Context Lake (Primary Differentiator)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Graph construction from catalog data | Automatically build a graph from entities + relations. Port announced their "dependency graph" as a major feature. Most catalogs are list-based, not graph-based. | High | Neo4j as the graph store. Dual-write from PostgreSQL entity changes to Neo4j graph. |
| Multi-hop dependency traversal | "What depends on this database, transitively?" -- traverse N hops through the graph. This is the killer feature for incident response and change management. | High | Cypher queries on Neo4j. Must support configurable depth limits. |
| Blast radius / impact analysis | "If this service goes down, what's affected?" -- reverse dependency traversal with scope quantification. Port's dependency graph enables this; few competitors do it well. | High | Combines forward and reverse traversal with criticality weighting. |
| Semantic search (vector embeddings) | Natural language queries: "find the payment processing services" instead of exact keyword matching. Very few IDPs offer this today. | High | Requires embedding generation for entity metadata and vector similarity search. pgvector or dedicated vector store. |
| Graph visualization | Interactive dependency graph rendering in the UI. Port shipped this as a headline feature. Most catalogs only show list/table views. | High | Force-directed or hierarchical layout. Filtering by depth, entity type, relation type. Must be performant for large graphs. |
| Temporal graph queries | "What did the dependency graph look like last Tuesday?" -- historical graph state for post-incident analysis. Almost no IDP offers this. | Very High | Requires versioned graph snapshots or event-sourced graph construction. Major differentiator but very complex. |

### Layer 6: API + UI (Advanced)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Graph query API endpoint | Expose Cypher-like or custom graph query language via REST. Most IDPs only offer CRUD endpoints, not graph traversal endpoints. | High | Must abstract Neo4j query complexity while remaining powerful. |
| Dashboard/widget system | Customizable dashboards with entity counts, charts, dependency maps. Port has a dashboard builder with multiple widget types. | High | Useful but should be deferred after core graph features work. |
| Blueprint editor (visual) | Drag-and-drop or form-based blueprint creation in the UI. Port has this; Backstage requires YAML editing. | Medium | Significantly lowers barrier for non-developer platform engineers. |

## Anti-Features

Features to explicitly NOT build in this scope. These are either out of scope per PROJECT.md, premature, or actively harmful to the core mission.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Scorecard/maturity engine | Deferred per PROJECT.md. Building scorecards before the data model and integration layer are solid leads to scorecards over unreliable data. Port's own scorecards are criticized as "not first-class." | Get the catalog data right first. Aggregation properties in Layer 1 provide basic metric capability. |
| Self-service actions (scaffolding, provisioning) | Deferred per PROJECT.md. Actions are a Layer 5 concern. Building them before the catalog is complete means actions operate on incomplete context. | Focus on read-path excellence. Actions can be added once the catalog is trusted. |
| Full RBAC with entity-level permissions | Deferred per PROJECT.md. Entity-level ACLs add massive complexity to every query. Basic JWT auth is sufficient for single-org deployment. | JWT auth with role claims. Revisit RBAC when multi-team adoption creates real permission needs. |
| SSO/SAML | Enterprise feature deferred per PROJECT.md. Adds auth complexity without core value. | JWT-based auth. SSO integration is straightforward to add later. |
| AI agent / MCP interface | Out of scope per PROJECT.md. The knowledge graph must exist before AI agents can query it meaningfully. | Build the graph API well -- it becomes the foundation AI agents will use later. |
| Backstage-style YAML-file-as-source-of-truth | Backstage requires developers to maintain catalog-info.yaml in every repo. This creates adoption friction and data staleness. Port explicitly moved away from this. | Integration-driven discovery. The catalog should be populated automatically, not by developer toil. |
| Plugin marketplace / UI extension system | Backstage's plugin architecture is powerful but creates massive maintenance burden. For a focused IDP, connector extensibility is sufficient. | Plugin-based connectors yes; plugin-based UI components no. Keep the UI coherent and maintainable. |
| Multi-tenant isolation | Single-org deployment per PROJECT.md. Tenant isolation adds complexity to every data access path. | Single-tenant from day one. Tenant isolation is an architectural decision best made early IF needed, but it is not needed here. |
| Cloud provider resource discovery (AWS/GCP/Azure) | Deferred per PROJECT.md. Massive scope -- each cloud has hundreds of resource types. | Start with Git + K8s. Cloud connectors are a natural Phase 2+ expansion. |

## Feature Dependencies

```
Blueprint CRUD --> Entity CRUD (entities require blueprints)
Blueprint CRUD --> Relation Engine (relations connect blueprints)
Relation Engine --> Mirror Properties (mirrors traverse relations)
Relation Engine --> Aggregation Properties (aggregations span relations)
Entity CRUD --> Integration Connectors (connectors create entities)
Integration Connectors --> Data Mapping (JQ) (mapping transforms raw data to entities)
Integration Connectors --> Sync Mechanisms (full/incremental/webhook)
Entity CRUD + Relation Engine --> Graph Construction (graph built from entities + relations)
Graph Construction --> Multi-hop Queries (queries require graph)
Graph Construction --> Blast Radius Analysis (impact analysis requires graph)
Graph Construction --> Graph Visualization (UI requires graph data)
Entity CRUD --> Search + Filtering (search indexes entities)
Entity CRUD --> Semantic Search (embeddings generated from entity metadata)
Blueprint CRUD + Entity CRUD --> REST API (API exposes CRUD operations)
REST API --> Web UI (UI consumes API)
Authentication --> REST API (auth protects API)
```

## MVP Recommendation

**Prioritize (Phase 1 -- Foundation):**
1. Blueprint CRUD with rich property types -- the schema system everything else depends on
2. Relation engine (single/many, required/optional, reverse) -- connects the data model
3. Entity CRUD with JSONB storage + schema validation -- the core data operations
4. REST API for all above -- enables both UI and integrations to work
5. Basic authentication (JWT) -- protects the API

**Prioritize (Phase 2 -- Data Population):**
1. Connector base class + plugin architecture -- the extensibility foundation
2. GitLab connector -- real-world data validation (per project context: connects to actual infrastructure)
3. GitHub connector -- second source of truth, tests multi-source scenarios
4. JQ mapping engine -- makes connectors flexible without code changes
5. Full sync + incremental polling -- keeps catalog current

**Prioritize (Phase 3 -- Knowledge Graph):**
1. Graph construction (entity/relation sync to Neo4j) -- the core differentiator
2. Multi-hop dependency queries -- the killer query capability
3. Blast radius / impact analysis -- the killer use case
4. Graph query API endpoint -- expose graph power via REST

**Prioritize (Phase 4 -- UI + Search):**
1. Catalog browser (table/card views) -- primary browse experience
2. Entity detail page with relations -- navigate the catalog
3. Graph visualization -- see dependencies visually
4. Search + filtering -- find entities quickly
5. Semantic search -- natural language discovery

**Defer:**
- Scorecards: Until catalog data is trusted and comprehensive
- Self-service actions: Until catalog is the system of record
- Dashboard/widget system: Until core catalog UX is solid
- Temporal graph queries: Very high complexity, defer until graph fundamentals proven
- Blueprint versioning: Nice-to-have after migration engine works
- Kubernetes connector: Phase 2 or 3, after Git connectors validate the framework
- Cloud connectors: Future milestone entirely

## Sources

- [Port.io overview and features](https://docs.port.io/)
- [Port.io Blueprints guide](https://www.port.io/guide/blueprints)
- [Port.io Software Catalog guide](https://www.port.io/guide/software-catalog)
- [Port.io dependency graph announcement](https://www.port.io/blog/announcing-the-software-catalog-dependency-graph)
- [Port Ocean framework documentation](https://ocean.port.io/)
- [Port.io data model configuration](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/)
- [Port.io JQ mapping configuration](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-mapping/)
- [Port.io mirror properties](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/setup-blueprint/properties/mirror-property/)
- [Backstage system model](https://backstage.io/docs/features/software-catalog/system-model/)
- [Backstage entity descriptor format](https://backstage.io/docs/features/software-catalog/descriptor-format/)
- [OpsLevel vs Backstage comparison](https://www.opslevel.com/resources/cortex-vs-backstage-whats-the-best-internal-developer-portal)
- [Port vs Backstage comparison (OpsLevel)](https://www.opslevel.com/resources/port-vs-backstage-whats-the-best-internal-developer-portal)
- [Backstage alternatives 2025 (Port)](https://www.port.io/blog/top-backstage-alternatives)
- [Datadog IDP software catalog](https://docs.datadoghq.com/internal_developer_portal/software_catalog/)
- [2025 State of Internal Developer Portals (Port)](https://www.port.io/state-of-internal-developer-portals)
- [Harness IDP catalog overview](https://developer.harness.io/docs/internal-developer-portal/catalog/overview/)
