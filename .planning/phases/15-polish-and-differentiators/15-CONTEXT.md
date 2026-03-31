# Phase 15: Polish and Differentiators - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Add a minimap for viewport orientation and a color legend showing which color maps to which blueprint type. Both are orientation aids for the graph canvas.

</domain>

<decisions>
## Implementation Decisions

### Minimap
- React Flow's built-in `<MiniMap>` component — zero custom code needed
- Position: bottom-right corner of graph canvas
- Node colors: use `getBlueprintColor` palette via MiniMap's `nodeColor` callback
- Default React Flow minimap size (~120x80px)

### Color Legend
- Position: top-right corner as a floating card overlay on the graph canvas
- Content: auto-generated list of colored dots + blueprint titles from the active nodes in the graph
- Style: floating card with `bg-card` background, `border`, `rounded-lg`, `shadow-sm`, collapsible

### Claude's Discretion
- Legend collapse/expand toggle mechanism
- MiniMap styling to match dark/light theme
- Z-index layering of legend and minimap relative to controls

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/components/data-model/data-model-graph.tsx` — existing React Flow canvas, already has Controls and Background
- `frontend/src/lib/utils/palette.ts` — `getBlueprintColor(identifier, isDark)` returns `{ fill, accent, border }`
- `@xyflow/react` — includes `MiniMap` component export

### Established Patterns
- React Flow child components (Controls, Background) placed inside `<ReactFlow>` JSX
- CSS variables for theming
- Tailwind utility classes

### Integration Points
- Add `<MiniMap>` inside existing `<ReactFlow>` component in data-model-graph.tsx
- New legend component co-located with data-model components
- Legend reads from `data.nodes` prop already available in DataModelGraph

</code_context>

<specifics>
## Specific Ideas

No specific requirements — standard approaches accepted for all areas.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
