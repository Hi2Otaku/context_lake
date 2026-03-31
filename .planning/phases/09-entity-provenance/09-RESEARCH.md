# Phase 9: Entity Provenance - Research

**Researched:** 2026-03-31
**Domain:** Property-level provenance tracking, conflict resolution, audit trail
**Confidence:** HIGH

## Summary

This phase adds property-level provenance tracking to entities -- recording which connector wrote each property and when, resolving conflicts when multiple sources write the same property, and displaying provenance information in the entity detail UI. The technical domain is well-understood: a separate `property_provenance` PostgreSQL table with per-property records, a conflict resolution engine with configurable priority, and UI badges on the existing Properties tab.

The core challenge is intercepting entity upserts (particularly during connector syncs) to compare old vs. new property values at the per-key level, write provenance records, and apply priority-based conflict resolution. The existing `EntityService.upsert()` and `EntityRepository.upsert()` replace properties wholesale -- they need to be enhanced to do property-level diffing when provenance context is available.

**Primary recommendation:** Create a `ProvenanceService` that wraps property writes with per-key tracking, inject it into `EntityService` following the same optional service pattern used by `GraphSyncService` and `EmbeddingService`. Add a `property_provenance` table via Alembic migration and a `priority` column to `IntegrationConfig`. Frontend changes are scoped to the existing `PropertiesTab` component with badge/tooltip additions.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Separate `property_provenance` table (entity_id, property_key, source_connector, timestamp, previous_value) -- clean separation from entity data, independently queryable for audit
- **D-02:** Per-property tracking -- each JSONB key gets its own provenance record (not per-entity)
- **D-03:** Metadata per property: connector_id, connector_type, sync_run_id, timestamp, previous_value
- **D-04:** Manual edits tracked with source = "manual" and user email as connector_id
- **D-05:** Priority order: manual > connector (by priority field) > newest timestamp
- **D-06:** Configurable connector priority -- numeric priority field on IntegrationConfig (lower = higher priority)
- **D-07:** On conflict: winner applied, loser stored in audit trail with resolution reason
- **D-08:** Entity response includes `conflicts_count` field; detail endpoint exposes full audit trail
- **D-09:** Small icon + tooltip on hover showing source + timestamp -- minimal visual noise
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

### Deferred Ideas (OUT OF SCOPE)
None
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| PROV-01 | System tracks which integration sourced each entity property with timestamp and connector ID | D-01 through D-04: `property_provenance` table with per-key records, ProvenanceService hooks into EntityService upsert/update/create |
| PROV-02 | System resolves conflicts when multiple connectors write the same property using priority rules with audit trail | D-05 through D-08: Conflict resolution engine using IntegrationConfig.priority + timestamp tiebreaker, loser stored in audit trail |
| PROV-03 | Entity detail UI shows provenance badges on properties indicating their source | D-09 through D-12: Badge/tooltip on PropertiesTab, expandable history, conflict warning icons, connector filter |
</phase_requirements>

## Standard Stack

### Core (already in project)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| SQLAlchemy | 2.0.48 | ORM for provenance table | Already used for all models; JSONB operators for previous_value storage |
| Alembic | 1.18.x | Migration for new table + column | Standard migration tool already configured |
| Pydantic | 2.12.x | Provenance response schemas | Already used for all API schemas |
| FastAPI | 0.128.x | New provenance API endpoints | Already used for all routes |
| @base-ui/react | 1.3.0 | Collapsible for expandable property history | Already installed, used by shadcn/ui v4 in sidebar |
| @tanstack/react-query | 5.x | Provenance data fetching hooks | Already used for entity data fetching |

### New Additions
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| lucide-react | (already installed) | Icons for provenance badges | Info icon, warning triangle icon for conflict indicators |

No new packages needed. All functionality is achievable with the existing stack.

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/
  provenance/
    __init__.py
    models.py          # PropertyProvenance SQLAlchemy model
    repository.py      # CRUD for provenance records
    service.py         # ProvenanceService with conflict resolution
    schemas.py         # Pydantic schemas for API responses
    router.py          # GET endpoints for provenance data
backend/alembic/versions/
  007_add_provenance_table.py  # Migration

frontend/src/
  components/entity/
    provenance-badge.tsx       # Small icon + tooltip per property
    property-history.tsx       # Expandable audit trail list
  lib/api/
    provenance.ts              # API client functions
  lib/hooks/
    use-provenance.ts          # React Query hooks
  lib/types/
    provenance.ts              # TypeScript types
```

### Pattern 1: Optional Service Injection (established)
**What:** ProvenanceService injected into EntityService as optional dependency, following GraphSyncService/EmbeddingService pattern.
**When to use:** Always -- this is the established pattern for cross-cutting concerns.
**Example:**
```python
class EntityService:
    def __init__(
        self,
        entity_repo: EntityRepository,
        blueprint_repo: BlueprintRepository,
        graph_sync: GraphSyncService | None = None,
        embedding_service: EmbeddingService | None = None,
        provenance_service: ProvenanceService | None = None,  # NEW
    ) -> None:
        self.provenance_service = provenance_service
```

### Pattern 2: Property-Level Diffing on Upsert
**What:** Before writing properties, compare old vs. new at the per-key level to detect changes and conflicts.
**When to use:** In EntityService.upsert() and EntityService.update() when provenance_service is available and provenance_context is provided.
**Example:**
```python
# In EntityService.upsert() or update():
if self.provenance_service and provenance_context:
    old_props = existing_entity.properties if existing_entity else {}
    new_props = validated_properties

    # Diff to find changed keys
    changed_keys = {
        k for k in set(old_props) | set(new_props)
        if old_props.get(k) != new_props.get(k)
    }

    # For each changed key, check conflict and record provenance
    final_props = dict(new_props)
    for key in changed_keys:
        result = await self.provenance_service.record_property_write(
            entity_id=entity.id,
            property_key=key,
            new_value=new_props.get(key),
            old_value=old_props.get(key),
            context=provenance_context,
        )
        if not result.accepted:
            # Conflict resolution rejected this write
            final_props[key] = old_props.get(key)  # Keep existing
```

### Pattern 3: Provenance Context Passthrough
**What:** A dataclass/Pydantic model carrying source metadata through the call chain.
**When to use:** Whenever a write originates from a connector sync or manual edit.
**Example:**
```python
from dataclasses import dataclass
from uuid import UUID

@dataclass
class ProvenanceContext:
    source_type: str           # "connector" or "manual"
    connector_id: str          # integration identifier or user email
    connector_type: str        # "gitlab", "github", "kubernetes", "manual"
    sync_run_id: UUID | None   # None for manual edits
    priority: int              # 0 for manual (highest), connector priority otherwise
```

### Pattern 4: Conflict Resolution Algorithm
**What:** Deterministic priority-based conflict resolution.
**When to use:** When a property write comes in and a provenance record already exists from a different source.
**Algorithm:**
1. If new source is "manual" (priority=0), always wins
2. If existing source is "manual" and new is not, new loses
3. Compare connector priority (lower number = higher priority)
4. If same priority, newer timestamp wins
5. Loser stored in audit trail with resolution reason string

### Anti-Patterns to Avoid
- **Storing provenance inside entity JSONB:** Mixes data with metadata, breaks schema validation, makes audit queries expensive. Use the separate table per D-01.
- **Entity-level provenance only:** Loses per-property granularity (D-02). A single entity can have properties from 3 different connectors.
- **Synchronous provenance in hot path without batching:** For bulk syncs, batch provenance inserts rather than one-at-a-time. Use `session.add_all()` after processing a record.
- **Modifying EntityRepository.upsert() to always diff:** Only diff when provenance context is provided. Direct API edits without provenance context should work as before (backward compatibility).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON diff | Custom recursive object differ | Simple dict key comparison | Properties are flat JSONB keys; deep object diff is overkill. Only top-level keys need tracking per D-02. |
| Audit trail pagination | Custom cursor logic | Existing `encode_cursor`/`decode_cursor` from `context_lake.pagination` | Already established pattern with keyset pagination |
| Collapsible UI | Custom expandable div | `@base-ui/react` Collapsible primitive | Already installed, handles accessibility and animation |
| Tooltip | Custom hover state | shadcn/ui Tooltip (already used in PropertyRenderer) | Already established in entity detail page |

## Common Pitfalls

### Pitfall 1: Race Condition on Concurrent Writes
**What goes wrong:** Two connectors syncing simultaneously write the same property. Both read the old provenance record, both decide they win, both write.
**Why it happens:** No row-level locking on provenance check-then-write.
**How to avoid:** Use `SELECT ... FOR UPDATE` on the provenance row for the (entity_id, property_key) pair during conflict resolution. SQLAlchemy: `with_for_update()` on the select query.
**Warning signs:** Provenance records with the same (entity_id, property_key) having inconsistent audit trails.

### Pitfall 2: N+1 Queries on Entity Detail with Provenance
**What goes wrong:** Fetching entity + provenance for each property individually = N+1 queries.
**Why it happens:** Naive implementation fetches provenance per property key.
**How to avoid:** Single query: `SELECT * FROM property_provenance WHERE entity_id = :id`. Return all provenance records for the entity in one call. Frontend receives a map of property_key -> provenance.
**Warning signs:** Slow entity detail page load, many small queries in logs.

### Pitfall 3: Provenance Table Growth
**What goes wrong:** Every property write creates a provenance record. Audit trail grows unbounded for frequently-synced entities.
**Why it happens:** No retention policy.
**How to avoid:** For now, keep latest N audit records per (entity_id, property_key) -- suggest 50. Add a periodic cleanup or implement as a simple WHERE clause. This can be deferred to a future optimization but should be noted in the model design.
**Warning signs:** Provenance table becomes largest table in the database.

### Pitfall 4: Breaking Existing Tests
**What goes wrong:** Adding provenance_service parameter to EntityService breaks all existing test fixtures.
**Why it happens:** Optional parameter, but constructor signature changes.
**How to avoid:** Make it Optional with default None (same pattern as graph_sync and embedding_service). Existing code that constructs EntityService without provenance_service continues to work unchanged.
**Warning signs:** Test failures in unrelated test files after service constructor changes.

### Pitfall 5: Manual Edit Provenance in API
**What goes wrong:** PUT /entities/{identifier} updates properties but doesn't record provenance because no ProvenanceContext is created.
**Why it happens:** Only connector syncs create ProvenanceContext, forgetting the manual edit path.
**How to avoid:** In the entity update router, create a ProvenanceContext with source_type="manual", connector_id=current_user.email (from JWT). Pass it through to EntityService.update().
**Warning signs:** Properties edited via API show no provenance badge.

### Pitfall 6: IntegrationConfig Priority Column Default
**What goes wrong:** Existing integrations have no priority value after migration.
**Why it happens:** New column added but no default set.
**How to avoid:** Set `server_default="100"` on the priority column. All existing integrations get priority 100 (middle of range). Manual edits use priority 0 (highest).
**Warning signs:** NULL priority causes comparison errors in conflict resolution.

## Code Examples

### PropertyProvenance Model
```python
# backend/src/context_lake/provenance/models.py
class PropertyProvenance(Base):
    __tablename__ = "property_provenance"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    entity_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("entities.id", ondelete="CASCADE"),
        nullable=False,
    )
    property_key: Mapped[str] = mapped_column(String(255), nullable=False)
    source_connector_id: Mapped[str] = mapped_column(String(255), nullable=False)
    source_connector_type: Mapped[str] = mapped_column(String(100), nullable=False)
    sync_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PG_UUID(as_uuid=True), nullable=True
    )
    value_written: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    previous_value: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_current: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="1"
    )
    conflict_resolution: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )  # e.g., "priority_win", "timestamp_win", "manual_override", "conflict_lost"
    written_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now()
    )

    __table_args__ = (
        # Index for fast lookup of current provenance per entity
        Index("ix_provenance_entity_current", "entity_id", "is_current"),
        # Index for audit trail queries per property
        Index("ix_provenance_entity_key", "entity_id", "property_key"),
    )
```

### EntityResponse with Provenance
```python
# Addition to entities/schemas.py
class EntityResponseWithProvenance(EntityResponse):
    conflicts_count: int = 0
    provenance: dict[str, ProvenanceInfo] | None = None  # property_key -> latest provenance

class ProvenanceInfo(BaseModel):
    source_connector_id: str
    source_connector_type: str
    written_at: datetime
    has_conflicts: bool = False
```

### Provenance Badge Component
```tsx
// frontend/src/components/entity/provenance-badge.tsx
import { Info, AlertTriangle } from "lucide-react";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

interface ProvenanceBadgeProps {
  source: string;
  sourceType: string;
  writtenAt: string;
  hasConflicts: boolean;
}

export function ProvenanceBadge({ source, sourceType, writtenAt, hasConflicts }: ProvenanceBadgeProps) {
  const Icon = hasConflicts ? AlertTriangle : Info;
  const iconColor = hasConflicts ? "text-yellow-500" : "text-muted-foreground";

  return (
    <Tooltip>
      <TooltipTrigger render={<span className="inline-flex cursor-default" />}>
        <Icon className={`h-3 w-3 ${iconColor}`} />
      </TooltipTrigger>
      <TooltipContent>
        <p className="text-xs">
          Source: {sourceType}/{source}
          <br />
          Updated: {new Date(writtenAt).toLocaleString()}
        </p>
      </TooltipContent>
    </Tooltip>
  );
}
```

### Conflict Resolution Logic
```python
async def resolve_conflict(
    self,
    existing: PropertyProvenance | None,
    new_context: ProvenanceContext,
    new_value: Any,
) -> tuple[bool, str]:
    """Returns (new_value_wins, resolution_reason)."""
    if existing is None:
        return True, "first_write"

    # Manual always wins
    if new_context.source_type == "manual":
        return True, "manual_override"
    if existing.source_connector_type == "manual":
        return False, "existing_manual_priority"

    # Compare connector priority (lower = higher priority)
    existing_priority = existing_connector_priority  # looked up from IntegrationConfig
    if new_context.priority < existing_priority:
        return True, "priority_win"
    if new_context.priority > existing_priority:
        return False, "priority_loss"

    # Same priority: newest timestamp wins
    if new_context.timestamp > existing.written_at:
        return True, "timestamp_win"
    return False, "timestamp_loss"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Entity-level "last synced by" field | Per-property provenance tracking | Current best practice in IDP space | Enables multi-connector entities with mixed sources |
| Overwrite-always sync | Priority-based conflict resolution | Port.io reference architecture | Prevents data loss from lower-priority connector overwrites |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x + pytest-asyncio 0.24.x |
| Config file | backend/pytest.ini or pyproject.toml |
| Quick run command | `cd backend && python -m pytest tests/test_provenance/ -x -q` |
| Full suite command | `cd backend && python -m pytest --tb=short` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PROV-01 | Property write records provenance with connector_id, timestamp | unit | `pytest tests/test_provenance/test_service.py::test_record_provenance -x` | Wave 0 |
| PROV-01 | Manual edit records provenance with source="manual" | unit | `pytest tests/test_provenance/test_service.py::test_manual_provenance -x` | Wave 0 |
| PROV-02 | Higher priority connector wins conflict | unit | `pytest tests/test_provenance/test_service.py::test_priority_conflict -x` | Wave 0 |
| PROV-02 | Manual override wins over connector | unit | `pytest tests/test_provenance/test_service.py::test_manual_override -x` | Wave 0 |
| PROV-02 | Loser stored in audit trail with reason | unit | `pytest tests/test_provenance/test_service.py::test_audit_trail -x` | Wave 0 |
| PROV-02 | Timestamp tiebreaker for same priority | unit | `pytest tests/test_provenance/test_service.py::test_timestamp_tiebreaker -x` | Wave 0 |
| PROV-01 | GET provenance for entity returns all property sources | integration | `pytest tests/test_provenance/test_router.py::test_get_provenance -x` | Wave 0 |
| PROV-02 | GET audit trail for property with conflicts | integration | `pytest tests/test_provenance/test_router.py::test_get_audit_trail -x` | Wave 0 |
| PROV-03 | Frontend provenance badge rendering | manual-only | Visual verification in browser | N/A |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_provenance/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest --tb=short`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `backend/tests/test_provenance/__init__.py` -- package init
- [ ] `backend/tests/test_provenance/test_service.py` -- covers PROV-01, PROV-02
- [ ] `backend/tests/test_provenance/test_router.py` -- covers PROV-01, PROV-02 API
- [ ] Model import in `backend/tests/conftest.py` -- add PropertyProvenance to `create_tables`

## Open Questions

1. **Provenance for bulk sync performance**
   - What we know: A Kubernetes full sync can process 100+ entities with 10+ properties each = 1000+ provenance records per sync
   - What's unclear: Whether individual INSERTs will be too slow or if batch INSERT via `session.add_all()` is sufficient
   - Recommendation: Use `session.add_all()` for batch inserts within each entity's property set. Monitor query count during sync tests.

2. **Audit trail retention**
   - What we know: Every property write creates a record. Frequently synced entities could accumulate hundreds of records per property key.
   - What's unclear: Acceptable retention depth
   - Recommendation: Implement now with no limit but add `is_current` flag for efficient "latest only" queries. Retention cleanup can be added later.

3. **IntegrationConfig priority in existing sync tests**
   - What we know: Adding `priority` column with default 100 should not break existing tests since SQLite default works
   - What's unclear: Whether any test fixtures explicitly set all IntegrationConfig fields
   - Recommendation: Use `server_default="100"` and verify existing tests pass after migration

## Sources

### Primary (HIGH confidence)
- Codebase inspection: EntityService, EntityRepository, IntegrationService, IntegrationConfig models
- Codebase inspection: PropertiesTab, PropertyRenderer frontend components
- Codebase inspection: Alembic migration pattern (006_add_entity_embeddings.py)
- Codebase inspection: Test conftest.py patterns

### Secondary (MEDIUM confidence)
- Port.io reference architecture for provenance patterns
- SQLAlchemy 2.0 documentation for `with_for_update()` and batch operations

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries already in use, no new dependencies
- Architecture: HIGH - follows established service injection pattern from Phase 6/7
- Pitfalls: HIGH - based on direct codebase analysis of existing upsert/update flows

**Research date:** 2026-03-31
**Valid until:** 2026-04-30 (stable domain, no external dependencies changing)
