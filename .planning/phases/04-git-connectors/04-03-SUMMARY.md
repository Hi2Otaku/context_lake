---
phase: 04-git-connectors
plan: 03
subsystem: integrations
tags: [github, connector, pat-auth, rate-limiting, jq-mappings, httpx]

# Dependency graph
requires:
  - phase: 04-01
    provides: BaseConnector, RateLimitedClient, paginate_github, GITHUB_MAPPINGS, MappingEngine
provides:
  - GitHubConnector class with PAT auth, multi-resource fetching, secondary rate limit handling
  - GitHub connector registered in CONNECTOR_REGISTRY as "github"
  - Comprehensive test suite with mocked HTTP and JQ mapping validation
affects: [04-kubernetes-connector, sync-orchestration, integration-api]

# Tech tracking
tech-stack:
  added: []
  patterns: [secondary-rate-limit-handling, client-side-incremental-filtering, language-deduplication, workflow-runs-distinction]

key-files:
  created:
    - backend/src/context_lake/integrations/connector/github.py
    - backend/tests/test_integrations/test_github_connector.py
    - backend/tests/test_integrations/test_github_mappings.py
    - backend/tests/test_integrations/fixtures/github_repos.json
    - backend/tests/test_integrations/fixtures/github_workflows.json
    - backend/tests/test_integrations/fixtures/github_workflow_runs.json
    - backend/tests/test_integrations/fixtures/github_org.json
    - backend/tests/test_integrations/fixtures/github_teams.json
    - backend/tests/test_integrations/fixtures/github_languages.json
  modified:
    - backend/src/context_lake/integrations/service.py

key-decisions:
  - "Language records use __language_name key for JQ mapping input (plain string)"
  - "Client-side ISO string comparison for incremental sync filtering (no datetime parsing overhead)"
  - "Per-repo 150ms delay between API calls to avoid secondary rate limits"

patterns-established:
  - "Secondary rate limit pattern: check 403 + Retry-After header, fallback to 60s wait on rate limit text"
  - "Language deduplication via _seen_languages set on connector instance"
  - "Workflow + runs fetch pattern: definitions first, then last 5 runs per workflow with enriched __dunder fields"

requirements-completed: [INTG-03]

# Metrics
duration: 5min
completed: 2026-03-30
---

# Phase 04 Plan 03: GitHub Connector Summary

**GitHubConnector with PAT auth, multi-resource syncing (repos, teams, languages, workflows+runs, orgs), secondary rate limit handling, and 34 passing tests**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-30T14:31:42Z
- **Completed:** 2026-03-30T14:36:12Z
- **Tasks:** 2
- **Files modified:** 10

## Accomplishments
- GitHubConnector extending BaseConnector with Bearer PAT auth and X-GitHub-Api-Version header
- Multi-resource fetching with __source_kind tagging for 6 resource types (repository, team, language, pipeline, organization, repository_ext)
- Secondary rate limit handling (403 + Retry-After), client-side incremental filtering, language dedup across repos
- 34 tests covering auth, fetching, error handling, rate limits, and JQ mapping validation

## Task Commits

Each task was committed atomically:

1. **Task 1: GitHub connector implementation** - `6140e91` (feat)
2. **Task 2: GitHub connector tests with mocked HTTP and JQ mapping validation** - `38e606d` (test)

## Files Created/Modified
- `backend/src/context_lake/integrations/connector/github.py` - GitHubConnector class with PAT auth, multi-resource fetching, rate limit handling
- `backend/src/context_lake/integrations/service.py` - Register GitHubConnector in CONNECTOR_REGISTRY
- `backend/tests/test_integrations/test_github_connector.py` - 21 tests for connector auth, fetching, errors, rate limits
- `backend/tests/test_integrations/test_github_mappings.py` - 13 tests for JQ mapping validation
- `backend/tests/test_integrations/fixtures/github_repos.json` - 2 sample repos matching GitHub API shape
- `backend/tests/test_integrations/fixtures/github_workflows.json` - Workflow definitions fixture
- `backend/tests/test_integrations/fixtures/github_workflow_runs.json` - Workflow runs fixture
- `backend/tests/test_integrations/fixtures/github_org.json` - Organization fixture
- `backend/tests/test_integrations/fixtures/github_teams.json` - Teams fixture
- `backend/tests/test_integrations/fixtures/github_languages.json` - Languages fixture

## Decisions Made
- Language records pass `__language_name` as a plain string key for JQ mapping (the language mapping expects a string input, not the full bytes dict)
- Client-side ISO string comparison for incremental sync avoids datetime parsing overhead while remaining correct for ISO 8601 format
- 150ms delay between per-repo API calls prevents secondary rate limits without significantly impacting sync time

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Known Stubs
None - all data flows are wired to real connector logic.

## Next Phase Readiness
- GitHub connector ready for use via integration API
- Connector registered and discoverable in CONNECTOR_REGISTRY
- Ready for Kubernetes connector (Plan 04 future work) or sync orchestration testing

## Self-Check: PASSED

All 9 created files verified on disk. Both task commits (6140e91, 38e606d) verified in git log.

---
*Phase: 04-git-connectors*
*Completed: 2026-03-30*
