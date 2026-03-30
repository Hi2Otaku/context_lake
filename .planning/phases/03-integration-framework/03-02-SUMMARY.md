---
phase: 03-integration-framework
plan: 02
subsystem: integrations
tags: [jq-mapping, connector-abc, mock-connector, http-client, repository, schemas]
dependency_graph:
  requires: [03-01]
  provides: [MappingEngine, BaseConnector, MockConnector, RateLimitedClient, IntegrationRepository, integration-schemas]
  affects: [03-03]
tech_stack:
  added: [jq]
  patterns: [compile-cache, abc-connector-lifecycle, rate-limit-retry, repository-pattern]
key_files:
  created:
    - backend/src/context_lake/integrations/mapping_engine.py
    - backend/src/context_lake/integrations/connector/__init__.py
    - backend/src/context_lake/integrations/connector/base.py
    - backend/src/context_lake/integrations/connector/http_client.py
    - backend/src/context_lake/integrations/connector/mock.py
    - backend/src/context_lake/integrations/schemas.py
    - backend/src/context_lake/integrations/repository.py
    - backend/tests/test_integrations/test_mapping_engine.py
    - backend/tests/test_integrations/test_connector_base.py
  modified: []
decisions:
  - JQ compile cache uses expression string as key with dict-based memoization
  - MockConnector uses fixed seed (42) for reproducible test data
  - validate_output passes raw dict directly to built validator model (not nested under properties key)
  - RateLimitedClient supports both GET and POST with identical retry logic
metrics:
  duration: 4min
  completed: 2026-03-30T13:02:45Z
  tasks_completed: 2
  tasks_total: 2
  test_count: 142
  test_pass: 142
  files_created: 9
  files_modified: 0
---

# Phase 03 Plan 02: Mapping Engine, Connector Framework, and Repository Summary

JQ-based mapping engine with compile caching, BaseConnector ABC with lifecycle hooks, rate-limited HTTP client with exponential backoff, MockConnector generating 10 fake entities, Pydantic schemas for all integration CRUD, and IntegrationRepository for data access.

## What Was Built

### MappingEngine (mapping_engine.py)
- `compile()` with dict-based caching -- same expression returns same compiled program object
- `transform()` executes JQ expressions against dict or list input, returns list of result dicts
- `validate_output()` validates result dicts against blueprint schemas using `build_validator_model`
- `transform_and_validate()` chains transform + validate for end-to-end mapping pipeline

### BaseConnector ABC (connector/base.py)
- Abstract methods: `authenticate()`, `fetch_all()`, `fetch_changes(since)`, `get_kind()`
- Error recording: `record_error(raw_record, error)` with `errors` property
- Constructor accepts `config` and optional `http_client`

### RateLimitedClient (connector/http_client.py)
- Wraps httpx.AsyncClient with automatic retry on HTTP 429
- Exponential backoff with jitter: `retry_after * 2^attempt + random(0,1)`
- Supports GET and POST methods, configurable max_retries and timeout
- Context manager support for clean resource management

### MockConnector (connector/mock.py)
- Extends BaseConnector, generates 10 fake microservice entities (mock-svc-1 to mock-svc-10)
- Each entity has identifier, title, and properties (language, tier)
- Deterministic data using fixed random seed (42)
- `fetch_changes()` returns last 3 entities as "changed" records

### Pydantic Schemas (schemas.py)
- IntegrationConfigCreate/Update/Response -- credentials excluded from response
- MappingConfigCreate/Update/Response
- SyncRunResponse, SyncTriggerResponse
- All response models use `ConfigDict(from_attributes=True)`

### IntegrationRepository (repository.py)
- Full CRUD for IntegrationConfig, MappingConfig, SyncRun
- Keyset cursor pagination following existing repository patterns
- Methods: create/get/list/update/delete for integrations and mappings
- Sync run: create (status=pending), get, list, update

## Commits

| Commit | Type | Description |
|--------|------|-------------|
| d406118 | test | Failing tests for JQ mapping engine (RED) |
| 15efaac | feat | MappingEngine implementation (GREEN) |
| d6012ba | test | Failing tests for connector/repository (RED) |
| 4762a4c | feat | Connector base, HTTP client, mock, schemas, repository (GREEN) |

## Test Results

- 142 tests passing (38 integration-specific, 104 existing)
- 0 failures, 0 regressions
- TDD approach: RED-GREEN for both tasks

## Deviations from Plan

None -- plan executed exactly as written.

## Known Stubs

None -- all components are fully wired and functional.

## Self-Check: PASSED

All 9 created files verified on disk. All 4 commits verified in git log.
