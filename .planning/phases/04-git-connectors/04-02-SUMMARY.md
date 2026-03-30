---
phase: 04-git-connectors
plan: 02
subsystem: integrations
tags: [gitlab-connector, pat-auth, multi-resource-sync, error-handling, incremental-sync]
dependency_graph:
  requires: [04-01]
  provides: [gitlab-connector, gitlab-registration]
  affects: [04-03]
tech_stack:
  added: []
  patterns: [multi-kind-records, source-kind-tagging, per-resource-error-recording, incremental-updated-after]
key_files:
  created:
    - backend/src/context_lake/integrations/connector/gitlab.py
    - backend/tests/test_integrations/test_gitlab_connector.py
    - backend/tests/test_integrations/test_gitlab_mappings.py
    - backend/tests/test_integrations/fixtures/gitlab_repos.json
    - backend/tests/test_integrations/fixtures/gitlab_pipelines.json
    - backend/tests/test_integrations/fixtures/gitlab_group.json
    - backend/tests/test_integrations/fixtures/gitlab_members.json
    - backend/tests/test_integrations/fixtures/gitlab_languages.json
  modified:
    - backend/src/context_lake/integrations/service.py
decisions:
  - "Per-project sub-resources (languages, pipelines, ext) fetched inline with 100ms delay between projects for rate-limit courtesy"
  - "Languages deduplicated by name across all projects in a single sync run"
  - "Pipeline records built from latest run with __recent_runs array attached for JQ mapping"
metrics:
  duration: 4min
  completed: "2026-03-30T14:35:00Z"
  tasks_completed: 2
  tasks_total: 2
  test_count: 26
---

# Phase 04 Plan 02: GitLab Connector Summary

GitLabConnector with PAT auth, multi-resource fetching (repos/teams/languages/pipelines/groups), __source_kind tagging, incremental sync via updated_after, and per-resource error isolation

## What Was Built

### Task 1: GitLab Connector Implementation
- `GitLabConnector` extending `BaseConnector` with full lifecycle: authenticate, fetch_all, fetch_changes, get_kind
- PAT authentication via `GET /api/v4/user` with `PRIVATE-TOKEN` header using decrypted Fernet credentials
- Configurable scope: group (fetches group projects + members), user (user projects), repos (specific project IDs), or default (authenticated user's projects)
- All fetched records tagged with `__source_kind` for multi-blueprint dispatch: repository, organization, team, language, pipeline, repository_ext
- Language deduplication across projects (only one record per unique language name)
- Pipeline records include `__recent_runs` array (last 5 runs) and `__project_path` for JQ mapping
- Per-resource error isolation via `record_error()` -- individual endpoint failures don't crash the sync
- Incremental sync passes `updated_after` parameter to GitLab project listing endpoint
- 100ms delay between per-project API calls to avoid secondary rate limits
- Registered as `"gitlab"` in `IntegrationService.CONNECTOR_REGISTRY`

### Task 2: Tests and Fixtures
- 5 JSON fixture files with realistic GitLab API response shapes
- `test_gitlab_connector.py`: 14 tests across 5 test classes (TestAuthenticate, TestFetchRepos, TestAuthFailure, TestErrorHandling, TestConnectorBasics)
- `test_gitlab_mappings.py`: 12 tests across 5 test classes validating all JQ mappings produce correct entity shapes
- Mock HTTP infrastructure (_MockHTTP, _ErrorHTTP) for testing without real API calls
- All 26 tests passing

## Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 | a00706d | feat(04-02): implement GitLabConnector with PAT auth and multi-resource fetching |
| 2 | 39f0eab | test(04-02): add GitLab connector tests with mocked HTTP and JQ mapping validation |

## Deviations from Plan

None -- plan executed exactly as written.

## Known Stubs

None -- all data flows are wired to real connector logic and validated by tests.

## Self-Check: PASSED

- All 8 created files verified on disk
- Commits a00706d and 39f0eab verified in git log
- 26 tests passing
