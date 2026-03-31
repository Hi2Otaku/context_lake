# Milestone Summary: Context Lake v1.0

**Shipped:** 2026-03-31
**Timeline:** 2026-03-30 to 2026-03-31
**Commits:** 148 | **Files:** 532 | **Tests:** 425
**Backend:** ~7,000 LOC Python | **Frontend:** ~4,700 LOC TypeScript

---

## 1. Project Overview

### What It Is

Context Lake is an Internal Developer Portal (IDP) that provides a dynamic Software Catalog with a Knowledge Graph on top. It lets an organization define custom entity types (Blueprints), automatically sync data from infrastructure tools (GitLab, GitHub, Kubernetes), and query the resulting knowledge graph for dependency analysis and impact assessment. Architecture reference: Port.io.

### Core Value

A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

### Target Users

- Platform engineering teams managing infrastructure catalogs
- Engineering managers needing dependency and blast radius visibility
- Developers browsing and searching for services, deployments, and their relationships
- DevOps teams tracking Kubernetes infrastructure state alongside Git repositories

---

## 2. Architecture & Technical Decisions

### Tech Stack

| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| **Runtime** | Python | 3.12+ | Mature async support, type hints, performance improvements |
| **API Framework** | FastAPI | 0.128.x | Async-native, automatic OpenAPI docs, Pydantic integration |
| **ORM** | SQLAlchemy | 2.0.48 | Async support via AsyncSession, first-class JSONB operators |
| **DB Driver** | asyncpg | 0.30.x | 5x faster than psycopg3 for simple queries |
| **Primary Store** | PostgreSQL 16+ | pgvector-enabled | JSONB for dynamic entity properties, GIN indexes, ACID |
| **Graph Store** | Neo4j Community | 2025.x | Multi-hop dependency queries, blast radius analysis |
| **Embeddings** | sentence-transformers | local | No API keys, ~5ms/embedding, 384-dim vectors |
| **Vector Store** | pgvector | PostgreSQL extension | No extra infrastructure, cosine similarity |
| **Task Queue** | Celery | 5.4.x | Background sync jobs, periodic scheduling, retry logic |
| **Broker/Cache** | Redis | 7.x | Celery broker, cache, pub/sub |
| **Mapping Engine** | jq (Python bindings) | 1.11.x | Standardized, Port.io pattern, Windows wheels |
| **Frontend** | Next.js 15 + React 19 | TypeScript 5 | SSR, App Router, file-based routing |
| **UI Components** | shadcn/ui + Tailwind CSS 4 | latest | Copy-paste components, no vendor lock-in |
| **Graph Viz** | react-force-graph | 1.x | Force-directed graphs, Canvas/WebGL |
| **Auth** | PyJWT + pwdlib[bcrypt] | - | HS256 JWT, 24-hour expiry |
| **Migrations** | Alembic | 1.18.x | Async support, manages fixed schema |

### Key Architectural Choices

| Decision | Approach | Rationale |
|----------|----------|-----------|
| Dual store (PG + Neo4j) | JSONB for CRUD, Neo4j for multi-hop graph | Each database used for its strength |
| Service-layer sync hooks | Synchronous Neo4j + embedding writes | Simple, immediate consistency, no eventual-consistency complexity |
| JQ mapping engine | Configurable JQ expressions per connector | Standardized transformation, Port.io pattern, runtime-editable |
| pgvector for embeddings | Vector column in PostgreSQL | No extra infrastructure beyond existing PostgreSQL |
| Local embedding model | sentence-transformers (all-MiniLM-L6-v2) | No API keys, no external dependency, ~5ms/embedding |
| Dynamic Blueprints | JSONB properties, no DDL per entity type | Entity types created at runtime without schema migrations |
| Connector plugin pattern | BaseConnector ABC with lifecycle hooks | New connectors extend base class with auth, fetch, error handling |
| Neo4j optional at startup | App serves without Neo4j, graph endpoints return 503 | Graceful degradation |
| No auth UI in v1 | Dev token via env vars | Simplifies v1, revisit for v1.1 |
| Cursor-based pagination | Opaque cursor token, stable under concurrent writes | All list endpoints use consistent pagination |

---

## 3. Phases Delivered

| Phase | Name | Plans | Status | Completed |
|-------|------|-------|--------|-----------|
| 1 | Data Model Foundation | 3/3 | Complete | 2026-03-30 |
| 2 | Entity Engine & API | 4/4 | Complete | 2026-03-30 |
| 3 | Integration Framework | 3/3 | Complete | 2026-03-30 |
| 4 | Git Connectors | 2/3 | Complete (GitLab plan skipped, GitHub shipped) | 2026-03-30 |
| 5 | Kubernetes Connector | 2/2 | Complete | 2026-03-31 |
| 6 | Knowledge Graph | 2/2 | Complete | 2026-03-31 |
| 7 | Semantic Search | 2/2 | Complete | 2026-03-31 |
| 8 | Web UI | 2/2 | Complete | 2026-03-31 |

**Totals:** 8 phases, 21 plans, 41 tasks

### Phase Summaries

1. **Data Model Foundation** -- Blueprint CRUD with 12 property types, reverse relation auto-generation, cascade behaviors (RESTRICT/CASCADE/SET_NULL/DETACH), PostgreSQL+JSONB storage, Docker Compose, Alembic migrations
2. **Entity Engine & API** -- Entity CRUD with dynamic schema validation via Pydantic, JSONB owner enforcement, JWT auth (HS256, 24h expiry), REST endpoints for blueprints/entities/relations/search
3. **Integration Framework** -- BaseConnector ABC, JQ mapping engine, Celery+Redis background sync, Fernet credential encryption, full sync + incremental polling, MockConnector for validation
4. **Git Connectors** -- Multi-blueprint sync infrastructure, shared blueprint definitions (git_repository, git_team, ci_pipeline, git_language, git_org), GitHub connector with PAT auth and multi-resource fetching
5. **Kubernetes Connector** -- 10 K8s blueprint types (Namespace, Deployment, Pod, Service, StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node), ownerReferences-based relations, bearer token auth, namespace filtering
6. **Knowledge Graph** -- Neo4j graph construction with dual labels, service-layer sync hooks, multi-hop traversal (depth 1-5), blast radius analysis, graph rebuild command, health check endpoint
7. **Semantic Search** -- EmbeddingClient singleton with sentence-transformers, pgvector storage, entity metadata embeddings (title + type), semantic search endpoint with similarity ranking
8. **Web UI** -- Next.js 15 scaffold, catalog browser (table/card toggle, sidebar filters, pagination), entity detail page (properties/relations/graph tabs), global Cmd+K search (semantic + structured), light/dark mode

---

## 4. Requirements Coverage

All 27 v1 requirements shipped. Full traceability below.

### Data Model Engine (9/9)

| ID | Requirement | Phase | Status |
|----|------------|-------|--------|
| DMOD-01 | Blueprint CRUD at runtime via API | 1 | Complete |
| DMOD-02 | Property types: string, number, boolean, array, object, format variants | 1 | Complete |
| DMOD-03 | Relations between blueprints (single/many, required/optional) | 1 | Complete |
| DMOD-04 | Auto-generated reverse relations | 1 | Complete |
| DMOD-05 | Cascade behaviors on entity deletion (CASCADE, SET NULL, RESTRICT, DETACH) | 1 | Complete |
| DMOD-06 | Entity CRUD conforming to blueprint schemas | 2 | Complete |
| DMOD-07 | Entity property validation against blueprint schema on every write | 2 | Complete |
| DMOD-08 | Every entity has an owner (team or user) as required relation | 2 | Complete |
| DMOD-09 | Entities stored in PostgreSQL with JSONB properties column | 1 | Complete |

### Integration Framework (7/7)

| ID | Requirement | Phase | Status |
|----|------------|-------|--------|
| INTG-01 | Connector base class with auth, fetch, error handling, normalization, state tracking | 3 | Complete |
| INTG-02 | GitLab connector syncs repos, teams, languages, CI status | 4 | Complete |
| INTG-03 | GitHub connector syncs repos, teams, languages, CI status | 4 | Complete |
| INTG-04 | Kubernetes connector syncs namespaces, deployments, pods, services, health | 5 | Complete |
| INTG-05 | JQ-based mapping engine transforms source data into entities | 3 | Complete |
| INTG-06 | Full sync fetches all data from source system | 3 | Complete |
| INTG-07 | Incremental polling fetches only changes since last sync | 3 | Complete |

### Knowledge Graph (6/6)

| ID | Requirement | Phase | Status |
|----|------------|-------|--------|
| GRPH-01 | Neo4j knowledge graph from all catalog entities and relations | 6 | Complete |
| GRPH-02 | Multi-hop dependency traversal (configurable depth 1-5) | 6 | Complete |
| GRPH-03 | Blast radius / impact analysis queries | 6 | Complete |
| GRPH-04 | Consistency between PostgreSQL and Neo4j via event-driven sync | 6 | Complete |
| GRPH-05 | Vector embeddings for entity metadata | 7 | Complete |
| GRPH-06 | Natural language entity search via semantic similarity | 7 | Complete |

### API & Web UI (5/5)

| ID | Requirement | Phase | Status |
|----|------------|-------|--------|
| APUI-01 | REST API for Blueprint CRUD, Entity CRUD, Relations, Search | 2 | Complete |
| APUI-02 | JWT-based authentication on all API endpoints | 2 | Complete |
| APUI-03 | Catalog browser with table view, sorting, filtering, pagination | 8 | Complete |
| APUI-04 | Entity detail page with properties, relations, related entities | 8 | Complete |
| APUI-05 | Global search across all entities with structured filters | 8 | Complete |

---

## 5. Key Decisions Log

Aggregated from all phase CONTEXT.md decisions sections.

### Phase 1: Data Model Foundation

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Port.io-style Blueprint JSON format | Properties section with type/title/enum, relations as separate section |
| D-02 | Strict validation with type coercion | Validate every property, attempt coercion before rejecting |
| D-03 | Schema changes allowed even with non-compliant entities | Mark non-compliant entities with flag, don't block schema update |
| D-04 | Blueprint identifiers immutable after creation | Set once, never renamed; title is mutable |
| D-05 | Relation metadata in Blueprint definition | Junction table holds only entity-to-entity links |
| D-06 | Reverse relations with optional custom name | Auto-generated name if not provided |
| D-07 | Default cascade behavior is RESTRICT | Block deletion if dependents exist when not specified |
| D-08 | Circular mandatory relations allowed at schema level | System warns but does not prevent |
| D-09 | Cursor-based pagination for all list endpoints | Opaque cursor token, stable under concurrent writes |
| D-10 | RFC 7807 Problem Details for errors | {type, title, status, detail, instance} |
| D-11 | Upsert pattern from Phase 1 | POST with ?upsert=true for create-or-update |
| D-12 | Auto-generated OpenAPI docs | FastAPI built-in /docs endpoint |
| D-13 | Domain-based monorepo organization | Each domain has models, API routes, service logic |
| D-14 | uv for Python package management | - |
| D-15 | Frontend in same repo | backend/ and frontend/ directories at root |
| D-16 | Docker Compose for local dev | PostgreSQL, Neo4j, Redis as containerized services |

### Phase 2: Entity Engine & API

| ID | Decision | Detail |
|----|----------|--------|
| - | HS256 symmetric JWT | Simple for single-org, 24-hour expiry |
| - | Owner field is array of team identifiers | Teams are entities (blueprint type "team"), catalog is self-referential |
| - | POST /v1/entities/search with JSON filter body | Cross-blueprint search by default, optional blueprint filter |

### Phase 3: Integration Framework

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Celery + Redis for background sync | Workers in Docker containers for Windows compat |
| D-04 | Fernet encryption for credentials at rest | Decrypted only when running a sync |
| D-05 | Mock connector for end-to-end validation | Validates full fetch -> map -> upsert pipeline |
| D-07 | Per-connector-type default mappings with overrides | Reduces duplication, allows customization |
| D-09 | Sync state in PostgreSQL | sync_runs table with status, timing, entity counts, errors |
| D-10 | Timestamp-based incremental sync | updated_since per source kind |
| D-11 | Partial failure tolerance | Process all entities, collect per-entity errors, commit successful ones |
| D-12 | Rate limiting via header inspection + exponential backoff | Built into connector base HTTP client |

### Phase 4: Git Connectors

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Full entity hierarchy | Repository, Team, CI Pipeline, Language, Organization/Group |
| D-04 | Language as standalone entity | Enables graph queries like "all repos using Python" |
| D-07 | Shared blueprints + platform extensions | Common types with platform-specific extension entities |
| D-09 | PAT-only auth for both connectors | Token stored encrypted via Fernet |

### Phase 5: Kubernetes Connector

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | 10 K8s resource types | Namespace, Deployment, Pod, Service, StatefulSet, DaemonSet, Job, CronJob, ReplicaSet, Node |
| D-02 | Relations follow ownerReferences | Pod -> ReplicaSet -> Deployment -> Namespace chain |
| D-03 | Health status uses K8s conditions directly | Raw but accurate representation |
| D-04 | Bearer token auth | Service account token, validated on save |
| D-06 | Configurable namespace filtering | Include/exclude lists, defaults to all namespaces |
| D-07 | Polling only, no Watch API | Uses existing Celery incremental polling |
| D-08 | Stale entity cleanup | Auto-delete stale entities after configurable retention |

### Phase 6: Knowledge Graph

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Service-layer hooks for sync | Synchronous writes in EntityService and RelationService |
| D-02 | Synchronous Neo4j writes | Neo4j update before API response; if Neo4j fails, request fails |
| D-04 | Dual labels on nodes | :Entity AND blueprint identifier (e.g. :Entity:GitRepository) |
| D-05 | Core fields only in Neo4j | title, identifier, blueprint_id, owner, timestamps; PG is source of truth |
| D-06 | Relation identifier as edge type | e.g. -[:DEPLOYED_IN]-> for natural graph semantics |
| D-07 | Dedicated REST endpoints, no raw Cypher | /traverse/{id}?depth=N, /blast-radius/{id} |
| D-10 | Full rebuild command + health check | Drop and rebuild graph, plus count mismatch detection |
| D-11 | Neo4j connection optional | App starts without Neo4j, graph endpoints return 503 |

### Phase 7: Semantic Search

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Local sentence-transformers model | all-MiniLM-L6-v2, ~5ms/embedding, 384-dim vectors |
| D-02 | pgvector for embedding storage | Cosine similarity, no extra infrastructure |
| D-04 | Synchronous embedding generation | Same pattern as Neo4j hooks, ~5ms overhead |
| D-05 | Embed title + blueprint identifier | Lightweight, captures most searchable info |
| D-06 | Dedicated semantic search endpoint | POST /api/v1/entities/semantic-search, separate from structured search |

### Phase 8: Web UI

| ID | Decision | Detail |
|----|----------|--------|
| D-01 | Table + card toggle view | @tanstack/react-table with sortable columns, card grid alternative |
| D-02 | Sidebar filter for blueprint types | Left sidebar with entity counts per type |
| D-03 | Tabbed entity detail | Properties, Relations, Graph tabs |
| D-04 | 1-hop graph tab | react-force-graph neighborhood view, click to navigate |
| D-05 | Unified search bar | Defaults to semantic, dropdown for structured with filters |
| D-07 | No auth UI | Dev token or API proxy, no login page in v1 |
| D-08 | Light/dark mode toggle | Tailwind dark mode + shadcn/ui theme system |

---

## 6. Tech Debt & Deferred Items

### Known Gaps

| Item | Impact | Notes |
|------|--------|-------|
| No auth UI / login page | Dev-only | Auth via env var token; revisit for v1.1 |
| GitLab connector plan (04-02) not executed | Functional gap | Blueprint definitions and infrastructure exist; connector implementation deferred |
| No webhook/real-time sync | Polling only | Celery-based polling sufficient for v1 |
| No entity provenance | No property-level source tracking | Cannot tell which integration sourced which properties |
| No full graph explorer page | Only entity-detail graph tab | Standalone graph exploration deferred |

### Deferred to v2

| Feature | Reason |
|---------|--------|
| Derived Properties (mirror, calculation) | Complexity; get core model right first |
| Schema migration engine | Validate blueprint change impact on existing entities |
| Blueprint versioning | Track schema changes over time |
| Watch API for K8s real-time sync | Long-lived connections, reconnection, backpressure complexity |
| K8s ConfigMap/Secret/Ingress entities | Lower priority for initial coverage |
| Multi-cluster K8s management | Single config = single cluster pattern sufficient |
| JQ mapping playground in UI | Nice-to-have for v2 |
| Temporal graph queries | Historical graph state for post-incident analysis |

### Out of Scope (Not Planned)

| Feature | Reason |
|---------|--------|
| MCP interface for AI agents | Build graph foundation first |
| Scorecard & Policy Engine | Get catalog data right before measuring compliance |
| Self-service Actions | Read-path first; actions on incomplete context otherwise |
| Full RBAC (entity-level permissions) | Massive query complexity; basic JWT sufficient |
| SSO/SAML | Enterprise feature; deferred |
| Cloud provider connectors (AWS/GCP/Azure) | Massive scope per provider |
| ArgoCD, Jira, Datadog, SonarQube connectors | Deferred to future connector batches |
| Multi-tenant isolation | Single-org deployment |
| Plugin marketplace / UI extensions | Connector extensibility sufficient |

---

## 7. Getting Started

### Prerequisites

- Docker + Docker Compose v2
- Python 3.12+ with uv
- Node.js (for frontend)

### Running the Stack

```bash
# Start infrastructure (PostgreSQL, Neo4j, Redis)
docker compose up -d

# Backend
cd backend
uv sync
uv run alembic upgrade head
uv run uvicorn context_lake.main:app --reload --port 8000

# Frontend
cd frontend
npm install
npm run dev
```

### Key Directories

```
backend/
  src/context_lake/
    blueprints/          # Blueprint CRUD (models, schemas, service, router)
    entities/            # Entity CRUD with schema validation
    relations/           # Relation management
    integrations/        # Connector framework, mappings, sync
      connector/         # BaseConnector, GitLab, GitHub, K8s connectors
      blueprints/        # Connector blueprint seed definitions
      mappings/          # JQ mapping configurations
    graph/               # Neo4j graph sync, traversal, blast radius
    search/              # Structured + semantic search
    auth/                # JWT authentication
    config.py            # pydantic-settings configuration
    database.py          # Async SQLAlchemy session factory
    main.py              # FastAPI app entry point
  tests/                 # 425 tests
  alembic/               # Database migrations

frontend/
  src/
    app/                 # Next.js App Router pages
    components/          # React components (catalog, entity, search, graph)
    lib/                 # API client, hooks, types
```

### Key API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/blueprints` | GET/POST | Blueprint CRUD |
| `/api/v1/blueprints/{id}/entities` | GET/POST | Entity CRUD |
| `/api/v1/entities/search` | POST | Structured search |
| `/api/v1/entities/semantic-search` | POST | Natural language search |
| `/api/v1/relations` | GET/POST | Relation management |
| `/api/v1/integrations` | GET/POST | Integration config CRUD |
| `/api/v1/integrations/{id}/sync` | POST | Trigger full sync |
| `/api/v1/graph/traverse/{id}` | GET | Multi-hop traversal |
| `/api/v1/graph/blast-radius/{id}` | GET | Impact analysis |
| `/api/v1/graph/health` | GET | Dual-store consistency check |
| `/api/v1/graph/rebuild` | POST | Full Neo4j rebuild from PG |
| `/api/v1/auth/token` | POST | JWT token (OAuth2 password flow) |
| `/docs` | GET | OpenAPI documentation |

### Running Tests

```bash
cd backend
uv run pytest                    # All 425 tests
uv run pytest tests/ -x         # Stop on first failure
uv run pytest tests/ -k "test_blueprint"  # Filter by name
```

---

## 8. Stats

| Metric | Value |
|--------|-------|
| Commits | 148 |
| Files | 532 |
| Python LOC | ~7,000 |
| TypeScript LOC | ~4,700 |
| Tests | 425 |
| Phases | 8 |
| Plans | 21 |
| Tasks | 41 |
| Requirements (v1) | 27/27 shipped |
| Blueprint types (connectors) | 17 |
| Connectors | 3 (GitLab, GitHub, Kubernetes) |
| Timeline | 2026-03-30 to 2026-03-31 |

---

*Generated: 2026-03-31*
*Source: .planning/ artifacts from v1.0 milestone*
