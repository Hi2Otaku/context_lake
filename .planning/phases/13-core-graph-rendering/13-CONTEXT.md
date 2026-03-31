# Phase 13: Core Graph Rendering - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Replace the placeholder in `/data-model` page with a fully rendered blueprint relationship diagram using React Flow (@xyflow/react). Each blueprint appears as a styled node with icon, title, and entity count. Relations appear as labeled directed edges with cardinality indicators. Layout is hierarchical and deterministic via dagre.

</domain>

<decisions>
## Implementation Decisions

### Node Visual Design
- Rounded rectangle nodes ~180x80px with icon (left), title (top-right), entity count badge pill (bottom-right)
- HSL rotation palette with deterministic hash of blueprint identifier — 12 distinct hues at 65% saturation, 50%/70% lightness for light/dark themes
- Render blueprint `icon` field as emoji or Lucide icon name with fallback to first letter of title in a colored circle
- Small rounded pill badge (e.g., `12 entities`) bottom-right corner, muted background

### Edge & Relation Rendering
- Smoothstep edge type (right-angle with rounded corners) for clean hierarchical appearance
- Text label on edge showing relation name + cardinality suffix: `→ 1` or `→ *` for single/many
- Edge labels centered on path with semi-transparent background pill for readability
- All edges use `text-muted-foreground` CSS variable — neutral, doesn't compete with node colors

### Layout & Theme Integration
- Dagre layout with `rankdir: 'TB'` (top-to-bottom hierarchical) — deterministic, stable positions
- Graph container fills remaining viewport height (`calc(100vh - header)`) with no scroll
- React Flow `<Controls>` component (zoom in/out/fit-view) positioned bottom-left
- React Flow `<Background variant="dots">` using CSS border color for subtle grid reference

### Claude's Discretion
- Internal component structure and file organization within the data-model feature
- React Flow node/edge type registration patterns
- Dagre layout parameter tuning (node spacing, rank separation)
- CSS variable mapping for dark/light theme compatibility

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/app/data-model/page.tsx` — existing page shell with loading/error/empty states, placeholder for graph canvas
- `frontend/src/lib/hooks/use-data-model-graph.ts` — react-query hook returning `DataModelGraphResponse`
- `frontend/src/lib/types/data-model.ts` — `DataModelNode`, `DataModelEdge`, `DataModelGraphResponse` types
- `frontend/src/lib/api/graph.ts` — `fetchDataModelGraph()` API function
- `frontend/src/components/ui/badge.tsx` — existing badge component for entity count
- `@xyflow/react` v12 and `@dagrejs/dagre` v3 already installed

### Established Patterns
- Tailwind CSS with shadcn/ui design tokens (oklch color system)
- CSS variables for theming: `--background`, `--foreground`, `--border`, `--muted-foreground`, `--card`, `--card-foreground`
- Dark mode via `.dark` class variant
- `"use client"` directive for interactive components

### Integration Points
- Replace placeholder div in `page.tsx` with React Flow canvas component
- New custom node component in `frontend/src/components/` or co-located with data-model page
- New layout utility for dagre graph computation
- Import React Flow CSS in the component or global styles

</code_context>

<specifics>
## Specific Ideas

No specific requirements — standard approaches accepted for all areas.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>
