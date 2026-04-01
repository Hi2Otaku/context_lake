# Technology Stack: v1.3 Self-Service Portal Additions

**Project:** Context Lake - Internal Developer Portal
**Milestone:** v1.3 Self-Service Portal
**Researched:** 2026-04-01
**Scope:** NEW dependencies only -- existing stack (Next.js 15, React 19, shadcn/ui, TanStack Query/Table, react-force-graph-2d, React Flow) is validated and not re-researched.

## Recommended Additions

### Form Engine

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| react-hook-form | ^7.72.0 | Form state management | Uncontrolled form approach minimizes re-renders. Handles dynamic field arrays (blueprint property editor), conditional fields (entity forms driven by blueprint schema), and complex nested objects. v8 is beta -- stay on v7. shadcn/ui Form component is built on react-hook-form, so this is the blessed path. | HIGH |
| zod | ^3.25.0 (with zod/v4 subpath) | Schema validation | Zod 4 introduces `z.fromJSONSchema()` which converts JSON Schema to Zod schemas at runtime -- critical for converting Blueprint property schemas to form validators. Use the `zod/v4` subpath export from the zod@3.25.x package. Experimental but functional for our limited type set. | MEDIUM-HIGH |
| @hookform/resolvers | ^5.2.2 | RHF-Zod bridge | Connects Zod schemas to react-hook-form validation. Stable, well-maintained. Required glue between form state and validation. | HIGH |

**Why react-hook-form + zod (not alternatives):**
- shadcn/ui's Form component is built on react-hook-form + zod. Using anything else fights the component library.
- Zod 4's `z.fromJSONSchema()` provides JSON-Schema-to-validator conversion, though for our limited PropertyType set (5 types, 6 formats) a manual mapping may be more predictable (see Risk section).
- Alternatives like Formik are heavier, re-render more, and lack the JSON Schema bridge.

### Dashboard Charts

| Technology | Version | Purpose | Why | Confidence |
|------------|---------|---------|-----|------------|
| recharts | ^3.8.1 | Chart rendering | shadcn/ui's Chart component is built on Recharts v3. Dashboard charts (entity count by blueprint, sync activity over time, health status distribution) use the same theming and design language as the rest of the UI. Bar, Line, Area, Pie, Radial all available. Actively maintained -- v3.8.1 released March 2026. | HIGH |

**Why recharts (not alternatives):**
- shadcn/ui Chart component already wraps Recharts with consistent theming. Adding Tremor, Nivo, or Chart.js means two charting systems fighting each other.
- Dashboard needs are simple: bar charts for entity counts, line charts for sync activity, pie/radial for status distribution. Recharts covers all.
- Tremor is also built on Recharts but adds its own abstraction layer on top of shadcn's -- redundant.

### shadcn/ui Component Additions

These are not npm dependencies (shadcn copies source files into your project). Listed here for the `npx shadcn add` commands needed.

| Component | Purpose | Needed For |
|-----------|---------|------------|
| `form` | Form field wrapper with RHF + Zod integration | All forms (blueprint editor, entity editor, integration config) |
| `select` | Dropdown select | Property type selector, format selector, on_delete picker |
| `checkbox` | Boolean toggle (form context) | Required field checkboxes, boolean property inputs |
| `switch` | Toggle switch | Boolean settings, enable/disable integration |
| `label` | Form field labels | All form fields |
| `popover` | Popover container | Date picker, combobox dropdown |
| `calendar` | Date picker calendar | datetime format property inputs |
| `chart` | Recharts wrapper with theming | Dashboard charts (pulls in recharts as transitive dep) |
| `alert` | Alert messages | Validation errors, sync warnings, destructive action confirmations |
| `progress` | Progress bar | Sync progress indicator |
| `accordion` | Collapsible sections | Blueprint property groups, integration settings sections |
| `avatar` | User/entity avatars | Activity feed, entity cards on dashboard |
| `radio-group` | Radio button group | Single-choice property inputs (enum with few options) |

**Already installed (no action needed):** button, card, command, dialog, dropdown-menu, input, input-group, badge, breadcrumb, pagination, scroll-area, separator, sheet, sidebar, skeleton, table, tabs, textarea, toggle, tooltip.

## What NOT to Add

| Category | What Exists Already | Why No New Dependency |
|----------|-------------------|---------------------|
| Date handling | Native `Date` + `Intl.DateTimeFormat` | Dashboard date ranges and datetime property display don't need date-fns or dayjs. shadcn Calendar handles date picking. Only add date-fns later if date math (relative time, durations) proves insufficient with native APIs. |
| Multi-select | cmdk (already installed) + Popover + Badge | Build multi-select from existing Command + Popover + Badge components. The cmdk library powers shadcn's Combobox pattern. No separate multi-select package needed. |
| Credential inputs | HTML `<input type="password">` + shadcn Input | Secrets are typed once and sent to backend over HTTPS. No specialized credential library needed. Use `type="password"` with `autocomplete="new-password"`. Backend stores encrypted; frontend handles transient input only. |
| State management | TanStack React Query (installed) | Server state is the primary concern. Form state handled by react-hook-form. No Zustand, Redux, or Jotai needed. |
| Drag and drop | Not needed | Blueprint property ordering could use DnD later, but v1.3 scope doesn't require reordering. Defer @dnd-kit or similar. |
| Rich text editor | Not needed | Markdown property format exists in the schema but v1.3 forms use textarea. Defer tiptap/slate to a future milestone if markdown editing UX is requested. |
| Toast notifications | Not needed yet | shadcn has a `sonner` integration for toasts. Add when real-time sync status notifications are needed (likely mid-milestone). Not a research concern. |
| Icon picker | Not needed | Blueprint icon field is a free-text string. A visual icon picker would be nice UX but is not in scope. Use text input for now. |

## Alternatives Considered

| Category | Recommended | Alternative | Why Not |
|----------|-------------|-------------|---------|
| Form library | react-hook-form | Formik | Controlled approach = more re-renders, larger bundle, no shadcn/ui integration. |
| Form library | react-hook-form | TanStack Form | Newer, less ecosystem support, shadcn/ui Form is explicitly built on RHF. Switching means rewriting the Form component. |
| Validation | zod | ajv | Ajv validates JSON Schema directly but doesn't integrate with RHF natively. Zod provides validation AND TypeScript type inference. @hookform/resolvers bridges them. |
| Validation | zod z.fromJSONSchema() | json-schema-to-zod | json-schema-to-zod is no longer maintained as of March 2026. Zod 4's native method replaces it. |
| Charts | recharts (via shadcn Chart) | tremor | Tremor adds its own component layer on top of Recharts. Since shadcn/ui already wraps Recharts, adding Tremor creates conflicting abstractions over the same underlying library. |
| Charts | recharts (via shadcn Chart) | nivo | Different rendering approach with its own theming system. Does not match shadcn design tokens. Overkill for dashboard stat widgets. |
| Charts | recharts (via shadcn Chart) | chart.js (react-chartjs-2) | Canvas-based rendering, different paradigm than shadcn's SVG approach. Less composable in React. |
| Date library | Native Date APIs | date-fns | Premature dependency. Add only if native Intl formatting proves insufficient for the actual use cases. |

## Dynamic Form Generation Strategy

The core technical challenge of v1.3 is converting Blueprint `PropertyDefinition` (stored in PostgreSQL JSONB) to validated form fields at runtime.

**Backend PropertyDefinition shape:**
```python
class PropertyDefinition:
    type: PropertyType       # string | number | boolean | array | object
    title: str
    description: str | None
    format: PropertyFormat | None  # url | email | datetime | markdown | user | team
    enum: list[str] | None
    default: Any | None
```

**Frontend pipeline:**
```
Blueprint schema (from GET /api/blueprints/{id})
  -> Build Zod schema per PropertyDefinition (manual switch on type/format)
  -> zodResolver(z.object({ ...fieldSchemas })) connects to react-hook-form
  -> Render form fields based on PropertyType + PropertyFormat
  -> Form submission -> POST/PUT /api/entities
```

**PropertyType to Form Component Mapping:**

| PropertyType | PropertyFormat | Form Component | shadcn Components Used |
|--------------|---------------|----------------|----------------------|
| string | (none) | Text input | Input |
| string | url | URL input with validation | Input (type="url") |
| string | email | Email input with validation | Input (type="email") |
| string | datetime | Date picker | Popover + Calendar |
| string | markdown | Multi-line textarea | Textarea |
| string | user | Entity combobox (filtered to user blueprint) | Command + Popover (existing) |
| string | team | Entity combobox (filtered to team blueprint) | Command + Popover (existing) |
| string | (with enum) | Select dropdown | Select |
| number | (none) | Number input | Input (type="number") |
| boolean | (none) | Switch toggle | Switch |
| array | (none) | Multi-value input with add/remove | Input + Badge + Button |
| object | (none) | Nested form group (recursive) | Card + recursive field rendering |

## Credential Handling Approach

For integration management UI (connector credentials: GitLab tokens, GitHub PATs, K8s kubeconfig):

1. **Input:** Standard `<input type="password">` via shadcn Input with `autocomplete="new-password"` to prevent browser autofill of unrelated passwords
2. **Display:** Show masked value (e.g., "ghp_****ab3f") for existing credentials. Backend API must never return full secret -- only presence indicator and last 4 chars
3. **Edit pattern:** "Click to change" -- show masked display by default, reveal password input only when user explicitly wants to update the credential
4. **Submission:** Send credential value only when changed. Clear from form state after successful save
5. **Storage:** Entirely backend responsibility (encrypted at rest in PostgreSQL). Frontend never persists credentials to localStorage/sessionStorage
6. **No special library needed** -- this is a UI pattern using existing shadcn Input + Button components

## Installation

```bash
# New npm dependencies (3 packages total)
npm install react-hook-form zod @hookform/resolvers

# New shadcn/ui components (copy-paste into project, not npm deps)
# The chart component will pull in recharts as a transitive dependency
npx shadcn@latest add form select checkbox switch label popover calendar chart alert progress accordion avatar radio-group
```

**Total new npm dependencies: 3** (react-hook-form, zod, @hookform/resolvers).
recharts arrives as a transitive dependency via shadcn's chart component.

## Version Pinning Strategy

```json
{
  "react-hook-form": "^7.72.0",
  "zod": "^3.25.0",
  "@hookform/resolvers": "^5.2.2"
}
```

- Pin react-hook-form to `^7.x` -- do NOT adopt v8 beta (v8.0.0-beta.1 released Jan 2026, breaking changes, not production-ready).
- Zod uses `^3.25.x` which includes the `zod/v4` subpath export containing `z.fromJSONSchema()`.
- @hookform/resolvers `^5.x` supports both RHF v7 and Zod v4 subpath.
- recharts arrives transitively via shadcn Chart. If pinning directly: `^3.8.0`.

## Risk: Zod 4 fromJSONSchema() is Experimental

`z.fromJSONSchema()` is marked experimental in Zod 4 docs and may undergo API changes.

**Mitigation strategy:**
1. Do NOT use `z.fromJSONSchema()` as the primary approach. Our PropertyType set is small and well-defined (5 types, 6 formats).
2. Build a manual `blueprintSchemaToZod(properties, required)` utility that switches on PropertyType/PropertyFormat to construct Zod schemas. This is approximately 60 lines of code and fully predictable.
3. Reserve `z.fromJSONSchema()` as a potential optimization only if users create deeply nested object/array schemas that make manual mapping unwieldy.
4. The manual mapping function is the single point of change if Zod APIs evolve.

**Recommendation:** Manual PropertyType-to-Zod mapping. More predictable, no experimental API dependency, trivial to test.

## Sources

- [react-hook-form npm](https://www.npmjs.com/package/react-hook-form) - v7.72.0, latest stable
- [react-hook-form v8 beta releases](https://github.com/react-hook-form/react-hook-form/releases) - v8.0.0-beta.1, not production-ready
- [@hookform/resolvers npm](https://www.npmjs.com/package/@hookform/resolvers) - v5.2.2
- [zod npm](https://www.npmjs.com/package/zod) - v3.25.x with zod/v4 subpath
- [Zod 4 JSON Schema docs](https://zod.dev/json-schema) - z.fromJSONSchema() experimental API
- [Zod 4 release notes](https://zod.dev/v4) - versioning and subpath export strategy
- [recharts npm](https://www.npmjs.com/package/recharts) - v3.8.1, published March 2026
- [shadcn/ui Chart component](https://ui.shadcn.com/docs/components/radix/chart) - built on Recharts v3
- [shadcn/ui Form component](https://ui.shadcn.com/docs/forms/react-hook-form) - built on react-hook-form + zod
- [shadcn/ui Date Picker](https://ui.shadcn.com/docs/components/radix/date-picker) - Popover + Calendar composition
- [shadcn/ui Combobox](https://ui.shadcn.com/docs/components/radix/combobox) - Command + Popover composition
- [shadcn/cli v4 changelog](https://ui.shadcn.com/docs/changelog/2026-03-cli-v4) - March 2026 update
- [shadcn/ui chart library discussion](https://github.com/shadcn-ui/ui/discussions/4133) - community consensus on Recharts
