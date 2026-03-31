# Roadmap: Context Lake -- Internal Developer Portal

## Overview

Context Lake delivers a unified, automatically-synced catalog of all software entities queryable as a knowledge graph. The build order follows strict data dependencies: the type system (blueprints) must exist before entities, entities before graph, connectors before UI. The knowledge graph is the key differentiator and is built once reliable entity and relation data flows from real infrastructure connectors. The web UI comes last as a thin consumer of stable APIs.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Data Model Foundation** - Blueprint CRUD, property types, relations, cascade behaviors, and PostgreSQL/JSONB storage
- [ ] **Phase 2: Entity Engine & API** - Entity CRUD with schema validation, REST API endpoints, and JWT authentication
- [x] **Phase 3: Integration Framework** - Connector plugin architecture, JQ mapping engine, full sync, and incremental polling (completed 2026-03-30)
- [ ] **Phase 4: Git Connectors** - GitLab and GitHub connectors syncing repos, teams, languages, and CI status
- [x] **Phase 5: Kubernetes Connector** - Kubernetes connector syncing namespaces, deployments, pods, services, and health (completed 2026-03-31)
- [x] **Phase 6: Knowledge Graph** - Neo4j graph construction, dual-store sync, multi-hop traversal, and blast radius analysis (completed 2026-03-31)
- [ ] **Phase 7: Semantic Search** - Vector embeddings and natural language entity search
- [x] **Phase 8: Web UI** - Catalog browser, entity detail pages, and global search interface (completed 2026-03-31)

## Phase Details

### Phase 1: Data Model Foundation
**Goal**: The type system that every other component builds on exists and works -- blueprints define entity schemas, relations connect them, and PostgreSQL stores everything
**Depends on**: Nothing (first phase)
**Requirements**: DMOD-01, DMOD-02, DMOD-03, DMOD-04, DMOD-05, DMOD-09
**Success Criteria** (what must be TRUE):
  1. User can create a blueprint with typed properties (string, number, boolean, array, object, url, email, datetime, markdown, user, team, enum) and retrieve it by identifier
  2. User can define a relation between two blueprints and the system automatically creates the corresponding reverse relation
  3. When an entity is deleted, the system enforces the configured cascade behavior (CASCADE, SET NULL, RESTRICT, DETACH) on related entities
  4. Blueprint definitions persist in PostgreSQL and survive server restarts
  5. User can update and delete existing blueprints via API
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md -- Project scaffolding, Docker Compose, SQLAlchemy models, Alembic migrations, shared infrastructure
- [x] 01-02-PLAN.md -- Blueprint CRUD API with relation support, reverse relations, cascade logic, and tests
- [x] 01-03-PLAN.md -- Gap closure: entity deletion service with cascade behavior enforcement (RESTRICT, CASCADE, SET_NULL, DETACH)

### Phase 2: Entity Engine & API
**Goal**: Users can create and manage catalog entities that conform to blueprint schemas, exposed through authenticated REST endpoints
**Depends on**: Phase 1
**Requirements**: DMOD-06, DMOD-07, DMOD-08, APUI-01, APUI-02
**Success Criteria** (what must be TRUE):
  1. User can create an entity for a given blueprint and the system rejects entities that violate the blueprint schema (wrong types, missing required fields)
  2. Every entity has an owner (team or user) enforced as a required relation
  3. REST API exposes full Blueprint CRUD, Entity CRUD, Relations, and Search endpoints with OpenAPI documentation
  4. All API endpoints require a valid JWT token -- unauthenticated requests are rejected with 401
  5. User can read, update, and delete existing entities through the API
**Plans**: 4 plans

Plans:
- [x] 02-01-PLAN.md -- JWT auth module: UserModel, PyJWT + pwdlib[bcrypt], token endpoint, get_current_user dependency
- [x] 02-02-PLAN.md -- Entity CRUD service: schemas, repository extension, schema validation, owner enforcement, team->owner migration
- [x] 02-03-PLAN.md -- Entity router, Search endpoint, wire all routes with JWT auth, API integration tests
- [x] 02-04-PLAN.md -- Gap closure: Relations REST endpoints, fix Alembic migration chain

### Phase 3: Integration Framework
**Goal**: A plugin-based connector architecture exists that can fetch data from external systems, transform it via JQ mappings, and upsert entities into the catalog
**Depends on**: Phase 2
**Requirements**: INTG-01, INTG-05, INTG-06, INTG-07
**Success Criteria** (what must be TRUE):
  1. A connector base class exists with hooks for authentication, data fetching, error handling, normalization, and state tracking that new connectors can extend
  2. JQ expressions can transform raw JSON from a source system into entities matching a target blueprint schema
  3. Full sync mode fetches all data from a source system and creates/updates corresponding entities in the catalog
  4. Incremental polling mode fetches only changes since last sync at a configurable interval
**Plans**: 3 plans

Plans:
- [x] 03-01-PLAN.md -- DB models (IntegrationConfig, MappingConfig, SyncRun), Celery + Redis infra, Fernet encryption, Docker Compose services
- [x] 03-02-PLAN.md -- JQ mapping engine, BaseConnector ABC, rate-limited HTTP client, MockConnector, Pydantic schemas, repository
- [x] 03-03-PLAN.md -- IntegrationService sync orchestration, REST API endpoints, Celery task wiring, end-to-end sync tests

### Phase 4: Git Connectors
**Goal**: Real repository, team, language, and CI data flows automatically from GitLab and GitHub into the catalog as live entities
**Depends on**: Phase 3
**Requirements**: INTG-02, INTG-03
**Success Criteria** (what must be TRUE):
  1. GitLab connector syncs repositories, teams, languages, and CI pipeline status as catalog entities with correct blueprint schemas
  2. GitHub connector syncs repositories, teams, languages, and CI workflow status as catalog entities with correct blueprint schemas
  3. After a sync run, entities in the catalog reflect the current state of the source Git provider
  4. Connector errors (auth failures, rate limits, network issues) are captured and reported without crashing the sync process
**Plans**: 3 plans

Plans:
- [x] 04-01-PLAN.md -- Multi-blueprint sync infrastructure, pagination helpers, shared blueprint definitions, default JQ mappings
- [ ] 04-02-PLAN.md -- GitLab connector implementation with PAT auth, multi-resource fetching, and tests
- [x] 04-03-PLAN.md -- GitHub connector implementation with PAT auth, multi-resource fetching, and tests

### Phase 5: Kubernetes Connector
**Goal**: Kubernetes infrastructure state (namespaces, deployments, pods, services, health) flows into the catalog as live entities with relations to other catalog objects
**Depends on**: Phase 3
**Requirements**: INTG-04
**Success Criteria** (what must be TRUE):
  1. Kubernetes connector syncs namespaces, deployments, pods, services, and their health status as catalog entities
  2. Relations between Kubernetes entities (e.g., pod belongs to deployment, deployment in namespace) are created automatically
  3. Health status of Kubernetes resources is reflected accurately in entity properties
**Plans**: 2 plans

Plans:
- [x] 05-01-PLAN.md -- K8s blueprint definitions (10 types), JQ mappings, test fixtures, kubernetes dependency
- [x] 05-02-PLAN.md -- KubernetesConnector implementation with auth, pagination, namespace filtering, and tests

### Phase 6: Knowledge Graph
**Goal**: All catalog entities and relations are projected into a Neo4j knowledge graph enabling multi-hop dependency analysis and blast radius queries
**Depends on**: Phase 2 (entities and relations must exist)
**Requirements**: GRPH-01, GRPH-02, GRPH-03, GRPH-04
**Success Criteria** (what must be TRUE):
  1. Every entity and relation in PostgreSQL is mirrored as a node/edge in Neo4j via event-driven sync
  2. User can execute multi-hop dependency traversal queries with configurable depth (1-5 hops)
  3. User can run blast radius / impact analysis queries ("what breaks if service X goes down?") and get a list of affected entities
  4. PostgreSQL and Neo4j stay consistent -- changes to entities in PostgreSQL propagate to Neo4j, and a reconciliation mechanism detects drift
**Plans**: 2 plans

Plans:
- [x] 06-01-PLAN.md -- Neo4j client, GraphSyncService, service-layer hooks in EntityService/RelationService/IntegrationService, Docker Compose
- [x] 06-02-PLAN.md -- Cypher query builders, traversal/blast-radius/rebuild/health endpoints, graph REST router

### Phase 7: Semantic Search
**Goal**: Users can find entities using natural language queries instead of exact-match filters
**Depends on**: Phase 6 (entities with rich metadata must exist)
**Requirements**: GRPH-05, GRPH-06
**Success Criteria** (what must be TRUE):
  1. System generates vector embeddings for entity metadata (name, description, properties, type)
  2. User can search for entities using natural language (e.g., "payment processing services") and get ranked results by semantic similarity
  3. Semantic search results include entities that match conceptually even when query terms do not appear literally in entity metadata
**Plans**: 2 plans

Plans:
- [x] 07-01-PLAN.md -- Embedding infrastructure: EmbeddingClient singleton, EntityEmbedding model, EmbeddingService, pgvector migration, config
- [x] 07-02-PLAN.md -- Semantic search endpoint, entity/integration service hooks, tests

### Phase 8: Web UI
**Goal**: Users can browse, explore, and search the entire catalog through a web interface that surfaces entity details, relations, and connections
**Depends on**: Phase 2 (API), Phase 6 (graph queries beneficial but not blocking)
**Requirements**: APUI-03, APUI-04, APUI-05
**Success Criteria** (what must be TRUE):
  1. User can browse all catalog entities in a table view with sorting, filtering, and pagination
  2. User can click into an entity detail page showing all properties, relations, and related entities with clickable navigation to related items
  3. User can search across all entities using a global search bar with structured filters (by type, owner, property values)
  4. The UI works in a standard web browser without additional client-side installation
**Plans**: 2 plans
**UI hint**: yes

Plans:
- [x] 08-01-PLAN.md -- Next.js scaffold, API layer (types/client/hooks), app shell (sidebar/topbar/theme), catalog browser (table/card/filter/pagination)
- [x] 08-02-PLAN.md -- Entity detail page (properties/relations/graph tabs), global search (Cmd+K with semantic/structured modes)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8
Note: Phases 4 and 5 can execute in parallel (both depend on Phase 3, not on each other). Phase 6 depends on Phase 2 and benefits from connector data but can start after Phase 2.

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Data Model Foundation | 3/3 | Complete | 2026-03-30 |
| 2. Entity Engine & API | 4/4 | Complete | 2026-03-30 |
| 3. Integration Framework | 3/3 | Complete   | 2026-03-30 |
| 4. Git Connectors | 2/3 | In Progress|  |
| 5. Kubernetes Connector | 2/2 | Complete   | 2026-03-31 |
| 6. Knowledge Graph | 2/2 | Complete   | 2026-03-31 |
| 7. Semantic Search | 1/2 | In Progress|  |
| 8. Web UI | 2/2 | Complete   | 2026-03-31 |
