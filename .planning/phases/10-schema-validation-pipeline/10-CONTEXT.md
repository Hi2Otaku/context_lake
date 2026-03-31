# Phase 10: Schema Validation Pipeline - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning
**Mode:** Auto-generated (infrastructure phase — discuss skipped)

<domain>
## Phase Boundary

Validate blueprint schema changes against existing entities before applying, with dry-run impact preview and automatic validator cache invalidation. Pure backend — no UI changes.

</domain>

<decisions>
## Implementation Decisions

### Claude's Discretion
All implementation choices are at Claude's discretion — pure backend infrastructure phase. Use ROADMAP phase goal, success criteria, and codebase conventions to guide decisions.

Key guidance from requirements:
- SCHM-01: Dry-run mode that reports violations without applying changes
- SCHM-02: Impact preview showing affected entity count and needed transformations
- SCHM-03: Validator cache invalidation on schema change

</decisions>

<canonical_refs>
## Canonical References

- `backend/src/context_lake/blueprints/service.py` — BlueprintService.update() where validation hooks attach
- `backend/src/context_lake/blueprints/validator.py` — build_validator_model() cache to invalidate
- `backend/src/context_lake/entities/repository.py` — EntityRepository for querying affected entities
- `backend/src/context_lake/blueprints/router.py` — Blueprint update endpoint to add dry-run parameter

</canonical_refs>

<code_context>
## Existing Code Insights

### Integration Points
- BlueprintService.update() — add pre-validation step
- build_validator_model() — add cache invalidation
- Blueprint PUT endpoint — add ?dry_run=true query parameter

</code_context>

<specifics>
## Specific Ideas

No specific requirements — refer to ROADMAP success criteria.

</specifics>

<deferred>
## Deferred Ideas

None.

</deferred>

---

*Phase: 10-schema-validation-pipeline*
*Context gathered: 2026-03-31*
