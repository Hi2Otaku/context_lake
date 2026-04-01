# Domain Pitfalls

**Domain:** Self-service portal UI for Internal Developer Portal (v1.3)
**Researched:** 2026-04-01
**Scope:** Adding dashboard, search page, blueprint/entity/integration management UIs to existing catalog app

---

## Critical Pitfalls

Mistakes that cause rewrites, data loss, or security incidents.

---

### Pitfall 1: Dynamic Form State Drift from Blueprint Schema

**What goes wrong:** The entity creation/edit form is generated from a Blueprint's schema definition at mount time, but the Blueprint can be updated while a user has the form open. The form submits properties that no longer match the current schema -- validation fails server-side, the user loses their work, or worse, stale schema allows invalid data through if client-side validation is the only gate.

**Why it happens:** Blueprint schemas are mutable at runtime (the core design of Context Lake). The existing `BlueprintResponse.schema.properties` dict drives form generation, but there is no mechanism to detect schema changes between form mount and form submit. React Hook Form or similar captures the schema once and renders fields from it.

**Consequences:**
- Silent data corruption if server validation is lenient
- Confusing 422 errors with no indication that the schema changed
- Lost user input on long entity creation forms (especially for blueprints with many properties)

**Prevention:**
- Include `blueprint.updated_at` in the entity creation payload; backend rejects if schema has changed since form was loaded, returning a specific error code (409 Conflict with schema version)
- On 409, re-fetch the blueprint schema and show a diff of what changed, pre-filling values that still apply
- Use `@tanstack/react-query`'s `staleTime` conservatively for blueprint queries (30s max) so the sidebar/header can warn "Blueprint was updated" while the form is open

**Detection:** Users reporting "my form submission failed for no reason" or entity properties that don't match the current blueprint schema.

**Phase relevance:** Entity Management UI -- must be solved before dynamic form generation is built.

---

### Pitfall 2: Credential Exposure in Integration Management UI

**What goes wrong:** The integration management UI displays, logs, or caches API tokens, webhook secrets, or service account credentials in the browser. Common paths: credentials returned in API responses and cached by React Query, credentials visible in browser DevTools network tab, credentials stored in localStorage or sessionStorage for "remember" functionality, Next.js Server Actions inadvertently serializing credential values to the client.

**Why it happens:** The existing `IntegrationConfigResponse` schema already excludes credentials (good), but developers building the edit form naturally want to show "current credential" state -- leading to a "masked credential" endpoint that returns `****` placeholders, which then gets confused with actual CRUD operations. Or the create form stores the typed credential in React state and it persists in React DevTools / memory.

**Consequences:**
- Credential theft via XSS, browser extensions, or shoulder surfing
- Audit compliance failures
- Integration tokens leaked in error reports (Sentry, LogRocket) that capture component state

**Prevention:**
- Credentials are WRITE-ONLY from the UI. Never return them in any API response. Show only "Credential set on [date]" or "Not configured"
- The edit form for credentials should be a separate "Update Credential" action, not part of the main edit form -- this prevents credential values from living in the same form state as non-sensitive fields
- Clear credential input values from React state immediately after successful submission (`form.reset()` on the credential field specifically)
- Never log or serialize form state that includes credential fields to error monitoring
- Use `autocomplete="off"` and `data-1p-ignore` attributes on credential inputs to prevent password managers from capturing integration tokens

**Detection:** Search codebase for credential values in API responses, React Query cache keys containing "credential", localStorage writes from integration pages.

**Phase relevance:** Integration Management UI -- must be the security design constraint before any integration form work begins.

---

### Pitfall 3: N+1 Query Cascade on Dashboard Home Page

**What goes wrong:** The dashboard needs entity counts per blueprint, recent activity across all entity types, sync health per integration, and quick-action context. A naive implementation fires one query per blueprint for counts, one query per integration for sync status, one query for recent entities, etc. With 17 blueprint types and multiple integrations, the dashboard page fires 25+ API requests on load.

**Why it happens:** The existing API is entity-centric (designed for catalog browsing), not dashboard-centric. Each endpoint returns one concern. Developers compose the dashboard from existing hooks (`useBlueprints`, `useEntities` per blueprint, etc.) without realizing the multiplicative effect.

**Consequences:**
- 2-5 second dashboard load times
- Request waterfall: `useBlueprints` must resolve before per-blueprint count queries can fire
- Backend connection pool exhaustion under moderate concurrent users
- Browser HTTP/2 connection limits hit with many small parallel requests

**Prevention:**
- Build a dedicated `/api/v1/dashboard/stats` endpoint that returns all dashboard data in a single query: blueprint counts (one SQL `GROUP BY`), recent activity (one query with `ORDER BY updated_at LIMIT N`), sync health (one query joining integrations + latest sync runs)
- Use `Promise.all` / parallel `useQueries` for any data that genuinely needs separate endpoints
- Set aggressive `staleTime` (60s+) for dashboard stats -- they are summaries, not real-time data
- Avoid per-blueprint count queries; use a single aggregated query

**Detection:** Network tab shows 15+ requests on dashboard load. Dashboard renders in visible "pop-in" stages as queries resolve.

**Phase relevance:** Dashboard -- must design the aggregation API endpoint BEFORE building dashboard components.

---

### Pitfall 4: Blueprint Editor Allows Schema Changes That Break Existing Entities

**What goes wrong:** The blueprint editor UI lets admins add required properties, change property types, or remove properties without showing the impact on existing entities. After saving, existing entities fail validation, search breaks for affected entities, and the catalog shows errors.

**Why it happens:** The backend already has a schema change dry-run endpoint (`SchemaChangeResponse` exists with `total_entities`, `affected_count`, `safe_to_apply`, and `violations` fields), but the UI doesn't surface it. The blueprint edit form treats schema changes like simple field edits -- save and done.

**Consequences:**
- Hundreds of entities become invalid after a schema change
- Cascading failures: Neo4j graph nodes reference properties that no longer exist in the schema
- Users lose trust in the portal when their entities suddenly show errors

**Prevention:**
- The blueprint editor MUST call the dry-run endpoint before allowing save, displaying affected entity count and specific violations
- For breaking changes (type change, new required property without default), show a confirmation dialog with the impact count: "This change will affect 342 entities. 15 entities will fail validation."
- Implement a "migration" step for adding required properties: require a default value that will be applied to existing entities
- Property removal should be soft (mark as deprecated, hide from forms) before hard delete

**Detection:** Backend logs showing bulk validation failures after blueprint updates. Entity list pages showing error badges.

**Phase relevance:** Blueprint Management UI -- the dry-run integration is non-negotiable for the editor.

---

## Moderate Pitfalls

---

### Pitfall 5: Dynamic Form Generation Ignores Property Type Edge Cases

**What goes wrong:** The form generator maps `PropertyType` to React components (string -> input, number -> number input, boolean -> checkbox) but handles `array`, `object`, and format variants (`url`, `email`, `datetime`, `markdown`, `user`, `team`) poorly or not at all. The existing `PropertyType` enum has 5 types, `PropertyFormat` has 6 formats -- that is 30 potential type+format combinations, most of which get a plain text input by default.

**Prevention:**
- Build a component registry mapping `(type, format)` tuples to specific form components BEFORE building individual components. The registry pattern prevents ad-hoc if/else chains
- `array` type needs `useFieldArray` from React Hook Form -- not a simple input. Decide upfront: is it a tag input, a repeatable group, or a JSON editor?
- `object` type is the hardest -- recursive form generation or a JSON editor. Start with a JSON editor (Monaco/CodeMirror) and add structured sub-forms later
- `enum` properties should render as select/radio, not free text
- `markdown` format needs a markdown editor component (not a plain textarea)
- `user` and `team` formats need entity-reference pickers that search the catalog, not free text

**Detection:** Users entering free text into fields that should be constrained. Entity properties stored as strings when they should be structured.

**Phase relevance:** Entity Management UI -- design the component registry in the first iteration, then build individual components incrementally.

---

### Pitfall 6: Search Page Combines Structured and Semantic Modes Badly

**What goes wrong:** The search page offers both structured search (ILIKE filters) and semantic search (vector similarity) but the UX for switching between them is confusing. Filters applied in structured mode don't carry over to semantic mode. Results look different (structured returns paginated `EntityResponse`, semantic returns `SemanticSearchResult` with scores). Users don't understand why the same query returns different results in different modes.

**Why it happens:** The existing API has two separate endpoints (`/entities/search` and `/entities/semantic-search`) with different request/response shapes (`SearchRequest` vs `SemanticSearchRequest`). The temptation is to build two separate search UIs behind a toggle.

**Prevention:**
- Default to structured search for filter-heavy workflows, semantic for natural language queries. Auto-detect: if the query contains filter syntax or is very short, use structured; if it reads like a sentence, use semantic
- Unify the results display: both modes should render the same entity card/row component. Semantic results can show a relevance score badge, but the layout should be identical
- Faceted filters should work in BOTH modes -- semantic search results can be post-filtered by blueprint type, owner, etc. client-side or via a combined backend endpoint
- Do NOT show two separate result lists side by side -- pick one mode and show those results
- URL-encode search state (`?q=...&mode=structured&blueprint=...`) so searches are shareable and back-button works

**Detection:** Users always using one mode and never the other. Support requests about "search doesn't find X" because they were in the wrong mode.

**Phase relevance:** Search Page -- design the unified search experience before building the page.

---

### Pitfall 7: Form Validation Mismatch Between Client and Server

**What goes wrong:** Dynamic forms implement validation from the blueprint schema on the client but don't match server-side validation exactly, or vice versa. Client says valid, server rejects. Or client is too strict (blocking valid inputs) because it interprets the schema differently than the backend Pydantic validators.

**Why it happens:** The backend uses Pydantic `PropertyDefinition` with `type`, `format`, `enum`, and the `SchemaDefinition.required` list. The frontend must generate equivalent Zod/Yup schemas at runtime. Subtle divergences accumulate: the backend accepts empty strings, the frontend blocks them; the backend coerces `"123"` to a number, the frontend does not.

**Prevention:**
- Server-side validation is the source of truth. Client-side validation is a UX optimization, not a security measure
- Derive client-side validation rules from the same blueprint schema the server uses. The `required` array and `PropertyDefinition` constraints (type, format, enum) must map to Zod schemas generated at runtime
- For `format` variants (url, email, datetime), use the same regex patterns on both sides. Define them once and share
- Always handle server-side 422 errors gracefully: parse the `detail` response and map violations back to specific form fields
- Test with edge cases: empty strings vs null, 0 vs false, empty arrays vs missing property

**Detection:** Users can submit forms that the server rejects, or forms block valid inputs that the API would accept.

**Phase relevance:** Entity Management UI -- must be addressed alongside Pitfall 5 (form generation).

---

### Pitfall 8: Integration Run History Table Becomes a Performance Bottleneck

**What goes wrong:** The sync run history table loads all historical runs for an integration, with no pagination or time-window filtering. With integrations running every 15 minutes, each integration accumulates thousands of run records within weeks. The table query slows down, the UI becomes sluggish, and the page takes seconds to load.

**Prevention:**
- Paginate sync run history from day one. Default to showing the last 20 runs with cursor-based pagination
- Add a time-range filter (last 24h, last 7d, last 30d) that becomes the primary navigation pattern
- Backend: ensure `sync_runs` table has an index on `(integration_id, created_at DESC)`
- For the "current sync status" indicator on the integration card, use a separate lightweight query (or include `latest_run` in the `IntegrationConfigResponse`) instead of querying the full history

**Detection:** Integration management page load time increasing over weeks of operation.

**Phase relevance:** Integration Management UI -- design pagination into the sync run API from the start.

---

### Pitfall 9: Relation Editor in Blueprint Form Creates Circular Dependencies

**What goes wrong:** The blueprint editor allows creating relations between blueprints, but doesn't prevent circular relation chains (A -> B -> C -> A) with `on_delete: CASCADE`. This creates infinite loops in cascade deletion. Self-referential relations (blueprint points to itself) ARE valid (e.g., "service depends-on service") but `on_delete: CASCADE` on self-referential relations causes recursive deletion of the entire chain.

**Prevention:**
- Before saving a new relation, validate on the backend that it doesn't create a circular dependency in the `on_delete: CASCADE` chain
- Self-referential relations with `on_delete: CASCADE` should be blocked or require explicit confirmation
- The relation editor UI should show a mini dependency graph preview so users can see the impact of adding a relation
- Default `on_delete` to `RESTRICT` (which the backend already does) and make `CASCADE` require explicit opt-in with a warning in the UI

**Detection:** Cascade deletion errors, stack overflow in recursive relation resolution, or entities that can never be deleted.

**Phase relevance:** Blueprint Management UI -- relation editor must include cycle detection.

---

### Pitfall 10: Optimistic Updates Cause Ghost State on Mutation Failures

**What goes wrong:** The UI uses React Query's optimistic updates for entity/blueprint mutations (update the cache immediately, roll back on error). When a mutation fails (network error, validation error, concurrent modification), the UI briefly shows the updated state, then reverts -- causing a confusing flash. Worse, if the rollback logic has bugs, the cache ends up in an inconsistent state showing data that doesn't exist on the server.

**Prevention:**
- Do NOT use optimistic updates for create operations (entity create, blueprint create). The server assigns IDs and timestamps -- optimistic creates require guessing these
- For updates, prefer `invalidateQueries` over optimistic updates unless the latency is genuinely unacceptable (it rarely is for admin UIs)
- If optimistic updates are used, always implement `onError` rollback AND `onSettled` invalidation as a safety net
- Show a loading indicator on the save button rather than optimistically updating the page content -- admin UIs prioritize correctness over speed

**Detection:** Stale data appearing in entity lists after failed mutations. Users reporting "I saved but it didn't stick."

**Phase relevance:** All management UIs -- establish the mutation pattern early (first phase of UI work).

---

### Pitfall 11: Faceted Search with Too Many Dynamic Filters

**What goes wrong:** The search page generates faceted filters from ALL blueprint properties across ALL blueprint types. With 17 blueprints and varying property schemas, the filter sidebar becomes an overwhelming wall of 50+ filter options. Most filters are irrelevant to any given search context.

**Why it happens:** The dynamic schema means filters cannot be hardcoded -- they must be generated from blueprint schemas. Without scoping, every property becomes a potential filter.

**Prevention:**
- Scope filters to the currently selected blueprint type. No blueprint selected = show only common filters (owner, created_at, updated_at)
- Limit visible facets to 5-7 per context, with a "More filters" expansion
- Prioritize filters by usage: frequently applied filters appear first
- Update filter counts asynchronously after each filter application so users see how many results each filter value produces
- Response times for filter updates must stay under 200ms -- pre-compute counts if needed

**Detection:** Users ignoring the filter sidebar entirely. Filter panel taking up more screen space than search results.

**Phase relevance:** Search Page -- filter scoping must be designed before the filter UI is built.

---

## Minor Pitfalls

---

### Pitfall 12: URL State Not Preserved for Filters and Pagination

**What goes wrong:** Users apply filters on the search page or navigate to page 3 of an entity list, then share the URL or use the back button. The page reloads with default state because filter/pagination state lives only in React state, not in the URL.

**Prevention:**
- Store search query, active filters, pagination cursor, sort order, and view mode (table/card) in URL search params from the start using `useSearchParams` (Next.js) or a URL state management library like `nuqs`
- This is a "build it right the first time" concern -- retrofitting URL state onto an existing page with local state is painful and bug-prone

**Phase relevance:** Search Page, all list pages -- implement URL state synchronization in the first iteration.

---

### Pitfall 13: Blueprint Property Editor Loses Unsaved Changes on Navigation

**What goes wrong:** A user is editing a blueprint's schema (adding properties, editing relations), accidentally clicks a sidebar link, and loses all changes. No "unsaved changes" warning, no autosave.

**Prevention:**
- Implement `beforeunload` event handler and Next.js route change interception for pages with dirty form state
- Consider auto-saving drafts to `sessionStorage` for the blueprint editor (it has the most complex form state)
- Show a visual "unsaved changes" indicator (dot on the save button, banner) so users know their state

**Phase relevance:** Blueprint Management UI.

---

### Pitfall 14: Dashboard Polling Interval Too Aggressive

**What goes wrong:** The dashboard polls for updated stats every 5 seconds "for real-time feel." This generates unnecessary backend load, and the stats (entity counts, sync health) don't actually change that frequently. With 50 concurrent dashboard viewers, the backend handles 600 extra requests per minute for data that changes once every few minutes.

**Prevention:**
- Dashboard stats: `refetchInterval: 60000` (60 seconds) is sufficient. Sync status: 30 seconds max
- Use SSE (Server-Sent Events) for sync status if true real-time is needed -- FastAPI already supports SSE via `StreamingResponse`
- Never poll more frequently than the data actually changes
- Set `staleTime` equal to or slightly less than `refetchInterval` to prevent unnecessary refetches on component remount

**Phase relevance:** Dashboard.

---

### Pitfall 15: Modal Dialogs for Everything Instead of Inline Editing or Dedicated Pages

**What goes wrong:** Every create/edit action opens a modal dialog. Modals stack when creating an entity that requires creating a relation that requires looking up a target entity. The user gets lost in nested modals.

**Prevention:**
- Use modals only for simple confirmations (delete, trigger sync) and quick actions
- Entity and blueprint create/edit should be dedicated pages with full-screen forms, not modals
- Relation assignment should use a command palette / combobox pattern (like the existing Cmd+K search), not a modal with a nested entity picker

**Phase relevance:** All management UIs -- establish the navigation pattern early.

---

### Pitfall 16: Entity Owner Field Treated as Free Text

**What goes wrong:** The entity `owner` field is `list[str]` -- the form renders a free text input where users type arbitrary strings. There's no validation that owners are real users, no autocomplete from existing users, and no way to find "all entities owned by me."

**Prevention:**
- Build an owner picker component that autocompletes from the user list (or a combined user+team search)
- At minimum, provide autocomplete suggestions from previously used owner values
- The `user` and `team` format types in `PropertyFormat` should inform the component rendering for owner-like fields

**Phase relevance:** Entity Management UI.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Dashboard | N+1 query cascade (Pitfall 3) | Build aggregation API endpoint before UI |
| Dashboard | Over-polling (Pitfall 14) | Set `staleTime` and `refetchInterval` conservatively from day one |
| Search Page | Mode confusion (Pitfall 6) | Design unified search UX before building, unify result rendering |
| Search Page | Non-persistent URL state (Pitfall 12) | Use URL search params from the start |
| Search Page | Filter overload (Pitfall 11) | Scope filters to selected blueprint, limit to 5-7 visible facets |
| Blueprint Management | Breaking schema changes (Pitfall 4) | Integrate dry-run endpoint into save flow, require it before save |
| Blueprint Management | Circular relations (Pitfall 9) | Add cycle detection to relation editor, warn on CASCADE |
| Blueprint Management | Lost changes (Pitfall 13) | Add unsaved-changes protection and route change interception |
| Entity Management | Schema drift (Pitfall 1) | Include schema version in submissions, handle 409 Conflict |
| Entity Management | Form type edge cases (Pitfall 5) | Build component registry before individual components |
| Entity Management | Validation mismatch (Pitfall 7) | Server is source of truth; generate client validators from blueprint schema |
| Entity Management | Owner as free text (Pitfall 16) | Build owner picker with autocomplete |
| Integration Management | Credential exposure (Pitfall 2) | Write-only credential pattern, separate credential update flow |
| Integration Management | Run history performance (Pitfall 8) | Paginate and time-filter from day one |
| All UIs | Mutation pattern (Pitfall 10) | Prefer `invalidateQueries` over optimistic updates for admin UIs |
| All UIs | Modal nesting (Pitfall 15) | Full pages for complex forms, modals only for confirmations |

---

## Sources

- [react-jsonschema-form](https://github.com/rjsf-team/react-jsonschema-form) -- reference implementation for JSON schema to React form mapping
- [Building Dynamic Forms in React (Smashing Magazine, 2026)](https://www.smashingmagazine.com/2026/03/building-dynamic-forms-react-next-js/)
- [Port.io State of IDPs 2025](https://www.port.io/state-of-internal-developer-portals) -- adoption rates, customization complexity
- [Port vs Backstage comparison (InfraCloud)](https://www.infracloud.io/blogs/port-vs-backstage-idp-comparison/) -- self-service limitations, fixed data model pitfalls
- [TanStack Query: Request Waterfalls](https://tanstack.com/query/v5/docs/react/guides/request-waterfalls) -- official docs on preventing query waterfalls
- [TanStack Query: Query Invalidation](https://tanstack.com/query/v5/docs/framework/react/guides/query-invalidation) -- mutation and invalidation patterns
- [Credential Leakage in Frontend Code (Cremit)](https://www.cremit.io/blog/credential-leakage-risks-hiding-in-frontend-code) -- frontend credential security
- [Frontend Security 2025 (Evrone)](https://evrone.com/blog/frontend-security-2025) -- localStorage vulnerabilities, source map leakage
- [Faceted Search Best Practices (Fact-Finder)](https://www.fact-finder.com/blog/faceted-search/) -- filter UX patterns and pitfalls
- [15 Filter UI Patterns 2025 (Bricx Labs)](https://bricxlabs.com/blogs/universal-search-and-filters-ui) -- 5-7 facets guideline, async updates
- [React Hook Form: useFieldArray](https://www.react-hook-form.com/api/usefieldarray/) -- dynamic field management patterns
- [SSE vs WebSockets vs Polling (dev.to, 2025)](https://dev.to/haraf/server-sent-events-sse-vs-websockets-vs-long-polling-whats-best-in-2025-5ep8) -- real-time communication tradeoffs
- [Cache Invalidation Patterns for TanStack Query (dev.to)](https://dev.to/ignasave/we-kept-breaking-cache-invalidation-in-tanstack-query-so-we-stopped-managing-it-manually-47k2) -- generated cache key strategy
- Existing codebase analysis: `BlueprintResponse`, `EntityCreate`, `IntegrationConfigResponse`, `SchemaChangeResponse`, `SearchRequest`, `SemanticSearchRequest` schemas
