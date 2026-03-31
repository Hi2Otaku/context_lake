# Phase 14: Interactions and Side Panel - Research

**Researched:** 2026-03-31
**Domain:** React Flow interactions, side panel UI, graph navigation controls
**Confidence:** HIGH

## Summary

Phase 14 adds three capabilities to the existing data model graph: node click selection with visual highlighting, a side panel showing blueprint details, and zoom/pan/fit-view controls. The good news is that most infrastructure is already in place from Phase 13. The `BlueprintNode` component already handles the `selected` prop with accent border styling, `elementsSelectable={true}` is set on the ReactFlow instance, and `<Controls>` is already rendered.

The main work is: (1) wiring `onNodeClick` to React state management, (2) building a side panel component as a conditional div (per project decision -- NOT shadcn Sheet), (3) fetching full blueprint details for the panel content, and (4) linking to the catalog page with the correct query parameter.

**Primary recommendation:** Use React state (`useState`) for selected node ID, React Flow's `onNodeClick`/`onPaneClick` for selection events, a conditional div panel (not Sheet) to avoid portal click interception, and the existing `getBlueprint()` API for fetching detail data.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Single click on node via React Flow's `onNodeClick` callback to select
- 2px border using node's vivid accent color for selected state (already implemented in Phase 13 BlueprintNode via `selected` prop -- just needs state management wiring)
- Deselect by clicking empty canvas area or pressing Escape
- Fixed width 400px side panel overlaying the graph on the right
- Content sections in order: title+icon header, description, entity count with catalog link, properties table, relations list
- "View N entities" button linking to catalog for navigation
- React Flow's built-in `<Controls>` component (already rendered from Phase 13) for zoom in, zoom out, fit view
- Standard React Flow keyboard shortcuts (+/- for zoom, arrow keys for pan)
- `fitView` on initial load (already set from Phase 13), fit-view button in Controls resets viewport

### Claude's Discretion
- How to fetch full blueprint details for the side panel (use existing API or extend data-model response)
- State management for selected node (React state vs React Flow's built-in selection)
- Sheet open/close animation details
- Property table formatting and layout within the panel

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INT-01 | User can click a blueprint node to select it with visual highlight | BlueprintNode already handles `selected` prop; wire `onNodeClick` + `onPaneClick` + Escape key |
| INT-02 | Side panel shows selected blueprint details (title, icon, description, entity count, properties, relations list) | Use existing `getBlueprint(identifier)` API; `BlueprintResponse` type has all required fields |
| INT-03 | User can zoom, pan, and fit-to-view the graph via built-in controls | Already implemented -- `<Controls>` rendered, `fitView` set; just verify keyboard shortcuts work |
| INT-04 | User can click through from side panel to filtered catalog view for selected blueprint | Catalog page uses `?type={identifier}` query parameter for blueprint filtering |
</phase_requirements>

## Standard Stack

### Core (already installed)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| @xyflow/react | (installed) | Graph canvas, node selection, controls | Already in use from Phase 13; provides `onNodeClick`, `onPaneClick`, `Controls` |
| @tanstack/react-query | 5.x | Server state for blueprint detail fetch | Already in use; `useQuery` for caching blueprint details |
| next/navigation | (Next.js) | Client-side navigation to catalog | `useRouter().push()` for catalog link, `Link` component |

### Supporting (already installed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lucide-react | (installed) | Icons for panel header, close button | Reuse BlueprintIcon pattern from blueprint-node.tsx |
| tailwind CSS | 4.x | Panel styling, transitions | All component styling |

No new packages need to be installed for this phase.

## Architecture Patterns

### Recommended Component Structure
```
frontend/src/components/data-model/
  data-model-graph.tsx       # MODIFY: add onNodeClick, onPaneClick, Escape handler, layout with panel
  blueprint-node.tsx         # NO CHANGES needed (selected prop already works)
  blueprint-detail-panel.tsx # NEW: side panel component
```

### Pattern 1: Conditional Div Panel (NOT Sheet)
**What:** Render the side panel as a conditionally-visible `<div>` alongside the ReactFlow canvas, not as a shadcn Sheet/Dialog portal.
**When to use:** When the panel coexists with an interactive canvas that has its own click handling.
**Why:** Project decision in STATE.md -- "Side panel as conditional div, not shadcn Sheet (avoids portal click interception)". Sheet uses a portal with backdrop overlay that intercepts clicks meant for the graph canvas.
**Example:**
```tsx
// Layout: graph takes remaining space, panel slides in from right
<div className="flex h-full">
  <div className="flex-1 relative">
    <ReactFlow ... />
  </div>
  {selectedNodeId && (
    <div className="w-[400px] border-l bg-background overflow-y-auto">
      <BlueprintDetailPanel identifier={selectedNodeId} onClose={handleDeselect} />
    </div>
  )}
</div>
```

### Pattern 2: React State for Selection (recommended discretion choice)
**What:** Use `useState<string | null>` for selectedNodeId rather than React Flow's internal selection state.
**Why:** Simpler to reason about, directly controls panel visibility, no need to sync two state sources. React Flow's `selected` prop on nodes is derived from which node IDs React Flow internally marks -- but we need to also trigger data fetching and panel rendering, which is simpler with explicit React state.
**Example:**
```tsx
const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

// Selection
const handleNodeClick = useCallback((_event: React.MouseEvent, node: Node) => {
  setSelectedNodeId(node.id);
}, []);

// Deselection
const handlePaneClick = useCallback(() => {
  setSelectedNodeId(null);
}, []);

// Escape key deselection
useEffect(() => {
  const handleKeyDown = (e: KeyboardEvent) => {
    if (e.key === "Escape") setSelectedNodeId(null);
  };
  document.addEventListener("keydown", handleKeyDown);
  return () => document.removeEventListener("keydown", handleKeyDown);
}, []);
```

### Pattern 3: React Flow Node Selection Sync
**What:** Pass selectedNodeId into React Flow nodes data so the `selected` prop works correctly.
**Why:** React Flow determines `selected` based on its internal state. When using external state, you need to sync via the `onSelectionChange` callback or by setting node `selected` field in the nodes array.
**Example:**
```tsx
// Set selected field on nodes to sync with React Flow's visual state
const nodesWithSelection = useMemo(() =>
  nodes.map(n => ({ ...n, selected: n.id === selectedNodeId })),
  [nodes, selectedNodeId]
);
```

### Pattern 4: Fetch Blueprint Details on Selection
**What:** Use existing `getBlueprint(identifier)` API with react-query when a node is selected.
**Why:** The graph endpoint (`/blueprints/graph`) returns `DataModelNode` which has identifier, title, icon, description, entity_count -- but NOT properties or relations detail. The existing `getBlueprint(id)` endpoint returns the full `BlueprintResponse` with schema.properties and relations.
**Example:**
```tsx
// In BlueprintDetailPanel
function BlueprintDetailPanel({ identifier, onClose }: Props) {
  const { data: blueprint, isLoading } = useQuery({
    queryKey: ["blueprint", identifier],
    queryFn: () => getBlueprint(identifier),
    enabled: !!identifier,
  });
  // render panel content...
}
```

### Anti-Patterns to Avoid
- **Using shadcn Sheet for the panel:** Portal-based overlay intercepts graph canvas clicks. Use conditional div instead (project decision).
- **Storing selection in React Flow internal state only:** Makes it harder to trigger side effects (data fetching, panel rendering). Use explicit React state.
- **Fetching blueprint details in the parent:** Keep the fetch in the panel component so it only fires when the panel is visible and the identifier changes.

## CRITICAL: Catalog Link Query Parameter

The CONTEXT.md states the catalog link should be `/catalog?blueprint={identifier}`. However, examining the actual catalog page implementation (`frontend/src/app/catalog/page.tsx` line 24), the blueprint filter uses the `type` query parameter:

```tsx
const selectedBlueprint = searchParams.get("type");
```

And navigation uses (line 49):
```tsx
router.push(`/catalog?type=${blueprint}`);
```

**The correct link format is `/catalog?type={identifier}`, NOT `/catalog?blueprint={identifier}`.**

This is a critical detail the planner must use to avoid a broken navigation link.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Zoom/pan controls | Custom zoom buttons | React Flow `<Controls>` | Already rendered, handles zoom in/out/fit-view with accessibility |
| Keyboard shortcuts | Custom key handlers for zoom/pan | React Flow built-in | React Flow handles +/- for zoom, arrow keys for pan out of the box |
| Node selection visual | Custom selection border logic | React Flow `selected` prop | BlueprintNode already styles based on `selected` prop |
| Blueprint data fetching | Custom fetch + caching | react-query `useQuery` | Already established pattern with `getBlueprint()` API function |

## Common Pitfalls

### Pitfall 1: Sheet Portal Click Interception
**What goes wrong:** Using shadcn Sheet causes the backdrop overlay to capture clicks meant for the graph canvas, making it impossible to interact with the graph while the panel is open.
**Why it happens:** Sheet renders via a portal with a backdrop element that covers the entire viewport.
**How to avoid:** Use a conditional div panel instead of Sheet (already decided).
**Warning signs:** Graph becomes unclickable when panel is open.

### Pitfall 2: React Flow Selection State Desync
**What goes wrong:** External React state and React Flow's internal selection state get out of sync, causing visual glitches (node appears selected but panel is closed, or vice versa).
**Why it happens:** React Flow manages its own selection state internally. If you only use `onNodeClick` to set external state but don't sync back to React Flow nodes, the visual `selected` prop may not update correctly.
**How to avoid:** Map `selectedNodeId` back into the nodes array by setting the `selected` field on each node. Use `onSelectionChange` or explicitly set `selected: n.id === selectedNodeId` in the nodes memo.
**Warning signs:** Clicking a second node shows the correct panel but the first node still appears highlighted.

### Pitfall 3: Escape Key Conflicts
**What goes wrong:** Escape key handler fires globally and conflicts with other components (e.g., search command palette, dialogs).
**Why it happens:** Adding a global `keydown` listener on `document` catches Escape from anywhere.
**How to avoid:** Only attach the listener when the graph page is mounted (component lifecycle). Consider `stopPropagation` or checking `e.target` to avoid conflicts with modals.
**Warning signs:** Pressing Escape in search closes the panel unexpectedly.

### Pitfall 4: Graph Canvas Resize on Panel Open
**What goes wrong:** When the side panel appears and the graph container shrinks, nodes may be partially hidden or the layout looks cramped.
**Why it happens:** The graph viewport doesn't automatically refit when its container size changes.
**How to avoid:** Call `reactFlowInstance.fitView()` after the panel opens/closes, with a short delay to allow the CSS transition to complete. Or use `useReactFlow()` hook's `fitView` method.
**Warning signs:** Opening the panel pushes nodes off-screen.

### Pitfall 5: Wrong Catalog Query Parameter
**What goes wrong:** Side panel link navigates to `/catalog?blueprint=X` which shows all entities (no filter applied).
**Why it happens:** Assuming the query param name without checking existing catalog code.
**How to avoid:** Use `?type={identifier}` which matches the existing catalog page implementation.
**Warning signs:** Clicking "View N entities" shows all entities, not filtered ones.

## Code Examples

### Panel Content Layout
```tsx
// BlueprintDetailPanel component structure
function BlueprintDetailPanel({ identifier, onClose }: {
  identifier: string;
  onClose: () => void;
}) {
  const { data: blueprint, isLoading } = useQuery({
    queryKey: ["blueprint", identifier],
    queryFn: () => getBlueprint(identifier),
    enabled: !!identifier,
  });

  if (isLoading) return <PanelSkeleton />;
  if (!blueprint) return null;

  return (
    <div className="flex flex-col h-full">
      {/* Header: icon + title + close button */}
      <div className="flex items-center justify-between p-4 border-b">
        <div className="flex items-center gap-3">
          <BlueprintIcon icon={blueprint.icon} title={blueprint.title} />
          <h2 className="text-lg font-semibold">{blueprint.title}</h2>
        </div>
        <Button variant="ghost" size="icon-sm" onClick={onClose}>
          <XIcon />
        </Button>
      </div>

      {/* Scrollable content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {/* Description */}
        {blueprint.description && (
          <p className="text-sm text-muted-foreground">{blueprint.description}</p>
        )}

        {/* Entity count + catalog link */}
        <Link href={`/catalog?type=${identifier}`}>
          <Button variant="outline" className="w-full">
            View {entityCount} {entityCount === 1 ? "entity" : "entities"} →
          </Button>
        </Link>

        {/* Properties table */}
        <section>
          <h3 className="text-sm font-medium mb-2">Properties</h3>
          <div className="rounded border">
            {Object.entries(blueprint.schema.properties).map(([key, prop]) => (
              <div key={key} className="flex justify-between px-3 py-2 border-b last:border-b-0">
                <span className="text-sm font-mono">{key}</span>
                <span className="text-xs text-muted-foreground">{prop.type}</span>
              </div>
            ))}
          </div>
        </section>

        {/* Relations list */}
        <section>
          <h3 className="text-sm font-medium mb-2">Relations</h3>
          {Object.entries(blueprint.relations).map(([key, rel]) => (
            <div key={key} className="flex items-center gap-2 py-1">
              <span className="text-sm">{rel.title}</span>
              <span className="text-xs text-muted-foreground">
                → {rel.target} ({rel.many ? "many" : "one"})
              </span>
            </div>
          ))}
        </section>
      </div>
    </div>
  );
}
```

### Entity Count from Graph Data
```tsx
// The graph response already includes entity_count per node.
// Pass it to the panel to avoid an extra API call for just the count.
// The full blueprint fetch is still needed for properties and relations.
const selectedNode = data.nodes.find(n => n.identifier === selectedNodeId);
const entityCount = selectedNode?.entity_count ?? 0;
```

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | Vitest (if configured) or manual browser testing |
| Config file | Check frontend/vitest.config.ts or package.json |
| Quick run command | `npm test` (frontend) |
| Full suite command | `npm test` (frontend) |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INT-01 | Click node selects it with visual highlight | manual | Browser: click node, verify border changes | N/A |
| INT-02 | Side panel shows blueprint details | manual | Browser: click node, verify panel content | N/A |
| INT-03 | Zoom, pan, fit-to-view work | manual | Browser: use controls, verify viewport changes | N/A |
| INT-04 | Catalog link navigates correctly | manual | Browser: click link, verify catalog filtered | N/A |

### Sampling Rate
- **Per task commit:** Visual verification in browser
- **Per wave merge:** Full manual walkthrough of all 4 interactions
- **Phase gate:** All 4 requirements verified manually

### Wave 0 Gaps
None -- this phase is UI interaction work best verified through manual browser testing. No unit test infrastructure gaps to fill.

## Open Questions

1. **Entity count source for panel**
   - What we know: Graph endpoint returns `entity_count` per node. `getBlueprint()` response does NOT include entity count.
   - What's unclear: Should panel use the graph data's count, or make a separate API call?
   - Recommendation: Pass `entity_count` from the graph node data as a prop to the panel. The panel fetches `getBlueprint()` for properties/relations but uses the already-available count. Avoids extra API call.

2. **Panel open/close animation**
   - What we know: CONTEXT.md leaves animation to Claude's discretion.
   - Recommendation: Use Tailwind `transition-all duration-200` with conditional width. Simple CSS transition is sufficient -- no need for Framer Motion or complex animation library.

## Sources

### Primary (HIGH confidence)
- Codebase inspection: `data-model-graph.tsx`, `blueprint-node.tsx`, `catalog/page.tsx` -- verified existing implementation
- Codebase inspection: `sheet.tsx` -- confirmed Sheet uses portal (Dialog from base-ui)
- Codebase inspection: `blueprints.ts` API, `use-blueprints.ts` hook -- verified existing data fetching
- STATE.md decision: "Side panel as conditional div, not shadcn Sheet"

### Secondary (MEDIUM confidence)
- React Flow documentation patterns for `onNodeClick`, `onPaneClick`, `useReactFlow` -- based on training data for @xyflow/react v12

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all libraries already installed and in use
- Architecture: HIGH -- follows established project patterns, clear decision from STATE.md
- Pitfalls: HIGH -- identified from codebase analysis (especially the catalog query param mismatch)

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable -- no library changes expected)
