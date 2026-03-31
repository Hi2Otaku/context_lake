# Roadmap: Context Lake — Internal Developer Portal

## Milestones

- **v1.0 MVP** — Phases 1-8 (shipped 2026-03-31) — [Archive](milestones/v1.0-ROADMAP.md)
- **v1.1 Update Graph System** — Phases 9-13 (in progress)

## Phases

<details>
<summary>v1.0 MVP (Phases 1-8) — SHIPPED 2026-03-31</summary>

- [x] Phase 1: Data Model Foundation (3/3 plans) — completed 2026-03-30
- [x] Phase 2: Entity Engine & API (4/4 plans) — completed 2026-03-30
- [x] Phase 3: Integration Framework (3/3 plans) — completed 2026-03-30
- [x] Phase 4: Git Connectors (3/3 plans) — completed 2026-03-30
- [x] Phase 5: Kubernetes Connector (2/2 plans) — completed 2026-03-31
- [x] Phase 6: Knowledge Graph (2/2 plans) — completed 2026-03-31
- [x] Phase 7: Semantic Search (2/2 plans) — completed 2026-03-31
- [x] Phase 8: Web UI (2/2 plans) — completed 2026-03-31

</details>

### v1.1 Update Graph System

- [ ] **Phase 9: Entity Provenance** - Track property-level data sources with conflict resolution and UI badges
- [ ] **Phase 10: Schema Validation Pipeline** - Validate blueprint changes against existing entities with dry-run and impact preview
- [ ] **Phase 11: Derived Properties** - Mirror and calculation properties that auto-update when sources change
- [ ] **Phase 12: Webhook Real-time Sync** - Push-based sync from GitLab/GitHub/K8s with HMAC verification
- [ ] **Phase 13: Graph Explorer & Visualization** - Standalone graph exploration page with full navigation and visual enhancements

## Phase Details

### Phase 9: Entity Provenance
**Goal**: Users can see exactly where each entity property came from and trust that conflicts are resolved consistently
**Depends on**: Phase 8 (v1.0 complete)
**Requirements**: PROV-01, PROV-02, PROV-03
**Success Criteria** (what must be TRUE):
  1. When a connector syncs an entity, each property records which connector wrote it and when
  2. When two connectors write the same property, the system applies priority rules (manual > connector, newer > older) and keeps an audit trail of the resolution
  3. On the entity detail page, each property displays a provenance badge showing its source connector and last-updated timestamp
  4. User can see the full audit trail for any property that had conflicting writes
**Plans**: 3 plans
Plans:
- [x] 09-01-PLAN.md — Provenance model, repository, service with conflict resolution, migration
- [x] 09-02-PLAN.md — Wire provenance into EntityService/IntegrationService, API endpoints
- [ ] 09-03-PLAN.md — Frontend provenance badges, history, connector filter on Properties tab
**UI hint**: yes

### Phase 10: Schema Validation Pipeline
**Goal**: Users can safely evolve blueprint schemas knowing the system will catch breaking changes before they apply
**Depends on**: Phase 8 (v1.0 complete)
**Requirements**: SCHM-01, SCHM-02, SCHM-03
**Success Criteria** (what must be TRUE):
  1. When a user modifies a blueprint schema, the system validates the change against all existing entities and reports violations before applying
  2. User can run a dry-run of a blueprint change that shows how many entities are affected and what data transformations are needed
  3. After a blueprint schema change is applied, the validator cache is automatically invalidated and rebuilt so subsequent entity operations use the new schema
**Plans**: 2 plans
Plans:
- [ ] 10-01-PLAN.md — Schema change validation engine with impact analysis
- [ ] 10-02-PLAN.md — Wire into service/router with dry-run endpoint and cache invalidation

### Phase 11: Derived Properties
**Goal**: Users can define properties that automatically pull or aggregate values from related entities, eliminating manual data duplication
**Depends on**: Phase 9 (provenance tracks derived property sources)
**Requirements**: DERV-01, DERV-02, DERV-03
**Success Criteria** (what must be TRUE):
  1. User can define a mirror property on a blueprint that pulls a value from a related entity (e.g., team.slack_channel mirrored onto service)
  2. User can define a calculation property that aggregates across relations (e.g., count of deployments, average pod CPU)
  3. When a source entity property changes, all derived properties that reference it are automatically recalculated without user intervention
  4. Derived property values are visible on entity detail pages alongside regular properties
**Plans**: TBD

### Phase 12: Webhook Real-time Sync
**Goal**: Source systems push changes to Context Lake in real time instead of waiting for polling intervals
**Depends on**: Phase 11 (webhook changes trigger derived property updates)
**Requirements**: SYNC-01, SYNC-02
**Success Criteria** (what must be TRUE):
  1. GitLab, GitHub, and Kubernetes can send webhook events to dedicated endpoints that trigger incremental entity sync
  2. All incoming webhooks are verified via HMAC signature validation, and unsigned or invalid requests are rejected with appropriate error responses
  3. A webhook-triggered sync produces the same entity state as a polling-based incremental sync for the same change
**Plans**: TBD

### Phase 13: Graph Explorer & Visualization
**Goal**: Users can explore the entire catalog as an interactive graph with full navigation controls and clear visual hierarchy
**Depends on**: Phase 8 (v1.0 graph visualization exists as entity detail tab)
**Requirements**: GVIZ-01, GVIZ-02, GVIZ-03, GVIZ-04
**Success Criteria** (what must be TRUE):
  1. User can open a standalone graph explorer page that shows the full catalog graph (not scoped to a single entity)
  2. User can control traversal depth with a slider, filter by entity type, and switch between layout modes
  3. User can zoom, pan, and use a minimap to navigate graphs with hundreds of nodes
  4. Graph nodes are color-coded by blueprint type with readable labels and sized by connection count
  5. A legend is visible mapping node colors to entity types and edge styles to relation types
**Plans**: TBD
**UI hint**: yes

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Data Model Foundation | v1.0 | 3/3 | Complete | 2026-03-30 |
| 2. Entity Engine & API | v1.0 | 4/4 | Complete | 2026-03-30 |
| 3. Integration Framework | v1.0 | 3/3 | Complete | 2026-03-30 |
| 4. Git Connectors | v1.0 | 3/3 | Complete | 2026-03-30 |
| 5. Kubernetes Connector | v1.0 | 2/2 | Complete | 2026-03-31 |
| 6. Knowledge Graph | v1.0 | 2/2 | Complete | 2026-03-31 |
| 7. Semantic Search | v1.0 | 2/2 | Complete | 2026-03-31 |
| 8. Web UI | v1.0 | 2/2 | Complete | 2026-03-31 |
| 9. Entity Provenance | v1.1 | 2/3 | In Progress|  |
| 10. Schema Validation Pipeline | v1.1 | 0/2 | Not started | - |
| 11. Derived Properties | v1.1 | 0/? | Not started | - |
| 12. Webhook Real-time Sync | v1.1 | 0/? | Not started | - |
| 13. Graph Explorer & Visualization | v1.1 | 0/? | Not started | - |
