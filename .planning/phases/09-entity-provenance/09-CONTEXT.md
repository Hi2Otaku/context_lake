# Phase 9: Entity Provenance - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Track property-level data sources for every entity property, resolve conflicts when multiple connectors write the same property, and display provenance badges in the entity detail UI. Does NOT include entity-level lineage graphs or data quality scoring.

</domain>

<decisions>
## Implementation Decisions

### Provenance Data Model
- **D-01:** Separate `property_provenance` table (entity_id, property_key, source_connector, timestamp, previous_value) — clean separation from entity data, independently queryable for audit
- **D-02:** Per-property tracking — each JSONB key gets its own provenance record (not per-entity)
- **D-03:** Metadata per property: connector_id, connector_type, sync_run_id, timestamp, previous_value
- **D-04:** Manual edits tracked with source = "manual" and user email as connector_id

### Conflict Resolution
- **D-05:** Priority order: manual > connector (by priority field) > newest timestamp
- **D-06:** Configurable connector priority — numeric priority field on IntegrationConfig (lower = higher priority)
- **D-07:** On conflict: winner applied, loser stored in audit trail with resolution reason
- **D-08:** Entity response includes `conflicts_count` field; detail endpoint exposes full audit trail

### Provenance UI
- **D-09:** Small icon + tooltip on hover showing source + timestamp — minimal visual noise
- **D-10:** Expandable section per property showing history (click badge to expand inline)
- **D-11:** Yellow warning icon on properties with resolved conflicts
- **D-12:** Filter toggle on Properties tab to show only properties from a specific connector

### Carried from Prior Phases
- Entity properties stored as JSONB (Phase 1)
- Connector sync via IntegrationService.execute_sync() (Phase 3)
- Entity detail page with tabbed Properties tab (Phase 8)
- Service-layer hooks pattern (Phase 6 graph sync, Phase 7 embeddings)

### Claude's Discretion
- Alembic migration details for provenance table
- Provenance service class internals
- Audit trail pagination approach
- Badge/tooltip component implementation details

</decisions>

<canonical_refs>
## Canonical References

### Existing Integration Points
- `backend/src/context_lake/entities/service.py` — EntityService where provenance hooks attach
- `backend/src/context_lake/integrations/service.py` — execute_sync() where connector writes happen
- `backend/src/context_lake/entities/models.py` — EntityModel with JSONB properties
- `backend/src/context_lake/integrations/models.py` — IntegrationConfig model (add priority field)
- `frontend/src/components/entity/properties-tab.tsx` — Properties tab UI to add badges
- `frontend/src/components/entity/property-renderer.tsx` — Property rendering component

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- Service-layer hook pattern from graph sync and embeddings
- Entity detail Properties tab and PropertyRenderer component
- shadcn/ui Tooltip, Badge, Collapsible components

### Established Patterns
- Alembic migrations for schema changes
- Pydantic schemas for API response types
- React Query hooks for data fetching
- Service injection via Depends()

### Integration Points
- EntityService create/update/upsert — add provenance tracking
- IntegrationService execute_sync — pass connector context to provenance
- Properties tab — add provenance badges
- Entity API response — add conflicts_count field

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-entity-provenance*
*Context gathered: 2026-03-31*
