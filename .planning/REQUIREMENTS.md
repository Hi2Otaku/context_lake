# Requirements: Context Lake v1.3 Self-Service Portal

**Defined:** 2026-04-01
**Core Value:** A unified, automatically-synced catalog of all software entities and their relationships, queryable as a knowledge graph for impact analysis and dependency understanding.

## v1.3 Requirements

Requirements for the Self-Service Portal milestone. Each maps to roadmap phases.

### Dashboard

- [ ] **DASH-01**: User can view entity count cards per blueprint type on the home page
- [ ] **DASH-02**: User can see a recent activity feed showing last created/updated entities
- [ ] **DASH-03**: User can see sync health status (green/yellow/red) for each integration
- [ ] **DASH-04**: User can see a chart showing entity distribution across blueprint types
- [ ] **DASH-05**: User can click quick action buttons to navigate to create/browse pages

### Search

- [ ] **SRCH-01**: User can search entities on a dedicated /search page with URL-persisted query state
- [ ] **SRCH-02**: User can filter search results by blueprint type
- [ ] **SRCH-03**: User can toggle between structured (keyword) and semantic (AI) search modes
- [ ] **SRCH-04**: User can filter by specific property values when a blueprint type is selected
- [ ] **SRCH-05**: User can paginate through search results

### Blueprint Management

- [ ] **BPMG-01**: User can view a list of all blueprints with title, icon, entity count, and relation count
- [ ] **BPMG-02**: User can create a new blueprint with identifier, title, icon, and description
- [ ] **BPMG-03**: User can add, edit, and remove properties on a blueprint (type, title, format, enum, default, required)
- [ ] **BPMG-04**: User can add, edit, and remove relations on a blueprint (target, cardinality, required, on_delete, reverse name)
- [ ] **BPMG-05**: User can edit blueprint metadata (title, description, icon)
- [ ] **BPMG-06**: User can delete a blueprint with confirmation showing affected entity count
- [ ] **BPMG-07**: User can preview schema change impact (dry-run) before applying property/relation changes

### Entity Management

- [ ] **ENTM-01**: User can create an entity by selecting a blueprint type and filling a schema-driven form
- [ ] **ENTM-02**: User can edit an existing entity's properties via the same dynamic form
- [ ] **ENTM-03**: User can assign and remove relations to other entities during create/edit
- [ ] **ENTM-04**: User can see which integration sourced each property when editing, with warnings before overwriting synced data
- [ ] **ENTM-05**: User sees inline validation errors mapped to specific form fields on save failure

### Integration Management

- [ ] **INTG-01**: User can view a list of all integrations with connector type, enabled status, and last sync health
- [ ] **INTG-02**: User can create an integration with connector-specific credential fields
- [ ] **INTG-03**: User can edit integration settings (title, credentials, schedule, enabled toggle)
- [ ] **INTG-04**: User can delete an integration with confirmation
- [ ] **INTG-05**: User can trigger full or incremental sync from the UI
- [ ] **INTG-06**: User can view sync run history with status, timestamps, entity counts, and error details
- [ ] **INTG-07**: User can view JQ mappings for an integration (source kind, expression, target blueprint, sample I/O)
- [ ] **INTG-08**: User can test JQ expressions against sample data in a live playground

## Future Requirements

Deferred to future milestones. Tracked but not in current roadmap.

### Bulk Operations

- **BULK-01**: User can select multiple entities and perform bulk delete
- **BULK-02**: User can bulk update a property across selected entities
- **BULK-03**: User can export entities to CSV/JSON

### Graph Intelligence

- **GINT-01**: Dashboard widget showing most connected entities
- **GINT-02**: Dashboard widget showing orphan entities with no relations
- **GINT-03**: Dashboard showing relationship density metrics

### Real-Time

- **RT-01**: Sync progress updates via WebSocket/SSE
- **RT-02**: Live entity update notifications

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Drag-and-drop dashboard builder | Entire product feature (grid engine, persistence, widget registry) — ship fixed layout |
| Self-service action execution engine | Requires workflow backend infrastructure — defer to future milestone |
| Custom dashboard widget types | Widget plugin system is a project in itself — ship specific widgets |
| RBAC on blueprints/entities | Full permission model needed — defer to enterprise phase |
| Visual blueprint builder (drag-and-drop graph) | Canvas interaction layer, edge creation UX — use form-based editor |
| Visual JQ pipeline builder | JQ is inherently textual — use text editor with live preview |
| SSO/SAML login | Deferred to enterprise phase per PROJECT.md |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DASH-01 | Phase 17 | Pending |
| DASH-02 | Phase 17 | Pending |
| DASH-03 | Phase 17 | Pending |
| DASH-04 | Phase 17 | Pending |
| DASH-05 | Phase 17 | Pending |
| SRCH-01 | Phase 18 | Pending |
| SRCH-02 | Phase 18 | Pending |
| SRCH-03 | Phase 18 | Pending |
| SRCH-04 | Phase 18 | Pending |
| SRCH-05 | Phase 18 | Pending |
| BPMG-01 | Phase 19 | Pending |
| BPMG-02 | Phase 19 | Pending |
| BPMG-03 | Phase 19 | Pending |
| BPMG-04 | Phase 19 | Pending |
| BPMG-05 | Phase 19 | Pending |
| BPMG-06 | Phase 19 | Pending |
| BPMG-07 | Phase 19 | Pending |
| ENTM-01 | Phase 20 | Pending |
| ENTM-02 | Phase 20 | Pending |
| ENTM-03 | Phase 20 | Pending |
| ENTM-04 | Phase 20 | Pending |
| ENTM-05 | Phase 20 | Pending |
| INTG-01 | Phase 21 | Pending |
| INTG-02 | Phase 21 | Pending |
| INTG-03 | Phase 21 | Pending |
| INTG-04 | Phase 21 | Pending |
| INTG-05 | Phase 21 | Pending |
| INTG-06 | Phase 21 | Pending |
| INTG-07 | Phase 21 | Pending |
| INTG-08 | Phase 21 | Pending |

**Coverage:**
- v1.3 requirements: 28 total
- Mapped to phases: 28
- Unmapped: 0

---
*Requirements defined: 2026-04-01*
*Last updated: 2026-04-01 after roadmap creation*
