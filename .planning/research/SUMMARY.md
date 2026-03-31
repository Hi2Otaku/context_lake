# Project Research Summary

**Project:** Context Lake -- Blueprint Data Model Graph UI (v1.2 milestone)
**Domain:** Graph visualization layer for Internal Developer Portal software catalog
**Researched:** 2026-03-31
**Confidence:** HIGH

## Executive Summary

Context Lake is an Internal Developer Portal (IDP) modeled after Port.io, already shipping a v1.0 entity-level catalog and graph. The v1.2 milestone adds a blueprint-level data model graph -- a fundamentally different visualization from the entity-level force graph in v1.0. Where the entity graph shows specific running instances (pods, services, deployments) connected by force physics, the data model graph shows the schema layer: which blueprint types exist, how they relate structurally, and how many entities populate each type. This is a diagram, not a simulation. Port.io's Builder page is the direct reference product, and research shows a clear implementation path using `@xyflow/react` (React Flow v12) + `@dagrejs/dagre` as the rendering stack.

The recommended approach involves two new npm packages, one new backend endpoint (`GET /api/v1/blueprints/graph`), and a new frontend page at `/data-model`. React Flow's SVG+HTML rendering model allows blueprint nodes to be styled as standard React components with Tailwind and shadcn/ui -- no Canvas drawing code required, which is a major simplification over extending the existing `react-force-graph-2d` approach. Dagre provides deterministic hierarchical layout (no jitter, stable positions) appropriate for schema diagrams. The total bundle impact is ~60KB gzipped. The architecture is deliberately additive: the existing entity graph, all existing API routes, the database schema, and Neo4j are untouched.

The primary risks are scope creep into blueprint editing (a common request for any interactive graph), and the N+1 query problem for entity counts (fetching per-blueprint counts individually would produce 17+ HTTP requests on page load). Both are solved by explicit design constraints: the graph is read-only, and a single server-side aggregation endpoint batch-computes all entity counts via a GROUP BY query. Broader IDP risks from the v1.0 research remain relevant context: stale catalog data killing adoption, PostgreSQL-Neo4j consistency drift, and JSONB index performance traps -- but these are addressed in the underlying infrastructure, not this visualization milestone.

## Key Findings

### Recommended Stack

The v1.2 milestone requires exactly two new npm dependencies. React Flow (`@xyflow/react`) replaces `react-force-graph-2d` for the blueprint graph only -- the entity graph keeps its library. The decision is driven by rendering model: `react-force-graph-2d` uses Canvas which requires hand-drawing every pixel of a rounded rectangle with icon, title, and count badge. React Flow uses SVG+HTML so custom nodes are ordinary React components styled with Tailwind and shadcn/ui primitives.

Layout uses `@dagrejs/dagre` (the actively maintained v3.0.0 fork, published one week before research) rather than ELK. For 5-30 node blueprint graphs, dagre is 24x lighter than ELK (~15KB vs ~1.45MB gzipped), simpler to configure (10 lines vs 50+), and produces clean hierarchical layouts appropriate for directed blueprint relation structures.

**Core technologies:**
- `@xyflow/react ^12.10.2`: Graph canvas with custom node/edge rendering -- SVG+HTML, React 19 + Next.js 15 compatible, 25K GitHub stars; published 3 days before research
- `@dagrejs/dagre ^3.0.0`: Stable hierarchical layout -- deterministic x/y positions, ~15KB gzipped, same API as legacy dagre 0.8.x, under active maintenance
- React Flow UI (via shadcn CLI): `BaseNode` component providing `rounded-md border bg-card` styling -- installed as copy-paste into project, no runtime dependency version lock

**What already exists and is reused (no new installs):**
- `react-force-graph-2d ^1.29.1` -- kept for entity graph tab, completely separate concern
- `lucide-react ^1.7.0` -- blueprint node icons already available
- `next-themes ^0.4.6` -- dark/light theme support already wired into providers
- `@tanstack/react-query ^5.95.2` -- global QueryClient config already in place
- `shadcn/ui` components (Sheet, Card, Badge) -- side panel components already installed

### Expected Features

The research maps Port.io's builder page feature set against existing API fields and identifies one backend gap: per-blueprint entity counts. All other required data (blueprint titles, icons, relation titles, cardinality, direction) already exists in the `GET /api/v1/blueprints` response.

**Must have (table stakes):**
- Rounded rectangle nodes with blueprint icon + title + entity count badge -- Port.io reference; circles cannot contain structured content
- Labeled directed edges with cardinality indicators (single vs many) -- relation names exist in blueprint `relations` dict; without labels the graph is meaningless
- Deterministic stable layout -- force-directed physics is wrong for schema diagrams; dagre provides stable positions
- Standalone `/data-model` page -- data model is a top-level catalog overview, not a tab inside an entity detail page
- Dark/light theme support -- existing `next-themes` already covers this with zero extra work
- Color-coded nodes from a deterministic palette -- needed to distinguish 17+ blueprint types visually

**Should have (differentiators):**
- Click-to-select with side panel showing blueprint details, properties, and relations list
- Fit-to-view button and zoom/pan controls (React Flow built-ins, trivial to add)
- Click-through from selected node to filtered catalog view for that blueprint type
- Minimap for graphs with 20+ blueprints (React Flow built-in `<MiniMap>`)

**Defer to v2+:**
- Node position persistence (localStorage or backend) -- adds complexity, not blocking launch
- Export graph as image (PNG/SVG) -- requires html-to-image, not core functionality
- Relation type filtering -- useful for dense graphs, not needed for MVP
- Visual blueprint editor (creation/editing from graph) -- massive scope increase, explicitly out of this milestone

**Explicit anti-features (do not build):**
- Drag-to-create-relation edges between nodes -- requires complex state, validation, API calls, undo/redo
- Entity-instance nodes mixed with blueprint-type nodes on the same canvas -- confusing hybrid, Port.io keeps these separate
- Replacing or refactoring the existing entity force graph -- different purpose, keep both

### Architecture Approach

The architecture is strictly additive. A single new backend endpoint aggregates blueprint metadata, relation definitions, and entity counts into a graph-ready response. The frontend adds a new page route, a new component directory, and a new data-fetching hook. The only modifications to existing files are: one new route added to `blueprints/router.py` and one new nav entry in `app-sidebar.tsx`. PostgreSQL is the exclusive data source; Neo4j is not involved because blueprint schema data lives entirely in the `blueprints` table.

**Major components:**
1. `GET /api/v1/blueprints/graph` (backend, new) -- aggregates all blueprints + LEFT JOIN entity counts + filters forward relations into `{ nodes, edges }` in a single SQL query; prevents N+1 fetches
2. `DataModelPage` at `/data-model` (frontend, new) -- page shell owning `selectedBlueprintId` state, orchestrating graph + side panel + controls; uses page-level state not global state
3. `DataModelGraph` (frontend, new) -- React Flow canvas with custom `BlueprintNode` components (HTML+Tailwind, not Canvas) and labeled edges with cardinality markers
4. `DataModelSidePanel` (frontend, new) -- blueprint detail panel driven by selection state; no extra API call needed since graph response contains all needed data
5. `useDataModelGraph` hook (frontend, new) -- react-query wrapper inheriting global 30-second staleTime; blueprint definitions change infrequently

**Key architectural decisions:**
- Server-side aggregation endpoint prevents N+1 entity count fetches (single GROUP BY query)
- Reverse relations (auto-generated `_reverse_of` entries) filtered on the backend to prevent duplicate edges
- Page-level lifted state (no context, no global store) -- consistent with existing codebase pattern
- Deterministic color assignment via identifier hash -- stable colors without backend storage or schema change
- Side panel as conditional div (not shadcn Sheet) -- Sheet portal would intercept graph canvas click events

### Critical Pitfalls

For this specific milestone, the most actionable pitfalls from research are:

1. **N+1 entity count queries** (Anti-Pattern documented in ARCHITECTURE.md) -- Fetching per-blueprint entity counts individually on the frontend generates 18+ HTTP requests on page load. Prevention: dedicated aggregation endpoint with a single GROUP BY query returning all counts at once.

2. **Wrong graph library for the use case** -- Force-directed layout (`react-force-graph-2d`) causes jitter and cannot render structured HTML inside nodes without Canvas drawing code. Prevention: React Flow for diagram-type graphs with stable layout; keep `react-force-graph-2d` for entity traversal graphs.

3. **Catalog UI information overload** (Pitfall 10 in PITFALLS.md) -- Showing every blueprint property in the side panel creates noise. Prevention: progressive disclosure -- summary view (title, icon, count, description) by default; link to full blueprint detail for advanced properties.

4. **Scope creep into blueprint editing** -- Interactive graph UIs invite feature requests for drag-to-create edges and inline property editing. Prevention: explicitly read-only graph; no drag-to-create-edge; all blueprint CRUD stays in existing API/UI.

5. **Using Neo4j for blueprint schema data** (Anti-Pattern 3 in ARCHITECTURE.md) -- Blueprint schema is metadata about types, not entity instance data. It lives entirely in the PostgreSQL `blueprints` table. Prevention: query PostgreSQL directly for the graph endpoint; do not route this through Neo4j.

**Broader IDP pitfalls that remain relevant context (from original v1.0 research):**
- Stale catalog data (Pitfall 1) -- automated connectors before UI, data freshness indicators
- PostgreSQL-Neo4j consistency drift (Pitfall 2) -- event-driven sync, reconciliation job
- JSONB GIN index performance trap (Pitfall 4) -- expression B-tree indexes on hot paths

## Implications for Roadmap

This research covers the v1.2 milestone specifically. The build order from ARCHITECTURE.md is dependency-aware and maps cleanly to five sequential phases.

### Phase 1: Backend Aggregation Endpoint
**Rationale:** Establishes the data contract before any frontend work begins. All UI components depend on the response shape. The endpoint is independently testable via curl/httpie without a browser. Building it first surfaces any edge cases in the blueprint relations data model (e.g., reverse relation filtering) while they are cheap to fix.
**Delivers:** `GET /api/v1/blueprints/graph` returning `{ nodes: DataModelNode[], edges: DataModelEdge[] }` with entity counts batch-computed via GROUP BY; Pydantic response models (`DataModelNode`, `DataModelEdge`, `DataModelGraphResponse`).
**Features addressed:** Entity count badge (the only feature requiring new backend work), relation edge metadata (title, many, required fields).
**Avoids:** N+1 entity count query anti-pattern; reverse relation duplication in edges.

### Phase 2: Frontend Foundation (Types, Hook, Page Shell)
**Rationale:** TypeScript types and the data-fetching hook must exist before any graph component can render -- TypeScript compilation fails without them. The page shell at `/data-model` with the sidebar nav link can be verified as navigable with a loading state before graph rendering is built, giving an early integration checkpoint.
**Delivers:** TypeScript interfaces (`DataModelNode`, `DataModelEdge`, `DataModelGraphResponse`), `useDataModelGraph()` react-query hook, navigable `/data-model` page with loading/error/empty states, sidebar nav entry.
**Uses:** Install `@xyflow/react` and `@dagrejs/dagre`; add React Flow UI base-node component via shadcn CLI.

### Phase 3: Core Graph Rendering
**Rationale:** The graph canvas is the central feature; all subsequent work (side panel, controls, polish) depends on visible, clickable nodes. Dagre layout and edge rendering are included here because they are structurally entangled with the node rendering.
**Delivers:** `DataModelGraph` component with custom `BlueprintNode` (rounded rect, icon, title, entity count badge), color-coded nodes from deterministic hash palette, dagre hierarchical layout (stable positions, no jitter), labeled directed edges with single/many cardinality indicators, dark/light theme support via CSS variables.
**Implements:** React Flow + Dagre integration pattern; Blueprint color system; edge label markers.
**Avoids:** Force layout jitter (dagre computes stable positions, React Flow renders them statically).

### Phase 4: Interactions and Side Panel
**Rationale:** Click-to-select and the detail side panel complete the table-stakes interaction model. These depend on a working graph (Phase 3). Zoom controls and click-through to the catalog are included here because they complete the user journey without adding structural complexity.
**Delivers:** Click-to-select with visual highlight, `DataModelSidePanel` (blueprint title/icon/description/entity count/relations list), close/dismiss, fit-to-view and zoom controls, click-through from side panel to filtered catalog view for the selected blueprint type.
**Avoids:** Sheet portal overlapping graph canvas (use conditional div with CSS transition); extra API calls on node click (graph response data is sufficient for the panel).

### Phase 5: Polish and Differentiators
**Rationale:** Additive enhancements once core graph and interactions are verified working end-to-end. None block launch.
**Delivers:** Minimap (`<MiniMap>` from React Flow, trivial to add), full-bleed layout fix (negative margin to counteract `p-6` from `layout.tsx`), animated edge hover effects, color legend/key auto-generated from palette.

### Phase Ordering Rationale

- Backend endpoint first because the data contract (response shape) is shared by all frontend components; building frontend first means types become assumptions that may not match reality.
- Types and hook before rendering because TypeScript fails to compile without them; isolating this in its own phase makes failures easy to diagnose.
- Core graph before interactions because the side panel and controls are meaningless without visible, clickable nodes.
- Polish last because it is purely additive -- each earlier phase is independently shippable and demonstrable.

### Research Flags

No phases require `/gsd:research-phase` -- this milestone's research is comprehensive and implementation-ready, verified against the actual codebase.

Phases with standard patterns (deep research not needed):
- **Phase 1 (Backend endpoint):** Standard FastAPI route + SQLAlchemy GROUP BY query; existing router file has the same pattern.
- **Phase 2 (Types/Hook/Shell):** Standard react-query hook + Next.js page; existing hooks in the codebase are direct templates.
- **Phase 3 (Graph rendering):** React Flow + Dagre integration pattern is fully documented in ARCHITECTURE.md with working code samples verified against React Flow docs.
- **Phase 4 (Interactions):** Standard React state lifting + conditional rendering; no novel patterns required.
- **Phase 5 (Polish):** React Flow built-in components (MiniMap, Controls) require minimal configuration.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Both packages verified on npm (published within days of research); React 19 + Next.js 15 compatibility confirmed by React Flow UI announcement; dagre v3.0.0 API verified as identical to legacy 0.8.x |
| Features | HIGH | Directly mapped against Port.io Builder page docs and Backstage catalog graph plugin; all existing API response fields verified against live codebase; single missing endpoint (entity count) clearly identified |
| Architecture | HIGH | All integration points verified against actual `frontend/src/` and `backend/src/context_lake/` files; existing patterns (react-query config, sidebar nav, proxy rewrite) confirmed working and reusable |
| Pitfalls | HIGH | Milestone-specific pitfalls verified against codebase; broader IDP pitfalls sourced from Port.io industry reports, Neo4j official modeling guides, and PostgreSQL JSONB performance literature |

**Overall confidence:** HIGH

### Gaps to Address

- **Blueprint `color` field:** Research recommends client-side deterministic color assignment for MVP. If users need customizable blueprint colors, this requires a new optional field on the blueprint schema and an Alembic migration. Flag for a future milestone.
- **Node position persistence:** Explicitly deferred. If early users report frustration with layout resetting on page refresh, localStorage persistence is a 30-minute addition; backend persistence requires a new API endpoint.
- **Blueprint count growth:** Architecture assumes 5-50 blueprints. If the catalog grows beyond 100 blueprint types, dagre layout may produce an unnavigable diagram and a minimap or clustering approach would be needed. Not expected at current project scale.
- **Supernode entity count badges:** If a blueprint type accumulates 10K+ entities, the badge display needs truncation logic (e.g., "12K entities"). Minor but worth noting before launch.

## Sources

### Primary (HIGH confidence)
- [@xyflow/react on npm](https://www.npmjs.com/package/@xyflow/react) -- v12.10.2, published March 2026; React 19 + Tailwind 4 compatibility confirmed
- [@dagrejs/dagre on npm](https://www.npmjs.com/package/@dagrejs/dagre) -- v3.0.0, published March 2026; API compatibility with legacy dagre verified
- [React Flow layouting guide](https://reactflow.dev/learn/layouting/layouting) -- dagre vs ELK vs d3 bundle size comparison
- [React Flow dagre example](https://reactflow.dev/examples/layout/dagre) -- integration pattern with `@dagrejs/dagre`
- [React Flow UI components](https://reactflow.dev/ui) -- BaseNode, shadcn/ui + Tailwind 4 integration; React 19 compatibility
- [Port.io Data Model docs](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/) -- blueprint graph design reference
- [Port.io Blueprint Entity Count API](https://docs.port.io/api-reference/get-a-blueprints-entity-count/) -- entity count endpoint pattern
- Codebase inspection (2026-03-31) -- all file paths, hook patterns, proxy config, sidebar structure verified against `frontend/src/` and `backend/src/context_lake/`

### Secondary (MEDIUM confidence)
- [Backstage Catalog Graph Plugin](https://roadie.io/backstage/plugins/catalog-graph/) -- feature set comparison for data model visualization
- [Graph Visualization UX Best Practices](https://cambridge-intelligence.com/graph-visualization-ux-how-to-avoid-wrecking-your-graph-visualization/) -- progressive disclosure, information overload prevention
- [Port.io State of Internal Developer Portals 2025](https://www.port.io/state-of-internal-developer-portals) -- adoption failure patterns, stale catalog syndrome (broader IDP context)
- [Neo4j Graph Modeling Pitfalls](https://neo4j.com/blog/graph-data-science/data-modeling-pitfalls/) -- supernode prevention (broader IDP context)
- [PostgreSQL JSONB GIN Index Performance](https://pganalyze.com/blog/gin-index) -- expression index patterns (broader IDP context)

### Tertiary (LOW confidence)
- [elkjs on npm](https://www.npmjs.com/package/elkjs) -- v0.11.1; bundle size used to reject ELK for this use case (~1.45MB gzipped)

---
*Research completed: 2026-03-31*
*Ready for roadmap: yes*
