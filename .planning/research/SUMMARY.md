# Project Research Summary

**Project:** Context Lake — Internal Developer Portal (v1.3 Self-Service Portal)
**Domain:** Internal Developer Portal — Self-Service Management UI
**Researched:** 2026-04-01
**Confidence:** HIGH

## Executive Summary

Context Lake v1.3 is a self-service management UI layer added to an existing read-only catalog application. The backend APIs are fully built and tested — all CRUD operations for blueprints, entities, integrations, sync runs, and mappings exist and work. The frontend is a clean Next.js 15 / React 19 / TypeScript application with an established layered architecture (`lib/api/`, `lib/hooks/`, `lib/types/`, `components/`). The challenge is not infrastructure — it is building 5 feature areas (dashboard, search, blueprint management, entity management, integration management) that add write capability to a read-only catalog, with the hardest piece being schema-driven dynamic form generation for entities.

The recommended approach is a sequential 6-phase build: foundation plumbing first (types, API clients, form primitives), then the two read-heavy features (dashboard and search page) for quick wins, then blueprint management which establishes the mutation pattern and must precede entity management since entity forms are generated from blueprint schemas, then entity management as the technically hardest UI, and finally integration management as the most isolated feature area. The total new npm dependency footprint is minimal: react-hook-form, zod, and @hookform/resolvers — plus recharts arriving transitively via shadcn's chart component. shadcn/ui copy-paste components handle the rest.

The top risks are: (1) the N+1 query problem on the dashboard if stats are composed naively from per-blueprint entity queries — requires a backend aggregate endpoint or careful use of the existing `/api/v1/blueprints/graph` endpoint which already returns entity counts; (2) schema-driven entity forms generating incorrect validators for all 30+ type+format combinations — requires a component registry built before individual components; (3) credential exposure in integration forms — must follow write-only credential pattern from day one; and (4) blueprint schema changes breaking existing entities silently — the backend dry-run endpoint must be integrated into the save flow, not bolted on afterward.

## Key Findings

### Recommended Stack

The existing stack requires only 3 new npm packages. react-hook-form (v7.72.x, NOT the v8 beta) handles form state via uncontrolled inputs — critical for the dynamic field arrays needed in the property editor. zod (v3.25.x with `zod/v4` subpath) provides runtime schema generation from blueprint property definitions. @hookform/resolvers bridges the two. recharts arrives as a transitive dependency when `npx shadcn add chart` is run — no direct install needed. shadcn/ui adds 13 new copy-paste components (form, select, checkbox, switch, label, popover, calendar, chart, alert, progress, accordion, avatar, radio-group).

**Core new technologies:**
- **react-hook-form 7.72.x**: Form state management with uncontrolled inputs and `useFieldArray` for dynamic property rows — shadcn/ui Form component is explicitly built on this; do not substitute.
- **zod 3.25.x (zod/v4 subpath)**: Runtime Zod schema generation from `PropertyDefinition` objects. Use manual `blueprintSchemaToZod()` switch — do NOT rely on experimental `z.fromJSONSchema()`.
- **@hookform/resolvers 5.2.2**: Bridge between react-hook-form and zod. Required glue, no alternative.
- **recharts 3.8.x** (transitive via shadcn Chart): Dashboard charts with consistent theming — no separate charting library needed.

See `STACK.md` for full version pinning, alternatives considered, and the dynamic form generation strategy.

### Expected Features

Research surveyed Port.io, Backstage, Cortex.io, and OpsLevel. The feature set covers the gap between the current read-only catalog and a full self-service portal.

**Must have (table stakes):**
- Dashboard home page — entity count cards, recent activity feed, sync health overview, quick action buttons, blueprint breakdown chart
- Dedicated search page — full-page search with URL state persistence, blueprint type facets, property-based filters, structured/semantic mode toggle
- Blueprint management UI — list, create, edit, delete blueprints with property editor and relation editor; schema change dry-run impact preview before save
- Entity management UI — schema-driven dynamic create/edit forms (the hardest UI task); relation assignment; inline validation from backend 422 error responses
- Integration management UI — list, create, edit, delete integrations; trigger sync (full + incremental); sync run history table with pagination; mapping configuration view

**Should have (competitive differentiators):**
- Live JQ mapping playground — test JQ expressions against sample data before saving (no competitor offers this; backend already validates JQ server-side)
- Schema change dry-run visualization — diff view showing exactly which entities break before applying blueprint changes (Port.io lacks this granularity)
- Semantic search relevance scoring — show similarity scores on semantic results (pgvector already produces scores; trivial to surface)
- Property-level provenance in edit forms — icon next to each field showing which integration sourced it; warn before overwriting synced data

**Defer (v1.4+):**
- Bulk entity operations — needs backend batch endpoints; High complexity
- Graph-aware dashboard widgets — nice-to-have graph intelligence layer
- Real-time sync status via WebSocket/SSE
- Drag-and-drop dashboard customization / visual blueprint builder
- SSO/SAML, RBAC on blueprints/entities

See `FEATURES.md` for full complexity and dependency analysis.

### Architecture Approach

The frontend already follows a clean 5-layer architecture: pages (`app/`), feature components (`components/{feature}/`), shadcn primitives (`components/ui/`), React Query hooks (`lib/hooks/`), and typed API clients (`lib/api/`). v1.3 extends this pattern into write operations. The key architectural addition is the mutation pattern: `useMutation` + `invalidateQueries` + sonner toast, which ensures any component referencing the same query key auto-refreshes after a mutation without prop-drilling callbacks.

**Major components:**
1. **Foundation layer** — New types (`lib/types/integration.ts`), new API client (`lib/api/integrations.ts`), extended mutation API clients for blueprints and entities, shadcn form primitives installed via `npx shadcn add`.
2. **Dashboard** — 5 components composing from existing query endpoints via a `useDashboardStats()` composite hook; replaces the root redirect with a real home page.
3. **Search page** — Promotes existing Cmd+K dialog logic into a dedicated `/search` route with URL-encoded state, blueprint facets, and property filters scoped to the selected blueprint.
4. **Blueprint management** — `blueprint-form.tsx` composes `property-editor.tsx` (useFieldArray) + `relation-editor.tsx` + `schema-change-preview.tsx`. The property editor is the hardest UI component in the milestone.
5. **Entity management** — `entity-form.tsx` generates Zod schemas at runtime from `BlueprintResponse.schema.properties` via a manual `buildZodSchema()` utility; `dynamic-field.tsx` renders the correct input per type+format combination.
6. **Integration management** — 7 new components; entirely new API layer; sync run polling via `refetchInterval` conditional that stops when run reaches terminal state.

Routing splits into `/settings/blueprints/` and `/settings/integrations/` for admin management, while entity create/edit stays under `/catalog/[blueprintId]/` to match the browsing flow. Modification of existing files is minimal: `app/page.tsx`, `app-sidebar.tsx`, `providers.tsx`, plus extensions to existing `lib/api/` and `lib/hooks/` files.

See `ARCHITECTURE.md` for component boundaries, all new file paths, the full build order, and anti-patterns to avoid.

### Critical Pitfalls

1. **N+1 query cascade on dashboard** — Composing per-blueprint entity count queries naively fires 17+ API requests on dashboard load. Prevention: use the existing `GET /api/v1/blueprints/graph` which already returns entity counts per blueprint, or build a dedicated `/api/v1/dashboard/stats` aggregate endpoint. Design data sourcing before building dashboard components.

2. **Schema-driven form ignores type+format edge cases** — The `PropertyType` × `PropertyFormat` matrix has 30+ combinations; a naive implementation gives plain text inputs to all non-string types. Prevention: build a `(type, format)` component registry first, then implement individual widgets. `array` type requires `useFieldArray`; `object` type requires a JSON editor; `user`/`team` formats need entity-reference pickers.

3. **Credential exposure in integration forms** — API tokens and secrets must be write-only from the UI. Never return credentials in API responses; use a separate "Update Credential" action with immediate form state clear after save. The existing `IntegrationConfigResponse` already excludes credentials — maintain this contract.

4. **Blueprint schema changes break existing entities silently** — The backend `POST /api/v1/blueprints/{id}/schema-changes/dry-run` endpoint returns `affected_count`, `violations`, and `safe_to_apply`. The blueprint editor must call this before allowing save and display the impact. Non-negotiable — do not ship the editor without it.

5. **Optimistic update ghost state** — Using React Query optimistic updates for admin operations causes confusing rollback flashes on failure. Prevention: prefer `invalidateQueries` over optimistic updates for all admin UIs; show loading state on save button instead.

See `PITFALLS.md` for 16 total pitfalls with phase-specific warnings.

## Implications for Roadmap

Based on combined research, the build order is dependency-driven: form infrastructure must precede management UIs; blueprint management must precede entity management; dashboard and search are independent and high-visibility.

### Phase 1: Foundation
**Rationale:** Zero UI work, pure plumbing. Everything else depends on these types, API clients, and form primitives being in place. Can be validated independently with unit tests on API client functions before any page is built.
**Delivers:** All new TypeScript types (integration, blueprint mutations, entity mutations), extended API clients (blueprints, entities, full integrations), shadcn form components installed (form, select, switch, checkbox, alert-dialog, sonner, label, popover, accordion, progress), `<Toaster />` in providers.
**Addresses:** Architecture foundation — Pitfall 10 (mutation pattern established correctly from the start).
**Avoids:** Type inference errors cascading across all subsequent phases.

### Phase 2: Dashboard Home Page
**Rationale:** Highest visibility quick win. Read-only (no mutations needed), so it validates the existing data layer and gives immediate product value. Replaces the bare root redirect that currently defines the "portal" experience.
**Delivers:** Dashboard at `/` with stat cards, sync health overview, recent activity feed, quick action CTAs, blueprint breakdown chart; Home nav link added to sidebar.
**Addresses:** Dashboard features from FEATURES.md.
**Avoids:** Pitfall 3 (N+1 queries — confirm data sourcing from `/api/v1/blueprints/graph` before building); Pitfall 14 (over-polling — set `staleTime: 60000`, `refetchInterval: 60000` from day one).

### Phase 3: Search Page
**Rationale:** Low risk and low complexity since all search logic already exists in the Cmd+K dialog. Promotes a key capability from a hidden keyboard shortcut to a discoverable full page.
**Delivers:** `/search` route with URL-encoded state, blueprint type facet, property-based filters (scoped to selected blueprint, max 5-7 visible), structured/semantic mode toggle, paginated results with relevance score badges on semantic results.
**Addresses:** Dedicated search page and semantic relevance scoring from FEATURES.md.
**Avoids:** Pitfall 6 (mode confusion — unified result rendering, one result list, not two); Pitfall 11 (filter overload — scope to selected blueprint); Pitfall 12 (URL state — use `useSearchParams` from day one).

### Phase 4: Blueprint Management
**Rationale:** Must precede entity management because entity forms are driven by blueprint schemas. Establishes the `useMutation` + `invalidateQueries` pattern that entity and integration phases reuse. The property editor is the hardest UI component in the milestone.
**Delivers:** `/settings/blueprints` list + create/edit/delete; property editor with `useFieldArray`; relation editor with cycle detection warning for CASCADE; schema change dry-run preview before save; Settings nav group in sidebar; automatic sidebar blueprint list updates via query invalidation.
**Addresses:** Blueprint management features and schema change dry-run differentiator from FEATURES.md.
**Avoids:** Pitfall 4 (dry-run required before save — non-negotiable); Pitfall 9 (circular relation cycle detection); Pitfall 13 (unsaved changes warning + route interception).

### Phase 5: Entity Management
**Rationale:** Depends on Phase 4 being complete — entity forms are generated from blueprint schemas and reuse property editor patterns. This is the single highest-complexity UI feature in the milestone.
**Delivers:** Dynamic entity create/edit forms at `/catalog/[blueprintId]/new` and `.../edit`; `buildZodSchema()` utility generating Zod validators from `PropertyDefinition`; `DynamicField` component registry covering all type+format combinations; relation assignment via entity combobox picker; inline 422 error mapping to form fields; Edit/Delete actions on entity detail header.
**Addresses:** Entity management features from FEATURES.md.
**Avoids:** Pitfall 1 (schema drift — include `blueprint.updated_at` in payload, handle 409 Conflict with schema diff); Pitfall 5 (component registry before individual widgets); Pitfall 7 (server is source of truth; parse 422 errors and map to fields); Pitfall 16 (owner picker with autocomplete).

### Phase 6: Integration Management
**Rationale:** Most isolated feature — no other feature depends on it. Benefits from mutation patterns established in Phases 4-5. Requires the most new code (full new API layer, types, hooks, 7 components).
**Delivers:** `/settings/integrations` list with sync health badges; create/edit/delete forms with connector-specific credential fields; full + incremental sync trigger buttons; sync run history table with cursor pagination and time-range filter; mapping configuration view; sync health data wired back into dashboard.
**Addresses:** Integration management features from FEATURES.md.
**Avoids:** Pitfall 2 (write-only credential pattern — separate Update Credential action, immediate state clear); Pitfall 8 (sync run history paginated and time-filtered from day one).

### Phase Ordering Rationale

- Phase 1 before all others: types and API clients are compile-time dependencies; form primitives are runtime dependencies for all management UIs.
- Phases 2-3 before Phases 4-6: both are read-only and validate the data layer before introducing mutation complexity; dashboard has highest business visibility.
- Phase 4 (blueprint management) strictly before Phase 5 (entity management): entity forms are schema-driven — they cannot be built until blueprint schema management is complete and tested.
- Phase 6 (integrations) last: maximum independence; benefits from patterns established in Phases 4-5; sync run polling pattern (Pattern 6) can be verified against the live backend independently.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2 (Dashboard):** Confirm `/api/v1/blueprints/graph` response shape covers all 5 dashboard widget data needs. If `recent entities` data is missing from available endpoints, a new lightweight backend endpoint is required — flag this as a backend task at the start of Phase 2.
- **Phase 5 (Entity Management):** The `user`/`team` format entity-reference pickers require catalog search integration — research the entity combobox pattern against the existing search API and existing Cmd+K component before building `DynamicField`.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** File creation and package installation — no research needed.
- **Phase 3 (Search Page):** All search logic exists in `search-command.tsx`; this is a promotion and extension, not new territory.
- **Phase 4 (Blueprint Management):** CRUD form patterns are well-established with react-hook-form + zod. Dry-run endpoint is documented and tested.
- **Phase 6 (Integration Management):** Standard CRUD + polling pattern; `refetchInterval` with conditional stop is a documented TanStack Query pattern.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All 3 new npm packages verified against current releases (March-April 2026). react-hook-form v7/v8 split is clear — stay on v7. Zod experimental API risk is documented with a concrete mitigation (manual mapping utility). |
| Features | HIGH | Based on direct analysis of Port.io, Backstage, Cortex.io, and OpsLevel reference platforms, plus the existing backend API surface. Feature list maps 1:1 to verified backend endpoints. |
| Architecture | HIGH | Primary source is the existing codebase — all integration points verified against real file paths, API schemas, and router files. No assumptions about what the codebase contains. |
| Pitfalls | HIGH | 16 pitfalls documented with prevention strategies. Most are derived from real codebase constraints (existing schema shapes, API response formats) and validated community patterns (TanStack Query docs, credential security literature). |

**Overall confidence:** HIGH

### Gaps to Address

- **Recent activity endpoint:** `GET /api/v1/entities/recent` may not exist. Workaround is using the search endpoint with `sort=updated_at`, but this needs verification during Phase 2 planning.
- **Integration list response shape normalization:** Backend returns `{ data: [...], cursor: ... }` instead of the standard `{ items: [...], next_cursor: ..., has_more: ... }` pattern. The API client must normalize this. Verify actual response shape before building hooks.
- **Zod `z.fromJSONSchema()` stability:** Marked experimental in Zod 4. The manual `blueprintSchemaToZod()` utility must be built as the primary approach — not a fallback.
- **`user`/`team` format entity-reference pickers:** Need the catalog search API as a lookup. The interaction model (combobox, minimum query length, debounce timing) needs design before Phase 5 implementation. The existing Cmd+K dialog is the closest reference pattern.

## Sources

### Primary (HIGH confidence)
- Existing codebase — all architecture findings verified against real files (`blueprints/router.py`, `entities/router.py`, `integrations/router.py`, `lib/types/`, `lib/hooks/`, `lib/api/`)
- [react-hook-form npm](https://www.npmjs.com/package/react-hook-form) — v7.72.0 latest stable; v8.0.0-beta.1 not production-ready
- [@hookform/resolvers npm](https://www.npmjs.com/package/@hookform/resolvers) — v5.2.2
- [zod npm](https://www.npmjs.com/package/zod) — v3.25.x with zod/v4 subpath
- [recharts npm](https://www.npmjs.com/package/recharts) — v3.8.1, March 2026
- [shadcn/ui Form component](https://ui.shadcn.com/docs/forms/react-hook-form) — built on react-hook-form + zod
- [shadcn/ui Chart component](https://ui.shadcn.com/docs/components/radix/chart) — built on Recharts v3
- [TanStack Query Mutations docs](https://tanstack.com/query/latest/docs/framework/react/guides/mutations) — mutation + invalidation patterns
- [TanStack Query Request Waterfalls](https://tanstack.com/query/v5/docs/react/guides/request-waterfalls) — N+1 query prevention

### Secondary (MEDIUM confidence)
- [Port.io Dashboard docs](https://docs.port.io/customize-pages-dashboards-and-plugins/page/dashboard-page/) — feature expectations for dashboard home
- [Port.io Blueprint Setup docs](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/setup-blueprint/) — property/relation editor patterns
- [Port.io Self-Service Action Forms](https://docs.port.io/actions-and-automations/create-self-service-experiences/setup-ui-for-action/) — dynamic form generation reference
- [Backstage Search docs](https://backstage.io/docs/features/search/getting-started/) — search page UX patterns
- [Backstage Catalog Customization](https://backstage.io/docs/features/software-catalog/catalog-customization/) — faceted filter patterns
- [react-hook-form useFieldArray](https://www.react-hook-form.com/api/usefieldarray/) — dynamic field management
- [Credential Leakage in Frontend Code (Cremit)](https://www.cremit.io/blog/credential-leakage-risks-hiding-in-frontend-code) — write-only credential pattern rationale
- [Faceted Search Best Practices (Fact-Finder)](https://www.fact-finder.com/blog/faceted-search/) — 5-7 facets guideline

### Tertiary (LOW confidence — needs validation during implementation)
- [Zod 4 JSON Schema docs](https://zod.dev/json-schema) — `z.fromJSONSchema()` marked experimental; manual mapping preferred
- [Building Dynamic Forms in React (Smashing Magazine, 2026)](https://www.smashingmagazine.com/2026/03/building-dynamic-forms-react-next-js/) — dynamic form generation patterns
- [react-jsonschema-form v6.x](https://github.com/rjsf-team/react-jsonschema-form) — reference implementation for JSON schema to React form mapping; evaluated but not adopted

---
*Research completed: 2026-04-01*
*Ready for roadmap: yes*
