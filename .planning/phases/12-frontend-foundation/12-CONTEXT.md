# Phase 12: Frontend Foundation - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning
**Mode:** Auto-generated (infrastructure/scaffolding phase — discuss skipped)

<domain>
## Phase Boundary

TypeScript types matching the Phase 11 backend response, a react-query data hook (`useDataModelGraph`), a navigable `/data-model` page shell with sidebar entry, and installing @xyflow/react + @dagrejs/dagre npm packages.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
All implementation choices are at Claude's discretion — scaffolding phase. Use ROADMAP phase goal, success criteria, existing frontend patterns, and codebase conventions to guide decisions.

Key patterns to follow:
- Existing hooks in `frontend/src/lib/hooks/` for react-query patterns
- Existing API client in `frontend/src/lib/api/client.ts` for fetch patterns
- Existing sidebar in layout for nav entry placement
- Backend schemas `DataModelNode`, `DataModelEdge`, `DataModelGraphResponse` from Phase 11 for type definitions

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/lib/api/client.ts` — apiClient function for API calls
- `frontend/src/lib/hooks/use-graph.ts` — existing graph hook pattern
- `frontend/src/lib/hooks/` — other hook patterns (use-blueprints, use-entities)
- `frontend/src/app/layout.tsx` — sidebar nav structure
- `frontend/src/components/ui/skeleton.tsx` — loading state component

### Established Patterns
- react-query hooks with staleTime config
- Next.js App Router page structure (`page.tsx` in directory)
- TypeScript interfaces in `frontend/src/lib/types/`

### Integration Points
- New page at `frontend/src/app/data-model/page.tsx`
- New hook at `frontend/src/lib/hooks/use-data-model-graph.ts`
- New API function at `frontend/src/lib/api/graph.ts` (extend existing)
- New types at `frontend/src/lib/types/data-model.ts`
- Sidebar nav entry in layout

</code_context>

<specifics>
## Specific Ideas

No specific requirements — scaffolding phase.

</specifics>

<deferred>
## Deferred Ideas

None.

</deferred>
