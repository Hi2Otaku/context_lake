---
phase: 08-web-ui
plan: 01
subsystem: ui
tags: [nextjs, react, typescript, tailwind, shadcn-ui, tanstack-react-query, tanstack-react-table]

# Dependency graph
requires:
  - phase: 02-api-layer
    provides: REST API endpoints (blueprints, entities, relations, search)
  - phase: 07-semantic-search
    provides: Semantic search endpoint
provides:
  - Next.js 15 frontend project scaffold with all dependencies
  - TypeScript types matching backend Pydantic schemas
  - API client with dev token auth and domain API functions
  - React Query hooks for all API endpoints
  - App shell with collapsible sidebar, top bar, theme toggle
  - Catalog browser with table/card views, sorting, pagination, filtering
affects: [08-02-PLAN]

# Tech tracking
tech-stack:
  added: [next@15, react@19, typescript@5, tailwindcss@4, shadcn-ui, @tanstack/react-query@5, @tanstack/react-table@8, react-force-graph-2d@1, next-themes, lucide-react]
  patterns: [base-ui render prop (not asChild), cursor-based pagination with page tracking, initAuth on mount]

key-files:
  created:
    - frontend/src/lib/api/client.ts
    - frontend/src/lib/types/entity.ts
    - frontend/src/lib/types/blueprint.ts
    - frontend/src/lib/hooks/use-search.ts
    - frontend/src/lib/hooks/use-blueprints.ts
    - frontend/src/components/providers.tsx
    - frontend/src/components/layout/app-sidebar.tsx
    - frontend/src/components/layout/top-bar.tsx
    - frontend/src/components/layout/theme-toggle.tsx
    - frontend/src/app/catalog/page.tsx
    - frontend/src/components/catalog/entity-table.tsx
    - frontend/src/components/catalog/entity-card-grid.tsx
    - frontend/src/components/catalog/view-toggle.tsx
    - frontend/src/components/catalog/blueprint-filter.tsx
    - frontend/next.config.ts
  modified: []

key-decisions:
  - "shadcn/ui v4 uses base-ui render prop pattern instead of Radix asChild -- adapted all component composition accordingly"
  - "Cursor-based pagination mapped to page numbers via cursors array tracking"
  - "initAuth() fire-and-forget on mount with env var token or dev credentials"

patterns-established:
  - "render prop composition: SidebarMenuButton render={<Link />} instead of asChild"
  - "API client pattern: apiClient<T>(path, options) with auth token injection"
  - "Hook pattern: useSearchEntities returns useInfiniteQuery with cursor pagination"
  - "View toggle: useState for table/card with URL search params for blueprint filter"

requirements-completed: [APUI-03]

# Metrics
duration: 10min
completed: 2026-03-31
---

# Phase 8 Plan 1: Frontend Foundation & Catalog Browser Summary

**Next.js 15 frontend with shadcn/ui app shell, full API layer, and catalog browser with table/card views, sorting, pagination, and blueprint type filtering**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-31T06:24:41Z
- **Completed:** 2026-03-31T06:35:02Z
- **Tasks:** 2
- **Files modified:** 64

## Accomplishments
- Scaffolded complete Next.js 15 project with TypeScript, Tailwind CSS 4, and 18 shadcn/ui components
- Built full API layer: TypeScript types matching backend schemas, fetch client with auth, domain API functions, React Query hooks
- Created app shell with collapsible sidebar (Catalog + Search nav, blueprint types list), top bar with search placeholder and theme toggle
- Implemented catalog browser at /catalog with table view (sortable Name/Updated columns), card grid view (responsive 3/2/1 col), blueprint type filter, cursor-based pagination, empty/error/loading states

## Task Commits

Each task was committed atomically:

1. **Task 1: Scaffold Next.js project, install dependencies, configure API proxy, create TypeScript types and API layer** - `b211ad9` (feat)
2. **Task 2: Catalog browser page with table/card views, sorting, pagination, and blueprint filtering** - `87b4225` (feat)

## Files Created/Modified
- `frontend/next.config.ts` - API proxy rewrites to localhost:8000
- `frontend/src/lib/api/client.ts` - Generic fetch wrapper with auth token injection
- `frontend/src/lib/api/blueprints.ts` - Blueprint API functions
- `frontend/src/lib/api/entities.ts` - Entity API functions
- `frontend/src/lib/api/relations.ts` - Relation API functions
- `frontend/src/lib/api/search.ts` - Search API functions (structured + semantic)
- `frontend/src/lib/api/graph.ts` - Graph traversal API function
- `frontend/src/lib/types/entity.ts` - EntityResponse TypeScript type
- `frontend/src/lib/types/blueprint.ts` - BlueprintResponse, BlueprintProperty, BlueprintRelation types
- `frontend/src/lib/types/relation.ts` - RelationResponse type
- `frontend/src/lib/types/search.ts` - SearchRequest, SemanticSearchRequest/Response types
- `frontend/src/lib/types/graph.ts` - TraversalResponse, TraversalNode types
- `frontend/src/lib/types/pagination.ts` - PaginatedResponse generic type
- `frontend/src/lib/hooks/use-blueprints.ts` - useBlueprints hook
- `frontend/src/lib/hooks/use-entities.ts` - useEntities, useEntity hooks
- `frontend/src/lib/hooks/use-search.ts` - useSearchEntities, useSemanticSearch hooks
- `frontend/src/components/providers.tsx` - QueryClientProvider + ThemeProvider + initAuth
- `frontend/src/components/layout/app-sidebar.tsx` - Collapsible sidebar with nav and blueprint types
- `frontend/src/components/layout/top-bar.tsx` - Top bar with hamburger, logo, search, theme toggle
- `frontend/src/components/layout/theme-toggle.tsx` - Light/dark mode toggle with tooltips
- `frontend/src/app/layout.tsx` - Root layout with Inter font, providers, sidebar, top bar
- `frontend/src/app/page.tsx` - Root redirect to /catalog
- `frontend/src/app/catalog/page.tsx` - Catalog browser page
- `frontend/src/components/catalog/entity-table.tsx` - Data table with @tanstack/react-table
- `frontend/src/components/catalog/entity-card-grid.tsx` - Card grid with responsive columns
- `frontend/src/components/catalog/view-toggle.tsx` - Table/card view toggle
- `frontend/src/components/catalog/blueprint-filter.tsx` - Blueprint type filter

## Decisions Made
- shadcn/ui v4 (latest) uses base-ui with render prop pattern, not Radix asChild -- all component composition adapted
- Cursor-based pagination mapped to page index via cursors array tracking previous next_cursor values
- initAuth() called as fire-and-forget on app mount, reads NEXT_PUBLIC_API_TOKEN or NEXT_PUBLIC_DEV_USER/NEXT_PUBLIC_DEV_PASSWORD env vars

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Removed embedded .git directory from frontend**
- **Found during:** Task 1 (commit)
- **Issue:** create-next-app created a .git directory inside frontend/, causing it to be committed as a submodule
- **Fix:** Removed frontend/.git and re-committed as regular files
- **Files modified:** frontend/ (all files)
- **Verification:** git status shows regular files, not submodule
- **Committed in:** b211ad9

**2. [Rule 3 - Blocking] Fixed asChild to render prop for shadcn/ui v4 components**
- **Found during:** Task 1 (build verification)
- **Issue:** shadcn/ui v4 uses base-ui's render prop pattern instead of Radix's asChild -- TooltipTrigger and SidebarMenuButton don't accept asChild
- **Fix:** Changed all component composition to use render={<Component />} pattern
- **Files modified:** app-sidebar.tsx, theme-toggle.tsx
- **Verification:** npx next build succeeds
- **Committed in:** b211ad9

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Both fixes necessary for project to compile. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviations above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Frontend foundation complete with all API types, client, and hooks ready for Plan 02
- Catalog browser functional (will show data when backend is running)
- Entity detail page route pattern established (/catalog/{blueprint_id}/{identifier})
- App shell with sidebar and theme toggle ready for additional pages

## Self-Check: PASSED

All 13 key files verified present. Both task commits (b211ad9, 87b4225) verified in git log.

---
*Phase: 08-web-ui*
*Completed: 2026-03-31*
