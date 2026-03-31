# Phase 8: Web UI - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 08-web-ui
**Areas discussed:** Catalog browser layout, Entity detail page, Search experience, Navigation & shell

---

## Catalog Browser Layout

### Q1: Entity display format

| Option | Description | Selected |
|--------|-------------|----------|
| Table view only | Clean data table with sortable columns. Simple. | |
| Table + card toggle | Default table with toggle to card grid view. More visual. | ✓ |
| You decide | Claude picks. | |

**User's choice:** Table + card toggle

### Q2: Blueprint type navigation

| Option | Description | Selected |
|--------|-------------|----------|
| Sidebar filter list | Left sidebar with blueprint types and counts. | ✓ |
| Top tab bar | Horizontal tabs per type. Doesn't scale well. | |
| You decide | Claude picks. | |

**User's choice:** Sidebar filter list

---

## Entity Detail Page

### Q1: Page organization

| Option | Description | Selected |
|--------|-------------|----------|
| Tabbed sections | Tabs: Properties, Relations, Graph. Clean separation. | ✓ |
| Single scrollable page | Everything on one page. Simpler but long. | |
| You decide | Claude picks. | |

**User's choice:** Tabbed sections

### Q2: Graph visualization

| Option | Description | Selected |
|--------|-------------|----------|
| Yes - 1-hop graph tab | Force-directed graph of immediate neighbors. | ✓ |
| No graph viz | Skip for v1, relations as clickable list only. | |
| You decide | Claude picks. | |

**User's choice:** Yes - 1-hop graph tab

---

## Search Experience

| Option | Description | Selected |
|--------|-------------|----------|
| Unified search bar | Single bar, defaults semantic, dropdown for structured. | ✓ |
| Two separate search modes | Toggle between Smart Search and Filter Search. | |
| You decide | Claude picks. | |

**User's choice:** Unified search bar

---

## Navigation & Shell

### Q1: Navigation pattern

| Option | Description | Selected |
|--------|-------------|----------|
| Sidebar navigation | Collapsible left sidebar with Catalog, Search, Graph Explorer. | ✓ |
| Top navigation only | Horizontal nav bar. Cleaner but less room. | |
| You decide | Claude picks. | |

**User's choice:** Sidebar navigation

### Q2: Auth UI

| Option | Description | Selected |
|--------|-------------|----------|
| Login page | Email + password form, JWT in localStorage. | |
| No auth UI | Skip login, dev token or API proxy. | ✓ |
| You decide | Claude picks. | |

**User's choice:** No auth UI

### Q3: Theme

| Option | Description | Selected |
|--------|-------------|----------|
| Light mode only | Single light theme. | |
| Dark mode only | Single dark theme. | |
| Both with toggle | Light/dark toggle in header. | ✓ |

**User's choice:** Both with toggle

---

## Claude's Discretion

- Next.js App Router file structure
- shadcn/ui component selection
- API client implementation
- Loading/error/empty states
- Responsive design
- Card view layout
- Property type rendering
- Graph visualization settings

## Deferred Ideas

None — discussion stayed within phase scope
