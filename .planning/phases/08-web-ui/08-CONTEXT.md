# Phase 8: Web UI - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Web interface for browsing, exploring, and searching the entire software catalog. Includes: catalog browser (table + card toggle), entity detail page (tabbed: properties/relations/graph), global search bar (unified semantic + structured), and app shell with sidebar navigation. Does NOT include blueprint editor, dashboard/widgets, scorecard views, or admin pages.

</domain>

<decisions>
## Implementation Decisions

### Catalog Browser
- **D-01:** Table + card toggle view — default table using @tanstack/react-table with sortable columns (name, type, owner, updated), toggle to card grid view with entity name, type icon, key properties.
- **D-02:** Sidebar filter list for blueprint types — left sidebar showing all blueprint types with entity counts, click to filter. Always visible for quick type switching.

### Entity Detail Page
- **D-03:** Tabbed sections — header with entity name/type/owner, then tabs: Properties (all JSONB fields rendered), Relations (linked entities as clickable list), Graph (mini neighborhood view).
- **D-04:** 1-hop graph tab — force-directed graph of entity's immediate neighbors using react-force-graph. Click a neighbor to navigate. Uses existing traverse API with depth=1.

### Search Experience
- **D-05:** Unified search bar in header — defaults to semantic search (natural language). Dropdown to switch to structured search with filters. Results in a dropdown/modal with entity name, type, and relevance score.

### Navigation & App Shell
- **D-06:** Collapsible left sidebar — nav items: Catalog (main view), Search, Graph Explorer (stretch). Top bar has search and user menu.
- **D-07:** No auth UI — skip login page. Assume dev token or API proxy handles auth. Not a complete auth flow for v1.
- **D-08:** Light/dark mode toggle — both themes with toggle in header. Uses Tailwind's dark mode support and shadcn/ui theme system.

### Carried from Prior Phases
- Next.js 15 + React 19 + TypeScript + Tailwind CSS 4 + shadcn/ui (CLAUDE.md stack)
- @tanstack/react-query 5.x for server state management
- @tanstack/react-table 8.x for data table
- react-force-graph 1.x for graph visualization
- REST API fully built: blueprints, entities, relations, search, graph, semantic search
- JWT auth on all API endpoints (frontend needs to pass token in headers)

### Claude's Discretion
- Next.js App Router file structure and routing conventions
- shadcn/ui component selection and customization
- API client implementation (fetch wrapper vs axios)
- Loading states, error boundaries, empty states design
- Responsive breakpoints and mobile behavior
- Card view layout (grid columns, card content)
- Property type rendering (how to display different JSONB property types)
- Graph visualization colors, node sizing, physics settings

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture & Requirements
- `.planning/REQUIREMENTS.md` — APUI-03, APUI-04, APUI-05 define the UI requirements
- `.planning/PROJECT.md` — Core value and technology stack
- `CLAUDE.md` — Frontend stack: Next.js 15, React 19, TypeScript 5, Tailwind CSS 4, shadcn/ui, react-force-graph, @tanstack/react-query, @tanstack/react-table

### Backend API (source of truth for API contracts)
- `backend/src/context_lake/blueprints/router.py` — Blueprint CRUD endpoints
- `backend/src/context_lake/entities/router.py` — Entity CRUD endpoints
- `backend/src/context_lake/relations/router.py` — Relation endpoints
- `backend/src/context_lake/search/router.py` — Structured search endpoint
- `backend/src/context_lake/search/semantic_router.py` — Semantic search endpoint
- `backend/src/context_lake/graph/router.py` — Graph traverse, blast-radius, health endpoints
- `backend/src/context_lake/auth/router.py` — Auth token endpoint

### Backend Schemas (response types)
- `backend/src/context_lake/blueprints/schemas.py` — Blueprint response shape
- `backend/src/context_lake/entities/schemas.py` — Entity response shape
- `backend/src/context_lake/search/semantic_schemas.py` — Semantic search response shape
- `backend/src/context_lake/graph/schemas.py` — Graph query response shapes

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- No frontend code exists yet — this is a greenfield Next.js project
- Backend API is fully built with OpenAPI docs at /docs — can use as reference for API types

### Established Patterns
- Backend uses cursor-based pagination (next_cursor in responses)
- All endpoints require JWT Bearer token in Authorization header
- Error responses follow RFC 7807 ProblemDetail format
- Entity properties are dynamic JSONB — UI must render arbitrary key-value pairs

### Integration Points
- Backend runs at localhost:8000 — Next.js needs proxy or CORS config
- OpenAPI spec auto-generated — could use for type generation
- Auth token obtained via POST /api/v1/auth/token (username + password)

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 08-web-ui*
*Context gathered: 2026-03-31*
