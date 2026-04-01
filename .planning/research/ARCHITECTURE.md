# Architecture Patterns

**Domain:** Self-service portal UI features for Internal Developer Portal (v1.3)
**Researched:** 2026-04-01
**Confidence:** HIGH (all integration points verified against existing codebase)

## Existing Architecture Summary

The frontend is a Next.js 15 App Router application with a clean, consistent layered architecture:

```
app/                          # File-based routing (pages)
components/{feature}/         # Feature-scoped components
components/ui/                # shadcn/ui primitives (20 installed)
components/layout/            # Shell: sidebar, topbar
lib/api/                      # Thin API client functions (fetch wrappers)
lib/hooks/                    # React Query hooks (one per domain)
lib/types/                    # TypeScript interfaces matching backend Pydantic schemas
lib/utils/                    # Shared utilities
```

**Established patterns:**
- `apiClient<T>(path, options)` -- single fetch wrapper with auth token injection
- Read-only hooks: `useQuery` for single items, `useInfiniteQuery` for paginated lists
- Pages are `"use client"` with hooks for data fetching; no Server Components for data
- shadcn/ui components copied into `components/ui/` (not npm dependency)
- Sidebar nav driven by `navItems` array + blueprint list from `useBlueprints()`
- Root layout: `Providers > TooltipProvider > SidebarProvider > AppSidebar + SidebarInset`
- API proxy via Next.js rewrites: `/api/v1/*` -> `localhost:8000/api/v1/*`

**What exists today (read-only):**
- `/catalog` -- entity list with blueprint filter, table/card toggle, cursor pagination
- `/catalog/[blueprintId]/[identifier]` -- entity detail with properties/relations/graph tabs
- `/data-model` -- blueprint relationship graph visualization
- Cmd+K search dialog (semantic + structured modes)
- Root `/` redirects to `/catalog`

**What does NOT exist (needed for v1.3):**
- Any mutation hooks (no `useMutation` anywhere in the codebase)
- Any form components (no Form, Select, Switch, Checkbox, AlertDialog in shadcn/ui)
- Any dashboard/home page (root redirects to catalog)
- Any dedicated search page (only Cmd+K dialog)
- Any management UIs for blueprints, entities, or integrations
- No toast/notification system for mutation feedback
- No integration API client functions on the frontend

## Recommended Architecture

### New Pages (App Router)

| Route | Purpose | Key Data |
|-------|---------|----------|
| `/` (replace redirect) | Dashboard home | Aggregate stats, recent activity, sync health |
| `/search` | Dedicated search page | Faceted filters, mode toggle, paginated results |
| `/settings/blueprints` | Blueprint list + management | CRUD operations |
| `/settings/blueprints/new` | Blueprint creation form | Schema editor, relation editor |
| `/settings/blueprints/[identifier]/edit` | Blueprint edit form | Schema change dry-run |
| `/settings/integrations` | Integration list + management | Status, sync triggers |
| `/settings/integrations/new` | Integration creation form | Connector config, credentials |
| `/settings/integrations/[identifier]` | Integration detail | Config, mappings, sync history |
| `/catalog/[blueprintId]/new` | Entity creation form | Dynamic form from blueprint schema |
| `/catalog/[blueprintId]/[identifier]/edit` | Entity edit form | Dynamic form from blueprint schema |

**Routing rationale:** Management pages go under `/settings/` to separate admin-level operations from catalog browsing. Entity create/edit stays under `/catalog/` because it is a natural extension of the browsing flow. This mirrors Port.io's UX pattern where data model and integration management live in settings, but entity CRUD is inline with the catalog.

### Component Boundaries

| Component | Responsibility | Communicates With |
|-----------|---------------|-------------------|
| **Dashboard** | | |
| `dashboard/stat-card.tsx` | Single metric display (count, label, icon) | Props only |
| `dashboard/stats-grid.tsx` | Grid of stat cards for entity/blueprint counts | `useDashboardStats()` |
| `dashboard/recent-activity.tsx` | Recent entity changes list | `useRecentEntities()` |
| `dashboard/sync-health.tsx` | Integration sync status summary | `useIntegrations()` |
| `dashboard/quick-actions.tsx` | CTA buttons to common actions | Router navigation |
| **Search Page** | | |
| `search/search-page-filters.tsx` | Faceted filter sidebar (blueprint type, property filters) | Parent state via props |
| `search/search-mode-toggle.tsx` | Semantic vs structured toggle | Parent state via props |
| `search/search-results-list.tsx` | Paginated results with entity cards | `useSearchEntities()`, `useSemanticSearch()` |
| **Blueprint Management** | | |
| `blueprints/blueprint-list.tsx` | Table of blueprints with actions column | `useBlueprints()` |
| `blueprints/blueprint-form.tsx` | Create/edit form shell | `useCreateBlueprint()`, `useUpdateBlueprint()` |
| `blueprints/property-editor.tsx` | Add/edit/remove properties from schema | Parent form state via `useFieldArray` |
| `blueprints/relation-editor.tsx` | Add/edit/remove relations | Parent form state, `useBlueprints()` for target picker |
| `blueprints/schema-change-preview.tsx` | Dry-run impact display before applying edits | `useBlueprintDryRun()` |
| `blueprints/delete-blueprint-dialog.tsx` | Confirm deletion with AlertDialog | `useDeleteBlueprint()` |
| **Entity Management** | | |
| `entities/entity-form.tsx` | Dynamic form driven by blueprint schema | `useCreateEntity()`, `useUpdateEntity()` |
| `entities/dynamic-field.tsx` | Renders correct input based on property type/format | Props (type, format, value, onChange) |
| `entities/owner-field.tsx` | Multi-value owner input | Props |
| `entities/delete-entity-dialog.tsx` | Confirm entity deletion | `useDeleteEntity()` |
| **Integration Management** | | |
| `integrations/integration-list.tsx` | Table of integrations with status indicators | `useIntegrations()` |
| `integrations/integration-form.tsx` | Create/edit integration config | `useCreateIntegration()`, `useUpdateIntegration()` |
| `integrations/connector-type-picker.tsx` | Select connector type (gitlab, github, kubernetes) | Props |
| `integrations/credentials-form.tsx` | Connector-specific credential inputs | Parent form state |
| `integrations/sync-controls.tsx` | Trigger full/incremental sync buttons | `useTriggerSync()` |
| `integrations/sync-run-history.tsx` | Table of past sync runs with status badges | `useSyncRuns()` |
| `integrations/mapping-editor.tsx` | View/edit JQ mappings for integration | `useMappings()` |

### Data Flow

#### Current (Read-Only)

```
Page -> useQuery hook -> API client fn -> fetch(/api/v1/...) -> FastAPI
                                                                    |
Page <- React Query cache <- response JSON <-----------------------+
```

#### New (Read + Write)

```
Form Component -> useMutation hook -> API client fn -> fetch(POST/PUT/DELETE) -> FastAPI
       |                  |                                                         |
       |                  +-- onSuccess: invalidateQueries() ---------------------->+
       |                  +-- onSuccess: toast("Created successfully")
       |                  +-- onError: toast.error(error.message)
       |
Form state <-- react-hook-form (useForm) <-- defaultValues from useQuery
```

**Key addition: Mutation + Invalidation pattern.** Every write operation invalidates the relevant query cache so list views update immediately without manual refetching. The sidebar blueprint list updates automatically because it uses the same `["blueprints"]` query key.

### New API Client Functions

**File: `lib/api/blueprints.ts` (extend existing -- add 3 functions)**

```typescript
export async function createBlueprint(data: BlueprintCreate): Promise<BlueprintResponse> {
  return apiClient<BlueprintResponse>("/blueprints", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateBlueprint(
  identifier: string, data: BlueprintUpdate, dryRun?: boolean
): Promise<BlueprintResponse | SchemaChangeResponse> {
  const qs = dryRun ? "?dry_run=true" : "";
  return apiClient(`/blueprints/${identifier}${qs}`, {
    method: "PUT",
    body: JSON.stringify(data),
  });
}

export async function deleteBlueprint(identifier: string): Promise<void> {
  return apiClient(`/blueprints/${identifier}`, { method: "DELETE" });
}
```

**File: `lib/api/entities.ts` (extend existing -- add 3 functions)**

```typescript
export async function createEntity(
  blueprintId: string, data: EntityCreate
): Promise<EntityResponse> {
  return apiClient<EntityResponse>(`/blueprints/${blueprintId}/entities`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export async function updateEntity(
  blueprintId: string, identifier: string, data: EntityUpdate
): Promise<EntityResponse> {
  return apiClient<EntityResponse>(
    `/blueprints/${blueprintId}/entities/${identifier}`,
    { method: "PUT", body: JSON.stringify(data) }
  );
}

export async function deleteEntity(
  blueprintId: string, identifier: string
): Promise<void> {
  return apiClient(`/blueprints/${blueprintId}/entities/${identifier}`, {
    method: "DELETE",
  });
}
```

**File: `lib/api/integrations.ts` (NEW -- 12 functions)**

Maps 1:1 to the backend `integrations/router.py` endpoints:

```typescript
export async function listIntegrations(cursor?: string, limit?: number): Promise<...>
export async function getIntegration(identifier: string): Promise<IntegrationConfig>
export async function createIntegration(data: IntegrationCreate): Promise<IntegrationConfig>
export async function updateIntegration(identifier: string, data: IntegrationUpdate): Promise<IntegrationConfig>
export async function deleteIntegration(identifier: string): Promise<void>
export async function triggerFullSync(identifier: string): Promise<SyncTriggerResponse>
export async function triggerIncrementalSync(identifier: string): Promise<SyncTriggerResponse>
export async function listSyncRuns(identifier: string, cursor?: string, limit?: number): Promise<...>
export async function getSyncRun(identifier: string, runId: string): Promise<SyncRun>
export async function listMappings(identifier: string): Promise<MappingConfig[]>
export async function createMapping(data: MappingCreate): Promise<MappingConfig>
export async function deleteMapping(mappingId: string): Promise<void>
```

**Note on response shape:** The backend integration list endpoint returns `{ data: [...], cursor: ... }` instead of the standard `{ items: [...], next_cursor: ..., has_more: ... }` used by blueprint/entity endpoints. The API client function should normalize this to match the frontend `PaginatedResponse<T>` type for consistency.

### New Type Definitions

**File: `lib/types/integration.ts` (NEW)**

```typescript
export interface IntegrationConfig {
  id: string;
  identifier: string;
  title: string;
  connector_type: string;
  target_blueprint_id: string | null;
  schedule: string | null;
  enabled: boolean;
  priority: number;
  sync_state: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface IntegrationCreate {
  identifier: string;
  title: string;
  connector_type: string;
  target_blueprint_id?: string;
  credentials?: Record<string, unknown>;
  schedule?: string;
  enabled?: boolean;
  priority?: number;
}

export interface IntegrationUpdate {
  title?: string;
  credentials?: Record<string, unknown>;
  schedule?: string;
  enabled?: boolean;
}

export interface SyncRun {
  id: string;
  integration_id: string;
  status: string;  // "pending" | "running" | "completed" | "failed"
  sync_type: string;  // "full" | "incremental"
  started_at: string | null;
  completed_at: string | null;
  entities_processed: number;
  entities_created: number;
  entities_updated: number;
  errors: Record<string, unknown>;
  created_at: string;
}

export interface SyncTriggerResponse {
  sync_run_id: string;
  status: string;
}

export interface MappingConfig {
  id: string;
  integration_id: string | null;
  connector_type: string;
  source_kind: string;
  jq_expression: string;
  target_blueprint_id: string | null;
  sample_input: Record<string, unknown> | null;
  sample_output: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface MappingCreate {
  connector_type: string;
  source_kind: string;
  jq_expression: string;
  integration_id?: string;
  target_blueprint_id?: string;
  sample_input?: Record<string, unknown>;
}
```

**File: `lib/types/blueprint.ts` (extend existing -- add 3 interfaces)**

```typescript
export interface BlueprintCreate {
  identifier: string;
  title: string;
  icon?: string;
  description?: string;
  schema: BlueprintSchema;
  relations: Record<string, BlueprintRelation>;
}

export interface BlueprintUpdate {
  title?: string;
  icon?: string;
  description?: string;
  schema?: BlueprintSchema;
  relations?: Record<string, BlueprintRelation>;
}

export interface SchemaChangeResponse {
  total_entities: number;
  affected_count: number;
  safe_to_apply: boolean;
  violations: Array<Record<string, unknown>>;
}
```

**File: `lib/types/entity.ts` (extend existing -- add 2 interfaces)**

```typescript
export interface EntityCreate {
  identifier: string;
  title: string;
  owner: string[];
  properties: Record<string, unknown>;
}

export interface EntityUpdate {
  title?: string;
  owner?: string[];
  properties?: Record<string, unknown>;
}
```

### New Hooks

**File: `lib/hooks/use-blueprints.ts` (extend existing -- add 4 hooks)**

```typescript
export function useCreateBlueprint() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createBlueprint,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["blueprints"] }),
  });
}

export function useUpdateBlueprint(identifier: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: BlueprintUpdate) => updateBlueprint(identifier, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["blueprints"] });
      queryClient.invalidateQueries({ queryKey: ["blueprint", identifier] });
    },
  });
}

export function useBlueprintDryRun(identifier: string) {
  return useMutation({
    mutationFn: (data: BlueprintUpdate) => updateBlueprint(identifier, data, true),
  });
}

export function useDeleteBlueprint() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: deleteBlueprint,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["blueprints"] }),
  });
}
```

**File: `lib/hooks/use-entities.ts` (extend existing -- add 3 hooks)**

```typescript
export function useCreateEntity(blueprintId: string) { ... }
export function useUpdateEntity(blueprintId: string, identifier: string) { ... }
export function useDeleteEntity(blueprintId: string) { ... }
// Each follows same pattern: useMutation + invalidateQueries(["entities", blueprintId])
```

**File: `lib/hooks/use-integrations.ts` (NEW -- 10 hooks)**

```typescript
export function useIntegrations() { ... }           // useInfiniteQuery, queryKey: ["integrations"]
export function useIntegration(identifier: string) { ... }  // useQuery, queryKey: ["integration", identifier]
export function useCreateIntegration() { ... }      // useMutation + invalidate ["integrations"]
export function useUpdateIntegration(id: string) { ... }  // useMutation + invalidate both
export function useDeleteIntegration() { ... }      // useMutation + invalidate ["integrations"]
export function useTriggerSync(identifier: string) { ... }  // useMutation + invalidate ["sync-runs", identifier]
export function useSyncRuns(identifier: string) { ... }  // useInfiniteQuery, queryKey: ["sync-runs", identifier]
export function useMappings(identifier: string) { ... }  // useQuery, queryKey: ["mappings", identifier]
export function useCreateMapping() { ... }          // useMutation + invalidate ["mappings", ...]
export function useDeleteMapping(integrationId: string) { ... }  // useMutation + invalidate ["mappings", ...]
```

**File: `lib/hooks/use-dashboard.ts` (NEW -- 1 composite hook)**

```typescript
export function useDashboardStats() {
  // Composes from existing endpoints -- no new backend endpoint needed
  const blueprints = useBlueprints();  // reuses existing hook
  const integrations = useIntegrations();  // new hook
  // Recent entities: use searchEntities with sort by updated_at
  // Returns: { totalBlueprints, totalEntities, entityCountsByType, recentEntities, integrationHealth }
}
```

### New shadcn/ui Components Needed

| Component | Why Needed | Used By |
|-----------|-----------|---------|
| `form` | react-hook-form + zod integration layer | All create/edit forms |
| `select` | Dropdown selects (connector type, property type, target blueprint) | Blueprint form, integration form, dynamic fields |
| `switch` | Boolean toggles (enabled flag, required flag) | Integration form, property editor, dynamic fields |
| `checkbox` | Multi-select in required fields array | Blueprint property editor |
| `alert-dialog` | Destructive action confirmation | Delete dialogs |
| `sonner` | Toast notifications for mutation feedback | All mutation operations |
| `label` | Form field labels | All forms |
| `popover` | Filter dropdowns on search page | Search page filters |
| `accordion` | Collapsible property/relation sections in forms | Blueprint form editors |
| `progress` | Sync progress indicator | Sync run status display |

**Installation command:**
```bash
npx shadcn@latest add form select switch checkbox alert-dialog sonner label popover accordion progress
```

This automatically installs `react-hook-form`, `@hookform/resolvers`, and `zod` as npm dependencies.

### Additional npm Dependencies

No additional manual installs beyond what `shadcn add form` brings. The existing stack (TanStack Query 5, TanStack Table 8, lucide-react) covers all other needs.

## Patterns to Follow

### Pattern 1: Mutation Hook with Cache Invalidation and Toast

**What:** Every write operation uses the same `useMutation` + `invalidateQueries` + toast pattern.
**When:** All CRUD operations across all management UIs.

```typescript
export function useCreateBlueprint() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: BlueprintCreate) => createBlueprint(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["blueprints"] });
      toast.success("Blueprint created");
    },
    onError: (error: Error) => {
      toast.error(error.message);
    },
  });
}
```

**Why:** Matches existing read-only hook style. `invalidateQueries` ensures stale data is refetched globally without prop drilling refresh callbacks. Toast feedback is co-located with the mutation for consistency across all features.

### Pattern 2: Dynamic Form from Blueprint Schema

**What:** Entity create/edit forms generate Zod validation schemas at runtime from the blueprint's property definitions.
**When:** Entity creation and editing pages.

```typescript
function buildZodSchema(blueprint: BlueprintResponse): z.ZodObject<any> {
  const shape: Record<string, z.ZodTypeAny> = {};
  for (const [key, prop] of Object.entries(blueprint.schema.properties)) {
    switch (prop.type) {
      case "string":
        let field = z.string();
        if (prop.enum) field = z.enum(prop.enum as [string, ...string[]]);
        shape[key] = blueprint.schema.required.includes(key)
          ? field.min(1) : field.optional();
        break;
      case "number":
        shape[key] = blueprint.schema.required.includes(key)
          ? z.number() : z.number().optional();
        break;
      case "boolean":
        shape[key] = z.boolean().default(prop.default ?? false);
        break;
      case "array":
        shape[key] = z.array(z.unknown());
        break;
      case "object":
        shape[key] = z.record(z.unknown());
        break;
    }
  }
  return z.object(shape);
}
```

**Why:** Blueprints define entity structure at runtime. Static forms are impossible. Building Zod schemas dynamically gives frontend validation that mirrors backend validation without duplicating logic. The `useMemo` on the Zod schema prevents re-building on every render.

### Pattern 3: Dynamic Field Renderer

**What:** A single component that renders the correct input widget based on property type and format.
**When:** Entity forms, and potentially blueprint default value editors.

```typescript
function DynamicField({ name, property, control }: DynamicFieldProps) {
  switch (property.type) {
    case "string":
      if (property.format === "markdown") return <Textarea .../>;
      if (property.format === "url") return <Input type="url" .../>;
      if (property.enum) return <Select .../>;
      return <Input type="text" .../>;
    case "number": return <Input type="number" .../>;
    case "boolean": return <Switch .../>;
    case "array": return <TagInput .../>;  // custom: comma-separated to array
    case "object": return <Textarea .../>;  // JSON input with parse validation
  }
}
```

### Pattern 4: Sidebar Navigation Extension

**What:** Add Home link and Settings section to existing sidebar.
**When:** Phase 2 (dashboard) and Phase 4/6 (settings pages).

```typescript
// app-sidebar.tsx -- updated navItems
const navItems = [
  { title: "Home", href: "/", icon: Home },           // NEW
  { title: "Catalog", href: "/catalog", icon: LayoutGrid },
  { title: "Data Model", href: "/data-model", icon: GitFork },
  { title: "Search", href: "/search", icon: Search },
];

const settingsItems = [                                 // NEW group
  { title: "Blueprints", href: "/settings/blueprints", icon: Blocks },
  { title: "Integrations", href: "/settings/integrations", icon: Plug },
];
```

Render `settingsItems` in a second `SidebarGroup` with "Settings" label. This separates browse (top) from manage (bottom).

### Pattern 5: Optimistic Sidebar Updates

**What:** Sidebar blueprint list updates automatically when blueprints are created/deleted.
**When:** Blueprint management operations.
**Why it works for free:** The sidebar already calls `useBlueprints()` with query key `["blueprints"]`. Mutation hooks invalidate this key on success. React Query re-fetches, sidebar re-renders. Zero additional code needed.

### Pattern 6: Sync Run Polling

**What:** After triggering a sync, poll the sync run status until completion.
**When:** Integration management -- sync controls.

```typescript
export function useSyncRunStatus(identifier: string, runId: string | null) {
  return useQuery({
    queryKey: ["sync-run", identifier, runId],
    queryFn: () => getSyncRun(identifier, runId!),
    enabled: !!runId,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "completed" || status === "failed") return false;
      return 3000;  // Poll every 3 seconds while pending/running
    },
  });
}
```

**Why:** Sync runs are async (Celery or inline). The frontend must poll to show progress. React Query's `refetchInterval` with a conditional function auto-stops polling once the run reaches a terminal state.

## Anti-Patterns to Avoid

### Anti-Pattern 1: Server Actions for Mutations

**What:** Using Next.js Server Actions (`"use server"`) for write operations.
**Why bad:** The app uses client-side React Query for all data fetching. Server Actions bypass the React Query cache, causing stale UI. The API proxy pattern already handles authentication. Introducing a second data flow creates inconsistency.
**Instead:** All mutations through `apiClient()` + React Query `useMutation`.

### Anti-Pattern 2: Prop-Drilling Refresh Callbacks

**What:** Passing `onSuccess={() => refetch()}` callbacks through component trees after mutations.
**Why bad:** Fragile, scales poorly, easy to miss consumers. The sidebar, the list page, the detail page all show blueprint data -- you would need callbacks everywhere.
**Instead:** `queryClient.invalidateQueries({ queryKey: [...] })` in mutation hooks. Any component using the same query key auto-refreshes.

### Anti-Pattern 3: One Giant Form Component per Feature

**What:** A single 500+ line `BlueprintForm` with all property/relation fields inline.
**Why bad:** Blueprints have complex nested structures (schema.properties with N fields, relations with targets). A monolithic component becomes unmaintainable.
**Instead:** Compose from smaller pieces. `BlueprintForm` orchestrates layout. `PropertyEditor` manages the property array via `useFieldArray`. `RelationEditor` handles relation array separately. Each sub-editor is independently testable.

### Anti-Pattern 4: Static Entity Forms per Blueprint Type

**What:** Hardcoding a different form component for each blueprint type (e.g., `GitRepoForm`, `K8sDeploymentForm`).
**Why bad:** Blueprint types are user-defined at runtime. New types have no form. Defeats the purpose of dynamic blueprints.
**Instead:** Dynamic form pattern (Pattern 2). Build form schema from the blueprint at render time.

### Anti-Pattern 5: Separate Dashboard Backend Endpoint

**What:** Creating a new `GET /api/v1/dashboard` endpoint that aggregates stats.
**Why bad:** Adds backend work and couples the dashboard layout to a specific API shape. The data already exists across existing endpoints.
**Instead:** Compose dashboard stats from existing endpoints on the frontend using parallel `useQuery` calls. Blueprint list provides blueprint count and names. Search endpoint with empty query provides entity counts. Integration list provides sync health. Only add a backend aggregate endpoint if dashboard load time exceeds 500ms (unlikely at current scale).

### Anti-Pattern 6: useState for Form State

**What:** Managing form fields with raw `useState` instead of react-hook-form.
**Why bad:** No built-in validation, no dirty tracking, no field-level error display, no integration with shadcn/ui `<Form>` components. Manual validation code proliferates.
**Instead:** `react-hook-form` with `zodResolver`. shadcn/ui's Form component is designed for exactly this pattern.

## Modification Map: Existing Files That Change

| File | Change Type | What Changes |
|------|-------------|-------------|
| `app/page.tsx` | **Replace** | Redirect becomes dashboard page component |
| `components/layout/app-sidebar.tsx` | **Modify** | Add Home link, add Settings nav group |
| `components/providers.tsx` | **Modify** | Add `<Toaster />` from sonner |
| `lib/api/blueprints.ts` | **Extend** | Add `createBlueprint`, `updateBlueprint`, `deleteBlueprint` |
| `lib/api/entities.ts` | **Extend** | Add `createEntity`, `updateEntity`, `deleteEntity` |
| `lib/hooks/use-blueprints.ts` | **Extend** | Add mutation hooks (create, update, delete, dry-run) |
| `lib/hooks/use-entities.ts` | **Extend** | Add mutation hooks (create, update, delete) |
| `lib/types/blueprint.ts` | **Extend** | Add `BlueprintCreate`, `BlueprintUpdate`, `SchemaChangeResponse` |
| `lib/types/entity.ts` | **Extend** | Add `EntityCreate`, `EntityUpdate` |
| `components/entity/entity-header.tsx` | **Modify** | Add Edit and Delete action buttons |
| `components/catalog/entity-table.tsx` | **Modify** | Add "New Entity" action button |
| `app/catalog/page.tsx` | **Modify** | Add "New Entity" button in header area |

**New files only (not modifying existing):**
- `lib/api/integrations.ts`
- `lib/types/integration.ts`
- `lib/hooks/use-integrations.ts`
- `lib/hooks/use-dashboard.ts`
- `app/search/page.tsx`
- `app/settings/blueprints/page.tsx`, `.../new/page.tsx`, `.../[identifier]/edit/page.tsx`
- `app/settings/integrations/page.tsx`, `.../new/page.tsx`, `.../[identifier]/page.tsx`
- `app/catalog/[blueprintId]/new/page.tsx`
- `app/catalog/[blueprintId]/[identifier]/edit/page.tsx`
- All new components in `components/dashboard/`, `components/blueprints/`, `components/entities/`, `components/integrations/`

## Build Order (Dependency-Aware)

### Phase 1: Foundation (No UI Features, Enables Everything)

1. Install shadcn/ui form dependencies (`form`, `select`, `switch`, `checkbox`, `alert-dialog`, `sonner`, `label`, `popover`, `accordion`, `progress`)
2. Add `<Toaster />` to `providers.tsx`
3. Add mutation request types to `lib/types/blueprint.ts`, `lib/types/entity.ts`
4. Create `lib/types/integration.ts`
5. Add mutation API client functions to `lib/api/blueprints.ts` and `lib/api/entities.ts`
6. Create `lib/api/integrations.ts`

**Rationale:** Everything else needs these types, API clients, and UI primitives. Zero UI work, pure plumbing. Can be validated with unit tests on API client functions.

### Phase 2: Dashboard Home Page

1. Create `lib/hooks/use-dashboard.ts` (aggregates existing queries)
2. Create dashboard components (5 components in `components/dashboard/`)
3. Replace `app/page.tsx` redirect with dashboard page
4. Update sidebar: add Home nav item

**Rationale:** Highest visibility, read-only (no mutations needed), lowest risk. Establishes the dashboard layout. Gives immediate user-facing value. Only depends on Phase 1 types for integration health display.

### Phase 3: Search Page

1. Install `popover` shadcn component if not done in Phase 1
2. Create `components/search/search-page-filters.tsx`
3. Create `components/search/search-results-list.tsx` (extends existing `SearchResultItem`)
4. Create `app/search/page.tsx`

**Rationale:** Read-only, reuses existing search hooks (`useSearchEntities`, `useSemanticSearch`) and existing `SearchResultItem` component. The Cmd+K dialog already has all the search logic -- the dedicated page adds faceted filters and persistent results with pagination. No backend work needed.

### Phase 4: Blueprint Management

1. Add mutation hooks to `lib/hooks/use-blueprints.ts`
2. Create `components/blueprints/blueprint-list.tsx`
3. Create `components/blueprints/property-editor.tsx` (with `useFieldArray`)
4. Create `components/blueprints/relation-editor.tsx` (with `useFieldArray`)
5. Create `components/blueprints/blueprint-form.tsx` (composes property + relation editors)
6. Create `components/blueprints/schema-change-preview.tsx`
7. Create `components/blueprints/delete-blueprint-dialog.tsx`
8. Create pages: `app/settings/blueprints/page.tsx`, `.../new/page.tsx`, `.../[identifier]/edit/page.tsx`
9. Update sidebar: add Settings group with Blueprints link

**Rationale:** Blueprints must be manageable before entities because entity forms depend on blueprint schemas. This is the first feature requiring `useMutation`, so it establishes the mutation pattern that entity and integration management reuse. The schema change dry-run (PUT with `?dry_run=true`) is critical to prevent breaking existing entities -- must be built before edit is exposed.

### Phase 5: Entity Management

1. Add mutation hooks to `lib/hooks/use-entities.ts`
2. Create `components/entities/dynamic-field.tsx`
3. Create `components/entities/entity-form.tsx` (dynamic Zod schema from blueprint)
4. Create `components/entities/owner-field.tsx`
5. Create `components/entities/delete-entity-dialog.tsx`
6. Create pages: `app/catalog/[blueprintId]/new/page.tsx`, `.../[identifier]/edit/page.tsx`
7. Add edit/delete buttons to `entity-header.tsx`
8. Add "New Entity" button to catalog page

**Rationale:** Depends on Phase 4 patterns (mutation hooks, form components). The dynamic form from blueprint schema is the most complex UI in the milestone. It needs the foundation of mutation patterns and form primitives established in Phase 4.

### Phase 6: Integration Management

1. Create `lib/hooks/use-integrations.ts`
2. Create integration components (7 components in `components/integrations/`)
3. Create pages: `app/settings/integrations/page.tsx`, `.../new/page.tsx`, `.../[identifier]/page.tsx`
4. Update sidebar: add Integrations link to Settings group
5. Wire sync health data into dashboard `sync-health.tsx`

**Rationale:** Most isolated feature -- no other feature depends on it. Requires the most new code (entirely new API client, types, hooks). Sync run polling requires the `refetchInterval` pattern (Pattern 6). The credentials form needs careful handling (never display stored credentials, only accept new values).

## Scalability Considerations

| Concern | At 100 entities | At 10K entities | At 100K entities |
|---------|-----------------|-----------------|-------------------|
| Dashboard stats | Single query per stat, fast | GROUP BY queries, still fast with indexes | May need backend aggregate endpoint |
| Search page | Instant | Cursor pagination handles scale | Debounce tuning, possible backend search index |
| Blueprint form | Fine | N/A (blueprints are always < 100) | N/A |
| Entity form | Simple form | Form is per-entity, always fine | N/A |
| Entity table | All in memory | Cursor pagination sufficient | May need TanStack Virtual for row virtualization |
| Integration sync history | Small list | Cursor pagination | Cursor pagination with date range filter |

## Backend Gaps (May Need New Endpoints)

| Endpoint | Purpose | Priority | Workaround |
|----------|---------|----------|------------|
| `GET /api/v1/entities/recent?limit=N` | Recently updated entities across all blueprints | Low | Use search endpoint with `sort=updated_at` if supported, or aggregate from per-blueprint queries |
| `GET /api/v1/stats` | Entity counts by blueprint, totals | Low | Compose from `listBlueprints()` + per-blueprint entity counts via data model graph endpoint |

**Recommendation:** Start with frontend-only aggregation. Only add backend aggregate endpoints if dashboard load time becomes noticeable. The data model graph endpoint (`GET /api/v1/blueprints/graph`) already returns entity counts per blueprint, which covers the main dashboard stat.

## Sources

- Existing codebase analysis (primary source -- all file paths, patterns, and API contracts verified)
- Backend router files: `blueprints/router.py`, `entities/router.py`, `integrations/router.py`
- Backend schema files: `blueprints/schemas.py`, `entities/schemas.py`, `integrations/schemas.py`
- Frontend types: `lib/types/blueprint.ts`, `lib/types/entity.ts`, `lib/types/search.ts`
- shadcn/ui component docs: https://ui.shadcn.com/docs/components/form
- TanStack Query mutation docs: https://tanstack.com/query/latest/docs/framework/react/guides/mutations
- react-hook-form + zod: https://react-hook-form.com/get-started#SchemaValidation
- Port.io UI patterns (reference architecture): https://docs.getport.io/

---
*Architecture research for: v1.3 Self-Service Portal UI features*
*Researched: 2026-04-01*
