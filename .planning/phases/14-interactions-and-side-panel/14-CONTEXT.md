# Phase 14: Interactions and Side Panel - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Add node selection with visual highlighting, a right-side detail panel (shadcn Sheet) showing blueprint properties/relations/catalog link, and zoom/pan controls. Users click a node to explore its details and navigate to catalog views.

</domain>

<decisions>
## Implementation Decisions

### Node Selection & Highlighting
- Single click on node via React Flow's `onNodeClick` callback to select
- 2px border using node's vivid accent color for selected state (already implemented in Phase 13 BlueprintNode via `selected` prop — just needs state management wiring)
- Deselect by clicking empty canvas area or pressing Escape

### Side Panel Design
- Conditional div panel (NOT shadcn Sheet — Sheet portal intercepts React Flow canvas clicks per STATE.md decision)
- Fixed width 400px
- Content sections in order: title+icon header, description, entity count with catalog link, properties table, relations list
- "View N entities →" button linking to `/catalog?type={identifier}` for catalog navigation

### Zoom & Navigation Controls
- React Flow's built-in `<Controls>` component (already rendered from Phase 13) — includes zoom in, zoom out, fit view
- Standard React Flow keyboard shortcuts (+/- for zoom, arrow keys for pan)
- `fitView` on initial load (already set from Phase 13), fit-view button in Controls resets viewport

### Claude's Discretion
- How to fetch full blueprint details for the side panel (use existing API or extend data-model response)
- State management for selected node (React state vs React Flow's built-in selection)
- Panel open/close animation details
- Property table formatting and layout within the panel

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/components/data-model/data-model-graph.tsx` — existing React Flow canvas with `elementsSelectable={true}`
- `frontend/src/components/data-model/blueprint-node.tsx` — already handles `selected` prop with accent border styling
- `frontend/src/components/ui/sheet.tsx` — shadcn Sheet component (installed)
- `frontend/src/lib/types/blueprint.ts` — `BlueprintResponse` type with schema, relations, properties
- `frontend/src/lib/api/blueprints.ts` — existing API functions for fetching blueprint details
- `frontend/src/lib/hooks/use-blueprints.ts` — existing react-query hook for blueprint data
- `frontend/src/lib/types/data-model.ts` — `DataModelNode` with identifier, title, icon, description, entity_count

### Established Patterns
- react-query hooks with staleTime config
- shadcn/ui components with Tailwind styling
- CSS variables for theming

### Integration Points
- Wire `onNodeClick` in `data-model-graph.tsx` to manage selected state
- New side panel component co-located with data-model components
- Link to `/catalog?type={identifier}` for navigation

</code_context>

<specifics>
## Specific Ideas

No specific requirements — standard approaches accepted for all areas.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
