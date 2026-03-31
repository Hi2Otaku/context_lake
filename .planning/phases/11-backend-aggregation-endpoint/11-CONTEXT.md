# Phase 11: Backend Aggregation Endpoint - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning
**Mode:** Auto-generated (infrastructure phase — discuss skipped)

<domain>
## Phase Boundary

Single API endpoint (`GET /api/v1/blueprints/graph`) returning blueprint graph data with entity counts and deduplicated relation edges. Pure backend work — PostgreSQL only, no Neo4j.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
All implementation choices are at Claude's discretion — pure infrastructure phase. Use ROADMAP phase goal, success criteria, and codebase conventions to guide decisions.

</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `backend/src/context_lake/blueprints/router.py` — existing blueprint router to add new endpoint
- `backend/src/context_lake/blueprints/repository.py` — BlueprintRepository with existing query patterns
- `backend/src/context_lake/blueprints/schemas.py` — Pydantic models for blueprint responses
- `backend/src/context_lake/entities/repository.py` — EntityRepository for count queries

### Established Patterns
- FastAPI router with Pydantic response models
- SQLAlchemy async queries via repository pattern
- GROUP BY aggregation possible via SQLAlchemy func.count()

### Integration Points
- New route in blueprints/router.py
- New Pydantic schemas for DataModelNode, DataModelEdge, DataModelGraphResponse
- Reverse relation filtering using `_reverse_of` marker in relation metadata

</code_context>

<specifics>
## Specific Ideas

No specific requirements — infrastructure phase. Refer to ROADMAP phase description and success criteria.

</specifics>

<deferred>
## Deferred Ideas

None — discuss phase skipped.

</deferred>
