# Domain Pitfalls: Blueprint-Level Graph UI Redesign

**Domain:** Data model graph visualization for Internal Developer Portal
**Researched:** 2026-03-31
**Scope:** Adding a Port.io-style data model graph to existing Context Lake app
**Current stack:** Next.js 15 + React 19, react-force-graph-2d, shadcn/ui, Canvas rendering

## Critical Pitfalls

Mistakes that cause rewrites, visual breakage, or unusable graph experiences.

---

### Pitfall 1: Force-Directed Layout Jitter on a Blueprint-Level Graph

**What goes wrong:** Force-directed layout (d3-force) is designed for large, organic networks. For a data model graph with 5-30 blueprint nodes, the force simulation creates constant jitter -- nodes bounce around for seconds before settling, and any interaction (drag, add node) restarts the simulation. Port.io's data model graph has stable, near-static positioning. Using the default force-directed approach produces a fidgety, unprofessional result that looks nothing like the reference.

**Why it happens:** The existing `graph-tab.tsx` uses `d3AlphaDecay={0.05}` and `d3VelocityDecay={0.3}`, tuned for entity-level graphs with many nodes. Blueprint-level graphs have few nodes but need pixel-perfect stability. Force simulation is the wrong paradigm for this use case.

**Consequences:** Users perceive the graph as broken or unfinished. Every interaction triggers re-layout. Impossible to build a polished side-panel selection experience when nodes keep moving.

**Prevention:**
- Use a **fixed/deterministic layout** for the data model graph, not force-directed. Pre-calculate positions server-side or client-side using a hierarchical/grid algorithm, then render them as static positions.
- If sticking with react-force-graph, set `cooldownTicks={0}` and pre-assign `x`/`y` coordinates on each node. Use `d3AlphaMin={1}` to immediately freeze the simulation.
- Alternative: Use `dagre` (directed acyclic graph layout) or a simple grid layout for blueprint-level graphs. Reserve force-directed for entity-level exploration graphs.
- Port.io uses a clean, manually-arrangeable layout with snap-to-grid behavior -- consider `reactflow` for the data model view specifically (it handles fixed-position nodes natively).

**Detection:** If nodes visibly move after initial render, you have this problem.

**Phase to address:** Phase 1 (layout algorithm selection). Wrong choice here means rewriting the entire graph component later.

---

### Pitfall 2: React Re-render Storms Destroying Canvas Performance

**What goes wrong:** Every React state change (hover, selection, theme toggle, side panel open) causes react-force-graph to re-initialize or re-render the entire canvas. With custom `nodeCanvasObject` callbacks, each render recalculates all node drawings. In the existing code, `nodeCanvasObject` depends on `resolvedTheme` -- changing the theme recreates the callback and triggers a full graph re-render.

**Why it happens:** react-force-graph treats `graphData` as an immutable prop. If the reference changes (even if contents are identical), the simulation restarts. Similarly, callback props like `nodeCanvasObject` trigger re-renders when their reference changes. React 19's stricter rendering behavior amplifies this.

**Consequences:** Theme toggles cause the graph to restart its layout animation. Selecting a node to show a side panel triggers re-layout. Performance degrades as node count increases.

**Prevention:**
- **Memoize everything:** `graphData` must be memoized with `useMemo` (already done in existing code -- good). But callbacks must also use `useCallback` with stable dependencies. The current `nodeCanvasObject` depends on `resolvedTheme` which changes -- extract theme colors to a ref instead.
- **Use refs for mutable state:** Store theme colors, selected node ID, and hover state in `useRef` rather than `useState`. Read them inside canvas callbacks without creating new function references.
- **Separate graph data from visual state:** Graph topology (nodes/links) should be a stable reference. Visual state (colors, selection highlights) should be read from refs during canvas paint, not embedded in the data object.
- **Avoid spreading new objects into graphData:** Never do `setGraphData({...graphData, nodes: graphData.nodes.map(...)})` to update a color. Instead, mutate the existing node objects and call `graphRef.current.refresh()` (undocumented but works).

**Detection:** Open React DevTools Profiler. If the ForceGraph2D component re-renders on hover or selection, you have this problem.

**Phase to address:** Phase 1 (component architecture). Must establish the ref-based pattern before building features on top.

---

### Pitfall 3: Circular Hitbox on Rectangular Nodes

**What goes wrong:** react-force-graph uses circular hit detection (`nodePointerAreaPaint`) regardless of the visual node shape. When you render rounded rectangles (Port.io style: icon + label + count badge), clicks in the rectangle corners miss the node because the circle hitbox does not cover them. Conversely, the hitbox may extend beyond narrow nodes.

**Why it happens:** The library's collision and hover detection is hardcoded to circular areas. Custom `nodeCanvasObject` only changes the visual rendering, not the interaction geometry. This is a known limitation (GitHub issue #244).

**Consequences:** Users click on visible parts of a node and nothing happens. Frustrating UX that feels broken. Particularly bad for wide blueprint nodes with long names.

**Prevention:**
- Override `nodePointerAreaPaint` to draw a rectangle matching the visual bounds. The existing code already does this for circles -- change it to `ctx.fillRect()` matching the rounded rectangle dimensions.
- Store computed node dimensions (width based on text measurement) on the node object during `nodeCanvasObject`, then read them in `nodePointerAreaPaint`.
- Alternatively, if using `reactflow` instead of react-force-graph for the data model view, this problem disappears -- React Flow renders actual DOM elements with native click targets.

**Detection:** Click near the edges of a rectangular node. If it does not register, the hitbox is wrong.

**Phase to address:** Phase 2 (custom node rendering). Must be solved simultaneously with the visual node design.

---

### Pitfall 4: Edge Label Overlap and Unreadable Relation Names

**What goes wrong:** Blueprint relations have labels like "deployed_in", "owned_by", "depends_on" plus cardinality indicators (single/many). When multiple relations exist between blueprints, or when nodes are close together, edge labels overlap each other and become unreadable. Force-directed layout provides no guarantee about edge routing, so labels pile up.

**Why it happens:** react-force-graph renders edges as straight lines by default. Labels are placed at the midpoint. With multiple edges between the same pair of nodes, all labels render at the same position. The library has `linkCurvature` to separate parallel edges, but label placement on curved links requires manual calculation.

**Consequences:** The most important information on a data model graph (what the relationships ARE) becomes unreadable. Users cannot understand the data model.

**Prevention:**
- Use `linkCurvature` with automatic curvature for parallel edges. The library supports this via `linkCurveRotation` to fan out parallel links.
- Implement custom `linkCanvasObject` or `linkCanvasObjectMode` to draw labels along the curve path, not at a fixed midpoint. Use `ctx.translate` + `ctx.rotate` to align text with the edge direction.
- For the data model graph specifically (small node count), consider rendering edges as SVG overlays or using reactflow's built-in edge labels which handle this natively.
- Limit label length and use abbreviations. Show full relation name on hover tooltip.

**Detection:** Create two blueprints with 2+ relations between them. If you cannot read both relation labels, you have this problem.

**Phase to address:** Phase 2-3 (edge rendering). Requires the layout to be stable first.

---

### Pitfall 5: Canvas Does Not Inherit CSS Theme Variables

**What goes wrong:** HTML Canvas has no access to CSS custom properties or Tailwind classes. When the app switches between light and dark themes via `next-themes`, every color on the canvas must be manually updated. Miss one color (edge labels, selection highlight, tooltip background, node border, shadow) and it becomes invisible or jarring in one theme.

**Why it happens:** Canvas drawing uses explicit color values (`ctx.fillStyle = "#3b82f6"`). Unlike DOM elements styled with `className="bg-background text-foreground"`, canvas colors do not respond to CSS variable changes. The current code reads `resolvedTheme` and sets colors manually, but only covers node fill and label text -- it misses edge colors, selection states, and hover effects.

**Consequences:** Partial theme support. Some elements look correct in dark mode, others are invisible (light text on light background) or garish (saturated colors on dark backgrounds that appear to vibrate).

**Prevention:**
- Create a **theme color map** object that derives all canvas colors from the current theme. Include: node fill, node border, node text, selected node highlight, edge color, edge label text, edge label background, hover highlight, tooltip background, tooltip text, grid/background.
- Store the color map in a ref. Update it via a `useEffect` that watches `resolvedTheme`. Canvas callbacks read from the ref (no re-render needed).
- Test EVERY visual element in both themes. Create a visual regression test or screenshot comparison.
- Avoid highly saturated colors on dark backgrounds -- they cause visual vibration. Use muted/pastel variants for dark mode.
- Port.io uses a neutral palette with color accents only on node icons -- follow this pattern to minimize theme-switching surface area.

**Detection:** Toggle dark/light mode with the graph visible. If any element is invisible, has poor contrast, or flashes during the transition, you have this problem.

**Phase to address:** Phase 1 (establish theme color system before any visual work).

---

## Moderate Pitfalls

---

### Pitfall 6: Responsive Container Sizing with Canvas

**What goes wrong:** Canvas elements require explicit pixel dimensions -- percentage-based CSS sizing does not work. When the graph container resizes (window resize, sidebar collapse, panel open), the canvas does not resize automatically. The graph either overflows its container or leaves empty space.

**Why it happens:** react-force-graph requires `width` and `height` as number props. Unlike DOM elements, the canvas does not respond to flexbox or percentage layouts. The existing code uses `ResizeObserver` (good), but hardcodes `height: 500` -- a standalone graph page needs full-viewport height.

**Prevention:**
- Continue using `ResizeObserver` for width (already implemented).
- Calculate height dynamically: `window.innerHeight - headerHeight - toolbarHeight` or use CSS `calc(100vh - Xpx)` on the container, then read its `clientHeight`.
- Debounce resize handling (16ms / one frame) to avoid excessive canvas redraws during window resize.
- Test on: window resize, sidebar toggle, browser zoom, mobile viewport (if applicable).

**Detection:** Resize the browser window or toggle a sidebar. If the graph does not fill its container, you have this problem.

**Phase to address:** Phase 1 (page layout and container setup).

---

### Pitfall 7: No Backend API for Blueprint-Level Graph Data

**What goes wrong:** The current graph API (`/api/v1/graph/traverse/{entity_id}`) returns entity-level traversal data starting from a specific entity. A data model graph needs blueprint-level data: all blueprints, their relations (with labels and cardinality), and entity counts per blueprint. There is no endpoint that returns this aggregate view.

**Why it happens:** The v1.0 graph was entity-centric. The data model graph is schema-centric -- a fundamentally different query. Attempting to use the traversal API and aggregating client-side will produce incorrect results (not all blueprints may have entities, relations are defined on blueprints not entities).

**Consequences:** Frontend team builds the UI, then discovers the API does not provide the right data shape. Blocks progress or forces inefficient client-side aggregation.

**Prevention:**
- Build a dedicated endpoint: `GET /api/v1/blueprints/graph` that returns all blueprints with their relation definitions, entity counts, and color assignments.
- This data comes from PostgreSQL (blueprint definitions + relation table + entity count aggregation), NOT from Neo4j. Neo4j stores entity-level relationships; the data model graph shows blueprint-level schema.
- Return shape should include: blueprint id, title, icon, color, entity_count, and an array of relations with source_blueprint, target_blueprint, relation_key, title, cardinality (single/many), required flag.

**Detection:** If you start building the frontend and realize you are making N+1 API calls to assemble the graph data, you missed this.

**Phase to address:** Phase 1 (API first, before any frontend work).

---

### Pitfall 8: SSR/Hydration Mismatch with Dynamic Import

**What goes wrong:** react-force-graph depends on browser APIs (`window`, `document`, Canvas). Even with `dynamic(() => import(...), { ssr: false })`, edge cases cause hydration mismatches in Next.js 15 App Router. The server renders the loading skeleton, the client renders the graph, and React complains about the mismatch.

**Why it happens:** Next.js 15 App Router with React 19 has stricter hydration checking. Even with `ssr: false`, the dynamic import boundary must be clean. If any parent component passes browser-dependent props (like `resolvedTheme` which is undefined on the server), the hydration tree diverges.

**Prevention:**
- Wrap the entire graph component (not just ForceGraph2D) in `dynamic(() => import(...), { ssr: false })`.
- Do NOT read `useTheme()` or `window.matchMedia()` in the parent page component and pass results as props. Let the dynamically imported component handle all browser-dependent logic internally.
- Use a stable loading skeleton that exactly matches the initial client render dimensions to minimize layout shift (CLS).

**Detection:** Check browser console for React hydration warnings after page load.

**Phase to address:** Phase 1 (component boundary design).

---

### Pitfall 9: Graph State Loss on Navigation

**What goes wrong:** User arranges the data model graph (zoom level, pan position, selected node), navigates to a blueprint detail page, then returns. The graph resets to its initial state -- all positioning, zoom, and selection lost.

**Why it happens:** React unmounts the graph component on navigation. Next.js App Router does not preserve client component state across route transitions by default. Force-directed simulations are non-deterministic, so even if data is the same, node positions will differ.

**Prevention:**
- For deterministic layouts (recommended): positions are calculated from data, so state is inherently preserved. This is another reason to avoid force-directed layout.
- If using force-directed: serialize camera state (zoom, pan) and node positions to URL search params or a React context/zustand store. Restore on mount.
- Consider using Next.js parallel routes or intercepting routes to show blueprint details in a side panel/modal without unmounting the graph.

**Detection:** Navigate away from the graph page and back. If the view resets, you have this problem.

**Phase to address:** Phase 3 (interaction polish).

---

### Pitfall 10: Zoom/Pan Conflicts with Page Scroll

**What goes wrong:** On a standalone graph page, mouse wheel zooms the graph. But if the graph does not fill the entire viewport (e.g., toolbar above it), the wheel event sometimes zooms the graph and sometimes scrolls the page. On trackpads, pinch-to-zoom conflicts between browser zoom and graph zoom. Touch devices have similar issues with pan vs. scroll.

**Why it happens:** Canvas captures wheel events for zoom, but event propagation to the page is not consistently prevented. react-force-graph's default behavior is to capture wheel events only when the mouse is over the canvas, but the boundary detection is imperfect.

**Prevention:**
- Make the graph fill the entire available viewport below the toolbar. Eliminate page scroll entirely on the graph page.
- If the graph must coexist with scrollable content, use a "zoom lock" toggle -- user clicks a button or holds a modifier key to enable graph zoom.
- Set `enableZoomInteraction` and `enablePanInteraction` explicitly. Consider `enablePointerInteraction={false}` during page scroll.
- Test on: trackpad pinch-zoom, mouse wheel, touch devices.

**Detection:** Use a trackpad to scroll on the graph page. If the page and graph zoom compete, you have this problem.

**Phase to address:** Phase 2 (interaction layer).

---

## Minor Pitfalls

---

### Pitfall 11: Canvas Text Rendering is Blurry on Retina/HiDPI Displays

**What goes wrong:** Canvas renders at 1x pixel density by default. On Retina displays (2x, 3x), text and lines appear blurry compared to the crisp DOM-rendered UI around them.

**Prevention:**
- react-force-graph-2d handles device pixel ratio internally for the main canvas, but custom drawing in `nodeCanvasObject` may not account for subpixel rendering. Verify text sharpness on HiDPI displays.
- If rendering custom overlays (tooltips, labels) as DOM elements on top of canvas, they will be sharp while canvas content is blurry -- creating a jarring contrast.

**Phase to address:** Phase 2 (visual polish).

---

### Pitfall 12: Accessibility -- Canvas Graph is Invisible to Screen Readers

**What goes wrong:** Canvas-based graphs produce zero semantic content for assistive technology. Screen readers see an empty element. Keyboard-only users cannot navigate between nodes or trigger interactions.

**Prevention:**
- Add an ARIA label to the canvas container describing the graph: `aria-label="Data model graph showing N blueprints and M relations"`.
- Provide a **text-based alternative view**: a table listing all blueprints with their relations (accessible equivalent of the graph). This is standard practice for complex visualizations per WCAG.
- For keyboard navigation: implement Tab-to-focus on the graph container, then arrow keys to move between nodes. This requires custom keyboard event handlers outside react-force-graph's scope.
- Respect `prefers-reduced-motion` (already implemented in existing code -- good pattern to maintain).

**Phase to address:** Phase 3 (accessibility pass). Do not defer indefinitely.

---

### Pitfall 13: Color-Coded Blueprints with Insufficient Contrast

**What goes wrong:** Each blueprint gets a color. With 10+ blueprints, distinguishing colors becomes difficult. Users with color vision deficiency cannot differentiate nodes at all. Colors that look distinct in light mode may become indistinguishable in dark mode.

**Prevention:**
- Use a curated palette of 8-12 colors that are distinguishable even with deuteranopia (the most common color vision deficiency). Test with a color blindness simulator.
- Supplement color with shape or icon differences -- Port.io uses distinct icons per blueprint type (microservice, database, team, cloud resource).
- Maintain WCAG 4.5:1 contrast ratio between node text and node background in both themes.
- Consider user-assignable colors per blueprint (Port.io allows this) with a sensible default palette.

**Phase to address:** Phase 2 (node design).

---

### Pitfall 14: Entity Count Badge Becomes Stale

**What goes wrong:** The data model graph shows entity counts per blueprint (e.g., "Services: 47"). These counts become stale as entities are created/deleted. If counts are fetched once on page load and never updated, the graph shows incorrect numbers.

**Prevention:**
- Use `@tanstack/react-query` with a reasonable `staleTime` (30-60 seconds) for the blueprint graph data endpoint.
- Consider SSE or polling for count updates on the graph page, especially if the page is likely to stay open.
- Show "last updated" timestamp on the graph to set user expectations.

**Phase to address:** Phase 3 (data freshness).

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Layout algorithm selection | Force-directed jitter (#1) | Choose deterministic layout (dagre/grid) or pre-positioned nodes. Decide in Phase 1. |
| Component architecture | Re-render storms (#2) | Establish ref-based pattern for visual state. No useState for hover/selection. |
| Backend API | Missing blueprint-level endpoint (#7) | Build `GET /blueprints/graph` before any frontend work. |
| Page setup | SSR hydration (#8), responsive sizing (#6) | Dynamic import the entire graph page. ResizeObserver for dimensions. |
| Theme support | Canvas color management (#5) | Create theme color map before any visual rendering code. |
| Custom node rendering | Hitbox mismatch (#3), HiDPI blur (#11) | Override nodePointerAreaPaint with rectangle. Test on Retina. |
| Edge rendering | Label overlap (#4) | Use linkCurvature for parallel edges. Custom label placement. |
| Interaction | Zoom conflicts (#10), state loss (#9) | Full-viewport graph page. Deterministic layout for state preservation. |
| Accessibility | Screen reader invisible (#12) | Text alternative view (table). ARIA labels. Keyboard nav. |
| Visual design | Color contrast (#13) | Curated palette, icon differentiation, CVD testing. |

## Integration Pitfalls (Adding to Existing App)

### Pitfall 15: Sharing react-force-graph Between Entity Graph and Data Model Graph

**What goes wrong:** The existing `graph-tab.tsx` uses react-force-graph-2d for entity-level traversal. The new data model graph also uses it but with fundamentally different configuration (fixed layout vs. force-directed, rectangular nodes vs. circles, labeled edges vs. plain lines). Developers try to create an "uber-component" that handles both cases, leading to a complex props-driven branching mess.

**Prevention:**
- Keep them as **separate components**. `graph-tab.tsx` (entity traversal, force-directed, circles) and `data-model-graph.tsx` (blueprint schema, fixed layout, rectangles). They share the library but not component code.
- Extract only truly shared utilities: theme color map, canvas text rendering helpers, zoom/pan controls.
- If the data model graph needs a fundamentally different rendering approach (e.g., reactflow), that is fine -- the entity graph can remain on react-force-graph.

**Phase to address:** Phase 1 (architecture decision).

### Pitfall 16: Bundle Size Impact of Additional Graph Libraries

**What goes wrong:** Adding `reactflow` or `dagre` alongside `react-force-graph-2d` increases the frontend bundle. If both are loaded on the same page or not properly code-split, initial load time increases.

**Prevention:**
- Use Next.js dynamic imports for both graph components. Neither should be in the main bundle.
- Verify with `next build && next analyze` (or `@next/bundle-analyzer`) that graph libraries are only loaded on their respective pages.
- react-force-graph-2d is ~150KB gzipped. reactflow is ~50KB gzipped. dagre is ~30KB. None are catastrophic but all should be lazy-loaded.

**Phase to address:** Phase 1 (verify after setup).

## Sources

- [react-force-graph GitHub - performance issues with large graphs](https://github.com/vasturiano/react-force-graph/issues/223)
- [react-force-graph - re-render on color change](https://github.com/vasturiano/react-force-graph/issues/226)
- [react-force-graph - custom hitbox shapes limitation](https://github.com/vasturiano/react-force-graph/issues/244)
- [react-force-graph - responsive width issue](https://github.com/vasturiano/react-force-graph/issues/233)
- [react-force-graph - maintain node coordinates after render](https://github.com/vasturiano/react-force-graph/issues/188)
- [react-force-graph - edge overlap with curved links](https://github.com/vasturiano/react-force-graph/issues/292)
- [react-force-graph - overlapping linked nodes](https://github.com/vasturiano/react-force-graph/issues/332)
- [Cambridge Intelligence - accessible graph visualization](https://cambridge-intelligence.com/build-accessible-data-visualization-apps-with-keylines/)
- [Passing CSS theme to canvas](https://www.aaron-gustafson.com/notebook/passing-your-css-theme-to-canvas/)
- [Dark mode design considerations for data viz](https://ananyadeka.medium.com/implementing-dark-mode-for-data-visualizations-design-considerations-66cd1ff2ab67)
- [Next.js dynamic imports with SSR disabled](https://nextjs.org/docs/pages/guides/lazy-loading)
- [Port.io data model blog](https://www.port.io/blog/what-you-need-to-know-about-the-data-model-in-an-internal-developer-portal)
- [React Flow performance docs](https://reactflow.dev/learn/advanced-use/performance)
- [Lessons learned from custom graph visualization in React (Splunk Engineering)](https://medium.com/splunk-engineering/lessons-learned-from-creating-a-custom-graph-visualization-in-react-9a667ba799d1)
