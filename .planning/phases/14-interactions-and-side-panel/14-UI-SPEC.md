---
status: approved
phase: 14
phase_name: Interactions and Side Panel
design_system: shadcn/ui v4 (base-nova style, neutral base, oklch)
created: 2026-03-31
---

# UI Design Contract: Phase 14 — Interactions and Side Panel

## Tool

shadcn/ui v4 with base-nova style. Detected from `frontend/components.json`.

- Style: base-nova
- Base color: neutral
- CSS variables: oklch color system
- Icon library: Lucide
- Radius: 0.625rem (--radius)
- Registries: none (shadcn official only)

## Spacing

8-point scale inherited from Phase 13. All spacing values multiples of 4px.

| Token | Value | Usage |
|-------|-------|-------|
| `xs` | 4px | Icon-to-text gap inside panel header |
| `sm` | 8px | Gap between property rows in side panel |
| `md` | 16px | Side panel section padding, internal content margins |
| `lg` | 24px | Side panel header/footer vertical padding |
| `xl` | 32px | Not used this phase |

### Phase-Specific Spacing

| Element | Value | Reason |
|---------|-------|--------|
| Side panel width | 400px | CONTEXT.md locked decision |
| Side panel internal padding | 24px | Comfortable reading width at 400px - 48px = ~352px content |
| Section gap (between panel sections) | 24px | Clear visual separation between title, description, properties, relations |
| Properties table row height | 36px | Readable row with 8px vertical padding |
| Relations list item height | 40px | Room for relation name + target badge |
| Panel-to-graph gap | 0px | Panel overlays graph edge, no gap |

Source: CONTEXT.md (400px width), Phase 13 UI-SPEC spacing scale.

## Typography

Inherits Phase 13 font stack (`--font-sans` / Geist Sans). 4 sizes for this phase, 2 weights.

| Role | Size | Weight | Line Height | Usage |
|------|------|--------|-------------|-------|
| Panel title | 18px | 600 (semibold) | 1.3 | Selected blueprint name in panel header |
| Section heading | 14px | 600 (semibold) | 1.2 | "Properties", "Relations" section labels |
| Body text | 14px | 400 (regular) | 1.5 | Description text, property values, relation names |
| Caption | 12px | 400 (regular) | 1.4 | Property types, secondary labels |

Source: Phase 13 UI-SPEC typography, shadcn base-nova defaults.

## Color

### Surface Distribution (60/30/10)

| Layer | Percentage | Token | Usage |
|-------|-----------|-------|-------|
| Dominant (graph canvas) | 60% | `--background` | React Flow canvas fills viewport |
| Secondary (side panel) | 30% | `--card` | Panel background surface |
| Accent (selection, CTA) | 10% | Per-node palette accent | Selected node border, "View entities" button |

### Node Selection Color

| State | Border Width | Border Color | Shadow |
|-------|-------------|-------------|--------|
| Default | 1px | Node palette border color | none |
| Selected | 2px | Node palette accent color (vivid) | `0 0 0 4px` with accent color at 20% opacity (glow ring) |

The selected node uses the same accent color already defined in Phase 13 palette. The 4px ring shadow adds a visible glow to make selection unmistakable at any zoom level.

Source: CONTEXT.md locked decision (2px border using node's vivid accent color), STATE.md decision.

### Side Panel Colors

| Element | CSS Variable | Purpose |
|---------|-------------|---------|
| Panel background | `--card` | Matches card surface from design system |
| Panel border (left edge) | `--border` | 1px left border separating panel from graph |
| Panel header text | `--card-foreground` | Blueprint title |
| Description text | `--muted-foreground` | Secondary content |
| Section heading text | `--card-foreground` | "Properties", "Relations" labels |
| Property name | `--card-foreground` | Property identifier |
| Property type badge | `--muted` bg, `--muted-foreground` text | Type indicator (string, number, etc.) |
| Separator lines | `--border` | Between sections |
| CTA button | `--primary` bg, `--primary-foreground` text | "View N entities" button |

### Reserved Accent Usage

| Element | How Color Is Applied |
|---------|---------------------|
| Selected node border | 2px solid, node's vivid accent color |
| Selected node glow ring | `box-shadow: 0 0 0 4px hsla(H, 65%, 50%, 0.2)` |
| Panel header icon background | Node's accent color (matches selected node) |
| "View entities" button | `--primary` (global accent, not node-specific) |

Source: Phase 13 UI-SPEC palette, CONTEXT.md decisions.

## Layout

### Side Panel Architecture

**Implementation: Conditional div, NOT shadcn Sheet.** The panel renders as a sibling div alongside the React Flow container. This avoids portal-based click interception that would break graph interactions.

Source: STATE.md accumulated decision — "Side panel as conditional div, not shadcn Sheet (avoids portal click interception)".

```
+--------------------------------------------------+------------+
|                                                  |            |
|              React Flow Canvas                   | Side Panel |
|              (flex: 1)                           | (w-[400px])|
|                                                  |            |
|                                                  |  [Header]  |
|                                                  |  [Desc]    |
|   [Controls]                                     |  [Props]   |
|                                                  |  [Rels]    |
|                                                  |  [CTA]     |
+--------------------------------------------------+------------+
```

- Parent container: `flex` row, full viewport height `h-[calc(100vh-48px)]`
- Graph area: `flex-1 min-w-0` (shrinks when panel opens)
- Side panel: `w-[400px] flex-shrink-0`, conditionally rendered when a node is selected
- Transition: panel slides in from right with `transition-all duration-200 ease-out`
- When panel opens, graph area shrinks by 400px; React Flow auto-adjusts via its resize observer
- Panel is scrollable via `overflow-y-auto` for blueprints with many properties/relations

### Side Panel Anatomy

```
+----------------------------------------+
| [X]                                    |  <- Close button, top-right
|                                        |
| [Icon]  Blueprint Title               |  <- 18px semibold
| Description text goes here...          |  <- 14px regular, muted
|                                        |
| ────────────────────────────────────── |  <- Separator
|                                        |
| 42 entities                            |  <- Entity count
| [ View 42 entities -> ]               |  <- Primary CTA button
|                                        |
| ────────────────────────────────────── |  <- Separator
|                                        |
| Properties                             |  <- 14px semibold heading
| name          string                   |  <- Property rows
| version       string                   |
| stars         number                   |
|                                        |
| ────────────────────────────────────── |  <- Separator
|                                        |
| Relations                              |  <- 14px semibold heading
| depends_on -> service (many)           |  <- Relation rows
| owned_by -> team (single)              |
+----------------------------------------+
```

### Side Panel Sections (top to bottom)

1. **Header**: Icon (28x28, using `BlueprintIcon` pattern from Phase 13) + title (18px semibold) + close button (top-right, ghost variant, X icon)
2. **Description**: Blueprint description text (14px regular, `--muted-foreground`). Hidden if description is null.
3. **Entity Count + CTA**: Count display + "View N entities" button (full width, `default` variant)
4. **Properties Table**: Two-column layout — property name (left, `--card-foreground`) and type badge (right, `Badge` variant="secondary"). Empty state: "No properties defined" in muted text.
5. **Relations List**: Each relation shows: relation key, arrow, target blueprint identifier, and cardinality indicator (single/many). Empty state: "No relations defined" in muted text.

### React Flow Configuration Changes (from Phase 13)

| Setting | Phase 13 Value | Phase 14 Value | Reason |
|---------|---------------|---------------|--------|
| `onNodeClick` | not set | Callback setting selected node ID | Enables selection |
| `onPaneClick` | not set | Callback clearing selected node ID | Deselect on canvas click |

All other React Flow settings remain unchanged from Phase 13.

### Keyboard Interactions

| Key | Action |
|-----|--------|
| `Escape` | Deselect node and close side panel |
| `+` / `-` | Zoom in/out (React Flow built-in) |
| Arrow keys | Pan canvas (React Flow built-in) |

Source: CONTEXT.md locked decisions (Escape to deselect, React Flow keyboard shortcuts).

## Copywriting

| Element | Copy | Notes |
|---------|------|-------|
| Panel close button | `aria-label="Close panel"` | Screen reader label |
| Entity count (singular) | "1 entity" | In side panel |
| Entity count (plural) | "{n} entities" | In side panel |
| CTA button (singular) | "View 1 entity" | Links to catalog |
| CTA button (plural) | "View {n} entities" | Links to catalog |
| CTA button (zero) | "View in catalog" | No count when zero entities |
| Properties heading | "Properties" | Section label |
| Properties empty state | "No properties defined" | When schema.properties is empty |
| Relations heading | "Relations" | Section label |
| Relations empty state | "No relations defined" | When relations is empty |
| Relation cardinality (single) | "single" | Badge text next to relation |
| Relation cardinality (many) | "many" | Badge text next to relation |
| Description empty state | (section hidden) | Do not show "No description" — just hide the section |

### Navigation URL

Catalog click-through URL: `/catalog?type={blueprint_identifier}`

The existing catalog page uses `?type=` query parameter for blueprint filtering (verified from `frontend/src/app/catalog/page.tsx`).

Source: CONTEXT.md (catalog navigation), existing catalog page code.

### Destructive Actions

None. This phase is entirely read-only interaction.

## Registry

### shadcn Official Components Used

| Component | Already Installed | Usage |
|-----------|-------------------|-------|
| `badge` | Yes | Property type badges, cardinality indicators |
| `button` | Yes | "View entities" CTA, close panel button |
| `separator` | Yes | Between panel sections |
| `scroll-area` | Yes | Panel content scrolling |

No new shadcn components need to be installed.

### Third-Party Registries

None declared. No third-party registries in `components.json`.

## Component Inventory

| Component | Type | File Path | New/Existing |
|-----------|------|-----------|-------------|
| `DataModelGraph` | Graph canvas wrapper | `frontend/src/components/data-model/data-model-graph.tsx` | Existing (modified) |
| `BlueprintNode` | React Flow custom node | `frontend/src/components/data-model/blueprint-node.tsx` | Existing (no changes) |
| `BlueprintDetailPanel` | Side panel | `frontend/src/components/data-model/blueprint-detail-panel.tsx` | New |
| `page.tsx` | Page shell | `frontend/src/app/data-model/page.tsx` | Existing (modified) |

### Data Fetching Strategy

When a node is selected, fetch full blueprint details via the existing `getBlueprint(identifier)` API function. Use a react-query hook wrapping this call, enabled only when a node is selected. The `DataModelNode` from the graph response already has title, icon, description, and entity_count for the header — the full fetch adds schema.properties and relations.

Source: CONTEXT.md (Claude's discretion on data fetching), existing `frontend/src/lib/api/blueprints.ts`.

## Interaction States

### Node States (updated from Phase 13)

| State | Visual Treatment |
|-------|-----------------|
| Default | Node fill + 1px border from palette, no shadow |
| Hover | Cursor `pointer`, subtle box-shadow (`0 2px 8px rgba(0,0,0,0.08)` light / `0 2px 8px rgba(0,0,0,0.3)` dark) |
| Selected | 2px border using node's vivid accent color + 4px glow ring shadow at 20% opacity |
| Unrelated (when a node is selected) | No dimming — all nodes remain at full opacity. Dimming deferred to Phase 15 or later. |

### Side Panel States

| State | Visual Treatment |
|-------|-----------------|
| Closed | Panel not rendered, graph fills full width |
| Open (loading) | Panel visible at 400px, content area shows skeleton placeholders for properties and relations |
| Open (loaded) | Full content rendered with all sections |
| Open (error) | Panel shows header from graph data + "Unable to load details" message in body |

### Panel Loading Skeleton

When blueprint details are being fetched:
- Header: rendered immediately from graph node data (title, icon, entity count are already available)
- Description: `Skeleton` 80% width, h-4
- Properties section: 3x `Skeleton` rows, h-4, alternating 60%/40% width
- Relations section: 2x `Skeleton` rows, h-4, 70% width

### Controls Component

React Flow `<Controls>` remains at bottom-left (inherited from Phase 13). No custom control buttons added. The built-in controls provide:
- Zoom in (+)
- Zoom out (-)
- Fit view (reset viewport)
- Interactive toggle (lock/unlock)

Source: CONTEXT.md locked decision (React Flow built-in Controls, already rendered from Phase 13).

## Accessibility

| Concern | Implementation |
|---------|---------------|
| Keyboard navigation | Tab to nodes (React Flow built-in), Escape to close panel |
| Focus management | When panel opens, do NOT move focus to panel — user may want to continue navigating graph. Panel close button is focusable via Tab. |
| Focus indicator | `--ring` CSS variable for focus outline on close button and CTA |
| Screen reader (panel) | Panel uses `role="complementary"` with `aria-label="Blueprint details"` |
| Screen reader (close) | Close button has `aria-label="Close panel"` |
| Screen reader (CTA) | "View {n} entities" is self-descriptive |
| Color contrast | All text on `--card` background uses `--card-foreground` or `--muted-foreground` (AA compliant by design system) |
| Reduced motion | Panel slide-in transition respects `prefers-reduced-motion: reduce` — use `motion-safe:` Tailwind prefix |

## Dark/Light Theme Contract

Inherits Phase 13 theme contract. Additional elements for this phase:

| Element | Light | Dark | CSS Variable |
|---------|-------|------|-------------|
| Side panel background | White | Near-black | `--card` |
| Side panel border | Light gray | Dark gray | `--border` |
| Panel title text | Near-black | Near-white | `--card-foreground` |
| Description text | Medium gray | Light gray | `--muted-foreground` |
| Section headings | Near-black | Near-white | `--card-foreground` |
| Property type badge bg | Light gray | Dark gray | `--muted` |
| Property type badge text | Medium gray | Light gray | `--muted-foreground` |
| Separator | Light gray | Dark gray | `--border` |
| CTA button | Primary bg | Primary bg | `--primary`, `--primary-foreground` |
| Close button | Ghost | Ghost | Inherits ghost variant styling |

Node selection glow ring uses HSL values computed per-node, same as Phase 13. The 20% opacity alpha works in both themes.

---

*Generated: 2026-03-31*
*Source: CONTEXT.md decisions, STATE.md accumulated decisions, REQUIREMENTS.md INT-01 through INT-04, Phase 13 UI-SPEC, existing codebase*
