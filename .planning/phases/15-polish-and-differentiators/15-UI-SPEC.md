---
status: approved
phase: 15
phase_name: Polish and Differentiators
design_system: shadcn/ui v4 (base-nova style, neutral base, oklch)
created: 2026-03-31
---

# UI Design Contract: Phase 15 — Polish and Differentiators

> Minimap and color legend for graph orientation. Minimal phase adding two overlay components to the existing React Flow canvas.

---

## Design System

| Property | Value |
|----------|-------|
| Tool | shadcn/ui v4 |
| Preset | base-nova |
| Component library | base-ui |
| Icon library | Lucide |
| Font | Geist Sans (`--font-sans`) |

Inherits fully from Phase 13 design system. No new design system configuration.

---

## Spacing Scale

Inherited from Phase 13. Only phase-specific additions listed.

| Token | Value | Usage |
|-------|-------|-------|
| xs | 4px | Gap between color dot and blueprint label in legend |
| sm | 8px | Legend internal padding (vertical between rows) |
| md | 16px | Legend card padding (all sides) |

Exceptions: none

---

## Typography

2 sizes, 2 weights. Subset of Phase 13 contract.

| Role | Size | Weight | Line Height | Usage |
|------|------|--------|-------------|-------|
| Legend title | 12px | 600 (semibold) | 1.2 | "Legend" heading text in collapsed/expanded card |
| Legend item | 12px | 400 (regular) | 1.4 | Blueprint name next to color dot |

No new page-level typography. All headings, badges, and node text remain as Phase 13 specified.

---

## Color

Inherits Phase 13 60/30/10 surface distribution and per-node HSL palette entirely.

### Phase-Specific Color Usage

| Element | Color Source | Treatment |
|---------|-------------|-----------|
| Legend card background | `--card` | Matches existing card surfaces |
| Legend card border | `--border` | Standard 1px border |
| Legend color dots | `getBlueprintColor(identifier, isDark).accent` | Vivid accent per blueprint (same as node left bar) |
| Legend text | `--card-foreground` | Standard readable text on card |
| MiniMap node fills | `getBlueprintColor(identifier, isDark).fill` | Matches graph node fills via `nodeColor` callback |
| MiniMap mask | `--background` at 60% opacity | Semi-transparent overlay for non-viewport area |

Accent reserved for: color dots in legend (matching node accent bars), minimap node fills (matching graph nodes).

---

## Layout

### MiniMap

| Property | Value | Source |
|----------|-------|--------|
| Position | bottom-right | CONTEXT.md locked decision |
| Component | `<MiniMap>` from `@xyflow/react` | Built-in, zero custom code |
| Size | Default (~120x80px) | CONTEXT.md locked decision |
| `nodeColor` callback | `(node) => node.data.color.fill` | Uses existing color data on nodes |
| `maskColor` | Light: `rgba(255,255,255,0.6)` / Dark: `rgba(20,20,20,0.6)` | Semi-transparent viewport mask |
| `style` | `{ borderRadius: 'var(--radius)' }` | Rounded corners matching design system |
| Z-index | Default React Flow panel z-index (5) | Below legend overlay |

### Color Legend

| Property | Value | Source |
|----------|-------|--------|
| Position | top-right corner, absolute overlay | CONTEXT.md locked decision |
| Inset | 16px from top, 16px from right | Consistent with React Flow control spacing |
| Z-index | 10 | Above minimap and background, below modals |
| Max width | 200px | Prevents legend from dominating small viewports |
| Max height | 240px | Scrollable if many blueprints; `overflow-y: auto` |
| Collapsed state | Shows only toggle button with palette icon | Claude's discretion per CONTEXT.md |
| Expanded state | Full list of color dots + blueprint titles | Default state on load |

### Legend Card Anatomy

```
+----------------------------+
| Legend            [v]      |   <- title + collapse toggle (ChevronDown icon)
+----------------------------+
| [*] microservice           |   <- colored dot (10px) + label
| [*] environment            |
| [*] deployment             |
| [*] package                |
+----------------------------+
```

- Card classes: `bg-card border rounded-lg shadow-sm p-4`
- Title row: flex, justify-between, items-center
- Toggle icon: `ChevronDown` (16px), rotates 180deg when collapsed
- Color dot: 10px circle, `border-radius: 50%`, background = blueprint accent color
- Item row: flex, items-center, gap-2 (8px)
- Item label: 12px regular, `text-card-foreground`, truncate with ellipsis if exceeds width

### Component Placement in ReactFlow JSX

```tsx
<ReactFlow ...>
  <Controls position="bottom-left" />
  <MiniMap position="bottom-right" nodeColor={...} />
  <Background ... />
</ReactFlow>
{/* Legend is absolute-positioned inside the graph container div, outside ReactFlow */}
```

The legend component is positioned absolutely within the `relative flex-1 min-w-0` wrapper div that already exists in `data-model-graph.tsx`, ensuring it overlays the canvas without interfering with React Flow internals.

---

## Copywriting Contract

| Element | Copy |
|---------|------|
| Legend title | "Legend" |
| Legend toggle (aria-label, collapsed) | "Show color legend" |
| Legend toggle (aria-label, expanded) | "Hide color legend" |
| Legend empty (0 nodes) | Not applicable -- legend hidden when no nodes |

No primary CTA. No destructive actions. No error states (minimap and legend are passive overlays that render only when graph data is present).

---

## Interaction States

### Legend

| State | Visual Treatment |
|-------|-----------------|
| Expanded (default) | Full card with title + color list |
| Collapsed | Card shrinks to title row only; list hidden; toggle icon rotated 180deg |
| Toggle hover | Toggle icon uses `text-muted-foreground` default, `text-foreground` on hover |
| Transition | `motion-safe:transition-all motion-safe:duration-200` on card height |

### MiniMap

| State | Visual Treatment |
|-------|-----------------|
| Default | Shows scaled-down graph with colored nodes and viewport rectangle |
| Interaction | Click-to-pan and drag viewport rectangle (React Flow built-in behavior) |

No new node or edge interaction states. All node hover/selected states remain as Phase 13/14 specified.

---

## Registry Safety

| Registry | Blocks Used | Safety Gate |
|----------|-------------|-------------|
| shadcn official | none (no new shadcn components) | not required |

No third-party registries. The `MiniMap` comes from `@xyflow/react` (already installed). The legend is a custom component using only Tailwind utilities and Lucide icons.

---

## Component Inventory

| Component | Type | File Path |
|-----------|------|-----------|
| `ColorLegend` | Custom overlay component | `frontend/src/components/data-model/color-legend.tsx` |

The minimap requires zero custom components -- it is a built-in React Flow child component added directly in `data-model-graph.tsx`.

---

## Accessibility

| Concern | Implementation |
|---------|---------------|
| Legend toggle | `<button>` element with `aria-expanded` and `aria-label` |
| Legend list | `<ul>` with `<li>` items for screen reader list semantics |
| Color dots | Decorative only (`aria-hidden="true"`); blueprint name provides the information |
| MiniMap | React Flow built-in keyboard support; no custom a11y needed |
| Reduced motion | Collapse/expand transition respects `prefers-reduced-motion` via `motion-safe:` prefix |

---

## Dark/Light Theme Contract

All elements use CSS variables. No new JavaScript theme detection beyond the existing `useTheme()` already in `data-model-graph.tsx`.

| Element | Light | Dark | Source |
|---------|-------|------|--------|
| Legend card bg | Card surface | Card surface | `--card` |
| Legend card border | Light gray | Dark gray | `--border` |
| Legend text | Near-black | Near-white | `--card-foreground` |
| Legend shadow | `shadow-sm` (subtle) | `shadow-sm` (subtle) | Tailwind utility |
| Color dots | `hsl(H, 65%, 50%)` | `hsl(H, 65%, 70%)` | `getBlueprintColor().accent` |
| MiniMap node fills | `hsl(H, 65%, 95%)` | `hsl(H, 65%, 20%)` | `getBlueprintColor().fill` |
| MiniMap mask | White 60% opacity | Near-black 60% opacity | Inline style |

---

## Checker Sign-Off

- [ ] Dimension 1 Copywriting: PASS
- [ ] Dimension 2 Visuals: PASS
- [ ] Dimension 3 Color: PASS
- [ ] Dimension 4 Typography: PASS
- [ ] Dimension 5 Spacing: PASS
- [ ] Dimension 6 Registry Safety: PASS

**Approval:** pending

---

*Generated: 2026-03-31*
*Source: CONTEXT.md decisions (minimap position, legend position/style, collapsibility), Phase 13 UI-SPEC (inherited design system), existing palette.ts and data-model-graph.tsx*
