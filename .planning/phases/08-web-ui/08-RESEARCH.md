# Phase 8: Web UI - Research

**Researched:** 2026-03-31
**Domain:** Next.js 15 + React 19 frontend for catalog browsing, entity detail, and search
**Confidence:** HIGH

## Summary

Phase 8 is a greenfield Next.js frontend that consumes the existing backend REST API (built in phases 1-7). The backend provides all necessary endpoints: entity CRUD nested under blueprints, cross-entity search (POST /api/v1/entities/search), semantic search, relations listing, and graph traversal. The frontend directory exists but is empty -- the phase starts from `create-next-app`.

The tech stack is fully locked by CLAUDE.md: Next.js 15 (App Router), React 19, TypeScript 5, Tailwind CSS 4, shadcn/ui, @tanstack/react-query 5, @tanstack/react-table 8, react-force-graph-2d 1.x. The UI-SPEC provides detailed layout contracts, component inventories, copy, and interaction states. Research focuses on project structure, API integration patterns, cursor-based pagination mapping, and avoiding common Next.js 15 / React 19 pitfalls.

**Primary recommendation:** Use Next.js App Router with a clear separation: server components for layout/shell, client components for interactive data views. Use `next.config.ts` rewrites to proxy API calls to the backend at localhost:8000, avoiding CORS issues entirely. Generate TypeScript types manually from the backend Pydantic schemas (not auto-generated -- schema set is small and stable).

<user_constraints>

## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Table + card toggle view -- default table using @tanstack/react-table with sortable columns (name, type, owner, updated), toggle to card grid view
- **D-02:** Sidebar filter list for blueprint types -- left sidebar showing all blueprint types with entity counts, click to filter
- **D-03:** Tabbed sections on entity detail -- Properties, Relations, Graph tabs
- **D-04:** 1-hop graph tab -- force-directed graph of entity's immediate neighbors using react-force-graph, depth=1
- **D-05:** Unified search bar in header -- defaults to semantic search, dropdown to switch to structured
- **D-06:** Collapsible left sidebar -- nav items: Catalog, Search
- **D-07:** No auth UI -- skip login page, assume dev token or API proxy handles auth
- **D-08:** Light/dark mode toggle using Tailwind dark mode + shadcn/ui theme system

### Claude's Discretion
- Next.js App Router file structure and routing conventions
- shadcn/ui component selection and customization
- API client implementation (fetch wrapper vs axios)
- Loading states, error boundaries, empty states design
- Responsive breakpoints and mobile behavior
- Card view layout (grid columns, card content)
- Property type rendering (how to display different JSONB property types)
- Graph visualization colors, node sizing, physics settings

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope

</user_constraints>

<phase_requirements>

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| APUI-03 | Catalog browser with table view, sorting, filtering, and pagination | D-01 (table+card), D-02 (sidebar filter), @tanstack/react-table for table, search API for cross-blueprint listing, cursor pagination mapping |
| APUI-04 | Entity detail page showing all properties, relations, and related entities (clickable navigation) | D-03 (tabs), D-04 (graph), entity GET endpoint, relations list endpoint, traverse API for graph tab |
| APUI-05 | Global search across all entities with structured filters | D-05 (unified search), structured search POST endpoint, semantic search POST endpoint, shadcn Command component |

</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| next | 16.2.1 | React framework (App Router) | CLAUDE.md says 15.x but 16.x is current on npm. **Use 15.x (latest 15.2.x)** per CLAUDE.md instruction to stick with 15. Pin `next@^15.2.0` explicitly. |
| react | 19.2.4 | UI framework | Current stable. React 19 required by CLAUDE.md. |
| typescript | 5.x (6.0.2 is latest) | Type safety | CLAUDE.md says 5.x. Pin to `typescript@~5.8` to avoid 6.0 which may have breaking changes. |
| tailwindcss | 4.2.2 | Utility CSS | CLAUDE.md specifies 4.x. Current stable. |
| @tanstack/react-query | 5.95.2 | Server state management | Caching, refetching, optimistic updates. CLAUDE.md locked. |
| @tanstack/react-table | 8.21.3 | Headless data table | Sorting, filtering, pagination. CLAUDE.md locked. |
| react-force-graph-2d | 1.29.1 | 2D force-directed graph | UI-SPEC specifies 2D variant for performance. |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lucide-react | 1.7.0 | Icons | shadcn/ui default icon library. Used for nav icons, toggles, badges. |
| next-themes | 0.4.6 | Theme switching | Light/dark mode toggle (D-08). Integrates with shadcn/ui theme system. |
| class-variance-authority | latest | Component variants | Required by shadcn/ui for variant-based component styling. |
| clsx + tailwind-merge | latest | Class merging | Required by shadcn/ui `cn()` utility. |
| cmdk | latest | Command palette | Powers shadcn/ui `command` component for Cmd+K search (D-05). |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| fetch wrapper | axios | fetch is built into Next.js with caching; axios adds a dependency with no benefit for this project |
| openapi-typescript-codegen | Manual types | Schema set is small (6 response types). Codegen adds tooling complexity for minimal gain. |
| @tanstack/react-router | Next.js App Router | Next.js routing is locked by stack decision |
| cytoscape.js | react-force-graph-2d | Heavier, more complex API. Locked out by CLAUDE.md. |

**Installation:**
```bash
npx create-next-app@15 frontend --typescript --tailwind --eslint --app --src-dir --no-turbopack
cd frontend
npx shadcn@latest init
npx shadcn@latest add button input table card tabs badge dropdown-menu command dialog skeleton separator scroll-area tooltip sidebar sheet toggle pagination breadcrumb
npm install @tanstack/react-query @tanstack/react-table react-force-graph-2d next-themes lucide-react
```

**Version pinning (package.json):**
```json
{
  "next": "^15.2.0",
  "react": "^19.0.0",
  "typescript": "~5.8.0",
  "tailwindcss": "^4.0.0",
  "@tanstack/react-query": "^5.0.0",
  "@tanstack/react-table": "^8.0.0",
  "react-force-graph-2d": "^1.0.0"
}
```

## Architecture Patterns

### Recommended Project Structure

```
frontend/
├── src/
│   ├── app/                          # Next.js App Router
│   │   ├── layout.tsx                # Root layout: providers, sidebar, top bar
│   │   ├── page.tsx                  # Redirect to /catalog
│   │   ├── catalog/
│   │   │   ├── page.tsx              # Catalog browser (APUI-03)
│   │   │   └── [blueprintId]/
│   │   │       └── [identifier]/
│   │   │           └── page.tsx      # Entity detail (APUI-04)
│   │   └── search/
│   │       └── page.tsx              # Full search results page (optional)
│   ├── components/
│   │   ├── ui/                       # shadcn/ui generated components
│   │   ├── catalog/                  # Catalog-specific components
│   │   │   ├── entity-table.tsx      # Table view with @tanstack/react-table
│   │   │   ├── entity-card-grid.tsx  # Card grid view
│   │   │   ├── view-toggle.tsx       # Table/card toggle
│   │   │   └── blueprint-filter.tsx  # Sidebar blueprint type filter
│   │   ├── entity/                   # Entity detail components
│   │   │   ├── properties-tab.tsx    # Properties key-value display
│   │   │   ├── relations-tab.tsx     # Relations grouped list
│   │   │   ├── graph-tab.tsx         # 1-hop force graph
│   │   │   └── property-renderer.tsx # Dynamic JSONB property rendering
│   │   ├── search/                   # Search components
│   │   │   ├── search-command.tsx    # Cmd+K command palette
│   │   │   └── search-mode-toggle.tsx
│   │   ├── layout/                   # App shell components
│   │   │   ├── app-sidebar.tsx       # Collapsible sidebar
│   │   │   ├── top-bar.tsx           # Header with search
│   │   │   └── theme-toggle.tsx      # Light/dark mode switch
│   │   └── providers.tsx             # QueryClientProvider + ThemeProvider
│   ├── lib/
│   │   ├── api/                      # API client layer
│   │   │   ├── client.ts             # Base fetch wrapper with auth token
│   │   │   ├── blueprints.ts         # Blueprint API functions
│   │   │   ├── entities.ts           # Entity API functions
│   │   │   ├── relations.ts          # Relation API functions
│   │   │   ├── search.ts             # Search API functions
│   │   │   └── graph.ts              # Graph API functions
│   │   ├── types/                    # TypeScript types matching backend schemas
│   │   │   ├── blueprint.ts
│   │   │   ├── entity.ts
│   │   │   ├── relation.ts
│   │   │   ├── search.ts
│   │   │   ├── graph.ts
│   │   │   └── pagination.ts
│   │   ├── hooks/                    # React Query hooks
│   │   │   ├── use-blueprints.ts
│   │   │   ├── use-entities.ts
│   │   │   ├── use-relations.ts
│   │   │   ├── use-search.ts
│   │   │   └── use-graph.ts
│   │   └── utils.ts                  # cn() helper, formatters
│   └── styles/
│       └── globals.css               # Tailwind + shadcn/ui CSS vars
├── next.config.ts
├── tailwind.config.ts
├── tsconfig.json
├── components.json                   # shadcn/ui config
└── package.json
```

### Pattern 1: API Client with Token Injection

**What:** Thin fetch wrapper that injects JWT auth token into all API requests.
**When to use:** Every API call from the frontend.

```typescript
// src/lib/api/client.ts
const API_BASE = "/api/v1"; // Proxied via next.config.ts rewrites

// For v1: hardcoded dev token (D-07: no auth UI)
let authToken: string | null = null;

export function setAuthToken(token: string) {
  authToken = token;
}

export async function apiClient<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...((options.headers as Record<string, string>) || {}),
  };
  if (authToken) {
    headers["Authorization"] = `Bearer ${authToken}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, error.detail || "Unknown error");
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}
```

### Pattern 2: React Query Hooks Wrapping API Client

**What:** Custom hooks that combine API client functions with @tanstack/react-query.
**When to use:** Every data-fetching component.

```typescript
// src/lib/hooks/use-entities.ts
import { useQuery, useInfiniteQuery } from "@tanstack/react-query";
import { listEntities, getEntity } from "@/lib/api/entities";

export function useEntities(blueprintId: string, limit = 25) {
  return useInfiniteQuery({
    queryKey: ["entities", blueprintId],
    queryFn: ({ pageParam }) => listEntities(blueprintId, pageParam, limit),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (lastPage) =>
      lastPage.has_more ? lastPage.next_cursor : undefined,
  });
}

export function useEntity(blueprintId: string, identifier: string) {
  return useQuery({
    queryKey: ["entity", blueprintId, identifier],
    queryFn: () => getEntity(blueprintId, identifier),
  });
}
```

### Pattern 3: Next.js API Proxy via Rewrites

**What:** Proxy /api/v1/* requests to the backend to avoid CORS.
**When to use:** Development and potentially production.

```typescript
// next.config.ts
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: "http://localhost:8000/api/v1/:path*",
      },
    ];
  },
};

export default nextConfig;
```

### Pattern 4: Cursor-Based Pagination Mapped to Pages

**What:** Backend uses cursor-based pagination but UI shows page numbers. Use useInfiniteQuery and track cursors per page.
**When to use:** Catalog table pagination.

```typescript
// The catalog table maintains a Map<pageIndex, cursor> to allow
// forward/backward page navigation with cursor-based APIs.
// Page 1 = no cursor, Page N = cursor from page N-1 response.
// useInfiniteQuery handles this naturally with getNextPageParam.
```

### Pattern 5: Dynamic Property Rendering

**What:** Render arbitrary JSONB properties based on blueprint schema property types.
**When to use:** Entity detail Properties tab.

```typescript
// src/components/entity/property-renderer.tsx
// Reads blueprint schema to determine property type + format,
// then renders appropriately:
// - string: plain text
// - string+url: <a> with external link icon
// - string+email: <a href="mailto:...">
// - string+datetime: formatted date with relative tooltip
// - string+markdown: rendered markdown (use a lightweight renderer)
// - number: right-aligned monospace
// - boolean: "Yes" / "No"
// - array: comma-separated or vertical list
// - object: JSON code block
// - enum: Badge component
```

### Anti-Patterns to Avoid
- **Server-component data fetching for interactive views:** The catalog table, search, and entity detail are highly interactive. Use client components with React Query, not server components with fetch. Server components are for the app shell/layout only.
- **Direct API calls without React Query:** Every API call should go through React Query for caching, deduplication, and background refetching. Never call fetch directly from components.
- **Generating full OpenAPI client:** The backend has ~10 endpoints with simple types. A codegen tool adds complexity. Hand-written types matching Pydantic schemas are sufficient and more maintainable.
- **Using react-force-graph (3D):** The UI-SPEC mandates react-force-graph-2d specifically. The 3D variant is heavier and unnecessary.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Data table with sorting/pagination | Custom table component | @tanstack/react-table | Column definitions, sorting state, pagination -- all handled |
| Command palette / search overlay | Custom modal with input | shadcn/ui `command` (wraps cmdk) | Keyboard shortcuts, fuzzy matching, accessible |
| Theme switching | Manual CSS class toggling | next-themes + shadcn/ui CSS vars | SSR-safe, flash-free, localStorage persistence |
| Force-directed graph | D3 from scratch | react-force-graph-2d | Canvas rendering, physics, node interaction -- all built-in |
| Infinite scroll / pagination | Custom cursor tracking | @tanstack/react-query useInfiniteQuery | Cursor management, cache, loading states |
| Sidebar collapse/expand | Custom sidebar with state | shadcn/ui `sidebar` component | Collapse animation, responsive sheet on mobile, cookie persistence |
| Accessible dropdown menus | Custom dropdown | shadcn/ui `dropdown-menu` (Radix) | Focus management, keyboard nav, ARIA |

**Key insight:** shadcn/ui provides 18 of the required components out of the box. The interactive data layer is fully covered by @tanstack. The only custom code is glue: API client, type definitions, and domain-specific rendering (property-renderer, graph config).

## Common Pitfalls

### Pitfall 1: CORS Blocking API Calls
**What goes wrong:** Frontend at localhost:3000 calls backend at localhost:8000, browser blocks due to CORS.
**Why it happens:** Backend has no CORS middleware configured (verified -- main.py has none).
**How to avoid:** Use Next.js `rewrites` in next.config.ts to proxy /api/v1/* to the backend. All frontend API calls go to same-origin.
**Warning signs:** "Access-Control-Allow-Origin" errors in browser console.

### Pitfall 2: Hydration Mismatch with Theme Toggle
**What goes wrong:** Server renders light theme, client has dark theme in localStorage, causing hydration mismatch.
**Why it happens:** next-themes reads localStorage on client but SSR has no access.
**How to avoid:** Use `next-themes` with `attribute="class"` and `suppressHydrationWarning` on the html element. The library handles this correctly when configured per their docs.
**Warning signs:** Flash of wrong theme on page load, React hydration warnings in console.

### Pitfall 3: react-force-graph-2d SSR Crash
**What goes wrong:** Importing react-force-graph-2d in a server component or during SSR causes crash (uses Canvas/window).
**Why it happens:** Force graph requires browser APIs (Canvas, requestAnimationFrame).
**How to avoid:** Use `dynamic(() => import("react-force-graph-2d"), { ssr: false })` to lazy-load the graph component client-side only.
**Warning signs:** "window is not defined" or "document is not defined" errors during build.

### Pitfall 4: Cursor Pagination vs Page Numbers
**What goes wrong:** UI shows page numbers but backend only supports forward cursor pagination. User clicks "page 3" but we don't have the cursor.
**Why it happens:** Cursor-based pagination is stateful -- you need previous cursors to go backwards.
**How to avoid:** Use useInfiniteQuery to prefetch all pages up to current. Store cursors in a map keyed by page index. Alternatively, only show "Next / Previous" controls (simpler).
**Warning signs:** Broken "go to page N" functionality, extra API calls on page nav.

### Pitfall 5: Entity Listing Needs Cross-Blueprint Query
**What goes wrong:** The catalog view needs to show ALL entities across ALL blueprints, but the entity list endpoint is scoped to a single blueprint (/api/v1/blueprints/{blueprint_id}/entities).
**Why it happens:** Entity routes are nested under blueprints by design.
**How to avoid:** Use the search endpoint (POST /api/v1/entities/search) with no filters as the "list all entities" query. When a blueprint filter is selected in the sidebar, pass `blueprint` param to the search request.
**Warning signs:** Attempting to merge results from multiple blueprint-scoped list calls.

### Pitfall 6: Tailwind CSS 4 Configuration Differences
**What goes wrong:** Using Tailwind 3 config patterns (tailwind.config.ts with content array) that are different in v4.
**Why it happens:** Tailwind 4 uses CSS-based configuration (@import "tailwindcss") instead of JS config. create-next-app@15 may scaffold v3 patterns.
**How to avoid:** If create-next-app scaffolds Tailwind 3, upgrade to v4 or keep v3 -- either works. shadcn/ui init will configure correctly for whichever version is detected.
**Warning signs:** Classes not being applied, purging issues.

### Pitfall 7: Next.js 15 and Node.js 25 Compatibility
**What goes wrong:** Next.js 15.x may have issues on Node.js 25.x (which is very new).
**Why it happens:** The environment runs Node.js 25.8.0 which is bleeding edge.
**How to avoid:** If build errors occur related to Node.js version, use `--experimental-vm-modules` or consider using Node 22 LTS. Most likely fine but flag as risk.
**Warning signs:** Unexpected build failures, crypto or module resolution errors.

## Backend API Contract Summary

Critical reference for the planner -- all endpoints the frontend will consume:

### Endpoints

| Endpoint | Method | Auth | Purpose | Response Type |
|----------|--------|------|---------|---------------|
| `/api/v1/auth/token` | POST | No | Get JWT token (OAuth2 password flow) | `{ access_token, token_type }` |
| `/api/v1/blueprints` | GET | Yes | List all blueprints (for sidebar filter) | `PaginatedResponse<BlueprintResponse>` |
| `/api/v1/blueprints/{id}` | GET | Yes | Get blueprint schema (for property rendering) | `BlueprintResponse` |
| `/api/v1/blueprints/{id}/entities` | GET | Yes | List entities for one blueprint | `PaginatedResponse<EntityResponse>` |
| `/api/v1/blueprints/{id}/entities/{identifier}` | GET | Yes | Get single entity | `EntityResponse` |
| `/api/v1/blueprints/{id}/entities/{identifier}` | DELETE | Yes | Delete entity | 204 |
| `/api/v1/entities/search` | POST | Yes | Cross-blueprint search with filters | `PaginatedResponse<EntityResponse>` |
| `/api/v1/entities/semantic-search` | POST | Yes | Natural language search | `SemanticSearchResponse` |
| `/api/v1/entities/{entity_id}/relations` | GET | Yes | List entity relations | `RelationResponse[]` |
| `/api/v1/graph/traverse/{entity_id}` | GET | Yes | Graph traversal (depth param) | `TraversalResponse` |

### Key Response Shapes

```typescript
// PaginatedResponse<T>
interface PaginatedResponse<T> {
  items: T[];
  next_cursor: string | null;
  has_more: boolean;
}

// EntityResponse
interface EntityResponse {
  id: string;           // UUID
  blueprint_id: string;
  identifier: string;
  title: string;
  owner: string[];
  properties: Record<string, unknown>;
  created_at: string;   // ISO datetime
  updated_at: string;
}

// BlueprintResponse
interface BlueprintResponse {
  identifier: string;
  title: string;
  icon: string | null;
  description: string | null;
  schema: {
    properties: Record<string, {
      type: "string" | "number" | "boolean" | "array" | "object";
      title: string;
      description?: string;
      format?: "url" | "email" | "datetime" | "markdown" | "user" | "team";
      enum?: string[];
      default?: unknown;
    }>;
    required: string[];
  };
  relations: Record<string, {
    target: string;
    many: boolean;
    required: boolean;
    title: string;
  }>;
  mirror_properties: Record<string, unknown>;
  calculation_properties: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

// SearchRequest (POST body)
interface SearchRequest {
  query?: string;
  blueprint?: string;
  filters?: Array<{
    field: string;
    operator: "eq" | "neq" | "contains" | "gt" | "lt" | "in";
    value: unknown;
  }>;
  cursor?: string;
  limit?: number;
}

// SemanticSearchRequest (POST body)
interface SemanticSearchRequest {
  query: string;
  blueprint_id?: string;
  limit?: number;
  min_score?: number;
}

// SemanticSearchResponse
interface SemanticSearchResponse {
  items: Array<{ entity: EntityResponse; score: number }>;
  query: string;
}

// RelationResponse
interface RelationResponse {
  id: string;
  source_entity_id: string;
  target_entity_id: string;
  relation_id: string;
  created_at: string;
}

// TraversalResponse
interface TraversalResponse {
  start_entity_id: string;
  depth: number;
  nodes: Array<{
    pg_id: string;
    title: string;
    identifier: string;
    blueprint_id: string;
    depth: number;
  }>;
}
```

### Auth Strategy (D-07: No Auth UI)

The backend uses OAuth2 password flow (POST /api/v1/auth/token with form-encoded username + password). Since D-07 says no auth UI for v1:

1. Hardcode a dev token in environment variable (`NEXT_PUBLIC_API_TOKEN`)
2. Or auto-login at app startup by calling the token endpoint with dev credentials from env vars
3. Inject token into all API calls via the fetch wrapper

Recommended: Environment variable approach with a dev token that gets set once and used throughout the session.

## Code Examples

### shadcn/ui Init + Component Addition

```bash
# Initialize shadcn/ui in the Next.js project
npx shadcn@latest init
# Select: New York style, Neutral color, CSS variables: yes

# Add all required components
npx shadcn@latest add button input table card tabs badge dropdown-menu \
  command dialog skeleton separator scroll-area tooltip sidebar sheet \
  toggle pagination breadcrumb
```

### next-themes Setup

```typescript
// src/components/providers.tsx
"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ThemeProvider } from "next-themes";
import { useState } from "react";

export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () => new QueryClient({
      defaultOptions: {
        queries: {
          staleTime: 30_000,     // 30 seconds
          refetchOnWindowFocus: false,
        },
      },
    })
  );

  return (
    <QueryClientProvider client={queryClient}>
      <ThemeProvider
        attribute="class"
        defaultTheme="system"
        enableSystem
        disableTransitionOnChange
      >
        {children}
      </ThemeProvider>
    </QueryClientProvider>
  );
}
```

### Dynamic Import for react-force-graph-2d

```typescript
// src/components/entity/graph-tab.tsx
"use client";

import dynamic from "next/dynamic";

const ForceGraph2D = dynamic(
  () => import("react-force-graph-2d"),
  { ssr: false }
);

// Use ForceGraph2D in JSX with graph data from traverse API
```

### Entity Table with @tanstack/react-table

```typescript
// Column definitions for the catalog table
import { ColumnDef } from "@tanstack/react-table";
import { EntityResponse } from "@/lib/types/entity";

export const columns: ColumnDef<EntityResponse>[] = [
  {
    accessorKey: "title",
    header: "Name",
    enableSorting: true,
  },
  {
    accessorKey: "blueprint_id",
    header: "Type",
    cell: ({ row }) => <Badge>{row.getValue("blueprint_id")}</Badge>,
  },
  {
    accessorFn: (row) => row.owner.join(", "),
    header: "Owner",
  },
  {
    accessorKey: "updated_at",
    header: "Last Updated",
    enableSorting: true,
    cell: ({ row }) => formatRelativeTime(row.getValue("updated_at")),
  },
];
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Next.js Pages Router | App Router (stable since 13.4) | 2023 | Use app/ directory, server components default, layouts |
| getServerSideProps | Server components + fetch | Next.js 13+ | Simpler data fetching model in server context |
| styled-components/CSS modules | Tailwind CSS 4 | 2025 | CSS-first config, faster builds |
| SWR | @tanstack/react-query | Ecosystem shift | More features (mutations, infinite queries, devtools) |
| axios | Native fetch | Browser + Next.js built-in | No dependency needed, built-in caching in Next.js |

**Deprecated/outdated:**
- `next/font` with `@next/font` package: Use `next/font` from `next` directly (built-in since 13.2)
- Tailwind CSS 3 `tailwind.config.js`: Tailwind 4 uses CSS-based config, though JS config still works
- `getStaticProps` / `getServerSideProps`: Replaced by server components in App Router

## Open Questions

1. **Node.js 25 + Next.js 15 compatibility**
   - What we know: Environment runs Node 25.8.0; Next.js 15 is tested against Node 18/20/22 LTS
   - What's unclear: Whether Node 25 causes any runtime issues
   - Recommendation: Proceed with Node 25; fall back to Node 22 LTS only if build fails

2. **Tailwind 4 vs 3 from create-next-app**
   - What we know: `create-next-app@15` may scaffold Tailwind 3 or 4 depending on version
   - What's unclear: Which version the scaffold produces
   - Recommendation: Check after scaffold; upgrade to v4 if v3 is scaffolded (or keep v3 if shadcn/ui works fine)

3. **Cross-blueprint entity count for sidebar**
   - What we know: Sidebar needs entity counts per blueprint type. No dedicated "count" endpoint exists.
   - What's unclear: Whether to call list blueprints + search per blueprint, or add a backend endpoint
   - Recommendation: List all blueprints, then for the initial load use the search endpoint grouped display. Counts can be approximate from paginated responses (has_more flag). Alternatively, the catalog page can just show the blueprint list without counts and add counts as a future enhancement.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js | Next.js runtime | Yes | 25.8.0 | Node 22 LTS if issues |
| npm | Package installation | Yes | 11.11.0 | -- |
| npx | create-next-app, shadcn CLI | Yes | 11.11.0 | -- |
| Backend API (localhost:8000) | All data fetching | Assumed | -- | Mock data for development |

**Missing dependencies with no fallback:** None

**Missing dependencies with fallback:** None -- all required tooling is available.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | Playwright (e2e) + Vitest (unit) |
| Config file | None -- needs setup in Wave 0 |
| Quick run command | `cd frontend && npx vitest run --reporter=verbose` |
| Full suite command | `cd frontend && npx vitest run && npx playwright test` |

### Phase Requirements to Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| APUI-03 | Catalog table renders with sorting and pagination | unit | `npx vitest run src/__tests__/catalog-table.test.tsx` | No -- Wave 0 |
| APUI-03 | Blueprint filter narrows entity list | unit | `npx vitest run src/__tests__/blueprint-filter.test.tsx` | No -- Wave 0 |
| APUI-04 | Entity detail shows properties, relations, graph tabs | unit | `npx vitest run src/__tests__/entity-detail.test.tsx` | No -- Wave 0 |
| APUI-04 | Clicking related entity navigates to its detail page | e2e | `npx playwright test tests/entity-navigation.spec.ts` | No -- Wave 0 |
| APUI-05 | Search bar returns results for semantic and structured queries | unit | `npx vitest run src/__tests__/search-command.test.tsx` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `npx vitest run` (unit tests only)
- **Per wave merge:** `npx vitest run` (e2e requires running backend -- defer to manual)
- **Phase gate:** All unit tests green + manual smoke test of catalog/detail/search

### Wave 0 Gaps
- [ ] `vitest.config.ts` -- Vitest configuration with React plugin
- [ ] `src/__tests__/` directory -- test file structure
- [ ] Test utilities: `@testing-library/react`, `@testing-library/jest-dom`, `msw` for API mocking
- [ ] Playwright config -- `playwright.config.ts` if e2e tests are included

## Project Constraints (from CLAUDE.md)

- **Database**: PostgreSQL + JSONB for entities, Neo4j for graph -- frontend consumes these via REST API only
- **Frontend stack locked**: Next.js 15, React 19, TypeScript 5, Tailwind CSS 4, shadcn/ui, react-force-graph, @tanstack/react-query, @tanstack/react-table
- **Connector pattern**: Not relevant to this phase (backend only)
- **GSD workflow**: Use GSD commands for file changes
- **No RBAC**: Basic JWT auth only -- no role-based UI elements needed

## Sources

### Primary (HIGH confidence)
- Backend source code: router.py, schemas.py files for all modules -- exact API contracts
- Backend main.py -- confirmed no CORS middleware exists
- Backend pagination.py -- confirmed cursor-based pagination with base64-encoded cursor
- npm registry -- verified all package versions (2026-03-31)

### Secondary (MEDIUM confidence)
- Next.js 15 App Router patterns -- based on Next.js 15 stable documentation and established patterns
- shadcn/ui component registry -- based on official shadcn/ui documentation
- react-force-graph-2d -- based on GitHub repo documentation

### Tertiary (LOW confidence)
- Node.js 25 + Next.js 15 compatibility -- untested combination, likely works but not verified

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all locked by CLAUDE.md, versions verified against npm registry
- Architecture: HIGH -- standard Next.js App Router patterns, well-documented
- API contract: HIGH -- read directly from backend source code
- Pitfalls: HIGH -- common, well-documented issues with known solutions
- Test strategy: MEDIUM -- Vitest + Playwright is standard but neither is set up yet

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable stack, no fast-moving dependencies)
