---
phase: 04-git-connectors
plan: 01
subsystem: integrations
tags: [multi-blueprint-sync, pagination, blueprints, jq-mappings, seed]
dependency_graph:
  requires: [03-01, 03-02, 03-03]
  provides: [multi-blueprint-dispatch, pagination-helpers, git-blueprints, jq-mappings, seed-wiring]
  affects: [04-02, 04-03]
tech_stack:
  added: []
  patterns: [source-kind-dispatch, keyset-pagination, blueprint-seeding, mapping-seeding]
key_files:
  created:
    - backend/src/context_lake/integrations/connector/pagination.py
    - backend/src/context_lake/integrations/blueprints/__init__.py
    - backend/src/context_lake/integrations/blueprints/git_repository.py
    - backend/src/context_lake/integrations/blueprints/git_team.py
    - backend/src/context_lake/integrations/blueprints/ci_pipeline.py
    - backend/src/context_lake/integrations/blueprints/git_language.py
    - backend/src/context_lake/integrations/blueprints/git_org.py
    - backend/src/context_lake/integrations/blueprints/github_ext.py
    - backend/src/context_lake/integrations/blueprints/gitlab_ext.py
    - backend/src/context_lake/integrations/mappings/__init__.py
    - backend/src/context_lake/integrations/mappings/github_mappings.py
    - backend/src/context_lake/integrations/mappings/gitlab_mappings.py
    - backend/alembic/versions/005_add_mapping_target_blueprint.py
    - backend/tests/test_integrations/test_pagination.py
    - backend/tests/test_integrations/test_multi_blueprint_sync.py
    - backend/tests/test_integrations/test_blueprint_seed.py
    - backend/tests/test_integrations/test_seed_wiring.py
  modified:
    - backend/src/context_lake/integrations/models.py
    - backend/src/context_lake/integrations/schemas.py
    - backend/src/context_lake/integrations/service.py
    - backend/src/context_lake/main.py
decisions:
  - "MappingConfig.target_blueprint_id overrides IntegrationConfig.target_blueprint_id per-mapping"
  - "execute_sync dispatches by __source_kind with single-mapping backward compat"
  - "Blueprints seeded in dependency order: no-deps first, then dependents"
  - "Seeding wrapped in try/except to avoid blocking app startup"
metrics:
  duration: 7min
  completed: 2026-03-30
  tasks: 3
  files_created: 17
  files_modified: 4
  tests_added: 38
---

# Phase 04 Plan 01: Multi-Blueprint Sync Infrastructure Summary

Multi-blueprint sync dispatch with source_kind routing, pagination helpers for GitHub/GitLab, 7 blueprint definitions (5 shared + 2 extensions) with D-02 stats fields, default JQ mapping expressions, and idempotent seed wiring into FastAPI lifespan.

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | 614c7ff | Multi-blueprint sync infrastructure: MappingConfig target_blueprint_id, execute_sync dispatch, pagination helpers |
| 2 | 0ee7607 | Shared blueprint definitions, platform extensions, default JQ mappings |
| 3 | 352b8af | Wire seed functions into FastAPI lifespan |

## What Was Built

### Task 1: Multi-blueprint sync infrastructure
- Added `target_blueprint_id` column to `MappingConfig` model (nullable FK to blueprints.identifier)
- Updated `MappingConfigCreate` and `MappingConfigResponse` schemas
- Created Alembic migration 005
- Refactored `execute_sync` to build `mapping_by_kind` dispatch table from `__source_kind` field
- Backward compatibility: single mapping with no matching source_kind still works (MockConnector pattern)
- Created `pagination.py` with `parse_link_header`, `paginate_github` (Link header), `paginate_gitlab` (keyset)
- 11 tests covering pagination parsing, multi-page fetching, and multi-blueprint dispatch

### Task 2: Blueprint definitions and JQ mappings
- 7 blueprint definition modules: git-repository (D-02 with contributor_count, coverage_pct, build_frequency), git-team, ci-pipeline (D-03/D-08 unified), git-language (D-04 standalone), git-org, github-repository-ext (D-07), gitlab-repository-ext (D-07)
- `ALL_BLUEPRINTS` list ordered by dependency for safe creation
- `seed_blueprints()` creates blueprints idempotently via BlueprintService
- `GITHUB_MAPPINGS` and `GITLAB_MAPPINGS` dicts with JQ expressions for 6 source_kinds each (repository, team, language, pipeline, organization, repository_ext)
- `seed_mappings()` creates default MappingConfig rows idempotently
- 24 tests: blueprint structure, D-02 fields, JQ compilation, sample transforms

### Task 3: Lifespan seed wiring
- Updated FastAPI lifespan to call `seed_blueprints()` and `seed_mappings()` on startup
- Uses `async_session_factory` with explicit transaction commit
- Wrapped in try/except so seeding failure does not prevent app startup
- 3 tests: startup integration, idempotency, failure resilience

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

None - all data paths are wired. JQ mappings reference connector-injected fields (`__contributor_count`, `__build_frequency`, etc.) that will be populated by actual connectors in plans 04-02 and 04-03.

## Self-Check: PASSED

- All 17 created files verified on disk
- Commits 614c7ff, 0ee7607, 352b8af verified in git log
- 38 tests pass across 4 test files
