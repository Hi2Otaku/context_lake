# Requirements: Context Lake — v1.2 Redesign GraphUI

**Defined:** 2026-03-31
**Core Value:** A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## v1.2 Requirements

Requirements for the blueprint-level data model graph redesign. Port.io Builder page is the direct reference.

### Backend API

- [x] **API-01**: Dedicated `GET /api/v1/blueprints/graph` endpoint returning blueprint nodes with entity counts and relation edges in a single aggregated response (GROUP BY, no N+1)
- [x] **API-02**: Reverse relation filtering on backend to prevent duplicate edges in graph response

### Graph Rendering

- [x] **GRAPH-01**: Standalone `/data-model` page accessible from sidebar navigation
- [x] **GRAPH-02**: Rounded rectangle nodes displaying blueprint icon, title, and entity count badge (React Flow custom nodes)
- [x] **GRAPH-03**: Color-coded nodes using deterministic palette based on blueprint identifier
- [x] **GRAPH-04**: Labeled directed edges showing relation name with single/many cardinality indicators
- [x] **GRAPH-05**: Stable deterministic layout via dagre (no force-simulation jitter)
- [x] **GRAPH-06**: Dark/light theme support using CSS variables (not Canvas color management)

### Interactions

- [x] **INT-01**: User can click a blueprint node to select it with visual highlight
- [x] **INT-02**: Side panel shows selected blueprint details (title, icon, description, entity count, properties, relations list)
- [x] **INT-03**: User can zoom, pan, and fit-to-view the graph via built-in controls
- [x] **INT-04**: User can click through from side panel to filtered catalog view for selected blueprint

### Polish

- [x] **POL-01**: Minimap for orientation in larger blueprint graphs
- [x] **POL-02**: Color legend auto-generated from blueprint palette

## Carried Forward (from v1.1 — not in this milestone)

- SYNC-01/02: Webhook real-time sync
- PROV-03: Provenance badges in UI
- DERV-01/02/03: Derived properties
- SCHM-01/02/03: Schema validation UI improvements
- GVIZ-01: Entity-level full graph explorer (separate from blueprint-level graph)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Visual blueprint editor (create/edit from graph) | Massive scope, read-only graph for v1.2 |
| Drag-to-create-relation edges | Complex state + validation, defer to future |
| Entity-instance nodes on blueprint graph | Port.io keeps these separate |
| Node position persistence | Defer unless user feedback demands it |
| Export graph as image | Not core functionality |
| Replacing entity force graph | Different purpose, keep both |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| API-01 | Phase 11 | Complete |
| API-02 | Phase 11 | Complete |
| GRAPH-01 | Phase 12 | Complete |
| GRAPH-02 | Phase 13 | Complete |
| GRAPH-03 | Phase 13 | Complete |
| GRAPH-04 | Phase 13 | Complete |
| GRAPH-05 | Phase 13 | Complete |
| GRAPH-06 | Phase 13 | Complete |
| INT-01 | Phase 14 | Complete |
| INT-02 | Phase 14 | Complete |
| INT-03 | Phase 14 | Complete |
| INT-04 | Phase 14 | Complete |
| POL-01 | Phase 15 | Complete |
| POL-02 | Phase 15 | Complete |

**Coverage:**
- v1.2 requirements: 14 total
- Mapped to phases: 14
- Unmapped: 0

---
*Requirements defined: 2026-03-31*
*Traceability updated: 2026-03-31*
