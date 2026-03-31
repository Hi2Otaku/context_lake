# Phase 6: Knowledge Graph - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 06-knowledge-graph
**Areas discussed:** Sync mechanism, Graph data model, Query API design, Reconciliation

---

## Sync Mechanism

### Q1: Change propagation approach

| Option | Description | Selected |
|--------|-------------|----------|
| Service-layer hooks | Add sync calls directly in EntityService and RelationService after create/update/delete. Simplest, immediate consistency, no new infrastructure. | ✓ |
| Redis pub/sub events | Services publish events to Redis channels, a subscriber writes to Neo4j. Decoupled, async. | |
| Batch rebuild only | No real-time sync. Periodic full rebuild of Neo4j from PostgreSQL. | |

**User's choice:** Service-layer hooks
**Notes:** Recommended as simplest approach with immediate consistency

### Q2: Sync timing

| Option | Description | Selected |
|--------|-------------|----------|
| Synchronous | Neo4j write happens in the same request. API response confirms both stores updated. | ✓ |
| Fire-and-forget async | Neo4j write dispatched as background task. API returns immediately after PostgreSQL commit. | |
| You decide | Claude picks the best approach. | |

**User's choice:** Synchronous
**Notes:** Strong consistency preferred over latency optimization

### Q3: Connector sync coverage

| Option | Description | Selected |
|--------|-------------|----------|
| Both — all paths | Any entity/relation creation (API or connector sync) triggers Neo4j update. | ✓ |
| API writes only | Only direct REST API operations sync to Neo4j. | |
| You decide | Claude picks based on complexity. | |

**User's choice:** Both — all paths
**Notes:** Graph must be complete regardless of data source

---

## Graph Data Model

### Q4: Node label strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Blueprint as label | Node label = blueprint identifier. Typed Cypher queries. | |
| Generic :Entity label | All nodes are :Entity with a blueprint_identifier property. | |
| Both labels | Nodes get both :Entity AND blueprint-specific label. | ✓ |

**User's choice:** Both labels
**Notes:** Maximum flexibility for querying across all entities or by type

### Q5: Property projection

| Option | Description | Selected |
|--------|-------------|----------|
| Core fields only | Title, identifier, blueprint_id, owner, timestamps. Keep nodes lightweight. | ✓ |
| All JSONB properties | Project all entity properties onto the node. | |
| Core + selected | Core fields plus configurable subset per blueprint. | |

**User's choice:** Core fields only
**Notes:** Neo4j for traversal, PostgreSQL as source of truth for full data

### Q6: Edge type mapping

| Option | Description | Selected |
|--------|-------------|----------|
| Relation identifier as type | Edge type = relation identifier (e.g. -[:DEPLOYED_IN]->). | ✓ |
| Generic RELATES_TO | All edges are :RELATES_TO with property. | |
| You decide | Claude picks. | |

**User's choice:** Relation identifier as type
**Notes:** Natural graph semantics

---

## Query API Design

### Q7: Query exposure

| Option | Description | Selected |
|--------|-------------|----------|
| Dedicated endpoints | Purpose-built endpoints for traverse and blast-radius. Structured, secured. | ✓ |
| Cypher pass-through | POST endpoint with raw Cypher. Maximum flexibility, security risk. | |
| Query DSL | Custom JSON query language translating to Cypher. | |

**User's choice:** Dedicated endpoints
**Notes:** No raw Cypher exposure for security

### Q8: Blast radius response format

| Option | Description | Selected |
|--------|-------------|----------|
| Flat affected list | [{entity, depth, path}]. Simple to consume and paginate. | ✓ |
| Tree structure | Nested tree rooted at source. More visual but harder to paginate. | |
| You decide | Claude picks. | |

**User's choice:** Flat affected list

### Q9: Traversal filters

| Option | Description | Selected |
|--------|-------------|----------|
| Yes — both filters | Filter by blueprint type and/or relation type. | ✓ |
| No filtering | Traverse all types. Simpler but noisy. | |
| You decide | Claude picks. | |

**User's choice:** Yes — both filters
**Notes:** Essential for useful blast radius analysis

---

## Reconciliation

### Q10: Consistency mechanism

| Option | Description | Selected |
|--------|-------------|----------|
| Full rebuild command | CLI/API command to drop and rebuild Neo4j from PostgreSQL. | |
| Incremental diff check | Periodic job comparing counts/checksums between stores. | |
| Both rebuild + health check | Full rebuild command PLUS lightweight health endpoint for drift detection. | ✓ |

**User's choice:** Both rebuild + health check
**Notes:** Rebuild for disaster recovery, health endpoint for monitoring

### Q11: Neo4j availability

| Option | Description | Selected |
|--------|-------------|----------|
| Optional / graceful | App works without Neo4j. Graph endpoints return 503. Sync hooks warn but don't fail writes. | ✓ |
| Required | App refuses to start without Neo4j. | |
| You decide | Claude picks. | |

**User's choice:** Optional / graceful
**Notes:** Better dev experience, don't require Neo4j container for non-graph work

---

## Claude's Discretion

- Neo4j driver connection pooling and session management
- Cypher query construction for traversal and blast radius
- Graph rebuild batching strategy
- Health check diff algorithm
- Docker Compose Neo4j service configuration

## Deferred Ideas

None — discussion stayed within phase scope
