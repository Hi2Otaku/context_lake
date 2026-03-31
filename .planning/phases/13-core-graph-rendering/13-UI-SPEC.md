---
status: approved
phase: 13
phase_name: Core Graph Rendering
design_system: shadcn/ui v4 (base-nova style, neutral base, oklch)
created: 2026-03-31
---

# UI Design Contract: Phase 13 — Core Graph Rendering

## Tool

shadcn/ui v4 with base-nova style. Detected from `frontend/components.json`.

- Style: base-nova
- Base color: neutral
- CSS variables: oklch color system
- Icon library: Lucide
- Radius: 0.625rem (--radius)
- Registries: none (shadcn official only)

## Spacing

8-point scale. All spacing values must be multiples of 4px.

| Token | Value | Usage |
|-------|-------|-------|
| `xs` | 4px | Icon-to-text gap inside node |
| `sm` | 8px | Node internal padding (horizontal/vertical) |
| `md` | 16px | Node content region padding |
| `lg` | 24px | Not used this phase |
| `xl` | 32px | Not used this phase |

### Phase-Specific Spacing

| Element | Value | Reason |
|---------|-------|--------|
| Node internal padding | 12px vertical, 16px horizontal | Comfortable touch target for ~180x80px node |
| Dagre node separation | 60px | Horizontal gap between sibling nodes |
| Dagre rank separation | 80px | Vertical gap between hierarchy levels |
| Edge label pill padding | 4px vertical, 8px horizontal | Compact label without crowding |

Source: CONTEXT.md locked decision (~180x80px nodes), dagre tuning at Claude's discretion.

## Typography

2 sizes, 2 weights. Inherits project font stack (`--font-sans` / Geist Sans).

| Role | Size | Weight | Line Height | Usage |
|------|------|--------|-------------|-------|
| Node title | 14px | 600 (semibold) | 1.2 | Blueprint name inside node |
| Entity count badge | 12px | 400 (regular) | 1.0 | Pill badge text inside node (differentiated by pill container, not weight) |
| Edge label | 12px | 400 (regular) | 1.0 | Relation name + cardinality on edge |

Page heading ("Data Model") already established at 28px/600/1.2 from Phase 12 page shell. Not re-specified here.

Source: CONTEXT.md (icon + title + badge layout), Phase 12 existing page.tsx.

## Color

### Surface Distribution (60/30/10)

| Layer | Percentage | Token | Light Value | Dark Value |
|-------|-----------|-------|-------------|------------|
| Dominant (canvas) | 60% | `--background` | oklch(1 0 0) | oklch(0.145 0 0) |
| Secondary (nodes) | 30% | Per-node HSL from palette | See palette below | See palette below |
| Accent (badges, selection) | 10% | Per-node palette accent | See palette below | See palette below |

### Node Color Palette

12-hue deterministic palette. Blueprint identifier hashed to select hue index. HSL rotation at fixed saturation/lightness.

| Property | Light Theme | Dark Theme |
|----------|-------------|------------|
| Hue count | 12 (0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330) | Same hues |
| Saturation | 65% | 65% |
| Lightness (node fill) | 95% (very light tint) | 20% (very dark tint) |
| Lightness (left accent bar) | 50% (vivid) | 70% (vivid for dark bg) |
| Border | hsl(H, 65%, 80%) | hsl(H, 65%, 35%) |

Implementation: `hue = (hashCode(blueprint.identifier) % 12) * 30`. The `hashCode` function must be a deterministic string hash (e.g., djb2 or simple char-code sum modulo) that produces the same result across page reloads.

Source: CONTEXT.md locked decision (HSL rotation, 12 hues, 65% saturation, 50%/70% lightness for accent bar).

### Reserved Accent Usage

Accent color is NOT a single global color in this phase. Each node has its own hue-derived accent. The following elements use node-specific accent:

| Element | How Color Is Applied |
|---------|---------------------|
| Left accent bar on node | `hsl(H, 65%, 50%)` light / `hsl(H, 65%, 70%)` dark |
| Node background fill | `hsl(H, 65%, 95%)` light / `hsl(H, 65%, 20%)` dark |
| Node border | `hsl(H, 65%, 80%)` light / `hsl(H, 65%, 35%)` dark |

### Theme-Neutral Elements (CSS Variables)

| Element | CSS Variable | Purpose |
|---------|-------------|---------|
| Edge lines | `--muted-foreground` | Neutral, doesn't compete with node colors |
| Edge label text | `--muted-foreground` | Matches edge line tone |
| Edge label pill background | `--background` at 90% opacity | Semi-transparent, readable over dots background |
| React Flow background dots | `--border` | Subtle grid reference |
| React Flow controls | `--card` bg, `--card-foreground` icons | Matches card surface from design system |
| Node title text | `--card-foreground` | Readable on any node fill |
| Entity count badge | `--muted` bg, `--muted-foreground` text | Subdued, secondary information |

Source: CONTEXT.md locked decision (edge uses `text-muted-foreground`, background dots use border color).

## Layout

### Graph Container

- Container fills remaining viewport height: `calc(100vh - 48px)` (48px = top bar height from `h-12`)
- No page-level scroll — the graph canvas handles its own pan/zoom
- Page heading "Data Model" removed or integrated into the graph area since the graph must fill the viewport
- Alternative: heading overlaid as absolute-positioned label top-left, `z-10`, with background blur

Implementation note: The Phase 12 page shell wraps content in `<div className="space-y-6">` with a heading. This phase replaces that wrapper entirely when data is loaded, using a full-bleed React Flow container.

### Node Anatomy (Custom React Flow Node)

```
+--+-------------------------------+
|  |  [icon]  Blueprint Title      |
|  |          _______________      |
|  |         | 12 entities  |      |
+--+-------------------------------+
^
accent bar (4px wide, full height, node's accent color)
```

- Total node size: ~180px wide, ~80px tall (content-driven, not fixed)
- Left accent bar: 4px wide, full node height, node's vivid accent color
- Icon region: 24x24px, left side after accent bar
- Icon rendering: If `icon` field is a Lucide icon name, render Lucide component; if emoji, render as text; if null, render first letter of title in a 24px colored circle using accent color
- Title: 14px semibold, truncated with ellipsis if exceeds available width
- Entity count badge: `Badge` component (variant="secondary"), 12px regular, bottom-right area
- Node border-radius: `var(--radius-lg)` (inherits from design system, ~0.625rem)
- Node border: 1px solid, node-specific border color from palette

### Edge Anatomy

- Type: `smoothstep` (right-angle with rounded corners)
- Stroke width: 1.5px
- Stroke color: `var(--muted-foreground)`
- Animated: false (no dash animation)
- Marker end: arrow marker, same color as stroke
- Label: relation name + cardinality suffix
  - Single relation: `"relation_name -> 1"`
  - Many relation: `"relation_name -> *"`
- Label style: 12px regular, `var(--muted-foreground)`, with background pill (8px horizontal padding, 4px vertical, `var(--background)` at 90% opacity, border-radius `var(--radius-sm)`)

### Dagre Layout Parameters

| Parameter | Value | Reason |
|-----------|-------|--------|
| `rankdir` | `'TB'` | Top-to-bottom hierarchy, locked in CONTEXT.md |
| `nodesep` | 60 | Horizontal spacing between nodes at same rank |
| `ranksep` | 80 | Vertical spacing between ranks |
| `marginx` | 20 | Canvas left/right margin |
| `marginy` | 20 | Canvas top/bottom margin |

### React Flow Configuration

| Setting | Value | Reason |
|---------|-------|--------|
| `fitView` | `true` | Auto-fit on initial render |
| `fitViewOptions.padding` | `0.2` | 20% padding around fitted graph |
| `nodesDraggable` | `false` | Deterministic layout, no user repositioning (Phase 13 scope) |
| `nodesConnectable` | `false` | Read-only graph |
| `elementsSelectable` | `true` | Prep for Phase 14 click-to-select |
| `proOptions.hideAttribution` | `false` | Keep React Flow attribution (open source courtesy) |

### Controls Position

- React Flow `<Controls>` component: bottom-left corner
- React Flow `<Background variant="dots">`: enabled, uses `--border` CSS variable color

Source: CONTEXT.md locked decisions (dagre TB, Controls bottom-left, Background dots with border color, full viewport height).

## Copywriting

| Element | Copy | Notes |
|---------|------|-------|
| Page title | "Data Model" | Inherited from Phase 12 |
| Empty state heading | "No blueprints yet" | Inherited from Phase 12 |
| Empty state body | "Create blueprints to see the data model graph showing entity types and their relationships." | Inherited from Phase 12 |
| Error state heading | "Something went wrong" | Inherited from Phase 12 |
| Error state body | "Unable to load the data model graph. Check that the backend is running and try refreshing." | Inherited from Phase 12 |
| Entity count badge (singular) | "1 entity" | Inside node badge |
| Entity count badge (plural) | "{n} entities" | Inside node badge |
| Edge label (single) | "{relation_title} -> 1" | On edge, arrow indicates direction + single cardinality |
| Edge label (many) | "{relation_title} -> *" | On edge, arrow indicates direction + many cardinality |

No destructive actions in this phase. No primary CTA — this is a visualization page.

Source: Phase 12 page.tsx (loading/error/empty), CONTEXT.md (edge label format).

## Registry

### shadcn Official Components Used

| Component | Already Installed | Usage |
|-----------|-------------------|-------|
| `badge` | Yes | Entity count pill inside custom node |
| `skeleton` | Yes | Loading state (inherited from Phase 12) |

No new shadcn components required for this phase. The graph rendering is handled entirely by React Flow custom nodes and edges.

### Third-Party Registries

None declared. No third-party registries in `components.json`.

## Component Inventory

| Component | Type | File Path |
|-----------|------|-----------|
| `BlueprintNode` | React Flow custom node | `frontend/src/components/data-model/blueprint-node.tsx` |
| `DataModelGraph` | Graph canvas wrapper | `frontend/src/components/data-model/data-model-graph.tsx` |
| `layout-dagre.ts` | Layout utility (not a component) | `frontend/src/lib/utils/layout-dagre.ts` |
| `palette.ts` | Color palette utility | `frontend/src/lib/utils/palette.ts` |

File organization is at Claude's discretion per CONTEXT.md. The above is a recommendation.

## Interaction States

### Node States

| State | Visual Treatment |
|-------|-----------------|
| Default | Node fill + border from palette, no shadow |
| Hover | Cursor `pointer`, subtle box-shadow (`0 2px 8px rgba(0,0,0,0.08)` light / `0 2px 8px rgba(0,0,0,0.3)` dark) |
| Selected | 2px border using node's vivid accent color instead of 1px muted border (prep for Phase 14) |

### Edge States

| State | Visual Treatment |
|-------|-----------------|
| Default | 1.5px stroke `--muted-foreground`, label visible |
| Hover | Not implemented this phase |

### Graph States

| State | Visual Treatment |
|-------|-----------------|
| Loading | Skeleton placeholders (inherited from Phase 12) |
| Error | Error card with destructive border (inherited from Phase 12) |
| Empty | Icon + heading + description card (inherited from Phase 12) |
| Loaded | Full-bleed React Flow canvas with nodes and edges |

## Accessibility

| Concern | Implementation |
|---------|---------------|
| Keyboard navigation | React Flow built-in tab navigation between nodes |
| Focus indicator | Use `--ring` CSS variable for focus outline on nodes |
| Color contrast | Node titles use `--card-foreground` on tinted backgrounds; verify WCAG AA (4.5:1 minimum) for each palette hue |
| Screen reader | Custom node uses `role="button"` with `aria-label="{title} blueprint, {n} entities"` |
| Reduced motion | Respect `prefers-reduced-motion` — disable any transition animations on hover |

## Dark/Light Theme Contract

All theme switching is handled via CSS variables. No JavaScript theme detection needed in graph components.

| Element | Light | Dark | CSS Variable |
|---------|-------|------|-------------|
| Canvas background | White | Near-black | `--background` |
| Dot grid | Light gray | White 10% opacity | `--border` |
| Edge stroke | Medium gray | Light gray | `--muted-foreground` |
| Edge label text | Medium gray | Light gray | `--muted-foreground` |
| Edge label pill | White 90% opacity | Near-black 90% opacity | `--background` with opacity |
| Node text | Near-black | Near-white | `--card-foreground` |
| Badge background | Light gray | Dark gray | `--muted` |
| Badge text | Medium gray | Light gray | `--muted-foreground` |
| Controls buttons | Card surface | Card surface | `--card`, `--card-foreground` |

Node fills and borders use HSL values computed per-node (not CSS variables), switching lightness based on `.dark` class presence. Implementation should check `document.documentElement.classList.contains('dark')` or use a theme context to select the appropriate lightness value.

---

*Generated: 2026-03-31*
*Source: CONTEXT.md decisions, REQUIREMENTS.md GRAPH-02 through GRAPH-06, Phase 12 existing code*
