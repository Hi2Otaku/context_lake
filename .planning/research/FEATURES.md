# Feature Landscape: v1.3 Self-Service Portal UI

**Domain:** Internal Developer Portal -- Self-Service Management Features
**Researched:** 2026-04-01
**Reference platforms:** Port.io, Backstage, Cortex.io, OpsLevel

## Existing State (What We Have)

Before defining features, what already exists and what it lacks:

**Backend APIs (all exist, tested):**
- Blueprint CRUD: `POST/GET/PATCH/DELETE /api/v1/blueprints` with schema validation, dry-run impact analysis
- Entity CRUD: `POST/GET/PATCH/DELETE /api/v1/blueprints/{id}/entities` with JSONB property validation
- Integration CRUD: `POST/GET/PATCH/DELETE /api/v1/integrations` with credential encryption
- Sync triggers: full + incremental sync with Celery tasks, sync run history
- Mapping CRUD: create/list/delete mappings with JQ validation against sample input
- Search: structured (`POST /api/v1/entities/search`) + semantic (`POST /api/v1/search/semantic`)
- Provenance: per-entity source tracking with conflict detection
- Graph: health check, data model graph endpoint with entity counts

**Frontend (read-only catalog):**
- Catalog browser: table/card view with blueprint type filtering, pagination
- Entity detail page: properties tab, relations tab, graph tab, provenance badges
- Data model graph: React Flow blueprint-level visualization with side panel
- Cmd+K search palette: semantic + structured search, results list
- Layout: collapsible sidebar with nav (Catalog, Data Model, Search), dark/light theme
- Home page (`/`): redirects to `/catalog` -- no dashboard

**Gap:** All management is API-only. No way to create/edit blueprints, entities, or integrations from the browser. No dashboard. Search is only available via Cmd+K overlay, not a dedicated page.

## Table Stakes

Features users expect from a self-service IDP portal. Missing = product feels incomplete.

### Dashboard Home Page

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| Entity count cards by blueprint type | Every IDP shows "how much stuff do we have" as the landing metric. Port.io leads with Number Chart widgets. Users need orientation on first visit. | Low | Existing `/api/v1/blueprints/graph` returns `entity_count` per blueprint via `DataModelNode` | Reuse existing data; render as stat cards |
| Recent activity feed | Users need to know "what changed recently" -- last synced/created/updated entities. Port.io shows recently viewed entities on its Home page. | Med | Needs new backend endpoint: recent entities sorted by `updated_at` with limit | Simple query on entities table, ordered by `updated_at DESC` |
| Sync health status overview | Integrations are the lifeblood; sync health is the heartbeat. Port.io shows ingestion status on its Data Sources page. Users must see at a glance if syncs are failing. | Med | Existing `GET /api/v1/integrations` returns `sync_state`; `GET /api/v1/integrations/{id}/sync-runs` returns run history | Aggregate last sync run per integration, derive green/yellow/red status |
| Quick action buttons | "Create Entity", "New Blueprint", "Browse Catalog" -- obvious CTAs. Port.io has Action Widgets on its Home dashboard. | Low | Links to existing pages + new management pages | Navigation buttons, no new API needed |
| Blueprint-type breakdown chart | Pie or bar chart showing entity distribution across types. Port.io offers Pie Chart and Bar Chart as core dashboard widgets, limited to 14 slices. | Low | Same entity count data as stat cards | Use recharts or a simple SVG chart; shadcn/ui has no built-in chart component |

### Dedicated Search Page

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| Full-page search with persistent URL state | Cmd+K is great for quick nav but a dedicated page is expected for exploration. Backstage has a full search page alongside its catalog. URL state means search is shareable/bookmarkable. | Low | Existing `search-command.tsx` logic + existing search API endpoints | New `/search` page route; sync query params to URL |
| Blueprint type filter (facet) | Filter results by entity type. Backstage provides `EntityKindPicker` and `EntityTypePicker` as default filters on its catalog index page. Table stakes for any catalog search. | Low | Existing `SearchRequest.blueprint` field already supports this | Dropdown or chip selector using existing blueprints list from `useBlueprints()` |
| Structured vs semantic mode toggle | Already in Cmd+K palette. Dedicated page must expose both modes explicitly with clear UX. Port.io lacks semantic search but Backstage supports pluggable search backends. | Low | Existing hooks for both search modes already wired | Toggle switch reusing existing logic |
| Property-based filters (faceted) | Filter by specific property values (language=Python, status=active). Port.io supports property filters on catalog pages. Backstage supports `SearchFilter.Select` and `SearchFilter.Checkbox`. | Med | Existing `PropertyFilter` schema supports eq/neq/contains/gt/lt/in operators; needs dynamic filter UI that reads blueprint schema | When a blueprint is selected, read its schema to offer relevant property filters |
| Results list with type badge and entity link | Users must see what type each result is and click through to detail. Every IDP shows typed, linked results. | Low | Existing entity response includes `blueprint_id`; existing entity detail route exists | Reuse entity-table or card-grid patterns |
| Pagination on results | Cannot show all results. Backstage and Port.io both paginate. | Low | Existing cursor pagination on search endpoints | Reuse existing pagination component |

### Blueprint Management UI

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| Blueprint list view | See all blueprints: title, icon, description, entity count, relation count. Port.io Builder page shows blueprints as expandable cards with entity counts. | Low | Existing `GET /api/v1/blueprints` + entity count from graph endpoint | Table or card grid, link each to detail/edit |
| Create blueprint form | Define identifier, title, icon, description. Port.io: click "+ Blueprint", fill title/icon/description, click Create. Identifier auto-generated from title. | Low | Existing `POST /api/v1/blueprints` | Form with auto-slug for identifier |
| Property editor (add/edit/remove) | Add properties with type, title, description, format, enum values, default, required flag. Port.io: expand blueprint, Properties tab, click to edit. This is the core of blueprint management and the most complex UI in the milestone. | **High** | Existing `PropertyDefinition` schema: type (string/number/boolean/array/object), title, description, format (url/email/datetime/markdown/user/team), enum, default | Dynamic form rows: each property needs type selector (changes available sub-fields), title input, conditional format/enum/default fields. Add/remove property rows. Order matters. |
| Relation editor (add/edit/remove) | Define relations: target blueprint, cardinality (many/single), required, on_delete behavior, reverse_name. Port.io: "+ New relation" button with a form. | Med | Existing `RelationDefinition` schema; existing blueprints list for target picker | Form with blueprint dropdown, many toggle, required toggle, on_delete selector, reverse_name input |
| Edit blueprint metadata | Update title, description, icon after creation. Port.io: "..." menu > "Edit blueprint". Identifier is immutable (enforced by backend). | Low | Existing `PATCH /api/v1/blueprints/{id}` | Reuse create form in edit mode |
| Delete blueprint with confirmation | Remove blueprint. Port.io allows deletion from Builder page. Must warn about cascading entity deletion. | Low | Existing `DELETE /api/v1/blueprints/{id}` | Confirmation dialog showing entity count ("This will delete 42 entities") |
| Schema change impact preview | Before saving property changes, show how many entities are affected and which would break. Port.io does not expose this explicitly, making it a safety advantage. | Med | Existing `POST /api/v1/blueprints/{id}/schema-changes/dry-run` returns `SchemaChangeResponse` with `affected_count`, `violations`, `safe_to_apply` | Display violations before confirming. Block save if `safe_to_apply` is false. |

### Entity Management UI

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| Create entity form (schema-driven) | Dynamic form generated from blueprint property schema. Port.io does this via Self-Service Action forms with typed inputs. Every IDP needs entity creation from the UI. | **High** | Existing `POST /api/v1/blueprints/{id}/entities`; blueprint schema defines property types and required fields | Must map PropertyType to form widgets: string->TextInput, number->NumberInput, boolean->Checkbox/Switch, array->multi-value input, object->JSON textarea. Format variants: url->URL input with validation, email->email input, datetime->DatePicker, markdown->Markdown editor. Required fields enforced client-side. |
| Edit entity form | Same dynamic form pre-populated with current values. Port.io allows editing entity properties from the entity page. | Med | Existing `PATCH /api/v1/blueprints/{id}/entities/{identifier}`; existing entity detail shows current values | Reuse create form, pre-fill from entity data. Add "Edit" button on entity detail page. |
| Blueprint selector on create | Choose which blueprint type to create. Port.io scopes entity creation to a blueprint. | Low | Existing blueprints list | Dropdown as step 1 of create flow, or navigate from blueprint context |
| Owner field (required) | Assign owner(s). Required field with min 1 per current schema (`EntityCreate.owner`). | Low | Existing `owner` field, validated by backend | Multi-value text input for owner strings |
| Relation assignment on entity | Link to related entities during create/edit. Port.io allows entity relation linking. | Med | Existing relation CRUD endpoints; relation definitions specify target blueprint and cardinality | Entity picker: search entities of target blueprint, select one (single) or many. Show current relations, allow add/remove. |
| Inline validation feedback | Show validation errors from backend (missing required properties, type mismatches, identifier conflicts) mapped to specific form fields. Port.io shows inline form validation. | Med | Backend returns structured error responses with field paths | Parse 422 errors, map to form field error states |

### Integration Management UI

| Feature | Why Expected | Complexity | Dependencies | Notes |
|---------|--------------|------------|--------------|-------|
| Integration list view | All integrations: connector type, enabled status, last sync time, health badge. Port.io Data Sources page shows exactly this. | Low | Existing `GET /api/v1/integrations` returns all needed fields including `sync_state`, `enabled`, `connector_type` | Table with status badges (green=healthy, red=last sync failed, gray=disabled) |
| Create integration form | New integration: identifier, title, connector_type selector, credentials, schedule, enabled toggle. Port.io has an "install integration" flow with connector-specific credential fields. | Med | Existing `POST /api/v1/integrations` | Connector type selector (gitlab/github/kubernetes) that conditionally shows relevant credential fields (API token + URL for git, kubeconfig for K8s) |
| Edit integration | Update title, credentials, schedule, enabled. Port.io: Settings tab on integration page. | Low | Existing `PATCH /api/v1/integrations/{id}` | Reuse create form in edit mode; credentials show "configured" if set, allow re-entry |
| Delete integration with confirmation | Remove integration. Warn about orphaned entities. | Low | Existing `DELETE /api/v1/integrations/{id}` | Confirmation dialog |
| Trigger sync buttons (full + incremental) | Manual sync from UI. Port.io shows sync button on each integration. Both types are distinct actions. | Low | Existing `POST /api/v1/integrations/{id}/sync` and `sync/incremental`, returns `SyncTriggerResponse` | Two buttons; show "pending" state after trigger; disable while last run is not completed |
| Sync run history table | Past runs: status, type (full/incremental), timestamps, entity counts (processed/created/updated), errors. Port.io displays ingestion results with success/failure counts. | Med | Existing `GET /api/v1/integrations/{id}/sync-runs` returns `SyncRunResponse` with all fields | Table with expandable error details row, status badges (pending/running/completed/failed), duration calculation |
| Credential management (masked) | Show credentials are configured without revealing. Port.io masks credentials. Backend already excludes credentials from responses. | Low | `IntegrationConfigResponse` has no `credentials` field by design | Show "Credentials configured" or "No credentials" badge; edit form allows re-entering |
| Mapping configuration view | JQ mappings for an integration: source_kind, JQ expression, target blueprint, sample I/O. Port.io has a mapping configuration page per integration. | Med | Existing `GET /api/v1/integrations/{id}/mappings` returns `MappingConfigResponse` | Read-only cards or table rows showing source_kind, JQ expression (code block), sample input/output |

## Differentiators

Features that set Context Lake apart. Not expected, but valued.

| Feature | Value Proposition | Complexity | Dependencies | Notes |
|---------|-------------------|------------|--------------|-------|
| Live JQ mapping playground | Test JQ expressions against sample data before saving. Port.io has mapping config but no live preview. Leverages our existing JQ engine. | Med | Existing `MappingConfigCreate.sample_input` validation already evaluates JQ server-side | Split-pane: input JSON (left) + JQ expression (center) + live output (right). Debounced API call to validate. |
| Schema change dry-run visualization | Before applying blueprint changes, show exactly which entities break and why. No other IDP exposes this granularity. Safety net for schema evolution. | Med | Existing `/schema-changes/dry-run` returns `affected_count` + `violations` list | Diff view: current schema vs proposed, list of affected entities with violation reasons |
| Semantic search relevance scoring | Show confidence/similarity score on semantic search results. Most IDPs have keyword search only. Our pgvector already produces similarity scores. | Low | Existing semantic search can return scores | Relevance badge (e.g., "92% match") on each result |
| Property-level provenance in edit forms | When editing an entity, show which integration sourced each property. No other IDP shows per-property provenance inline. Warns before overwriting synced data. | Med | Existing provenance endpoint + existing provenance badges in detail view | Icon next to each form field: "Synced from GitLab" with timestamp. Yellow warning if user edits a synced property. |
| Bulk entity operations | Select multiple entities, perform bulk delete/update/re-assign. Port.io supports bulk ops in catalog views. Most open-source IDPs do not. | High | Needs new backend batch endpoint | Checkbox selection in catalog table, bulk action toolbar. Defer to v1.4. |
| Graph-aware dashboard widget | Widget showing most connected entities, orphan entities, relationship density. Unique to Context Lake's knowledge graph focus. | Med | Neo4j graph queries; existing graph health endpoint | Extends dashboard into graph intelligence territory |

## Anti-Features

Features to explicitly NOT build in this milestone.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| Drag-and-drop dashboard builder | Port.io offers customizable widget placement with grid layout, resize handles, drag reorder. This is an entire product feature (requires grid engine, persistence, widget registry). | Fixed dashboard layout with predefined widget positions. Ship specific widgets, not a widget framework. |
| Self-service action execution engine | Port.io flagship: define actions with input forms, trigger backend workflows (webhooks, CI pipelines), approval flows. Requires workflow backend infrastructure. Explicitly out of scope per PROJECT.md. | Entity CRUD forms cover "create stuff from UI." Defer action engine to future milestone. |
| Custom dashboard widget types | Port.io supports iframe, custom, action, action-run widgets. Building a widget plugin system is a project in itself. | Ship the 5 specific widgets needed (stat cards, chart, activity, sync health, quick actions). No extensibility needed yet. |
| RBAC on blueprints/entities | Restricting who can create/edit which blueprints/entities needs a full permission model (roles, scopes, inheritance). Out of scope per PROJECT.md. | All authenticated users can manage everything. Defer RBAC to enterprise phase. |
| Visual blueprint builder (drag-and-drop graph) | Port.io Builder page lets you create relations by dragging between nodes on the graph. Beautiful but requires canvas interaction layer, form integration, edge creation UX. | Form-based blueprint editor for CRUD. Existing data-model graph provides read-only visualization. |
| Mapping editor with visual JQ pipeline | Visual JQ pipeline builder (drag blocks to compose transformations) is a separate product. JQ is powerful but inherently textual. | Text-based JQ editor with live preview (the differentiator above). Link to JQ language docs. |
| SSO/SAML login | Deferred to enterprise phase per PROJECT.md. | Simple username/password login form. JWT auth already exists in backend. |
| Real-time sync status via WebSocket/SSE | Live-updating sync progress would be ideal but requires WebSocket infrastructure and frontend state management. | Poll sync run status on the integration detail page. Manual refresh for now. |

## Feature Dependencies

```
Login Page (prerequisite if auth enforced)
  |
  v
Dashboard Home Page (independent, buildable in parallel)
  --> Entity Count Cards (reads blueprint graph endpoint)
  --> Recent Activity Feed (NEW endpoint: recent entities)
  --> Sync Health Overview (reads integration + sync-run endpoints)
  --> Quick Action Buttons (links to management pages)
  --> Blueprint Breakdown Chart (same data as count cards)

Search Page (semi-independent)
  --> Full-page search (promotes existing Cmd+K logic to page)
  --> Blueprint Type Facet (reads blueprints list)
  --> Property Facets (reads selected blueprint's schema)
  --> Mode Toggle (reuses existing structured/semantic toggle)

Blueprint Management (builds on existing API, unblocks entity management)
  --> Blueprint List View
    --> Create Blueprint Form
      --> Property Editor (add/edit/remove properties)
      --> Relation Editor (add/edit/remove relations)
    --> Edit Blueprint (reuses create form)
    --> Delete Blueprint (confirmation dialog)
    --> Schema Change Impact Preview (dry-run endpoint)

Entity Management (DEPENDS ON blueprint management for schema understanding)
  --> Entity Create Form (blueprint schema drives form fields)
    --> Entity Edit Form (reuses create form)
    --> Relation Assignment (depends on relation definitions)
    --> Inline Validation (parse backend errors)

Integration Management (independent of blueprint/entity management)
  --> Integration List View
    --> Create Integration Form (connector-type-specific fields)
    --> Edit Integration (reuses create form)
    --> Delete Integration (confirmation dialog)
  --> Trigger Sync Buttons (full + incremental)
  --> Sync Run History Table
  --> Mapping Configuration View
    --> JQ Mapping Playground (differentiator, optional)
```

## MVP Recommendation

### Phase 1: Dashboard + Search (build first, ~2 weeks)
1. **Dashboard home page** -- Stat cards, sync health, recent activity, quick actions, breakdown chart. Replaces the bare redirect to /catalog. Low-to-medium complexity, highest visibility improvement.
2. **Dedicated search page** -- Promote Cmd+K to full page with URL state, blueprint facet, mode toggle, property filters. Low complexity since core logic exists.

**Rationale:** Quick wins that immediately transform the product feel from "read-only catalog viewer" to "portal." No heavy form building yet.

### Phase 2: Blueprint Management (build second, ~2-3 weeks)
3. **Blueprint list + create/edit/delete** -- Full CRUD with the property editor and relation editor. The property editor is the single hardest UI component in the milestone.
4. **Schema change impact preview** -- Safety net leveraging existing dry-run endpoint.

**Rationale:** Blueprint management must precede entity management because entity forms are generated from blueprint schemas. Building the property editor also establishes patterns (dynamic form rows, type-dependent sub-fields) that entity forms will reuse.

### Phase 3: Entity + Integration Management (build third, ~3 weeks)
5. **Entity create/edit forms** -- Schema-driven dynamic forms. Reuses patterns from the blueprint property editor.
6. **Integration management UI** -- List, create, edit, delete + sync triggers + run history. All APIs exist, mostly table + form UI.

**Rationale:** Entity forms depend on understanding blueprint schemas. Integration management is independent but groups logically here since Phase 1 and 2 are higher priority.

### Defer to v1.4+
- Bulk entity operations (High complexity, needs backend batch endpoints)
- Graph-aware dashboard widgets (Nice-to-have, not management feature)
- Live JQ mapping playground (Could be Phase 3 stretch goal)
- Real-time sync status via WebSocket/SSE
- Drag-and-drop dashboard customization

## Complexity Assessment

| Feature Area | Table Stakes Count | Estimated Effort | Risk Level | Key Risk |
|-------------|-------------------|------------------|------------|----------|
| Dashboard | 5 features | 1-2 weeks | Low | New "recent activity" endpoint is the only backend work |
| Search Page | 6 features | 1 week | Low | Reuses existing search infrastructure entirely |
| Blueprint Mgmt | 7 features | 2-3 weeks | **High** | Property editor is the hardest UI; dynamic form rows with type-dependent sub-fields |
| Entity Mgmt | 6 features | 2-3 weeks | **High** | Schema-driven dynamic forms; mapping every property type to a form widget |
| Integration Mgmt | 8 features | 1-2 weeks | Low-Med | All backend APIs exist; connector-specific credential forms need design |

**Total estimated effort:** 7-11 weeks for all table stakes features.

## Sources

- [Port.io Dashboard Page](https://docs.port.io/customize-pages-dashboards-and-plugins/page/dashboard-page/)
- [Port.io Data Widgets](https://docs.port.io/customize-pages-dashboards-and-plugins/dashboards/data-widgets/)
- [Port.io Personal Widgets](https://docs.port.io/customize-pages-dashboards-and-plugins/dashboards/personal-widgets/)
- [Port.io Custom Widgets](https://docs.port.io/customize-pages-dashboards-and-plugins/dashboards/custom-widgets/)
- [Port.io Blueprint Setup](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/setup-blueprint/)
- [Port.io Properties](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/setup-blueprint/properties/)
- [Port.io Relations](https://docs.port.io/build-your-software-catalog/customize-integrations/configure-data-model/relate-blueprints/)
- [Port.io Self-Service Action Forms](https://docs.port.io/actions-and-automations/create-self-service-experiences/setup-ui-for-action/)
- [Port.io Advanced Form Configurations](https://docs.port.io/actions-and-automations/create-self-service-experiences/setup-ui-for-action/advanced-form-configurations/)
- [Port.io Integration Management](https://docs.port.io/build-your-software-catalog/sync-data-to-catalog/)
- [Backstage Catalog Customization](https://backstage.io/docs/features/software-catalog/catalog-customization/)
- [Backstage Search Getting Started](https://backstage.io/docs/features/search/getting-started/)
- [Backstage Search Concepts](https://backstage.io/docs/features/search/concepts/)
- [Cortex vs OpsLevel](https://www.cortex.io/compare/cortex-vs-opslevel)
- [react-jsonschema-form v6.x](https://github.com/rjsf-team/react-jsonschema-form) -- potential library for schema-driven entity forms
- [Port.io Widget Hackathon 2025](https://www.port.io/blog/widget-hackathon-2025)
