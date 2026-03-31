# Requirements: Context Lake -- Internal Developer Portal

**Defined:** 2026-03-30
**Core Value:** A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Data Model Engine

- [x] **DMOD-01**: User can create, read, update, and delete Blueprint definitions at runtime via API
- [x] **DMOD-02**: Blueprints support property types: string, number, boolean, array, object, and format variants (url, email, datetime, markdown, user, team, enum)
- [x] **DMOD-03**: User can define relations between blueprints (single/many, required/optional)
- [x] **DMOD-04**: System auto-generates reverse relations when a forward relation is defined
- [x] **DMOD-05**: System enforces cascade behaviors on entity deletion (CASCADE, SET NULL, RESTRICT, DETACH)
- [x] **DMOD-06**: User can create, read, update, and delete entities conforming to blueprint schemas
- [x] **DMOD-07**: System validates entity properties against blueprint schema on every write
- [x] **DMOD-08**: Every entity has an owner (team or user) as a required relation
- [x] **DMOD-09**: System stores entities in PostgreSQL with JSONB properties column

### Integration Framework

- [x] **INTG-01**: Connector base class with hooks for auth, fetch, error handling, normalization, and state tracking
- [x] **INTG-02**: GitLab connector syncs repositories, teams, languages, and CI status as catalog entities
- [x] **INTG-03**: GitHub connector syncs repositories, teams, languages, and CI status as catalog entities
- [x] **INTG-04**: Kubernetes connector syncs namespaces, deployments, pods, services, and health status
- [x] **INTG-05**: JQ-based mapping engine transforms raw source data into entities using configurable JQ expressions
- [x] **INTG-06**: Full sync fetches all data from a source system on initial connection
- [x] **INTG-07**: Incremental polling sync fetches only changes since last sync at configurable intervals

### Knowledge Graph

- [x] **GRPH-01**: System constructs a Neo4j knowledge graph from all catalog entities and relations
- [x] **GRPH-02**: Graph supports multi-hop dependency traversal queries (configurable depth 1-5)
- [x] **GRPH-03**: User can run blast radius / impact analysis queries ("what breaks if X goes down?")
- [x] **GRPH-04**: System maintains consistency between PostgreSQL and Neo4j via event-driven sync
- [x] **GRPH-05**: System generates vector embeddings for entity metadata to enable semantic search
- [x] **GRPH-06**: User can search entities using natural language queries via semantic similarity

### API & Web UI

- [x] **APUI-01**: REST API exposes endpoints for Blueprint CRUD, Entity CRUD, Relations, and Search
- [x] **APUI-02**: JWT-based authentication protects all API endpoints
- [x] **APUI-03**: Catalog browser with table view, sorting, filtering, and pagination
- [x] **APUI-04**: Entity detail page showing all properties, relations, and related entities (clickable navigation)
- [x] **APUI-05**: Global search across all entities with structured filters

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Data Model (Advanced)

- **DMOD-10**: Mirror properties -- pull values from related entities for display
- **DMOD-11**: Aggregation/calculation properties (count, avg, sum, min, max across relations)
- **DMOD-12**: Schema migration engine -- validate impact of blueprint changes on existing entities
- **DMOD-13**: Blueprint versioning -- track schema changes over time

### Integration (Advanced)

- **INTG-08**: Entity provenance -- property-level source tracking with conflict resolution
- **INTG-09**: Webhook/real-time sync from source systems
- **INTG-10**: JQ mapping playground/tester in UI

### API & UI (Advanced)

- **APUI-06**: Graph query API endpoint (expose traversal queries via REST)
- **APUI-07**: Interactive graph visualization in the UI
- **APUI-08**: Visual blueprint editor (form-based blueprint creation)
- **APUI-09**: Dashboard/widget system with customizable views

### Knowledge Graph (Advanced)

- **GRPH-07**: Temporal graph queries (historical graph state for post-incident analysis)

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| MCP interface for AI agents | AI agents not in current scope -- build graph foundation first |
| Scorecard & Policy Engine | Get catalog data right before measuring compliance |
| Self-service Actions | Read-path excellence first; actions operate on incomplete context otherwise |
| Full RBAC (entity-level permissions) | Massive query complexity; basic JWT auth sufficient for single-org |
| SSO/SAML | Enterprise feature; JWT auth sufficient for v1 |
| Cloud provider connectors (AWS/GCP/Azure) | Massive scope per provider; start with Git + K8s |
| ArgoCD connector | Deferred to next connector batch |
| Jira/Datadog/SonarQube connectors | Deferred to future milestone |
| Multi-tenant isolation | Single-org deployment |
| YAML-as-source-of-truth (Backstage style) | Creates adoption friction and data staleness |
| Plugin marketplace / UI extensions | Connector extensibility sufficient; keep UI coherent |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DMOD-01 | Phase 1 | Complete |
| DMOD-02 | Phase 1 | Complete |
| DMOD-03 | Phase 1 | Complete |
| DMOD-04 | Phase 1 | Complete |
| DMOD-05 | Phase 1 | Complete |
| DMOD-06 | Phase 2 | Complete |
| DMOD-07 | Phase 2 | Complete |
| DMOD-08 | Phase 2 | Complete |
| DMOD-09 | Phase 1 | Complete |
| INTG-01 | Phase 3 | Complete |
| INTG-02 | Phase 4 | Complete |
| INTG-03 | Phase 4 | Complete |
| INTG-04 | Phase 5 | Complete |
| INTG-05 | Phase 3 | Complete |
| INTG-06 | Phase 3 | Complete |
| INTG-07 | Phase 3 | Complete |
| GRPH-01 | Phase 6 | Complete |
| GRPH-02 | Phase 6 | Complete |
| GRPH-03 | Phase 6 | Complete |
| GRPH-04 | Phase 6 | Complete |
| GRPH-05 | Phase 7 | Complete |
| GRPH-06 | Phase 7 | Complete |
| APUI-01 | Phase 2 | Complete |
| APUI-02 | Phase 2 | Complete |
| APUI-03 | Phase 8 | Complete |
| APUI-04 | Phase 8 | Complete |
| APUI-05 | Phase 8 | Complete |

**Coverage:**
- v1 requirements: 27 total
- Mapped to phases: 27
- Unmapped: 0

---
*Requirements defined: 2026-03-30*
*Last updated: 2026-03-30 after roadmap creation*
