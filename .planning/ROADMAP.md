# Roadmap: Context Lake — Internal Developer Portal

## Milestones

- **v1.0 MVP** — Phases 1-8 (shipped 2026-03-31) — [Archive](milestones/v1.0-ROADMAP.md)
- **v1.1 Update Graph System** — Phase 9-10 (shipped 2026-03-31)
- **v1.2 Redesign GraphUI** — Phases 11-15 (active)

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

### v1.2 Redesign GraphUI

- [x] **Phase 11: Backend Aggregation Endpoint** - Single API endpoint returning blueprint graph data with entity counts and deduplicated relation edges (completed 2026-03-31)
- [x] **Phase 12: Frontend Foundation** - TypeScript types, data-fetching hook, navigable page shell at /data-model with sidebar entry (completed 2026-03-31)
- [x] **Phase 13: Core Graph Rendering** - Blueprint nodes, color-coded palette, dagre layout, labeled edges, and theme support via React Flow (completed 2026-03-31)
- [x] **Phase 14: Interactions and Side Panel** - Click-to-select, blueprint detail panel, zoom/pan controls, and catalog click-through (completed 2026-03-31)
- [x] **Phase 15: Polish and Differentiators** - Minimap and color legend for orientation and visual clarity (completed 2026-03-31)

## Phase Details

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
| 11. Backend Aggregation Endpoint | v1.2 | 1/1 | Complete   | 2026-03-31 |
| 12. Frontend Foundation | v1.2 | 1/1 | Complete   | 2026-03-31 |
| 13. Core Graph Rendering | v1.2 | 2/2 | Complete    | 2026-03-31 |
| 14. Interactions and Side Panel | v1.2 | 1/1 | Complete    | 2026-03-31 |
| 15. Polish and Differentiators | v1.2 | 1/1 | Complete    | 2026-03-31 |
