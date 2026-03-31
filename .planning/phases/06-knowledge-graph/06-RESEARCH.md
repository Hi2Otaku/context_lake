# Phase 6: Knowledge Graph - Research

**Researched:** 2026-03-31
**Domain:** Neo4j graph database integration, dual-store sync, graph traversal queries
**Confidence:** HIGH

## Summary

This phase projects all PostgreSQL entities and relations into Neo4j as a knowledge graph, enabling multi-hop dependency traversal and blast radius analysis. The core challenge is threefold: (1) building a reliable Neo4j async driver layer that mirrors the existing SQLAlchemy session pattern, (2) inserting synchronous graph sync hooks into EntityService and RelationService without breaking existing functionality, and (3) exposing Cypher-backed traversal and blast radius queries through dedicated REST endpoints.

The Neo4j Python driver 6.1.0 provides a mature async API (`AsyncGraphDatabase.driver`) with built-in connection pooling, retry logic for transient errors, and managed transaction functions (`execute_read`/`execute_write`). The key technical decision -- dynamic labels from blueprint identifiers -- requires string interpolation in Cypher (labels cannot be fully parameterized without APOC), but since blueprint identifiers come from our own validated data (not user input), this is safe with proper sanitization.

**Primary recommendation:** Build a `graph/` module following the existing domain module pattern (service + repository + router + schemas), with a `Neo4jClient` singleton managing the async driver lifecycle and a `GraphSyncService` handling entity/relation projection. Hook into EntityService and RelationService via direct method calls after PostgreSQL operations complete.

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Service-layer hooks in EntityService and RelationService -- after every create/update/delete, synchronously write the corresponding change to Neo4j within the same request.
- **D-02:** Synchronous writes -- Neo4j update happens before the API response returns. If Neo4j fails, the request fails. Simple error handling, strong consistency.
- **D-03:** All data paths trigger graph sync -- both direct REST API writes and connector syncs (execute_sync). Graph is always complete regardless of data source.
- **D-04:** Dual labels on nodes -- every entity gets both `:Entity` AND its blueprint identifier as labels (e.g. `:Entity:GitRepository`, `:Entity:K8sDeployment`).
- **D-05:** Core fields only projected onto nodes -- title, identifier, blueprint_id, owner, created_at, updated_at. Neo4j is for traversal, PostgreSQL is source of truth.
- **D-06:** Relation identifier as Neo4j edge type -- edge type = relation identifier from blueprint definition (e.g. `-[:DEPLOYED_IN]->`).
- **D-07:** Dedicated REST endpoints, no raw Cypher exposure -- `GET /api/v1/graph/traverse/{entity_id}?depth=N`, `GET /api/v1/graph/blast-radius/{entity_id}`.
- **D-08:** Flat affected list for blast radius -- return `[{entity, depth, path}]`.
- **D-09:** Traversal queries support filtering by blueprint type and/or relation type.
- **D-10:** Full rebuild command + health check -- CLI/API command to rebuild Neo4j graph from PostgreSQL, plus health endpoint reporting count mismatches.
- **D-11:** Neo4j connection is optional -- app starts without Neo4j. Graph endpoints return 503. Sync hooks log warnings but don't fail entity writes.

### Claude's Discretion
- Neo4j driver connection pooling and session management details
- Exact Cypher query construction for traversal and blast radius
- Graph rebuild batching strategy (batch size, transaction management)
- Health check diff algorithm (count-based vs checksum-based)
- Docker Compose Neo4j service configuration details

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GRPH-01 | System constructs a Neo4j knowledge graph from all catalog entities and relations | Neo4j async driver API, MERGE-based upsert pattern, dual-label node strategy, graph rebuild command |
| GRPH-02 | Graph supports multi-hop dependency traversal queries (configurable depth 1-5) | Variable-length path patterns in Cypher, label/relationship type filtering, depth parameter |
| GRPH-03 | User can run blast radius / impact analysis queries | Reverse traversal Cypher with variable-length paths, path collection for affected entity list |
| GRPH-04 | System maintains consistency between PostgreSQL and Neo4j via event-driven sync | Service-layer hooks pattern, optional Neo4j connection handling, reconciliation via count comparison |

</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| neo4j | 6.1.0 | Neo4j Python driver (async) | Official driver. AsyncGraphDatabase provides async sessions, connection pooling, managed transactions with automatic retry. Verified latest on PyPI. |
| Neo4j Community | 2025-community | Graph database | Already in docker-compose.yml (under `full` profile). CalVer versioning. Free single-node deployment. |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Docker (neo4j image) | neo4j:2025-community | Dev/test Neo4j instance | Already configured in docker-compose.yml under `full` profile. Move to default profile for this phase. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Raw Cypher via driver | neomodel OGM | Dynamic schemas (blueprints define entity types at runtime) make neomodel class-per-type approach fundamentally incompatible. Raw Cypher is correct. |
| APOC for dynamic labels | String interpolation | APOC adds a dependency and Community Edition may not include all APOC procs. String interpolation with validated blueprint identifiers is simpler and safe. |

**Installation:**
```bash
pip install "neo4j>=6.1.0,<7.0.0"
```

**Version verification:** neo4j 6.1.0 is the latest release on PyPI (confirmed 2026-03-31).

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/
  graph/
    __init__.py
    client.py          # Neo4jClient: async driver lifecycle, get_session helper
    service.py         # GraphSyncService: sync_entity, sync_relation, rebuild, health
    queries.py         # Cypher query builders (traversal, blast radius)
    router.py          # FastAPI router: /api/v1/graph/*
    schemas.py         # Pydantic response models (TraversalResult, BlastRadiusResult)
```

### Pattern 1: Neo4j Async Driver Singleton
**What:** A `Neo4jClient` class managing the `AsyncDriver` lifecycle, created at app startup, closed at shutdown.
**When to use:** All Neo4j interactions go through this client.
**Example:**
```python
# Source: https://neo4j.com/docs/python-manual/current/concurrency/
from neo4j import AsyncGraphDatabase

class Neo4jClient:
    """Manages Neo4j async driver lifecycle."""

    _driver = None

    @classmethod
    async def connect(cls, uri: str, user: str, password: str) -> None:
        cls._driver = AsyncGraphDatabase.driver(
            uri, auth=(user, password),
            max_connection_pool_size=50,
        )
        # Verify connectivity
        await cls._driver.verify_connectivity()

    @classmethod
    async def close(cls) -> None:
        if cls._driver:
            await cls._driver.close()
            cls._driver = None

    @classmethod
    def is_connected(cls) -> bool:
        return cls._driver is not None

    @classmethod
    def get_driver(cls):
        return cls._driver
```

### Pattern 2: Managed Transaction Functions
**What:** Use `execute_read` and `execute_write` for all Neo4j operations. The driver automatically retries transient failures.
**When to use:** Every graph read/write operation.
**Example:**
```python
# Source: https://neo4j.com/docs/python-manual/current/transactions/
async def sync_entity_node(driver, entity):
    async with driver.session() as session:
        await session.execute_write(_merge_entity, entity)

async def _merge_entity(tx, entity):
    # Labels cannot be parameterized -- use validated string interpolation
    label = sanitize_label(entity.blueprint_id)
    await tx.run(
        f"MERGE (e:Entity:{label} {{pg_id: $pg_id}}) "
        "ON CREATE SET e.title = $title, e.identifier = $identifier, "
        "  e.blueprint_id = $blueprint_id, e.owner = $owner, "
        "  e.created_at = $created_at, e.updated_at = $updated_at "
        "ON MATCH SET e.title = $title, e.identifier = $identifier, "
        "  e.owner = $owner, e.updated_at = $updated_at",
        pg_id=str(entity.id),
        title=entity.title,
        identifier=entity.identifier,
        blueprint_id=entity.blueprint_id,
        owner=entity.owner,
        created_at=entity.created_at.isoformat(),
        updated_at=entity.updated_at.isoformat(),
    )
```

### Pattern 3: Service-Layer Hook Integration
**What:** After each EntityService/RelationService operation succeeds on PostgreSQL, call the corresponding GraphSyncService method.
**When to use:** create/update/delete/upsert on entities and relations.
**Example:**
```python
# In EntityService.create(), after self.repo.create() returns:
entity = await self.repo.create(...)
if self.graph_sync:
    try:
        await self.graph_sync.sync_entity(entity)
    except Exception:
        if settings.neo4j_required:
            raise
        logger.warning("Neo4j sync failed for entity %s", entity.id)
return entity
```

### Pattern 4: Optional Neo4j (D-11 Graceful Degradation)
**What:** App starts without Neo4j. Graph endpoints return 503. Sync hooks are no-ops.
**When to use:** Development without Docker, CI tests without Neo4j container.
**Example:**
```python
# In lifespan:
try:
    await Neo4jClient.connect(settings.neo4j_uri, settings.neo4j_user, settings.neo4j_password)
except Exception:
    logger.warning("Neo4j unavailable -- graph features disabled")

# In graph router:
async def require_neo4j():
    if not Neo4jClient.is_connected():
        raise ServiceUnavailable(detail="Neo4j is not available")
```

### Pattern 5: Label Sanitization for Dynamic Blueprints
**What:** Blueprint identifiers like `git-repository` must be sanitized to valid Neo4j labels.
**When to use:** Every MERGE/MATCH that uses blueprint_id as a label.
**Example:**
```python
import re

def sanitize_label(blueprint_id: str) -> str:
    """Convert blueprint identifier to valid Neo4j label.

    Neo4j labels must start with a letter or underscore,
    contain only letters, digits, and underscores.
    Backtick-quoting handles most cases, but sanitization
    prevents injection.
    """
    # Replace hyphens with underscores, strip invalid chars
    label = re.sub(r'[^a-zA-Z0-9_]', '_', blueprint_id)
    # Ensure starts with letter
    if label and not label[0].isalpha():
        label = 'BP_' + label
    return label
```

Alternative: use backtick-quoted labels in Cypher: `` MERGE (e:Entity:`git-repository` {pg_id: $pg_id}) ``. This is safer and preserves original names. Recommend backtick quoting.

### Anti-Patterns to Avoid
- **Raw Cypher string concatenation with user input:** Always use parameterized queries for property values. Labels/relationship types from blueprint identifiers are internal data, but still sanitize.
- **Sharing AsyncSession across coroutines:** AsyncSession is NOT concurrency-safe. Create a new session per operation.
- **Returning raw Result objects from transaction functions:** Always consume results inside the transaction function (list(), single(), values()). Results become invalid after transaction closes.
- **Not consuming results before closing session:** Call `result.consume()` or iterate records inside the transaction to avoid connection leaks.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Connection pooling | Custom connection manager | Neo4j driver built-in pool (`max_connection_pool_size`) | Driver handles connection lifecycle, health checks, and routing |
| Transaction retry logic | Manual retry loops | `execute_read`/`execute_write` managed transactions | Driver retries transient errors (deadlocks, leader changes) automatically |
| Cypher injection prevention | Custom escaper | Parameterized queries (`$param`) + backtick-quoted labels | Parameters handle values; backticks handle dynamic labels safely |
| Graph rebuild chunking | Custom batch splitter | Cypher `UNWIND` with batched parameter lists | UNWIND processes lists server-side, reducing round trips |

**Key insight:** The Neo4j driver handles connection management, retry logic, and transaction safety. The only custom code needed is Cypher query construction and the sync hook orchestration.

## Common Pitfalls

### Pitfall 1: Labels Cannot Be Parameterized in Cypher
**What goes wrong:** `MERGE (e:$label {id: $id})` fails -- labels are not parameterizable in standard Cypher.
**Why it happens:** Cypher's query planner needs labels at parse time for index selection.
**How to avoid:** Use backtick-quoted string interpolation for labels from validated internal data: `` f"MERGE (e:Entity:`{blueprint_id}` {{pg_id: $pg_id}})" ``. Alternatively, use APOC `apoc.merge.node()` if available.
**Warning signs:** `SyntaxError` from Neo4j when trying to parameterize labels.

### Pitfall 2: Relationship Types Also Cannot Be Parameterized
**What goes wrong:** `MERGE (a)-[:$type]->(b)` fails for the same reason as labels.
**Why it happens:** Same as labels -- relationship types are structural, not data.
**How to avoid:** Same backtick approach: `` f"MERGE (a)-[:`{relation_id}`]->(b)" ``. Since relation_id comes from blueprint definitions (internal data), this is safe.
**Warning signs:** `SyntaxError` from Neo4j.

### Pitfall 3: AsyncSession Not Concurrency-Safe
**What goes wrong:** Sharing a session across multiple asyncio tasks causes `read() called while another coroutine is already waiting` errors.
**Why it happens:** Each session holds a single Bolt connection; concurrent reads/writes on the same connection corrupt state.
**How to avoid:** Create a fresh session for each operation: `async with driver.session() as session:`.
**Warning signs:** Random `ServiceUnavailable` or `SessionExpired` errors under concurrent load.

### Pitfall 4: Forgetting to Consume Results in Transaction Functions
**What goes wrong:** Returning a `Result` object from a transaction function and trying to iterate it outside fails because the transaction is already closed.
**Why it happens:** `execute_read`/`execute_write` close the transaction after the callback returns.
**How to avoid:** Always convert results inside the callback: `return [record.data() for record in await result]` or `await result.consume()`.
**Warning signs:** `ResultConsumedError` or empty results outside transaction scope.

### Pitfall 5: Neo4j MERGE Without Unique Constraint
**What goes wrong:** MERGE on a non-indexed property causes full graph scans, O(N) per operation. Rebuild with 10K entities becomes extremely slow.
**Why it happens:** Without a constraint/index, MERGE must scan all `:Entity` nodes to check for existing matches.
**How to avoid:** Create a uniqueness constraint on Entity.pg_id: `CREATE CONSTRAINT entity_pg_id IF NOT EXISTS FOR (e:Entity) REQUIRE e.pg_id IS UNIQUE`. This also creates an index automatically.
**Warning signs:** Rebuild taking minutes instead of seconds; query plans showing `NodeByLabelScan`.

### Pitfall 6: D-11 (Optional Neo4j) vs D-02 (Sync Writes Fail Request)
**What goes wrong:** D-02 says "if Neo4j fails, the request fails" but D-11 says "app starts without Neo4j, sync hooks log warnings but don't fail entity writes." These seem contradictory.
**Why it happens:** D-11 covers the case where Neo4j is not configured/available at all. D-02 covers the case where Neo4j IS configured and connected but a specific write fails.
**How to avoid:** Implement two modes: (1) Neo4j unavailable at startup -- sync hooks are no-ops, graph endpoints return 503. (2) Neo4j connected but a write fails mid-operation -- propagate the error per D-02.
**Warning signs:** Confusing behavior where sometimes writes fail and sometimes they silently skip graph sync.

## Code Examples

### Entity Node MERGE with Dual Labels (D-04)
```python
# Source: https://neo4j.com/docs/cypher-manual/current/clauses/merge/
async def _merge_entity_node(tx, entity_data: dict):
    """MERGE an entity node with :Entity and blueprint-specific labels."""
    bp_label = entity_data["blueprint_id"]
    query = (
        f"MERGE (e:Entity:`{bp_label}` {{pg_id: $pg_id}}) "
        "ON CREATE SET e.title = $title, e.identifier = $identifier, "
        "  e.blueprint_id = $blueprint_id, e.owner = $owner, "
        "  e.created_at = $created_at, e.updated_at = $updated_at "
        "ON MATCH SET e.title = $title, e.identifier = $identifier, "
        "  e.owner = $owner, e.updated_at = $updated_at"
    )
    await tx.run(query, **entity_data)
```

### Relation Edge MERGE (D-06)
```python
async def _merge_relation_edge(tx, source_pg_id: str, target_pg_id: str, relation_id: str):
    """MERGE a relationship edge using relation_id as the edge type."""
    query = (
        "MATCH (s:Entity {pg_id: $source_pg_id}) "
        "MATCH (t:Entity {pg_id: $target_pg_id}) "
        f"MERGE (s)-[:`{relation_id}`]->(t)"
    )
    await tx.run(query, source_pg_id=source_pg_id, target_pg_id=target_pg_id)
```

### Multi-Hop Traversal Query (GRPH-02)
```python
async def _traverse(tx, entity_pg_id: str, depth: int,
                    blueprint_filter: str | None, relation_filter: str | None):
    """Traverse outgoing relationships up to N hops."""
    # Build relationship pattern
    rel_pattern = f":`{relation_filter}`" if relation_filter else ""

    # Build node filter
    node_filter = f":`{blueprint_filter}`" if blueprint_filter else ":Entity"

    query = (
        "MATCH (start:Entity {pg_id: $pg_id}) "
        f"MATCH path = (start)-[{rel_pattern}*1..{depth}]->(target{node_filter}) "
        "RETURN target.pg_id AS pg_id, target.title AS title, "
        "  target.blueprint_id AS blueprint_id, target.identifier AS identifier, "
        "  length(path) AS depth "
        "ORDER BY depth"
    )
    result = await tx.run(query, pg_id=entity_pg_id)
    return [record.data() async for record in result]
```

### Blast Radius Query (GRPH-03)
```python
async def _blast_radius(tx, entity_pg_id: str, max_depth: int = 5):
    """Find all entities affected if the given entity goes down.

    Traverses INCOMING relationships -- entities that depend on this one.
    """
    query = (
        "MATCH (target:Entity {pg_id: $pg_id}) "
        "MATCH path = (affected:Entity)-[*1..$depth]->(target) "
        "RETURN DISTINCT affected.pg_id AS pg_id, affected.title AS title, "
        "  affected.blueprint_id AS blueprint_id, "
        "  affected.identifier AS identifier, "
        "  length(path) AS depth, "
        "  [n IN nodes(path) | n.identifier] AS path_identifiers "
        "ORDER BY depth"
    )
    result = await tx.run(query, pg_id=entity_pg_id, depth=max_depth)
    return [record.data() async for record in result]
```

### Graph Rebuild with UNWIND Batching (D-10)
```python
async def _batch_merge_entities(tx, entities_batch: list[dict]):
    """Batch MERGE entities using UNWIND for efficiency."""
    # Note: Cannot use UNWIND for dynamic labels. Must iterate or use APOC.
    # For rebuild, use per-entity MERGE in a single transaction.
    for entity in entities_batch:
        bp_label = entity["blueprint_id"]
        await tx.run(
            f"MERGE (e:Entity:`{bp_label}` {{pg_id: $pg_id}}) "
            "SET e.title = $title, e.identifier = $identifier, "
            "  e.blueprint_id = $blueprint_id, e.owner = $owner, "
            "  e.created_at = $created_at, e.updated_at = $updated_at",
            **entity,
        )
```

### Health Check Count Comparison (D-10)
```python
async def _count_graph_entities(tx):
    """Count entities and relations in Neo4j for health check."""
    result = await tx.run("MATCH (e:Entity) RETURN count(e) AS entity_count")
    record = await result.single()
    entity_count = record["entity_count"]

    result = await tx.run("MATCH ()-[r]->() RETURN count(r) AS relation_count")
    record = await result.single()
    relation_count = record["relation_count"]

    return {"entity_count": entity_count, "relation_count": relation_count}
```

### Schema Initialization (Constraints + Indexes)
```python
async def init_graph_schema(driver):
    """Create constraints and indexes on first connection."""
    async with driver.session() as session:
        # Uniqueness constraint on pg_id (also creates index)
        await session.run(
            "CREATE CONSTRAINT entity_pg_id IF NOT EXISTS "
            "FOR (e:Entity) REQUIRE e.pg_id IS UNIQUE"
        )
        # Index on identifier for lookups
        await session.run(
            "CREATE INDEX entity_identifier IF NOT EXISTS "
            "FOR (e:Entity) ON (e.identifier)"
        )
        # Index on blueprint_id for type filtering
        await session.run(
            "CREATE INDEX entity_blueprint_id IF NOT EXISTS "
            "FOR (e:Entity) ON (e.blueprint_id)"
        )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| neo4j-driver package | neo4j package | v5.0 (2023) | Package renamed; `neo4j-driver` is deprecated |
| Sync-only driver | AsyncGraphDatabase | v5.0 (2023) | Full async support via asyncio |
| APOC required for dynamic labels | Backtick quoting `\`label\`` | Cypher standard | No APOC dependency needed |
| Manual retry logic | execute_read/execute_write | v4.0+ | Driver handles transient error retries automatically |
| CalVer 5.x | CalVer 2025.x | 2025 | Neo4j server versioning changed; driver stays at 6.1.x |

**Deprecated/outdated:**
- `neo4j-driver` package: Replaced by `neo4j` package. Do NOT install `neo4j-driver`.
- `py2neo`: Third-party OGM, no longer maintained. Use official driver.
- `neomodel`: Class-based OGM incompatible with dynamic blueprint schemas.

## Open Questions

1. **UNWIND with dynamic labels**
   - What we know: UNWIND works for batch property operations but cannot set dynamic labels per row.
   - What's unclear: Whether APOC `apoc.merge.node()` is available in Neo4j Community 2025.x for batch operations with dynamic labels.
   - Recommendation: Use per-entity MERGE in a transaction loop for rebuild. For individual sync operations, this is not a concern since it is one MERGE per request. For rebuild, batch 500 entities per transaction to balance throughput and memory.

2. **D-02/D-11 interaction boundary**
   - What we know: D-11 says optional, D-02 says fail on error.
   - What's unclear: Exact error handling when Neo4j disconnects mid-operation after being connected at startup.
   - Recommendation: Implement a connection check before each sync. If driver was connected but connection is lost, log error and degrade gracefully (don't fail entity writes). Periodically attempt reconnection.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docker | Neo4j dev container | Yes | 29.2.1 | -- |
| Docker Compose | Neo4j orchestration | Yes | v5.0.2 | -- |
| Neo4j (container) | Graph database | Yes (docker-compose.yml, `full` profile) | 2025-community | -- |
| Python 3.12+ | Runtime | Yes | Already in use | -- |
| neo4j Python driver | Neo4j client | No (not installed) | 6.1.0 (PyPI) | Install via pip |

**Missing dependencies with no fallback:**
- neo4j Python driver must be installed: `pip install "neo4j>=6.1.0,<7.0.0"`

**Missing dependencies with fallback:**
- None. All infrastructure is available.

**Note:** Neo4j container is already defined in `docker-compose.yml` under the `full` profile. For development convenience, consider moving it to the default profile or documenting `docker compose --profile full up`.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.x + pytest-asyncio 0.24.x |
| Config file | `backend/pyproject.toml` ([tool.pytest.ini_options]) |
| Quick run command | `cd backend && python -m pytest tests/test_graph/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GRPH-01 | Entity/relation sync to Neo4j nodes/edges | unit | `pytest tests/test_graph/test_sync.py -x` | No -- Wave 0 |
| GRPH-01 | Full graph rebuild from PostgreSQL | unit | `pytest tests/test_graph/test_rebuild.py -x` | No -- Wave 0 |
| GRPH-02 | Multi-hop traversal with depth 1-5 | unit | `pytest tests/test_graph/test_traversal.py -x` | No -- Wave 0 |
| GRPH-03 | Blast radius query returns affected entities | unit | `pytest tests/test_graph/test_blast_radius.py -x` | No -- Wave 0 |
| GRPH-04 | Health check detects count mismatches | unit | `pytest tests/test_graph/test_health.py -x` | No -- Wave 0 |
| GRPH-04 | Optional Neo4j -- app works without it | unit | `pytest tests/test_graph/test_optional.py -x` | No -- Wave 0 |

### Testing Strategy for Neo4j
The existing test infrastructure uses SQLite in-memory for PostgreSQL tests. For Neo4j:
- **Unit tests:** Mock the Neo4j driver (`AsyncDriver`, `AsyncSession`) to test Cypher query construction, sync logic, and error handling without a running Neo4j instance.
- **Integration tests (future):** Use testcontainers-neo4j or Docker Compose to run actual Neo4j for end-to-end verification. Not required for initial phase delivery.
- **Graph endpoint tests:** Use the existing `authenticated_client` fixture with mocked `Neo4jClient` to test router/schema behavior.

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_graph/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_graph/__init__.py` -- package init
- [ ] `tests/test_graph/test_sync.py` -- entity/relation sync to Neo4j
- [ ] `tests/test_graph/test_rebuild.py` -- full rebuild + batching
- [ ] `tests/test_graph/test_traversal.py` -- multi-hop traversal queries
- [ ] `tests/test_graph/test_blast_radius.py` -- blast radius queries
- [ ] `tests/test_graph/test_health.py` -- health check count comparison
- [ ] `tests/test_graph/test_optional.py` -- graceful degradation without Neo4j
- [ ] `tests/test_graph/conftest.py` -- Neo4j mock fixtures

## Sources

### Primary (HIGH confidence)
- [Neo4j Python Driver 6.1 Async API](https://neo4j.com/docs/api/python-driver/current/async_api.html) -- AsyncGraphDatabase, AsyncSession, AsyncDriver API
- [Neo4j Python Driver Manual](https://neo4j.com/docs/python-manual/current/) -- Transaction patterns, concurrency, performance
- [Neo4j Cypher MERGE clause](https://neo4j.com/docs/cypher-manual/current/clauses/merge/) -- MERGE with ON CREATE/ON MATCH, relationship MERGE
- [Neo4j Cypher Variable-length patterns](https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-patterns/) -- Multi-hop traversal syntax
- [Neo4j Cypher Constraints](https://neo4j.com/docs/cypher-manual/5/constraints/create-constraints/) -- CREATE CONSTRAINT IF NOT EXISTS syntax
- [PyPI neo4j 6.1.0](https://pypi.org/project/neo4j/) -- Version verification

### Secondary (MEDIUM confidence)
- [Neo4j Concurrency Guide](https://neo4j.com/docs/python-manual/current/concurrency/) -- Async patterns, session safety
- [Neo4j Performance](https://neo4j.com/docs/python-manual/current/performance/) -- Connection pool configuration
- [Neo4j Community Forum on dynamic labels](https://community.neo4j.com/t/python-neo4j-driver-exception-while-passing-node-label-as-a-query-param/58529) -- Labels cannot be parameterized

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- Official Neo4j driver 6.1.0, verified on PyPI, well-documented async API
- Architecture: HIGH -- Follows existing project patterns (domain modules, service layer), Neo4j patterns well-documented
- Pitfalls: HIGH -- Label parameterization limitation, session concurrency issues are well-known and documented
- Cypher queries: MEDIUM -- Traversal and blast radius queries use standard Cypher patterns but exact optimization depends on data volume

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable technology, mature driver)
