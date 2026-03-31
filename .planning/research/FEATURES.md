# Feature Landscape: Blueprint-Level Data Model Graph (v1.2)

**Domain:** Data model graph visualization for Internal Developer Portal
**Researched:** 2026-03-31
**Reference products:** Port.io Builder Page, Backstage Catalog Graph Plugin, React Flow ecosystem
**Scope:** NEW blueprint-level graph only. Entity-level graph (react-force-graph-2d) already shipped in v1.0.

## Existing State (What We Have)

Before defining features, here is what already exists and what it lacks:

**Backend (sufficient for v1.2):**
- `GET /api/v1/blueprints` -- returns all blueprints with `relations`, `icon`, `title`, `identifier`
- `GET /api/v1/blueprints/{id}` -- single blueprint with full schema
- `GET /api/v1/graph/health` -- entity/relation counts (global, not per-blueprint)
- Blueprint `relations` field contains: `target`, `many`, `required`, `title`, `on_delete`, `reverse_name`
- No endpoint for per-blueprint entity counts (needed -- see below)

**Frontend (entity-level graph only):**
- `react-force-graph-2d` rendering circles with labels on canvas
- Force-directed layout with d3 physics (jittery until settled)
- No custom node shapes, no edge labels, no side panel
- Graph is a tab within entity detail page, not a standalone page

**Gap:** The existing graph is entity-instance-level (shows specific pods, services). The new graph is blueprint-schema-level (shows "Service" connects to "Team" connects to "Cluster"). Completely different data, layout, and interaction model.

## Table Stakes

Features users expect from a Port.io-style data model graph. Missing any of these means the graph feels like a prototype rather than a shipped feature.

### Node Rendering

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Rounded rectangle node shape | Port.io, Backstage graph plugin, and every ERD/schema visualization uses rectangles, not circles. Circles cannot contain structured content (icon + title + count). This is the single most visible difference from the existing entity graph. | Low | None -- frontend only |
| Blueprint icon inside node | Blueprints have an `icon` field (already in the API response). Port.io displays the icon prominently in each node. Without it, nodes are anonymous boxes. | Low | None -- `icon` field exists. Uses `lucide-react` icons already in the project. |
| Blueprint title as node label | The blueprint's `title` (e.g., "Microservice", "Deployment", "Team") must be readable inside or below the node. This is the primary identification mechanism. | Low | None -- `title` field exists |
| Entity count badge on node | Port.io shows how many entities exist for each blueprint (e.g., "42 services"). This turns the graph from a static schema diagram into a live catalog overview. Users immediately see which blueprints are populated vs empty. | Medium | **NEW ENDPOINT NEEDED:** `GET /api/v1/blueprints/{id}/entity-count` or batch endpoint returning counts for all blueprints. Port.io has this exact API. |
| Color-coded nodes | Each blueprint type needs a distinct, consistent color. Port.io assigns colors to blueprints. Without color coding, a graph with 10+ blueprints is visually indistinguishable noise. | Low | None -- assign colors from a palette based on blueprint identifier hash or index. Color could optionally become a blueprint-level field later. |

### Edge Rendering

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Labeled relation edges | Port.io labels every edge with the relation name (e.g., "uses", "owned-by", "deployed-to"). Without labels, users cannot understand what the connections mean. This is the #1 gap vs the existing entity graph. | Medium | None -- relation keys and `title` fields exist in blueprint `relations` dict |
| Direction arrows | Relations are directional (Service -> Team, not Team -> Service). Arrows show data flow / ownership direction. Every ER diagram and Port.io use arrows. | Low | None -- source/target implicit in relation definition |
| Single vs many cardinality indicator | Port.io visually distinguishes "has one" vs "has many" relations (like ER diagram crow's foot notation or 1/N labels). The `many` boolean exists in the relation definition. | Medium | None -- `many` field exists in relation definition |
| Distinct edge paths for multiple relations | Two blueprints can have multiple relations between them (e.g., Service->Team via "owner" and "oncall"). Each must be a separate, distinguishable edge. Port.io handles this. | Medium | None -- each key in `relations` dict is a separate relation |

### Interactions

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Click-to-select node | Clicking a blueprint node should visually select it and trigger a detail view. This is the universal interaction pattern for graph UIs. Port.io, Backstage graph, and React Flow all support this natively. | Low | None |
| Side panel with blueprint details | Port.io shows blueprint details (properties list, relations, entity count, description) in a slide-out panel when a node is selected. Without this, users must navigate away from the graph to learn about a blueprint. | Medium | None -- blueprint detail data already available from existing API |
| Zoom, pan, drag | Standard canvas interactions. Users need to navigate large data models (17+ blueprints already in this project). React Flow provides these out of the box. | Low | None -- React Flow built-in |
| Drag to reposition nodes | Users should be able to manually adjust node positions for clarity. Port.io and React Flow both support this. Positions should persist during the session. | Low | None -- React Flow built-in |

### Layout

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Stable deterministic layout | The existing entity graph uses force-directed physics which causes jitter on every load. A data model graph must be stable -- same positions on every render. Port.io's builder page uses a fixed/deterministic layout. Dagre or ELK algorithms produce stable tree/DAG layouts. | Medium | None -- layout is frontend-only. Use dagre or elkjs. |
| No force simulation | Force-directed layout is wrong for a schema/data-model graph. It treats all relationships equally and produces organic blobs. Data models have hierarchical structure (Service at center, infrastructure below, teams above). Dagre/ELK respect direction. | Low | None -- choosing the right layout algorithm |

### Theme Support

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Dark/light theme | The existing app uses `next-themes` with dark/light support. The graph must match. The existing entity graph already adapts edge colors to theme. React Flow supports CSS variable-based theming. | Low | None -- use existing `next-themes` / `resolvedTheme` |
| Consistent color palette across themes | Node colors must be readable in both light and dark modes. A single hex color per blueprint will look wrong in one mode. Need light-mode and dark-mode variants. | Low | None |

### Standalone Page

| Feature | Why Expected | Complexity | Backend Dependency |
|---------|--------------|------------|-------------------|
| Dedicated `/data-model` page | Port.io has `/settings/data-model` as a standalone page. The data model graph is an overview of the entire catalog structure, not tied to a single entity. It must be a top-level navigation destination. PROJECT.md lists "Full graph explorer page (standalone)" as an active requirement. | Medium | None -- new Next.js page route |

## Differentiators

Features that go beyond Port.io's baseline, providing extra value. Not expected for parity, but worth considering.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Click-through to entity list | Clicking a blueprint node could navigate to the filtered catalog view for that blueprint type (e.g., click "Service" node -> catalog filtered to services). Port.io does this. Bridges schema view and instance view. | Low | Existing catalog browser already supports blueprint filtering via URL params |
| Minimap | React Flow provides a built-in `<MiniMap>` component for large graphs. Shows a zoomed-out overview with current viewport indicator. Useful when 17+ blueprints overflow the viewport. | Low | React Flow built-in component, trivial to add |
| Relation type filtering | Toggle visibility of specific relation types (e.g., hide "reverse" relations, show only "ownership" relations). Reduces visual clutter in dense graphs. | Medium | Frontend-only filtering on existing relation data |
| Fit-to-view button | One-click to auto-zoom to fit all nodes in viewport. React Flow has `fitView()` API. | Low | React Flow built-in |
| Export graph as image | Download the data model graph as PNG/SVG for documentation or presentations. | Medium | React Flow does not have built-in export; requires html-to-image or similar |
| Persist node positions | Save manually-adjusted node positions to localStorage or backend so the layout survives page refresh. Port.io persists positions. | Medium | localStorage is simplest; backend persistence is more robust but needs a new API |
| Animated edge on hover | Highlight the edge path with animation when hovering, making it easier to trace connections in dense graphs. | Low | React Flow supports animated edges |
| Legend/key | Show a color legend mapping colors to blueprint types. Useful when there are many blueprint types. | Low | Frontend-only, auto-generated from palette |

## Anti-Features

Features to explicitly NOT build for this milestone.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Visual blueprint editor (create/edit blueprints by dragging on the graph) | Massive scope increase. Port.io's builder allows creating blueprints from the graph page but this requires form integration, validation UI, error handling. The milestone is about visualization, not editing. | Read-only graph. Use existing API/UI for blueprint CRUD. Add editing in a future milestone. |
| Entity-instance nodes on the same graph | Mixing blueprint-level and entity-level nodes creates a confusing hybrid. Port.io keeps these separate (builder page vs entity dependency graph). The existing entity graph already handles instance-level visualization. | Keep blueprint graph and entity graph as separate views. |
| Graph-based relation creation (drag edge between nodes to create relation) | Requires complex state management, validation, API calls, undo/redo. Out of scope for a visualization milestone. | Relations are created via API. The graph is read-only. |
| 3D graph rendering | react-force-graph supports 3D but it adds complexity without clear value for a schema diagram. 3D is useful for large entity graphs (thousands of nodes), not for 10-20 blueprint nodes. | 2D only. React Flow is 2D-native and provides the right abstractions. |
| Real-time collaborative editing | Multiple users editing blueprint positions simultaneously. Requires WebSocket infrastructure, conflict resolution. | Single-user view. Positions are per-session or per-user (localStorage). |
| Custom layout algorithm | Writing a custom layout engine for optimal blueprint positioning. Dagre/ELK are proven and sufficient. | Use dagre (simple, fast, good enough) or elkjs (more advanced if needed). |
| Replace existing entity graph | The v1.0 entity-level force graph (react-force-graph-2d) should remain untouched. It serves a different purpose (instance-level traversal). Do not refactor or replace it. | Coexist: entity graph tab stays as-is, new blueprint graph is a separate page. |

## Feature Dependencies

```
List Blueprints API (exists) -----> Blueprint Graph Page
                                        |
Per-Blueprint Entity Count (NEW) -------> Entity Count Badge on Nodes
                                        |
Blueprint Relations (exists) ---------> Edge Rendering (labels, arrows, cardinality)
                                        |
React Flow (NEW dep) -----------------> Custom Node Components
                                   |--> Dagre/ELK Layout
                                   |--> Zoom/Pan/Drag
                                   |--> Edge Labels + Markers
                                        |
next-themes (exists) -----------------> Dark/Light Theme
                                        |
Click-to-select ----------------------> Side Panel Detail View
                                        |
Side Panel --------------------------> Click-through to Catalog (optional)
```

**Critical new dependencies:**
1. `@xyflow/react` (React Flow v12) -- replaces react-force-graph-2d for the blueprint graph only
2. `@dagrejs/dagre` -- stable hierarchical layout algorithm
3. Backend: per-blueprint entity count endpoint (or batch all-counts endpoint)

## MVP Recommendation

**Phase 1 -- Core Graph (must-have):**
1. Standalone `/data-model` page with React Flow canvas
2. Rounded rectangle custom nodes with icon + title + entity count
3. Color-coded nodes from a consistent palette
4. Labeled directed edges with single/many indicators
5. Dagre layout (stable, no jitter)
6. Dark/light theme support
7. Backend: entity count per blueprint endpoint

**Phase 2 -- Interactions (must-have):**
1. Click-to-select with side panel (blueprint details, properties, relations)
2. Zoom/pan/drag with fit-to-view button
3. Click-through from side panel to filtered catalog view

**Defer to later:**
- Visual blueprint editor (creation/editing from graph)
- Position persistence (localStorage or backend)
- Export as image
- Relation type filtering
- Minimap (add if 20+ blueprints make navigation hard)

## Sources

- [Port.io Data Model Configuration](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/)
- [Port.io Blueprint Setup](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/setup-blueprint/)
- [Port.io Relate Blueprints](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/relate-blueprints/)
- [Port.io Blueprint Entity Count API](https://docs.port.io/api-reference/get-a-blueprints-entity-count/)
- [Port.io Blueprints Guide](https://www.port.io/guide/blueprints)
- [Port.io Data Model Blog](https://www.port.io/blog/what-you-need-to-know-about-the-data-model-in-an-internal-developer-portal)
- [React Flow Custom Nodes](https://reactflow.dev/learn/customization/custom-nodes)
- [React Flow Dagre Layout Example](https://reactflow.dev/examples/layout/dagre)
- [React Flow Theming](https://reactflow.dev/learn/customization/theming)
- [React Flow Edge Markers](https://reactflow.dev/examples/edges/markers)
- [Backstage Catalog Graph Plugin](https://roadie.io/backstage/plugins/catalog-graph/)
- [Graph Visualization UX Best Practices](https://cambridge-intelligence.com/graph-visualization-ux-how-to-avoid-wrecking-your-graph-visualization/)
- [InfraCloud Port.io Overview (Builder UI description)](https://www.infracloud.io/blogs/unlocking-basics-of-port/)
