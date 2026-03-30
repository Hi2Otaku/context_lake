# Architecture Patterns

**Domain:** Internal Developer Portal / Software Catalog with Knowledge Graph
**Researched:** 2026-03-30

## Recommended Architecture

Context Lake follows a layered architecture with six major subsystems. PostgreSQL is the source of truth for all CRUD operations; Neo4j is a derived read-optimized graph store kept in sync via application-level events.

```
+------------------------------------------------------+
|                     Web UI (React)                    |
|  Catalog Browser | Entity Detail | Graph Viz | Admin |
+------------------------------------------------------+
          |                              |
          v                              v
+------------------------------------------------------+
|                   REST API (FastAPI)                  |
|  Blueprint CRUD | Entity CRUD | Search | Graph Query  |
+------------------------------------------------------+
     |          |            |              |
     v          v            v              v
+----------+ +----------+ +----------+ +----------+
| Blueprint| | Entity   | | Graph    | | Search   |
| Engine   | | Engine   | | Engine   | | Engine   |
+----------+ +----------+ +----------+ +----------+
     |          |            |              |
     +-----+----+            |              |
           |                 |              |
           v                 v              v
     +----------+      +----------+   +---------+
     | PostgreSQL|      |  Neo4j   |   | (PG FTS |
     | (JSONB)  |----->| (Graph)  |   | or opt. |
     +----------+ CDC  +----------+   | vector) |
                  event               +---------+
           ^
           |
+------------------------------------------------------+
|              Integration / Sync Engine                |
|   Connector Plugin | JQ Mapping | Scheduler | State  |
+------------------------------------------------------+
     |          |            |
     v          v            v
  [GitLab]  [GitHub]   [Kubernetes]  ... (future)
```

### Component Boundaries

| Component | Responsibility | Communicates With | Data Stores |
|-----------|---------------|-------------------|-------------|
| **Blueprint Engine** | Define/validate entity schemas (types, properties, relations) at runtime. Schema migration, cache invalidation. | Entity Engine (schema enforcement), API layer | PostgreSQL `blueprints` table |
| **Entity Engine** | CRUD for entities. Validate properties against blueprint schema. Manage JSONB storage. Emit change events. | Blueprint Engine (schema lookup), Graph Engine (sync events), Search Engine (index updates) | PostgreSQL `entities` table (JSONB) |
| **Graph Engine** | Maintain Neo4j mirror of entities+relations. Execute multi-hop traversals, impact analysis, blast radius queries. | Entity Engine (consumes events), API layer (query interface) | Neo4j |
| **Integration Engine** | Plugin-based connectors. Fetch data from external sources, transform via JQ, upsert entities. Manage sync state, scheduling, webhooks. | Entity Engine (upsert calls), Blueprint Engine (auto-create blueprints) | PostgreSQL `integrations`, `sync_state` tables |
| **Search Engine** | Full-text search over entities. Optionally vector embeddings for semantic search. | Entity Engine (index updates), API layer | PostgreSQL full-text indexes (initial); vector store (future) |
| **REST API** | HTTP interface for all operations. Authentication, authorization, request validation, pagination. | All engines | None (stateless) |
| **Web UI** | Catalog browsing, entity detail, blueprint editor, graph visualization, search. | REST API exclusively | None (client-side) |

### Data Flow

**Write Path (Manual or API):**
```
Client Request
  -> REST API (validate auth, parse request)
    -> Blueprint Engine (if schema change) or Entity Engine (if entity CRUD)
      -> PostgreSQL (write, source of truth)
      -> Emit domain event (in-process event bus)
        -> Graph Engine listener: upsert node/edges in Neo4j
        -> Search Engine listener: update full-text index
      -> Return response
```

**Write Path (Integration Sync):**
```
Scheduler triggers connector (or webhook arrives)
  -> Connector fetches raw data from external API
  -> JQ Mapping Engine transforms raw data to entity shape
    -> For each mapped entity:
      -> Entity Engine.upsert(entity, source=connector_id)
        -> PostgreSQL write (with provenance metadata)
        -> Domain event -> Graph Engine + Search Engine
  -> Update sync_state (last_sync, cursor, etc.)
```

**Read Path (Catalog Browse):**
```
Client -> REST API -> Entity Engine -> PostgreSQL (JSONB query with filtering/pagination) -> Response
```

**Read Path (Graph Query):**
```
Client -> REST API -> Graph Engine -> Neo4j (Cypher query for traversal) -> Response
```

**Read Path (Search):**
```
Client -> REST API -> Search Engine -> PostgreSQL FTS / vector index -> Response
```

## Patterns to Follow

### Pattern 1: PostgreSQL as Source of Truth, Neo4j as Derived Store

**What:** All writes go through PostgreSQL. Neo4j is populated asynchronously (or semi-synchronously) from domain events emitted after PostgreSQL commits.

**When:** Always. This is the foundational consistency pattern for the dual-store architecture.

**Why:** PostgreSQL provides ACID guarantees, mature tooling, backup/restore. Neo4j excels at traversal queries but is harder to use as a transactional system of record. Treating Neo4j as a read-optimized projection simplifies consistency reasoning.

**Implementation:**
```python
# Entity Engine emits events after PG commit
class EntityEngine:
    async def create_entity(self, blueprint_id: str, data: dict) -> Entity:
        # 1. Validate against blueprint schema
        blueprint = await self.blueprint_engine.get(blueprint_id)
        validated = blueprint.validate(data)

        # 2. Write to PostgreSQL (source of truth)
        entity = await self.repo.create(validated)

        # 3. Emit domain event (consumed by Graph + Search engines)
        await self.event_bus.emit(EntityCreated(entity=entity))

        return entity

# Graph Engine subscribes
class GraphEngine:
    @subscribe(EntityCreated)
    async def on_entity_created(self, event: EntityCreated):
        entity = event.entity
        await self.neo4j.create_node(entity)
        for rel in entity.relations:
            await self.neo4j.create_edge(entity.id, rel.target_id, rel.type)
```

**Confidence:** HIGH -- this is the standard pattern for polyglot persistence with a relational source of truth.

### Pattern 2: Dynamic Schema via Blueprint + JSONB

**What:** Blueprints define entity schemas as JSON Schema-like documents stored in PostgreSQL. Entity properties are stored in a JSONB column, validated at the application layer against the blueprint before write.

**When:** Always for entity CRUD operations.

**Why:** Enables runtime schema definition without DDL migrations. JSONB gives flexible storage with indexing capability (GIN indexes). Validation at the app layer keeps the DB schema stable.

**Implementation:**
```python
# Blueprint defines schema
{
    "identifier": "microservice",
    "title": "Microservice",
    "properties": {
        "language": {"type": "string", "enum": ["python", "go", "typescript"]},
        "repo_url": {"type": "string", "format": "url"},
        "tier": {"type": "string", "enum": ["critical", "standard", "experimental"]}
    },
    "relations": {
        "owned_by": {"target": "team", "cardinality": "single", "required": true},
        "depends_on": {"target": "microservice", "cardinality": "many"}
    }
}
```

```sql
-- Entity table with JSONB
CREATE TABLE entities (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    blueprint_id TEXT NOT NULL REFERENCES blueprints(identifier),
    identifier TEXT NOT NULL,
    title TEXT,
    properties JSONB NOT NULL DEFAULT '{}',
    relations JSONB NOT NULL DEFAULT '{}',
    sources JSONB NOT NULL DEFAULT '{}',  -- provenance tracking
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now(),
    UNIQUE(blueprint_id, identifier)
);

-- GIN index for property queries
CREATE INDEX idx_entities_properties ON entities USING GIN (properties);
```

**Confidence:** HIGH -- this is exactly how Port.io structures blueprints/entities and is well-suited for dynamic catalogs.

### Pattern 3: Ocean-Style Connector Plugin Architecture

**What:** Each integration connector extends a base class providing: auth management, data fetching, JQ-based transformation, state tracking, and error handling. The framework handles scheduling, retry, and entity upsert -- the connector only implements extraction logic.

**When:** For every external data source integration.

**Why:** Follows Port Ocean's proven pattern. Decouples connector-specific logic from the core platform. New connectors are isolated units with a predictable interface.

**Implementation:**
```python
from abc import ABC, abstractmethod

class BaseConnector(ABC):
    """Base class for all integration connectors."""

    @abstractmethod
    async def get_resource_kinds(self) -> list[str]:
        """Return the kinds of resources this connector provides."""
        ...

    @abstractmethod
    async def fetch_resources(self, kind: str) -> AsyncIterator[dict]:
        """Yield raw resources from the external system."""
        ...

    async def sync(self):
        """Full sync orchestration (provided by framework)."""
        for kind in await self.get_resource_kinds():
            mapping = self.get_mapping(kind)
            async for raw_resource in self.fetch_resources(kind):
                if mapping.selector_matches(raw_resource):
                    entity_data = mapping.transform(raw_resource)  # JQ
                    await self.entity_engine.upsert(
                        entity_data,
                        source=self.connector_id
                    )
        await self.update_sync_state()
```

**Confidence:** HIGH -- directly modeled on Port Ocean's open-source framework.

### Pattern 4: JQ Mapping Engine (ETL Transform Layer)

**What:** YAML-configured JQ expressions transform raw API responses into entity shapes. Each mapping specifies: resource kind, selector filter (JQ predicate), and field-level JQ expressions for identifier, blueprint, properties, and relations.

**When:** Every integration sync operation.

**Why:** JQ is a standardized, powerful, well-documented JSON transformation language. YAML config makes mappings declarative and editable without code changes. Matches Port.io's proven approach.

**Implementation:**
```yaml
# connector-config.yaml for GitLab connector
resources:
  - kind: project
    selector:
      query: '.archived == false'
    port:
      entity:
        mappings:
          identifier: '.path_with_namespace | gsub("/"; "-")'
          blueprint: '"microservice"'
          title: '.name'
          properties:
            repo_url: '.web_url'
            language: '.predominant_language // "unknown"'
            default_branch: '.default_branch'
            last_activity: '.last_activity_at'
          relations:
            owned_by: '.namespace.path'
```

**Confidence:** HIGH -- standard JQ usage matching Port Ocean's resource mapping pattern.

### Pattern 5: Application-Level Event Bus for Dual-Store Sync

**What:** Use an in-process async event bus (not Kafka/RabbitMQ) for propagating changes from PostgreSQL writes to Neo4j and search indexes. Events are processed after the PG transaction commits.

**When:** For the initial implementation. Upgrade to a message broker only if you need multi-instance deployment or guaranteed delivery beyond what the app provides.

**Why:** At the expected scale (sub-100K entities), an in-process event bus avoids infrastructure complexity. If Neo4j falls behind, a full re-sync from PostgreSQL (source of truth) can rebuild it. The system is not mission-critical enough to warrant Kafka overhead initially.

**Risk mitigation:** Implement a "rebuild graph from PG" command from day one. If an event is lost, the periodic full-sync from connectors will also heal the graph.

**Confidence:** MEDIUM -- pragmatic for initial scale. Teams at larger scale use Kafka/Debezium CDC, but that adds significant infrastructure complexity.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Neo4j as Source of Truth

**What:** Writing entity data to Neo4j first or treating Neo4j as the primary store for CRUD operations.

**Why bad:** Neo4j's transaction model and tooling for backup/migration is less mature than PostgreSQL. Schema enforcement is weaker. If you lose Neo4j data, you lose everything. JSONB queries in PostgreSQL cover most non-graph use cases.

**Instead:** Always write to PostgreSQL first. Neo4j is a derived, rebuildable projection. Implement `rebuild_graph()` that can reconstruct Neo4j from PostgreSQL at any time.

### Anti-Pattern 2: Tight Coupling Between Connectors and Entity Model

**What:** Writing connector code that directly constructs entity objects with hardcoded property names and relation targets.

**Why bad:** When blueprints change, every connector breaks. Connector code becomes tied to a specific catalog schema.

**Instead:** Use declarative JQ mappings in YAML. The connector fetches raw data; the mapping layer (configured per-deployment) transforms it. Connector code never references blueprint identifiers or property names.

### Anti-Pattern 3: Synchronous Dual-Write (Write to PG + Neo4j in Same Transaction)

**What:** Wrapping PostgreSQL and Neo4j writes in a distributed transaction or writing to both in the same request handler synchronously.

**Why bad:** No native 2PC across PG and Neo4j. Failure in one leaves the other inconsistent. Doubles write latency. Makes error handling extremely complex.

**Instead:** Write to PG, emit event, process Neo4j write asynchronously. Accept eventual consistency (typically sub-second). Provide a rebuild mechanism for recovery.

### Anti-Pattern 4: One Giant API Handler per Endpoint

**What:** Putting schema validation, business logic, database calls, Neo4j sync, and response formatting in a single function.

**Why bad:** Untestable, unmaintainable, impossible to reuse logic across API and integration sync paths.

**Instead:** Layered architecture: API handlers (thin) -> Engine layer (business logic, validation) -> Repository layer (data access) -> Event bus (side effects).

## Scalability Considerations

| Concern | At 1K entities | At 100K entities | At 1M entities |
|---------|---------------|------------------|----------------|
| **PostgreSQL JSONB queries** | No issue, GIN index sufficient | Add blueprint-specific partial indexes, consider materialized views for common queries | Partition entities table by blueprint_id, add read replicas |
| **Neo4j graph traversal** | Trivial, in-memory | Fine with proper indexes on node labels and identifiers | Requires Neo4j clustering, query timeouts, depth limits |
| **Dual-store sync** | In-process event bus, synchronous-like | In-process still works, consider batching | Move to Debezium CDC + message queue for guaranteed delivery |
| **Integration sync** | Sequential, single-threaded per connector | Parallel resource fetching within connectors, batch upserts | Dedicated worker processes, rate limiting, incremental-only sync |
| **API response times** | Sub-50ms | Sub-200ms with pagination | Caching layer (Redis), query result streaming |
| **Search** | PostgreSQL FTS sufficient | PostgreSQL FTS still works, add trigram indexes | Dedicated search engine (Elasticsearch/Meilisearch) or pgvector for semantic |

## Component Build Order (Dependencies)

The build order is dictated by data dependencies -- each layer requires the one below it.

```
Phase 1: Foundation
  Blueprint Engine + PostgreSQL schema
    (everything depends on blueprints existing first)

Phase 2: Core Data
  Entity Engine + JSONB storage + validation
    (depends on: Blueprint Engine)
  REST API - Blueprint + Entity CRUD endpoints
    (depends on: Blueprint + Entity Engines)

Phase 3: Graph Layer
  Domain Event Bus
    (depends on: Entity Engine emitting events)
  Graph Engine + Neo4j sync
    (depends on: Event Bus + Entity Engine)
  Graph query API endpoints
    (depends on: Graph Engine)

Phase 4: Integration Layer
  Connector base class + JQ mapping engine
    (depends on: Entity Engine for upsert)
  First connector (GitLab or GitHub)
    (depends on: Connector framework)
  Sync scheduler + state tracking
    (depends on: Connector framework)

Phase 5: Search + UI
  Search Engine (FTS initially)
    (depends on: Entity Engine + event bus)
  Web UI - Catalog browser, entity detail
    (depends on: REST API being stable)
  Graph visualization
    (depends on: Graph query API)

Phase 6: Additional Connectors + Polish
  GitHub/Kubernetes connectors
    (depends on: Connector framework proven with first connector)
  Entity provenance + conflict resolution
    (depends on: Multiple connectors writing to same entities)
  Semantic search (vector embeddings)
    (depends on: Search infrastructure, lower priority)
```

**Rationale for ordering:**
- Blueprints first because literally every other component references them
- Entity Engine before Graph because Neo4j is derived from PG data
- One connector before many to validate the plugin architecture
- UI last because it is purely a consumer of the API
- Search and semantic features are enhancers, not blockers

## Technology Choices for Architecture Components

| Component | Technology | Rationale |
|-----------|-----------|-----------|
| REST API framework | **FastAPI** (Python) | Async, OpenAPI auto-docs, Pydantic validation, Python ecosystem matches connector code |
| Database ORM/query | **SQLAlchemy 2.0** (async) + raw SQL for JSONB | Mature, async support, good JSONB handling |
| Neo4j driver | **neo4j-python-driver** (async) | Official driver, async support |
| JQ engine | **jq.py** or **pyjq** | Python bindings for libjq. Execute JQ expressions in-process |
| Event bus | **Custom in-process** (asyncio) | Simple pub/sub with async handlers. No infrastructure dependency |
| Web UI framework | **React** + **TypeScript** | Standard choice for complex SPAs |
| Graph visualization | **react-force-graph** or **Cytoscape.js** | react-force-graph for interactive force-directed graphs up to ~10K nodes; Cytoscape.js if more layout options needed |
| Schema validation | **jsonschema** or **Pydantic** | Validate entity properties against blueprint-defined schemas |

## Sources

- [Port.io Documentation](https://docs.port.io/) -- Official Port docs for blueprint/entity/integration patterns
- [Port Ocean Framework](https://ocean.port.io/) -- Open-source connector framework architecture
- [Port Ocean Resource Mapping](https://ocean.port.io/framework/features/resource-mapping/) -- JQ mapping ETL pattern
- [Port Configure Mapping Docs](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-mapping/) -- JQ mapping YAML configuration
- [Backstage Architecture Overview](https://backstage.io/docs/overview/architecture-overview/) -- Alternative IDP architecture reference
- [graph-sync (Kafka PG-to-Neo4j)](https://github.com/ww-tech/graph-sync) -- Dual-store sync pattern using Kafka
- [Neo4j Graph Visualization Tools](https://neo4j.com/docs/getting-started/graph-visualization/graph-visualization-tools/) -- Graph viz library comparison
- [react-force-graph](https://lyonwj.com/blog/graph-visualization-with-graphql-react-force-graph) -- Force-directed graph visualization for React
