# Phase 13: Core Graph Rendering - Research

**Researched:** 2026-03-31
**Domain:** React Flow custom nodes/edges, dagre layout, CSS theming
**Confidence:** HIGH

## Summary

This phase replaces the placeholder in the `/data-model` page with a fully rendered React Flow graph. The core work involves: (1) a custom node component rendering blueprint cards with icon, title, and entity count, (2) smoothstep edges with relation labels and cardinality indicators, (3) dagre-based deterministic layout, and (4) CSS variable-based theming for dark/light mode.

All required libraries are already installed (`@xyflow/react` v12, `@dagrejs/dagre` v3, `@types/dagre`, `lucide-react`). The existing page shell, data types, and API hook from Phase 12 provide a clean integration surface. The primary challenge is getting the React Flow container to fill the viewport despite the root layout's `max-w-[1280px] mx-auto p-6` constraint.

**Primary recommendation:** Build a `BlueprintNode` custom node component, a dagre layout utility function, and wire them into the existing page.tsx with React Flow's `<ReactFlow>`, `<Controls>`, and `<Background>` components.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Rounded rectangle nodes ~180x80px with icon (left), title (top-right), entity count badge pill (bottom-right)
- HSL rotation palette with deterministic hash of blueprint identifier -- 12 distinct hues at 65% saturation, 50%/70% lightness for light/dark themes
- Render blueprint `icon` field as emoji or Lucide icon name with fallback to first letter of title in a colored circle
- Small rounded pill badge (e.g., `12 entities`) bottom-right corner, muted background
- Smoothstep edge type (right-angle with rounded corners) for clean hierarchical appearance
- Text label on edge showing relation name + cardinality suffix: -> 1 or -> * for single/many
- Edge labels centered on path with semi-transparent background pill for readability
- All edges use `text-muted-foreground` CSS variable -- neutral, doesn't compete with node colors
- Dagre layout with `rankdir: 'TB'` (top-to-bottom hierarchical) -- deterministic, stable positions
- Graph container fills remaining viewport height (`calc(100vh - header)`) with no scroll
- React Flow `<Controls>` component (zoom in/out/fit-view) positioned bottom-left
- React Flow `<Background variant="dots">` using CSS border color for subtle grid reference

### Claude's Discretion
- Internal component structure and file organization within the data-model feature
- React Flow node/edge type registration patterns
- Dagre layout parameter tuning (node spacing, rank separation)
- CSS variable mapping for dark/light theme compatibility

### Deferred Ideas (OUT OF SCOPE)
None
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GRAPH-02 | Rounded rectangle nodes displaying blueprint icon, title, and entity count badge | Custom node component with NodeProps typing, Handle components for connections |
| GRAPH-03 | Color-coded nodes using deterministic palette based on blueprint identifier | HSL hash function with 12 hues, light/dark lightness variants via CSS variables or theme detection |
| GRAPH-04 | Labeled directed edges showing relation name with single/many cardinality indicators | Edge `label`, `labelShowBg`, `labelBgStyle`, `labelBgPadding`, `labelBgBorderRadius`, `markerEnd` properties |
| GRAPH-05 | Stable deterministic layout via dagre (no force-simulation jitter) | Dagre `getLayoutedElements` pattern with TB rankdir, compute once from API data |
| GRAPH-06 | Dark/light theme support using CSS variables | React Flow's built-in CSS variables + oklch theme tokens from globals.css |
</phase_requirements>

## Standard Stack

### Core (already installed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| @xyflow/react | ^12.10.2 | Graph rendering framework | Official React Flow v12 -- custom nodes, edges, controls, background |
| @dagrejs/dagre | ^3.0.0 | Hierarchical layout algorithm | Deterministic directed graph layout, stable positions |
| @types/dagre | ^0.7.54 | TypeScript definitions for dagre | Type safety for dagre API |
| lucide-react | ^1.7.0 | Icon library | Blueprint icon rendering (Lucide icon name lookup) |

### Supporting (already installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| next-themes | ^0.4.6 | Theme detection | Detecting dark/light mode for HSL lightness toggle |
| class-variance-authority | ^0.7.1 | Component variants | Node styling variants if needed |
| tailwind-merge | ^3.5.0 | Class merging | Composing Tailwind classes on custom nodes |

### No Additional Packages Needed

All required dependencies are already in `package.json`. No `npm install` required.

## Architecture Patterns

### Recommended File Structure
```
frontend/src/
├── app/data-model/
│   └── page.tsx                    # Updated: replaces placeholder with DataModelGraph
├── components/data-model/
│   ├── data-model-graph.tsx        # Main React Flow canvas wrapper ("use client")
│   ├── blueprint-node.tsx          # Custom node component
│   └── constants.ts               # Node dimensions, color palette config
└── lib/
    └── utils/
        └── dagre-layout.ts         # Layout computation utility (pure function)
```

### Pattern 1: Custom Node with TypeScript (React Flow v12)

**What:** Define typed custom node using `Node` generic and `NodeProps`
**When to use:** For the BlueprintNode component

```typescript
// Source: https://reactflow.dev/learn/advanced-use/typescript
import type { Node, NodeProps } from '@xyflow/react';
import { Handle, Position } from '@xyflow/react';

type BlueprintNodeData = {
  title: string;
  icon: string | null;
  entityCount: number;
  color: string; // HSL color string
};

type BlueprintNodeType = Node<BlueprintNodeData, 'blueprint'>;

function BlueprintNode({ data }: NodeProps<BlueprintNodeType>) {
  return (
    <div
      className="rounded-lg border-2 bg-card px-3 py-2"
      style={{ borderColor: data.color, width: 180, height: 80 }}
    >
      {/* Icon left, title top-right, badge bottom-right */}
      <Handle type="target" position={Position.Top} className="!bg-border" />
      <Handle type="source" position={Position.Bottom} className="!bg-border" />
    </div>
  );
}
```

**Critical:** Use `type` not `interface` for node data -- React Flow v12 requires this for generic inference.

### Pattern 2: Dagre Layout Utility (Pure Function)

**What:** Transform API data into positioned React Flow nodes and edges
**When to use:** Called once when API data arrives, produces stable layout

```typescript
// Source: https://reactflow.dev/examples/layout/dagre
import dagre from '@dagrejs/dagre';
import type { Node, Edge } from '@xyflow/react';

const NODE_WIDTH = 180;
const NODE_HEIGHT = 80;

export function getLayoutedElements(
  nodes: Node[],
  edges: Edge[],
  direction = 'TB'
): { nodes: Node[]; edges: Edge[] } {
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  dagreGraph.setGraph({ rankdir: direction, nodesep: 60, ranksep: 80 });

  nodes.forEach((node) => {
    dagreGraph.setNode(node.id, { width: NODE_WIDTH, height: NODE_HEIGHT });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map((node) => {
    const pos = dagreGraph.node(node.id);
    return {
      ...node,
      targetPosition: 'top' as const,
      sourcePosition: 'bottom' as const,
      position: {
        x: pos.x - NODE_WIDTH / 2,
        y: pos.y - NODE_HEIGHT / 2,
      },
    };
  });

  return { nodes: layoutedNodes, edges };
}
```

**Key:** Create a new `dagre.graphlib.Graph()` per call (not a shared instance) to avoid stale state.

### Pattern 3: Edge Configuration with Labels

**What:** Map API edge data to React Flow edge objects with styled labels
**When to use:** When transforming `DataModelEdge[]` to React Flow edges

```typescript
import { MarkerType } from '@xyflow/react';

function toReactFlowEdge(edge: DataModelEdge): Edge {
  return {
    id: edge.relation_id,
    source: edge.source,
    target: edge.target,
    type: 'smoothstep',
    label: `${edge.title} ${edge.many ? '→ *' : '→ 1'}`,
    labelShowBg: true,
    labelBgPadding: [8, 4] as [number, number],
    labelBgBorderRadius: 4,
    labelBgStyle: { fill: 'var(--card)', opacity: 0.9 },
    labelStyle: { fill: 'var(--muted-foreground)', fontSize: 11 },
    style: { stroke: 'var(--muted-foreground)' },
    markerEnd: { type: MarkerType.ArrowClosed, color: 'var(--muted-foreground)' },
  };
}
```

### Pattern 4: nodeTypes Outside Component (Prevent Re-renders)

**What:** Define `nodeTypes` object at module scope
**When to use:** Always -- React Flow re-initializes on nodeTypes identity change

```typescript
// Source: https://reactflow.dev/learn/customization/custom-nodes
const nodeTypes = { blueprint: BlueprintNode };
// Pass to <ReactFlow nodeTypes={nodeTypes} />
```

### Pattern 5: Viewport-Filling Container

**What:** Override root layout constraints for the graph page
**When to use:** The graph needs full viewport height

The root layout applies `max-w-[1280px] mx-auto p-6` to `<main>`. The data-model page must break out of this constraint.

**Approach:** Use negative margins and full viewport sizing on the graph container:
```typescript
// In data-model-graph.tsx
<div className="h-[calc(100vh-var(--header-height,64px))]" style={{ width: '100%' }}>
  <ReactFlow ... fitView>
    <Controls position="bottom-left" />
    <Background variant={BackgroundVariant.Dots} color="var(--border)" />
  </ReactFlow>
</div>
```

Alternatively, the page can apply `-mx-6 -mt-6` to counteract the parent padding and use `w-[calc(100%+3rem)]`.

### Anti-Patterns to Avoid
- **Defining `nodeTypes` inside component render:** Causes React Flow to re-mount all nodes on every render. Always hoist to module scope.
- **Using force-directed layout (d3-force):** Produces non-deterministic positions with animation jitter. Dagre is deterministic.
- **Sharing a dagre Graph instance between calls:** Dagre mutates the graph in-place. Always create a fresh `Graph()` per layout call.
- **Using Canvas-based colors instead of CSS variables:** Breaks theme switching. Use CSS custom property references in style objects.
- **Storing positioned nodes in state and re-laying out on every render:** Layout should be computed once (or when data changes via `useMemo`).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Graph layout algorithm | Custom force/grid positioning | `@dagrejs/dagre` with TB rankdir | Dagre handles edge crossing minimization, rank assignment, and produces stable positions |
| Zoom/pan controls | Custom mouse/touch handlers | `<Controls />` from `@xyflow/react` | Built-in, accessible, handles wheel zoom + pinch + keyboard |
| Background grid | Canvas dot grid rendering | `<Background variant="dots" />` from `@xyflow/react` | Responds to zoom, minimal code |
| Node drag/selection | Custom draggable wrappers | React Flow built-in (comes free with `<ReactFlow>`) | Handles all edge cases: multi-select, bounds, snapping |
| Deterministic color hashing | Complex hash algorithm | Simple string charCode sum modulo 12 hues | Repeatable, fast, sufficient for ~20 blueprints |

## Common Pitfalls

### Pitfall 1: React Flow CSS Not Imported
**What goes wrong:** Graph renders with zero height or nodes invisible
**Why it happens:** `@xyflow/react` requires its stylesheet for layout
**How to avoid:** Import `@xyflow/react/dist/style.css` in the graph component or globals.css
**Warning signs:** Graph container exists but shows nothing

### Pitfall 2: Container Has No Height
**What goes wrong:** React Flow renders as 0px tall element
**Why it happens:** React Flow requires its parent to have explicit height -- it uses 100% of parent
**How to avoid:** Set explicit height on the graph container div (e.g., `h-[calc(100vh-64px)]`)
**Warning signs:** Component mounts but canvas is invisible

### Pitfall 3: Edge Labels Not Visible Against Background
**What goes wrong:** Edge labels hard to read on varying backgrounds
**Why it happens:** Default label styling has no background
**How to avoid:** Set `labelShowBg: true` with `labelBgStyle` using CSS variable colors
**Warning signs:** Labels overlap with edges or background dots

### Pitfall 4: SVG `fill` vs CSS Color Variables
**What goes wrong:** `var(--muted-foreground)` doesn't work in SVG marker fills
**Why it happens:** SVG markers render in a separate context; CSS variables may not resolve in `markerEnd` color
**How to avoid:** Use `currentColor` in SVG or pass resolved color values. Test marker arrow rendering in both themes.
**Warning signs:** Arrows visible in light mode but invisible in dark mode (or vice versa)

### Pitfall 5: Dagre Layout with Zero Nodes
**What goes wrong:** dagre.layout() throws when graph has no nodes
**Why it happens:** Edge cases with empty blueprints
**How to avoid:** The page already handles empty state (shows "No blueprints yet"). Guard layout call with `if (data.nodes.length === 0) return`.
**Warning signs:** Error on fresh install with no blueprints

### Pitfall 6: Lucide Icon Dynamic Lookup
**What goes wrong:** Can't dynamically import Lucide icons by string name
**Why it happens:** Lucide exports individual named components, not a lookup map
**How to avoid:** Use `lucide-react/dynamicIconImports` or maintain a small map of common icons. Alternatively, use a simple emoji check (if icon starts with emoji unicode range) and fallback to first-letter circle.
**Warning signs:** Icons only show fallback character

## Code Examples

### Deterministic Color Palette (HSL Hash)
```typescript
// 12 distinct hues evenly spaced
const PALETTE_HUES = Array.from({ length: 12 }, (_, i) => i * 30); // 0, 30, 60, ..., 330

function hashString(str: string): number {
  let hash = 0;
  for (let i = 0; i < str.length; i++) {
    hash = ((hash << 5) - hash + str.charCodeAt(i)) | 0;
  }
  return Math.abs(hash);
}

export function getBlueprintColor(identifier: string, isDark: boolean): string {
  const hue = PALETTE_HUES[hashString(identifier) % 12];
  const saturation = 65;
  const lightness = isDark ? 70 : 50;
  return `hsl(${hue}, ${saturation}%, ${lightness}%)`;
}
```

### Icon Rendering with Fallback
```typescript
import { icons } from 'lucide-react';

function BlueprintIcon({ icon, title, color }: { icon: string | null; title: string; color: string }) {
  // Check if it's an emoji (simple heuristic: non-ASCII first char)
  if (icon && /^\p{Emoji}/u.test(icon)) {
    return <span className="text-xl">{icon}</span>;
  }

  // Check if it's a valid Lucide icon name
  if (icon) {
    const pascalName = icon
      .split('-')
      .map(s => s.charAt(0).toUpperCase() + s.slice(1))
      .join('') as keyof typeof icons;
    const LucideIcon = icons[pascalName];
    if (LucideIcon) {
      return <LucideIcon className="h-5 w-5" style={{ color }} />;
    }
  }

  // Fallback: first letter in colored circle
  return (
    <div
      className="flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold text-white"
      style={{ backgroundColor: color }}
    >
      {title.charAt(0).toUpperCase()}
    </div>
  );
}
```

**Note on `lucide-react` icons object:** The `icons` export from `lucide-react` is a record of all icon components keyed by PascalCase name. This allows dynamic lookup without tree-shaking issues at the cost of bundling all icons. For a small admin portal this is acceptable. If bundle size becomes a concern, use `next/dynamic` for icon imports.

### React Flow CSS Import
```typescript
// In data-model-graph.tsx or globals.css
import '@xyflow/react/dist/style.css';
```

### Complete Data Transform (API Response -> React Flow)
```typescript
import type { DataModelGraphResponse } from '@/lib/types/data-model';
import type { Node, Edge } from '@xyflow/react';
import { MarkerType } from '@xyflow/react';

export function transformGraphData(
  data: DataModelGraphResponse,
  isDark: boolean
): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = data.nodes.map((n) => ({
    id: n.identifier,
    type: 'blueprint',
    position: { x: 0, y: 0 }, // dagre will set this
    data: {
      title: n.title,
      icon: n.icon,
      entityCount: n.entity_count,
      color: getBlueprintColor(n.identifier, isDark),
    },
  }));

  const edges: Edge[] = data.edges.map((e) => ({
    id: e.relation_id,
    source: e.source,
    target: e.target,
    type: 'smoothstep',
    label: `${e.title} ${e.many ? '-> *' : '-> 1'}`,
    labelShowBg: true,
    labelBgPadding: [8, 4] as [number, number],
    labelBgBorderRadius: 4,
    labelBgStyle: { fill: 'var(--card)', opacity: 0.9 },
    labelStyle: { fill: 'var(--muted-foreground)', fontSize: 11 },
    style: { stroke: 'var(--muted-foreground)' },
    markerEnd: { type: MarkerType.ArrowClosed, color: 'var(--muted-foreground)' },
  }));

  return getLayoutedElements(nodes, edges, 'TB');
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `reactflow` package | `@xyflow/react` | v12 (2024) | New import paths, new type generics, `Node<Data, Type>` pattern |
| `useNodes`/`useEdges` separate | `useNodesState`/`useEdgesState` | v11+ | Combined state + onChange handler |
| `dagre` package | `@dagrejs/dagre` | v3 (2024) | Scoped package, ESM/CJS dual, new graphlib |
| Interface for node data | Type for node data | v12 | TypeScript generic constraint requires `type` not `interface` |

**Deprecated/outdated:**
- `reactflow` npm package: renamed to `@xyflow/react` in v12
- `dagre` npm package: renamed to `@dagrejs/dagre` v3
- `isHidden` prop on nodes: replaced with standard node visibility
- `nodeInternals` Map: replaced with `useInternalNode` hook

## Open Questions

1. **Lucide icon dynamic import strategy**
   - What we know: `lucide-react` exports an `icons` object for dynamic lookup, but it bundles all icons (~200KB)
   - What's unclear: Whether the tree-shaking cost is acceptable for this internal portal
   - Recommendation: Use the `icons` object for simplicity. Bundle size is secondary for an internal tool. If needed later, switch to `next/dynamic` imports.

2. **SVG marker colors with CSS variables**
   - What we know: React Flow renders SVG markers in `<defs>`. CSS variables *should* resolve in SVG context but behavior can vary.
   - What's unclear: Whether `var(--muted-foreground)` works reliably in `markerEnd.color`
   - Recommendation: Test at implementation time. Fallback: use a hardcoded neutral gray and override per theme class.

3. **Root layout max-width constraint**
   - What we know: Root layout has `max-w-[1280px] mx-auto p-6` on `<main>`
   - What's unclear: Best approach to break out for full-width graph
   - Recommendation: Use negative margins (`-mx-6`) and full width on the graph page, or restructure the page to not use the parent padding. Since this is a single page, inline style overrides are simplest.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | None detected -- no test infrastructure in frontend |
| Config file | none -- see Wave 0 |
| Quick run command | N/A |
| Full suite command | N/A |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GRAPH-02 | Custom node renders icon, title, badge | manual-only | Visual verification in browser | N/A |
| GRAPH-03 | Deterministic color from identifier | unit (pure function) | N/A -- no test framework | N/A |
| GRAPH-04 | Edge labels with cardinality | manual-only | Visual verification in browser | N/A |
| GRAPH-05 | Dagre layout produces stable positions | unit (pure function) | N/A -- no test framework | N/A |
| GRAPH-06 | Dark/light theme CSS variables | manual-only | Toggle theme in browser | N/A |

### Sampling Rate
- **Per task commit:** `npm run build` (type checking + compilation)
- **Per wave merge:** Visual inspection in dev server
- **Phase gate:** `npm run build` passes + visual verification both themes

### Wave 0 Gaps
- No test framework exists. GRAPH-03 and GRAPH-05 have pure function logic that could be unit tested, but setting up vitest/jest is out of scope for this phase.
- Primary validation is `npm run build` (catches type errors) + visual inspection.

## Sources

### Primary (HIGH confidence)
- [React Flow Custom Nodes](https://reactflow.dev/learn/customization/custom-nodes) - custom node component patterns
- [React Flow TypeScript](https://reactflow.dev/learn/advanced-use/typescript) - Node<Data, Type> generic, NodeProps typing
- [React Flow Dagre Example](https://reactflow.dev/examples/layout/dagre) - dagre layout integration pattern
- [React Flow Edge Types](https://reactflow.dev/examples/edges/edge-types) - smoothstep edge configuration
- [React Flow Edge API](https://reactflow.dev/api-reference/types/edge) - label styling properties

### Secondary (MEDIUM confidence)
- WebSearch for @xyflow/react v12 patterns - confirmed package rename and type changes

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all packages already installed and verified in package.json
- Architecture: HIGH - React Flow official examples directly demonstrate the required patterns
- Pitfalls: HIGH - based on official documentation warnings and known React Flow constraints

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable libraries, well-documented APIs)
