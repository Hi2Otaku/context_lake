# Architecture Research: Blueprint-Level Data Model Graph

**Domain:** Graph UI integration into existing Next.js + FastAPI Internal Developer Portal
**Researched:** 2026-03-31
**Confidence:** HIGH (all integration points verified against existing codebase)

## System Overview

```
                          EXISTING                                    NEW
┌─────────────────────────────────────────────────────────────────────────────────┐
│                              Next.js App Router                                 │
│                                                                                 │
│  ┌──────────────────────┐   ┌───────────────────────────────────────────────┐   │
│  │  /catalog (existing) │   │  /data-model (NEW page)                       │   │
│  │  ┌────────────────┐  │   │  ┌──────────────────┐  ┌──────────────────┐  │   │
│  │  │ Entity Table   │  │   │  │ Graph Canvas     │  │ Side Panel       │  │   │
│  │  │ Entity Cards   │  │   │  │ (react-force-    │  │ (blueprint detail │  │   │
│  │  └────────────────┘  │   │  │  graph-2d)       │  │  + relations)    │  │   │
│  │  ┌────────────────┐  │   │  └──────────────────┘  └──────────────────┘  │   │
│  │  │ Entity Detail  │  │   │  ┌──────────────────┐                        │   │
│  │  │  > Graph Tab   │  │   │  │ Controls Bar     │                        │   │
│  │  │   (entity-lvl) │  │   │  │ (zoom, reset,    │                        │   │
│  │  └────────────────┘  │   │  │  layout toggle)  │                        │   │
│  └──────────────────────┘   └───────────────────────────────────────────────┘   │
│                                                                                 │
│  ┌─────────────────────────────────────────────────────────────────────────┐    │
│  │  Shared: hooks/ (useBlueprints, NEW useDataModelGraph)                  │    │
│  │  Shared: lib/api/ (blueprints.ts, graph.ts, NEW data-model.ts)          │    │
│  │  Shared: lib/types/ (blueprint.ts, NEW data-model.ts)                   │    │
│  └─────────────────────────────────────────────────────────────────────────┘    │
├─────────────────────────────────────────────────────────────────────────────────┤
│                        Next.js Rewrite Proxy (/api/v1/* -> :8000)               │
├─────────────────────────────────────────────────────────────────────────────────┤
│                              FastAPI Backend                                    │
│  ┌──────────────────────┐   ┌───────────────────────────────────────────────┐   │
│  │  EXISTING routers    │   │  NEW endpoint                                 │   │
│  │  /api/v1/blueprints  │   │  GET /api/v1/blueprints/graph                 │   │
│  │  /api/v1/graph/*     │   │  (aggregates blueprint + relation + counts)   │   │
│  │  /api/v1/entities    │   │                                               │   │
│  └──────────────────────┘   └───────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────────────────────┤
│  ┌───────────┐  ┌───────────┐                                                  │
│  │ PostgreSQL │  │  Neo4j    │  (data sources -- no schema changes needed)      │
│  └───────────┘  └───────────┘                                                  │
└─────────────────────────────────────────────────────────────────────────────────┘
```

## Component Responsibilities

### New Components (to build)

| Component | Responsibility | Location |
|-----------|----------------|----------|
| `DataModelPage` | Page shell: fetches data, manages selected-node state, orchestrates layout | `frontend/src/app/data-model/page.tsx` |
| `DataModelGraph` | Canvas rendering: blueprint nodes as rounded rects, relation edges with labels | `frontend/src/components/data-model/data-model-graph.tsx` |
| `DataModelSidePanel` | Shows selected blueprint detail: properties, relations, entity count | `frontend/src/components/data-model/side-panel.tsx` |
| `DataModelControls` | Zoom in/out, reset view, layout toggle (force vs hierarchical) | `frontend/src/components/data-model/controls.tsx` |
| `useDataModelGraph` hook | react-query wrapper for the new endpoint | `frontend/src/lib/hooks/use-data-model.ts` |
| API client function | `fetchDataModelGraph()` | `frontend/src/lib/api/data-model.ts` |
| TypeScript types | `DataModelNode`, `DataModelEdge`, `DataModelGraphResponse` | `frontend/src/lib/types/data-model.ts` |
| Backend endpoint | Aggregates blueprints + relations + entity counts into graph-ready shape | `backend/src/context_lake/blueprints/router.py` (new route) |

### Modified Components (existing, need changes)

| Component | Change | Why |
|-----------|--------|-----|
| `app-sidebar.tsx` | Add "Data Model" nav item with `GitBranch` or `Network` icon | Navigation entry point |
| `BlueprintResponse` schema (backend) | No change needed -- relations already include target, many, title | Existing response already has what we need |

### Unchanged Components

| Component | Why Unchanged |
|-----------|---------------|
| `graph-tab.tsx` (entity-level) | Completely separate concern: entity traversal vs blueprint schema |
| `lib/api/graph.ts` | Entity-level graph API -- different endpoint, different data shape |
| `lib/types/graph.ts` | Entity traversal types -- no overlap with blueprint graph types |
| All `lib/api/entities.ts`, `search.ts` | Unrelated data paths |

## Recommended File Structure (New Files Only)

```
frontend/src/
├── app/
│   └── data-model/
│       └── page.tsx                    # Page component (NEW)
├── components/
│   └── data-model/
│       ├── data-model-graph.tsx        # Canvas graph with custom node rendering (NEW)
│       ├── side-panel.tsx              # Selected blueprint detail panel (NEW)
│       ├── controls.tsx                # Zoom/reset/layout controls (NEW)
│       └── node-renderer.ts           # Canvas drawing functions for nodes (NEW)
├── lib/
│   ├── api/
│   │   └── data-model.ts              # API client for /blueprints/graph (NEW)
│   ├── hooks/
│   │   └── use-data-model.ts          # react-query hook (NEW)
│   └── types/
│       └── data-model.ts              # TypeScript interfaces (NEW)

backend/src/context_lake/blueprints/
└── router.py                           # Add GET /api/v1/blueprints/graph (MODIFIED)
```

### Structure Rationale

- **`app/data-model/`**: Top-level route (`/data-model`) -- not nested under `/settings/` because this is a primary navigation feature, not a configuration page. Port.io puts it at `/settings/data-model` but their settings section is first-class navigation. For Context Lake, a top-level route is simpler and matches the existing flat routing (`/catalog`, `/search`).
- **`components/data-model/`**: Follows existing pattern (`components/catalog/`, `components/entity/`, `components/search/`). Keeps data-model graph components isolated from entity-level graph.
- **`lib/api/data-model.ts`**: Separate from `blueprints.ts` and `graph.ts` because the data shape is distinct -- an aggregated graph projection, not raw CRUD or entity traversal.
- **`node-renderer.ts`**: Extracted from the graph component because Canvas drawing logic for rounded rectangles with icons, text, and counts is complex enough to warrant its own file. The existing `graph-tab.tsx` embeds its simple circle renderer inline, but the data model nodes are significantly more complex.

## Architectural Patterns

### Pattern 1: Dedicated Aggregation Endpoint

**What:** A single backend endpoint (`GET /api/v1/blueprints/graph`) that returns all blueprints with their relations and entity counts pre-aggregated, shaped for graph rendering.

**Why not compose on the frontend:** The existing `listBlueprints()` returns paginated results and does not include entity counts. Building the graph would require: (1) depaginating all blueprints, (2) N+1 queries for entity counts, (3) client-side relation deduplication. A server-side aggregation is a single SQL query with a LEFT JOIN + GROUP BY.

**Backend response shape:**

```python
# In blueprints/router.py -- new endpoint
class DataModelNode(BaseModel):
    identifier: str
    title: str
    icon: str | None
    description: str | None
    entity_count: int
    color: str | None = None  # Optional -- frontend can assign from palette

class DataModelEdge(BaseModel):
    source: str          # source blueprint identifier
    target: str          # target blueprint identifier
    relation_id: str     # relation key name
    title: str           # human-readable relation name
    many: bool           # single vs many cardinality
    required: bool

class DataModelGraphResponse(BaseModel):
    nodes: list[DataModelNode]
    edges: list[DataModelEdge]
```

**Backend implementation approach:**

```python
@router.get("/graph", response_model=DataModelGraphResponse)
async def get_blueprint_graph(
    service: BlueprintService = Depends(get_blueprint_service),
):
    """Return all blueprints and their relations as a graph structure."""
    # Fetch all blueprints (no pagination -- blueprint count is small, ~20-50 max)
    blueprints, _ = await service.list(cursor=None, limit=1000)

    # Batch-fetch entity counts (single query with GROUP BY)
    counts = await service.repo.session.execute(
        select(EntityModel.blueprint_id, func.count())
        .group_by(EntityModel.blueprint_id)
    )
    count_map = dict(counts.all())

    nodes = []
    edges = []
    for bp in blueprints:
        nodes.append(DataModelNode(
            identifier=bp.identifier,
            title=bp.title,
            icon=bp.icon,
            description=bp.description,
            entity_count=count_map.get(bp.identifier, 0),
        ))
        # Extract forward relations (skip reverse/auto-generated)
        for rel_key, rel_def in bp.relations.items():
            if isinstance(rel_def, dict) and rel_def.get("_reverse_of"):
                continue  # Skip auto-generated reverse relations
            target = rel_def.get("target") if isinstance(rel_def, dict) else rel_def.target
            edges.append(DataModelEdge(
                source=bp.identifier,
                target=target,
                relation_id=rel_key,
                title=rel_def.get("title", rel_key) if isinstance(rel_def, dict) else rel_def.title,
                many=rel_def.get("many", False) if isinstance(rel_def, dict) else rel_def.many,
                required=rel_def.get("required", False) if isinstance(rel_def, dict) else rel_def.required,
            ))

    return DataModelGraphResponse(nodes=nodes, edges=edges)
```

**Key decision: Filter out reverse relations.** The existing relation system auto-generates reverse relations (marked with `_reverse_of` and `_source_blueprint` fields). If included, every edge would appear twice. The graph should only show forward relations with directional arrows.

### Pattern 2: Page-Level State with Lifted Selection

**What:** The `DataModelPage` component owns `selectedBlueprintId` state and passes it down to both the graph (for highlighting) and the side panel (for detail display).

**Why:** This is the simplest pattern that avoids prop-drilling issues (only 1 level deep) and doesn't require a context or state management library. The existing codebase uses no global state beyond react-query cache -- keep it consistent.

```
DataModelPage (owns selectedBlueprintId state)
├── DataModelControls (receives callbacks for zoom/reset)
├── DataModelGraph (receives selectedId, calls onSelectNode)
└── DataModelSidePanel (receives selectedId, fetches detail via react-query)
```

**Example:**

```typescript
// data-model/page.tsx
"use client";

import { useState, useCallback } from "react";
import { useDataModelGraph } from "@/lib/hooks/use-data-model";
import { DataModelGraph } from "@/components/data-model/data-model-graph";
import { DataModelSidePanel } from "@/components/data-model/side-panel";
import { DataModelControls } from "@/components/data-model/controls";

export default function DataModelPage() {
  const { data, isLoading } = useDataModelGraph();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  const handleSelectNode = useCallback((id: string | null) => {
    setSelectedId(id);
  }, []);

  const selectedNode = data?.nodes.find(n => n.identifier === selectedId);

  return (
    <div className="flex h-[calc(100vh-theme(spacing.12)-theme(spacing.12))] gap-0">
      {/* Main graph area */}
      <div className="relative flex-1">
        <DataModelControls {/* zoom/reset refs */} />
        <DataModelGraph
          data={data}
          selectedId={selectedId}
          onSelectNode={handleSelectNode}
          isLoading={isLoading}
        />
      </div>

      {/* Collapsible side panel */}
      {selectedNode && (
        <DataModelSidePanel
          node={selectedNode}
          edges={data?.edges.filter(
            e => e.source === selectedId || e.target === selectedId
          ) ?? []}
          onClose={() => setSelectedId(null)}
        />
      )}
    </div>
  );
}
```

### Pattern 3: Canvas Custom Node Rendering (Existing Pattern, Extended)

**What:** Use react-force-graph-2d's `nodeCanvasObject` callback for custom node rendering, extending the existing pattern from `graph-tab.tsx` (which draws circles + labels) to draw rounded rectangles with icon, title, and entity count.

**Why react-force-graph-2d:** Already in the dependency tree (`graph-tab.tsx` uses it), already dynamically imported with SSR disabled, team already has a working pattern. No new dependency needed.

**Key difference from entity graph:** The entity-level `GraphTab` renders simple colored circles with text labels. The data model graph needs:
- Rounded rectangle nodes (~160x70px) with colored left border
- Icon area (emoji or first-letter badge) on the left
- Blueprint title (bold) on the top right
- Entity count (muted) below the title
- Selected state (highlight border, subtle glow)

**Canvas rendering extracted to `node-renderer.ts`:**

```typescript
// components/data-model/node-renderer.ts
export interface RenderableNode {
  x?: number;
  y?: number;
  identifier: string;
  title: string;
  icon: string | null;
  entity_count: number;
  color: string;
}

export function drawBlueprintNode(
  ctx: CanvasRenderingContext2D,
  node: RenderableNode,
  isSelected: boolean,
  theme: "dark" | "light",
) {
  const w = 160, h = 64, r = 8;
  const x = (node.x ?? 0) - w / 2;
  const y = (node.y ?? 0) - h / 2;

  // Shadow for selected
  if (isSelected) {
    ctx.shadowColor = node.color;
    ctx.shadowBlur = 12;
  }

  // Rounded rect background
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  ctx.fillStyle = theme === "dark" ? "#1f2937" : "#ffffff";
  ctx.strokeStyle = isSelected ? node.color : (theme === "dark" ? "#374151" : "#e5e7eb");
  ctx.lineWidth = isSelected ? 2 : 1;
  ctx.fill();
  ctx.stroke();
  ctx.shadowBlur = 0;

  // Color accent bar on left
  ctx.beginPath();
  ctx.roundRect(x, y, 6, h, [r, 0, 0, r]);
  ctx.fillStyle = node.color;
  ctx.fill();

  // Icon or letter badge
  const icon = node.icon ?? node.title.charAt(0).toUpperCase();
  ctx.font = "16px Inter, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = theme === "dark" ? "#e5e7eb" : "#374151";
  ctx.fillText(icon, x + 24, y + h / 2);

  // Title
  const label = node.title.length > 14 ? node.title.slice(0, 14) + "..." : node.title;
  ctx.font = "bold 12px Inter, sans-serif";
  ctx.textAlign = "left";
  ctx.fillStyle = theme === "dark" ? "#f3f4f6" : "#111827";
  ctx.fillText(label, x + 42, y + 24);

  // Entity count
  ctx.font = "11px Inter, sans-serif";
  ctx.fillStyle = theme === "dark" ? "#9ca3af" : "#6b7280";
  ctx.fillText(`${node.entity_count} entities`, x + 42, y + 42);
}
```

### Pattern 4: Edge Rendering with Relation Labels

**What:** Use react-force-graph-2d's `linkCanvasObject` to draw edges with:
- Directional arrows (source -> target)
- Relation title label at midpoint
- Cardinality indicator (optional: `1` or `*` at each end)

**Trade-off:** `linkCanvasObject` replaces the default edge rendering entirely. The existing `graph-tab.tsx` uses default links with just `linkColor`. For the data model graph, labeled edges are essential -- you need to see "deploys_to", "owned_by" on the lines.

## Data Flow

### Blueprint Graph Data Flow

```
DataModelPage mounts
    |
    v
useDataModelGraph() fires react-query
    |
    v
fetchDataModelGraph() -> GET /api/v1/blueprints/graph
    |
    v
Next.js rewrite proxy -> http://localhost:8000/api/v1/blueprints/graph
    |
    v
Backend: SELECT all blueprints + LEFT JOIN entity counts + filter forward relations
    |
    v
Response: { nodes: [...], edges: [...] }
    |
    v
react-query caches (staleTime: 30s from global config)
    |
    v
DataModelGraph receives data, renders via react-force-graph-2d
    |
    v
User clicks node -> onSelectNode(identifier) -> DataModelPage sets selectedId
    |
    v
DataModelSidePanel renders with blueprint detail (from cached graph data, no extra fetch)
```

### Key Data Flow Decisions

1. **No extra fetch for side panel detail.** The graph response already contains title, icon, description, entity_count, and the edges contain relation metadata. No need for a separate `getBlueprint()` call when clicking a node. If full schema/property detail is needed later, the existing `useQuery(["blueprint", id])` hook in `use-blueprints.ts` can be used -- but for MVP, the graph response data is sufficient.

2. **No real-time updates needed.** Blueprint definitions change infrequently (admin operation). The default 30-second staleTime from the global QueryClient config is appropriate. No SSE or WebSocket needed.

3. **Graph layout computed client-side.** react-force-graph-2d handles d3-force layout. The backend sends raw nodes/edges without position data. Use `d3AlphaDecay: 0.05` and `d3VelocityDecay: 0.4` (slightly more damped than entity graph) for quicker stabilization since blueprint graphs are small (~5-50 nodes).

## Integration Points

### Backend Integration

| Integration | Type | Detail |
|-------------|------|--------|
| New route in `blueprints/router.py` | Addition | `GET /api/v1/blueprints/graph` -- single new endpoint |
| Entity count query | Uses existing `EntityModel` | `GROUP BY blueprint_id` count -- no new repository method needed, inline query |
| Blueprint listing | Uses existing `BlueprintRepository.list()` | Fetches all blueprints (limit=1000 -- safe, blueprint count is always small) |
| Relation filtering | Logic only | Skip relations where `_reverse_of` key exists (auto-generated reverses) |

### Frontend Integration

| Integration | Type | Detail |
|-------------|------|--------|
| Sidebar nav | Modification | Add "Data Model" item to `navItems` array in `app-sidebar.tsx` |
| Next.js proxy | No change | Existing `/api/v1/:path*` rewrite catches the new endpoint automatically |
| react-force-graph-2d | No change | Already installed, already SSR-disabled via `dynamic()` import |
| Theme support | Uses existing | `useTheme()` from `next-themes` already available in Providers tree |
| react-query | Uses existing | Global `QueryClient` already configured in `providers.tsx` |

### What Does NOT Need to Change

| Component | Why |
|-----------|-----|
| Next.js config (`next.config.ts`) | Wildcard rewrite already covers new endpoint |
| `providers.tsx` | QueryClient + ThemeProvider already set up |
| Database schema / Alembic | No new tables -- entity counts from existing EntityModel |
| Neo4j | Not involved -- blueprint graph is derived from PostgreSQL data only |
| Entity-level `graph-tab.tsx` | Completely independent feature |

## Page Layout Architecture

### Full-Page Graph Layout

The data model page needs to break out of the existing `max-w-[1280px] mx-auto p-6` content constraint defined in `layout.tsx` to allow the graph to fill the viewport.

**Approach:** Use negative margins or a dedicated layout segment.

**Option A (simpler):** Override padding in the page component:
```tsx
// data-model/page.tsx -- render a full-bleed container
<div className="-m-6 h-[calc(100vh-3rem)] flex">
  {/* -m-6 counteracts the p-6 from layout.tsx */}
  {/* 3rem = 48px top bar height */}
</div>
```

**Option B (cleaner, if more pages need full-bleed):** Add a route group with a different layout. But since only this page needs full-bleed, Option A is pragmatic.

### Side Panel Behavior

- Default: hidden (no blueprint selected)
- On node click: slides in from right, 320px wide
- Shows: blueprint title, icon, description, entity count, list of relations (grouped by incoming/outgoing)
- Close button or click-away dismisses
- Use existing shadcn/ui `Sheet` component (already installed) for the slide-over, OR a simple conditional `div` with transition

**Recommendation:** Simple conditional div with CSS transition rather than Sheet. Sheet uses a portal + overlay which would intercept clicks on the graph canvas. A side panel that is part of the flex layout is more natural for a graph explorer.

## Color System for Blueprint Nodes

**Approach:** Deterministic color assignment from a fixed palette, based on blueprint identifier hash. This ensures colors are stable across page loads without requiring stored color data.

```typescript
const BLUEPRINT_PALETTE = [
  "#3b82f6", // blue
  "#10b981", // emerald
  "#f59e0b", // amber
  "#ef4444", // red
  "#8b5cf6", // violet
  "#06b6d4", // cyan
  "#f97316", // orange
  "#ec4899", // pink
  "#14b8a6", // teal
  "#6366f1", // indigo
];

function getBlueprintColor(identifier: string): string {
  let hash = 0;
  for (let i = 0; i < identifier.length; i++) {
    hash = ((hash << 5) - hash + identifier.charCodeAt(i)) | 0;
  }
  return BLUEPRINT_PALETTE[Math.abs(hash) % BLUEPRINT_PALETTE.length];
}
```

Alternatively, the backend can return a `color` field on the `DataModelNode` if users want to customize blueprint colors later. For MVP, client-side deterministic assignment is sufficient.

## Anti-Patterns

### Anti-Pattern 1: Reusing Entity Graph Components

**What people do:** Try to make `graph-tab.tsx` generic enough to handle both entity-level and blueprint-level rendering.
**Why it's wrong:** The two graphs differ in every dimension: data source (traversal API vs blueprint aggregation), node shape (circles vs rounded rects), edge semantics (entity connections vs schema relations), interaction model (navigate to entity vs show side panel), and layout needs (ego-centric vs global). Forcing them into one component creates a mess of conditionals.
**Do this instead:** Separate component trees. They share only the `react-force-graph-2d` library, not any application-level code.

### Anti-Pattern 2: Fetching Entity Counts Per-Blueprint on Frontend

**What people do:** Call `listBlueprints()` then loop through results calling a count endpoint for each.
**Why it's wrong:** N+1 query problem. With 17 blueprint types, that is 18 HTTP requests on page load.
**Do this instead:** Single aggregation endpoint that joins counts server-side.

### Anti-Pattern 3: Using Neo4j for Blueprint Graph Data

**What people do:** Query Neo4j for the blueprint-level graph since "it's a graph database."
**Why it's wrong:** The blueprint-level graph is a schema-level view (metadata about types and their relationships), not an instance-level traversal. All the data lives in the `blueprints` PostgreSQL table -- the relations dict on each blueprint defines the edges. Neo4j stores entity instances and their connections. Querying Neo4j for this would require aggregating across all nodes to discover blueprint types, which is backwards.
**Do this instead:** Query PostgreSQL directly. The blueprint table already has everything needed.

### Anti-Pattern 4: Force Layout Without Stabilization Controls

**What people do:** Let the force simulation run indefinitely, causing nodes to jitter when the user is trying to read labels.
**Why it's wrong:** Jittery graphs are unusable for reading relation labels and entity counts.
**Do this instead:** Use high `d3VelocityDecay` (0.4-0.5) and `cooldownTicks` (150-200) so the layout stabilizes quickly. Consider `d3AlphaMin: 0.01` to stop the simulation once settled. Allow manual node drag that re-pins the node position.

## Build Order (Dependency-Aware)

This ordering ensures each step is independently testable:

| Phase | What | Depends On | Delivers |
|-------|------|------------|----------|
| 1 | Backend: `GET /api/v1/blueprints/graph` endpoint | Nothing (uses existing models/repos) | Testable via curl/httpie, data contract established |
| 2 | Frontend: Types + API client + react-query hook | Phase 1 (needs data contract) | `useDataModelGraph()` returning typed data |
| 3 | Frontend: `DataModelPage` shell + sidebar nav link | Phase 2 (needs hook) | Navigable page at `/data-model`, renders loading/data states |
| 4 | Frontend: `DataModelGraph` with custom node rendering | Phase 3 (needs page shell) | Visible graph with blueprint nodes, clickable |
| 5 | Frontend: Edge rendering with labels + arrows | Phase 4 (needs graph working) | Complete visual: nodes + labeled edges |
| 6 | Frontend: Side panel + selection state | Phase 4 (needs node click) | Click node -> see detail panel |
| 7 | Frontend: Controls (zoom, reset, layout params) | Phase 4 (needs graph ref) | Polish: zoom buttons, fit-to-screen |
| 8 | Frontend: Dark/light theme, color palette, polish | All above | Production-ready visual quality |

**Rationale:** Backend first because it establishes the data contract. Types/hook second because all UI components depend on them. Graph rendering before side panel because the panel is meaningless without node selection. Controls and theme polish are last because they are additive, not structural.

## Sources

- Codebase inspection: All file paths and patterns verified against `frontend/src/` and `backend/src/context_lake/` as of 2026-03-31
- react-force-graph-2d: Already used in `frontend/src/components/entity/graph-tab.tsx` -- `nodeCanvasObject`, `linkColor`, `d3AlphaDecay` patterns confirmed working
- Port.io data model graph: Visual reference for node design (rounded rect, icon, count, color bar)
- Next.js App Router: File-based routing at `app/data-model/page.tsx` -- confirmed compatible with existing `app/layout.tsx` shell
- shadcn/ui sidebar: `navItems` array pattern in `app-sidebar.tsx` -- single-line addition for new nav entry

---
*Architecture research for: Blueprint-level data model graph integration*
*Researched: 2026-03-31*
