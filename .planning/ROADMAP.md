# Roadmap: Context Lake — Internal Developer Portal

## Milestones

- **v1.0 MVP** — Phases 1-8 (shipped 2026-03-31) — [Archive](milestones/v1.0-ROADMAP.md)
- **v1.1 Update Graph System** — Phase 9-10 (shipped 2026-03-31)
- **v1.2 Redesign GraphUI** — Phases 11-15 (shipped 2026-03-31)
- **v1.3 Self-Service Portal** — Phases 16-21 (active)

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

<details>
<summary>v1.1 Update Graph System (Phase 9-10) — SHIPPED 2026-03-31</summary>

- [x] Phase 10: Schema Validation Pipeline (2/2 plans) — completed 2026-03-31

</details>

<details>
<summary>v1.2 Redesign GraphUI (Phases 11-15) — SHIPPED 2026-03-31</summary>

- [x] **Phase 11: Backend Aggregation Endpoint** - Single API endpoint returning blueprint graph data with entity counts and deduplicated relation edges (completed 2026-03-31)
- [x] **Phase 12: Frontend Foundation** - TypeScript types, data-fetching hook, navigable page shell at /data-model with sidebar entry (completed 2026-03-31)
- [x] **Phase 13: Core Graph Rendering** - Blueprint nodes, color-coded palette, dagre layout, labeled edges, and theme support via React Flow (completed 2026-03-31)
- [x] **Phase 14: Interactions and Side Panel** - Click-to-select, blueprint detail panel, zoom/pan controls, and catalog click-through (completed 2026-03-31)
- [x] **Phase 15: Polish and Differentiators** - Minimap and color legend for orientation and visual clarity (completed 2026-03-31)

</details>

### v1.3 Self-Service Portal

- [ ] **Phase 16: Form Foundation & API Layer** - TypeScript types, API mutation clients, shadcn form primitives, and toast notifications for all management UIs
- [ ] **Phase 17: Dashboard Home** - Entity stats, recent activity, sync health, blueprint chart, and quick actions on the home page
- [ ] **Phase 18: Search Page** - Dedicated /search with URL state, blueprint facets, property filters, mode toggle, and pagination
- [ ] **Phase 19: Blueprint Management** - Create, edit, delete blueprints with property editor, relation editor, and schema change dry-run preview
- [ ] **Phase 20: Entity Management** - Schema-driven dynamic forms for entity create/edit with relation assignment and inline validation
- [ ] **Phase 21: Integration Management** - Configure connectors, manage credentials, trigger syncs, view run history, and test JQ mappings

## Phase Details

<details>
<summary>v1.0-v1.2 Phase Details (shipped)</summary>

### Phase 11: Backend Aggregation Endpoint
**Goal**: Frontend has a single, efficient data source for the entire blueprint graph
**Depends on**: Nothing (builds on existing blueprint infrastructure)
**Requirements**: API-01, API-02
**Success Criteria** (what must be TRUE):
  1. A GET request to `/api/v1/blueprints/graph` returns all blueprint nodes with entity counts and relation edges in a single response
  2. Entity counts are batch-computed (single GROUP BY query), not fetched per-blueprint
  3. Reverse relations are filtered out so no duplicate edges appear between the same two blueprints
  4. Response matches a documented Pydantic schema (`DataModelNode`, `DataModelEdge`, `DataModelGraphResponse`)
**Plans**: 1 plan
Plans:
- [x] 11-01-PLAN.md -- Aggregation endpoint with schemas, batch entity counts, and reverse relation filtering

### Phase 12: Frontend Foundation
**Goal**: Developers can navigate to /data-model and see a loading/empty state; TypeScript types and data hook are ready for graph components
**Depends on**: Phase 11 (needs API response shape to define types)
**Requirements**: GRAPH-01
**Success Criteria** (what must be TRUE):
  1. User can click "Data Model" in the sidebar navigation and land on the `/data-model` page
  2. Page shows a loading spinner while data is being fetched, and an empty state when no blueprints exist
  3. `useDataModelGraph()` hook successfully fetches and caches data from the Phase 11 endpoint
**Plans**: 1 plan
Plans:
- [x] 12-01-PLAN.md -- Types, data hook, /data-model page shell, sidebar nav entry, React Flow + dagre install
**UI hint**: yes

### Phase 13: Core Graph Rendering
**Goal**: Users see a complete, readable blueprint relationship diagram with styled nodes, labeled edges, and stable layout
**Depends on**: Phase 12 (needs page shell, types, and data hook)
**Requirements**: GRAPH-02, GRAPH-03, GRAPH-04, GRAPH-05, GRAPH-06
**Success Criteria** (what must be TRUE):
  1. Each blueprint renders as a rounded rectangle node showing its icon, title, and entity count badge
  2. Nodes are color-coded with consistent colors that persist across page reloads (deterministic palette from blueprint identifier)
  3. Relations render as directed edges with visible labels showing the relation name and single/many cardinality indicators
  4. Graph layout is stable and hierarchical -- refreshing the page produces the same node positions with no jitter or animation drift
  5. Graph renders correctly in both dark and light themes using CSS variables
**Plans**: 2 plans
Plans:
- [x] 13-01-PLAN.md -- Palette utility, dagre layout utility, and BlueprintNode custom component
- [x] 13-02-PLAN.md -- DataModelGraph canvas wrapper and page.tsx integration
**UI hint**: yes

### Phase 14: Interactions and Side Panel
**Goal**: Users can explore blueprint details and navigate to catalog views directly from the graph
**Depends on**: Phase 13 (needs rendered, clickable graph nodes)
**Requirements**: INT-01, INT-02, INT-03, INT-04
**Success Criteria** (what must be TRUE):
  1. User can click a blueprint node to select it, and the selected node shows a visible highlight distinguishing it from unselected nodes
  2. A side panel appears showing the selected blueprint's title, icon, description, entity count, properties, and relations list
  3. User can zoom in/out, pan the canvas, and use a fit-to-view button to reset the viewport
  4. User can click a link in the side panel to navigate to the catalog page filtered to the selected blueprint's entities
**Plans**: 1 plan
Plans:
- [x] 14-01-PLAN.md -- Node selection state, BlueprintDetailPanel component, side panel layout, catalog navigation
**UI hint**: yes

### Phase 15: Polish and Differentiators
**Goal**: The graph provides orientation aids for larger diagrams and visual context for the color system
**Depends on**: Phase 14 (core graph and interactions must be complete)
**Requirements**: POL-01, POL-02
**Success Criteria** (what must be TRUE):
  1. A minimap is visible in the corner of the graph canvas, showing the user's current viewport position relative to the full graph
  2. A color legend is displayed showing which color maps to which blueprint type, auto-generated from the active palette
**Plans**: 1 plan
Plans:
- [x] 15-01-PLAN.md -- MiniMap and ColorLegend overlays on graph canvas
**UI hint**: yes

</details>

### Phase 16: Form Foundation & API Layer
**Goal**: All TypeScript types, API mutation clients, form primitives, and notification infrastructure are in place so management UIs can be built without plumbing delays
**Depends on**: Nothing (builds on existing frontend infrastructure)
**Requirements**: None (infrastructure phase enabling Phases 17-21)
**Success Criteria** (what must be TRUE):
  1. New TypeScript types for integration responses, blueprint mutations, and entity mutations compile without errors and match backend API schemas
  2. API client functions for blueprint create/update/delete, entity create/update/delete, and full integration CRUD return typed responses
  3. shadcn form components (form, select, switch, checkbox, label, popover, alert-dialog, accordion, progress, avatar, radio-group, calendar, chart) are installed and importable
  4. Toast notifications appear on screen when triggered via sonner, with the Toaster provider mounted in the app layout
**Plans**: TBD
**UI hint**: yes

### Phase 17: Dashboard Home
**Goal**: Users land on a home page that shows the health and activity of their entire software catalog at a glance
**Depends on**: Phase 16 (needs chart component, avatar component, API types)
**Requirements**: DASH-01, DASH-02, DASH-03, DASH-04, DASH-05
**Success Criteria** (what must be TRUE):
  1. User sees entity count cards for each blueprint type on the home page, with counts matching the catalog
  2. User sees a recent activity feed showing the last created or updated entities with timestamps
  3. User sees sync health indicators (green/yellow/red) for each configured integration
  4. User sees a chart visualizing entity distribution across blueprint types
  5. User can click quick action buttons that navigate to create entity, browse catalog, and manage blueprints pages
**Plans**: TBD
**UI hint**: yes

### Phase 18: Search Page
**Goal**: Users can perform full-featured entity search from a dedicated page with persistent URL state and faceted filtering
**Depends on**: Phase 16 (needs select, checkbox form primitives)
**Requirements**: SRCH-01, SRCH-02, SRCH-03, SRCH-04, SRCH-05
**Success Criteria** (what must be TRUE):
  1. User can type a query on /search and see results, with the query and filters persisted in the URL so the page is bookmarkable and shareable
  2. User can select a blueprint type from a facet filter and see results narrowed to that type
  3. User can toggle between structured (keyword) and semantic (AI) search modes, with semantic results showing relevance scores
  4. User can apply property-value filters when a blueprint type is selected, scoped to that blueprint's schema
  5. User can paginate through search results without losing filter state
**Plans**: TBD
**UI hint**: yes

### Phase 19: Blueprint Management
**Goal**: Users can fully manage blueprint definitions from the browser -- creating, editing, and deleting blueprints with full property and relation configuration
**Depends on**: Phase 16 (needs form primitives, mutation API clients, toast notifications)
**Requirements**: BPMG-01, BPMG-02, BPMG-03, BPMG-04, BPMG-05, BPMG-06, BPMG-07
**Success Criteria** (what must be TRUE):
  1. User can view a list of all blueprints at /settings/blueprints showing title, icon, entity count, and relation count per blueprint
  2. User can create a new blueprint by filling in identifier, title, icon, and description, and it appears in the list after save
  3. User can add, edit, and remove properties on a blueprint, configuring type, title, format, enum values, default, and required flag
  4. User can add, edit, and remove relations on a blueprint, configuring target blueprint, cardinality, required flag, on_delete behavior, and reverse name
  5. User can delete a blueprint after seeing a confirmation dialog that shows how many entities will be affected, and the blueprint disappears from the list
**Plans**: TBD
**UI hint**: yes

### Phase 20: Entity Management
**Goal**: Users can create and edit entities through schema-driven forms that adapt to each blueprint's property and relation definitions
**Depends on**: Phase 19 (entity forms are generated from blueprint schemas; mutation patterns established in blueprint management)
**Requirements**: ENTM-01, ENTM-02, ENTM-03, ENTM-04, ENTM-05
**Success Criteria** (what must be TRUE):
  1. User can select a blueprint type and fill a dynamically generated form to create a new entity, with form fields matching the blueprint's property definitions
  2. User can open an existing entity and edit its properties through the same dynamic form, with current values pre-populated
  3. User can assign and remove relations to other entities during create or edit via a searchable entity picker
  4. User can see which integration sourced each property (provenance icons) and receives a warning before overwriting synced data
  5. User sees inline validation errors mapped to specific form fields when the backend rejects a save with 422 status
**Plans**: TBD
**UI hint**: yes

### Phase 21: Integration Management
**Goal**: Users can configure, monitor, and troubleshoot integrations entirely from the browser without touching API calls or config files
**Depends on**: Phase 16 (needs form primitives, API clients); Phase 19 (mutation patterns)
**Requirements**: INTG-01, INTG-02, INTG-03, INTG-04, INTG-05, INTG-06, INTG-07, INTG-08
**Success Criteria** (what must be TRUE):
  1. User can view a list of all integrations at /settings/integrations showing connector type, enabled status, and last sync health
  2. User can create a new integration with connector-specific credential fields and edit its settings (title, credentials, schedule, enabled toggle)
  3. User can trigger a full or incremental sync from the UI and see the sync status update in real time
  4. User can view sync run history with status, timestamps, entity counts, and expandable error details
  5. User can view JQ mappings for an integration and test JQ expressions against sample data in a live playground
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
| 10. Schema Validation Pipeline | v1.1 | 2/2 | Complete | 2026-03-31 |
| 11. Backend Aggregation Endpoint | v1.2 | 1/1 | Complete | 2026-03-31 |
| 12. Frontend Foundation | v1.2 | 1/1 | Complete | 2026-03-31 |
| 13. Core Graph Rendering | v1.2 | 2/2 | Complete | 2026-03-31 |
| 14. Interactions and Side Panel | v1.2 | 1/1 | Complete | 2026-03-31 |
| 15. Polish and Differentiators | v1.2 | 1/1 | Complete | 2026-03-31 |
| 16. Form Foundation & API Layer | v1.3 | 0/0 | Not started | - |
| 17. Dashboard Home | v1.3 | 0/0 | Not started | - |
| 18. Search Page | v1.3 | 0/0 | Not started | - |
| 19. Blueprint Management | v1.3 | 0/0 | Not started | - |
| 20. Entity Management | v1.3 | 0/0 | Not started | - |
| 21. Integration Management | v1.3 | 0/0 | Not started | - |
