# Stack Research: Blueprint Data Model Graph UI

**Domain:** Graph visualization for blueprint-level data model diagrams (Port.io style)
**Researched:** 2026-03-31
**Confidence:** HIGH

## Context

The existing app has an entity-level graph using `react-force-graph-2d` (force-directed, canvas-based circles). The new milestone needs a fundamentally different visualization: a **blueprint-level data model graph** with rounded rectangle nodes containing icons, names, and entity counts; labeled directional edges; and a stable, non-jittery layout. This is a diagram, not a physics simulation.

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| @xyflow/react (React Flow) | ^12.10.2 | Graph diagram framework | Purpose-built for node-based diagrams with custom nodes. SVG+HTML rendering (not Canvas) means custom nodes are just React components styled with Tailwind/shadcn -- no Canvas drawing code. Built-in zoom, pan, drag, minimap, and controls. 25K+ GitHub stars, active maintenance (published 3 days ago). React 19 + Tailwind 4 compatible. The existing entity graph uses react-force-graph-2d which is force-directed physics -- wrong paradigm for a static data model diagram. |
| @dagrejs/dagre | ^3.0.0 | Hierarchical graph layout | Computes stable x/y positions for nodes in a directed graph. Produces clean top-down or left-right layouts with no jitter -- nodes stay exactly where dagre places them. ~40KB bundle. Simple API: register nodes with dimensions, register edges, call layout, read positions. The v3.0.0 release (7 days ago) is the actively maintained fork under @dagrejs org. |

### Supporting Libraries (React Flow UI Components)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| React Flow UI (via shadcn CLI) | latest | Pre-built BaseNode, handles, edge components | Install specific components via `npx shadcn@latest add https://ui.reactflow.dev/base-node`. Built on shadcn/ui + Tailwind CSS. BaseNode provides `rounded-md border bg-card text-card-foreground` styling out of the box. Use as foundation for the blueprint node component. |

### What Already Exists (DO NOT Add)

These are already in the project and will be reused:

| Existing | How It's Used in This Milestone |
|----------|---------------------------------|
| react-force-graph-2d ^1.29.1 | **Keep for entity graph tab** (GraphTab component). Do NOT remove -- it serves a different purpose (entity relationship exploration with force physics). |
| lucide-react ^1.7.0 | Blueprint node icons. Already installed. Lucide has icons for services, databases, clusters, packages, etc. |
| next-themes ^0.4.6 | Dark/light theme support for the graph. Already used by the existing graph-tab.tsx. |
| @tanstack/react-query ^5.95.2 | Fetching blueprint and relation data for the graph. Already has useBlueprints/useRelations hooks. |
| shadcn/ui components | Side panel for blueprint details on click. Already have Sheet, Card, Badge, etc. |
| tailwind-merge + clsx + cva | Styling the custom React Flow nodes. Already installed. |

## Installation

```bash
# New dependencies (only 2 packages)
npm install @xyflow/react @dagrejs/dagre

# React Flow UI components (installed via shadcn CLI, not npm)
npx shadcn@latest add https://ui.reactflow.dev/base-node
```

**Total new npm dependencies: 2.** React Flow UI components are copy-pasted into the project (shadcn pattern), not runtime dependencies.

## CSS Integration

React Flow requires one CSS import, which must come after shadcn's styles:

```css
/* In globals.css, AFTER existing @import statements */
@import '@xyflow/react/dist/style.css';
```

React Flow supports CSS variables for theming. Dark mode works automatically via `next-themes` since the graph nodes are standard HTML elements styled with Tailwind's dark: variants.

## Architecture Decision: React Flow + Dagre (not ELK)

### Why Dagre over ELK

| Factor | Dagre | ELK |
|--------|-------|-----|
| Bundle size | ~40KB | ~1.45MB (36x larger) |
| API complexity | Simple: setNode, setEdge, layout() | Complex Java-ported API, async processing |
| Layout quality for this use case | Excellent for directed hierarchical graphs (which is exactly what blueprint relations are) | Overkill -- edge routing and nested groups not needed for flat blueprint diagrams |
| Setup time | 10 lines of code | 50+ lines, requires learning ELK options vocabulary |

**Blueprint data model graphs are small** (typically 5-30 nodes). Dagre handles this trivially. ELK's power (nested subgraphs, sophisticated edge routing) is wasted here and adds 1.4MB to the bundle.

### Why React Flow over Adapting react-force-graph-2d

| Factor | React Flow | react-force-graph-2d |
|--------|------------|----------------------|
| Node rendering | React components (HTML+CSS) -- use Tailwind classes, shadcn components directly | Canvas API -- must hand-draw rounded rects, icons, text with ctx.fillRect, ctx.drawImage |
| Layout stability | External layout (dagre) places nodes once, no physics | Force-directed physics simulation -- nodes drift, jitter, settle over time |
| Custom edges | SVG paths with labels, markers, animations built-in | Canvas line drawing only, no built-in edge labels |
| Interaction | Click, drag, select, zoom/pan built-in with React event handlers | Limited Canvas hit detection, manual event mapping |
| Theming | CSS variables + Tailwind -- automatic dark/light mode | Manual Canvas color switching per draw call |
| Side panel integration | Standard React composition -- render Sheet alongside graph | Requires callback-based state management, separate from Canvas |

react-force-graph-2d is excellent for what it does (entity-level force graphs with many nodes). But blueprint data model diagrams need HTML-rendered custom nodes (rounded rects with icons, text, badges) and stable positions. Forcing this into Canvas drawing code would be fighting the library.

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| @xyflow/react | Cytoscape.js | If you need advanced graph algorithms (shortest path, clustering) -- not needed for a static data model diagram |
| @xyflow/react | D3.js (raw) | If you need full control over SVG rendering and enjoy writing 500+ lines of zoom/pan/drag code from scratch |
| @dagrejs/dagre | elkjs 0.11.1 | If you have nested node groups (sub-flows), need edge routing around obstacles, or have 100+ node graphs requiring sophisticated layout |
| @dagrejs/dagre | d3-hierarchy | If the graph is strictly a tree (single parent per node). Blueprint relations can be many-to-many, so d3-hierarchy does not fit. |
| Keep both libs | Replace react-force-graph-2d | Not recommended. Entity graph (force physics, many nodes, Canvas) and blueprint graph (static layout, few nodes, HTML) serve different purposes. Keep both. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| vis.js / vis-network | Abandoned (last release 2021), poor React integration, no TypeScript types | @xyflow/react |
| jointjs | Commercial license for production features, heavyweight | @xyflow/react |
| elkjs (for this use case) | 1.45MB bundle for a 5-30 node diagram is unjustifiable | @dagrejs/dagre |
| d3-force (for blueprint graph) | Force simulation = jittery nodes. The whole point is a stable, clean diagram | @dagrejs/dagre (deterministic positions) |
| mermaid.js | Renders to static SVG/image, no interactivity (no click, drag, side panel) | @xyflow/react |
| reactflow (old package name) | Deprecated. Renamed to @xyflow/react at v12. Do not install the old `reactflow` package. | @xyflow/react |

## Custom Node Architecture

The blueprint node will be a React component, not Canvas drawing:

```tsx
// Conceptual structure of the custom BlueprintNode
function BlueprintNode({ data }: NodeProps<BlueprintNodeData>) {
  return (
    <BaseNode>  {/* from React Flow UI -- rounded-md border bg-card */}
      <div className="flex items-center gap-2 px-3 py-2">
        <div className="rounded-md p-1" style={{ backgroundColor: data.color }}>
          <Icon name={data.icon} className="h-4 w-4 text-white" />
        </div>
        <div>
          <div className="text-sm font-medium">{data.title}</div>
          <div className="text-xs text-muted-foreground">
            {data.entityCount} entities
          </div>
        </div>
      </div>
      <Handle type="source" position={Position.Bottom} />
      <Handle type="target" position={Position.Top} />
    </BaseNode>
  );
}
```

This is standard React + Tailwind + shadcn -- no new paradigm to learn.

## Layout Integration Pattern

```tsx
// Dagre computes positions, React Flow renders them
function useLayoutedElements(blueprints, relations) {
  return useMemo(() => {
    const g = new dagre.graphlib.Graph().setDefaultEdgeLabel(() => ({}));
    g.setGraph({ rankdir: 'TB', nodesep: 80, ranksep: 100 });

    blueprints.forEach(bp =>
      g.setNode(bp.identifier, { width: 220, height: 60 })
    );
    relations.forEach(rel =>
      g.setEdge(rel.source, rel.target)
    );

    dagre.layout(g);

    const nodes = blueprints.map(bp => {
      const pos = g.node(bp.identifier);
      return {
        id: bp.identifier,
        position: { x: pos.x - 110, y: pos.y - 30 },
        data: bp,
        type: 'blueprint',
      };
    });

    return { nodes, edges: /* map relations to React Flow edges */ };
  }, [blueprints, relations]);
}
```

## Bundle Impact Assessment

| Package | Gzipped Size | Justification |
|---------|-------------|---------------|
| @xyflow/react | ~45KB | Core graph rendering, zoom/pan, minimap, controls |
| @dagrejs/dagre | ~15KB | Layout computation |
| **Total new JS** | **~60KB** | Reasonable for a major new UI feature |

Compare: elkjs alone would be ~1.45MB gzipped. The dagre approach is 24x lighter.

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| @xyflow/react@^12.10 | React 19, Next.js 15 | Verified: requires React 19+, Tailwind 4+ for React Flow UI components |
| @dagrejs/dagre@^3.0 | Any (pure JS, no framework deps) | New major version (3.0.0) -- same API as dagre 0.8.x but under active maintenance |
| React Flow UI components | shadcn/ui (latest), Tailwind 4 | Installed via shadcn CLI, uses same design tokens as existing shadcn components |

## Version Pinning Strategy

Pin major only -- both packages follow semver:
- `@xyflow/react@^12.10.2`
- `@dagrejs/dagre@^3.0.0`

## Sources

- [@xyflow/react on npm](https://www.npmjs.com/package/@xyflow/react) -- v12.10.2, published March 2026
- [@dagrejs/dagre on npm](https://www.npmjs.com/package/@dagrejs/dagre) -- v3.0.0, published March 2026
- [React Flow layouting guide](https://reactflow.dev/learn/layouting/layouting) -- dagre vs ELK vs d3 comparison
- [React Flow dagre example](https://reactflow.dev/examples/layout/dagre) -- integration pattern using @dagrejs/dagre
- [React Flow UI components](https://reactflow.dev/ui) -- shadcn/ui integration, BaseNode component
- [React Flow UI announcement](https://xyflow.com/blog/react-flow-components) -- React 19 + Tailwind 4 compatibility confirmed
- [elkjs on npm](https://www.npmjs.com/package/elkjs) -- v0.11.1 (considered and rejected for bundle size)
- [Port.io data model docs](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/) -- reference for blueprint graph design

---
*Stack research for: Blueprint Data Model Graph UI*
*Researched: 2026-03-31*
