# Phase 4: Git Connectors - Context

**Gathered:** 2026-03-30
**Status:** Ready for planning

<domain>
## Phase Boundary

GitLab and GitHub connectors that extend BaseConnector to sync real repository, team, language, CI pipeline, and organization/group data into the catalog as live entities. Includes: connector implementations, shared + platform-specific blueprints, JQ mapping configs, PAT authentication, and connector-level tests. Does NOT include: Kubernetes connector (Phase 5), webhook/real-time sync (v2), or OAuth/GitHub App auth flows.

</domain>

<decisions>
## Implementation Decisions

### Entity Blueprints
- **D-01:** Full entity hierarchy — Repository, Team, CI Pipeline, Language (as entity), and Organization/Group. Maximum graph coverage for dependency and ownership analysis.
- **D-02:** Repository entities include core metadata + stats + CI: name, url, default_branch, visibility, primary language, created_at, last_activity, description, topics/tags, star count, fork count, open issues count, contributor count, size, last pipeline/workflow status, coverage %, build frequency.
- **D-03:** CI Pipeline entities track definition + recent runs: name, status (last run), trigger type, branch filter, plus last N runs as nested properties (status, duration, timestamp).
- **D-04:** Language entities are standalone (not just a property on repos) to enable graph queries like "all repos using Python."

### API Data Scope
- **D-05:** Configurable scope — integration config specifies: org, group, user, or list of specific repos. Most flexible for different org structures.
- **D-06:** Fetch all pages during sync — paginate through all results completely. Full sync may take minutes for large orgs but runs in background via Celery. No configurable page limits.

### Connector Parity
- **D-07:** Shared blueprints + platform extensions. Both connectors map to common blueprints (git_repository, git_team, ci_pipeline, git_language, git_org) with shared fields. Platform-specific fields go in a related extension entity (e.g., github_repository_ext, gitlab_repository_ext). Enables cross-platform queries while preserving platform-specific data.
- **D-08:** Unified ci_pipeline blueprint — map both GitHub Actions workflows and GitLab pipelines to a shared ci_pipeline type. Common fields: name, status, trigger, branch. Platform-specific structure (stages vs jobs) goes in the extension entity.

### Auth Strategy
- **D-09:** PAT (Personal Access Token) only for both connectors. Token stored encrypted in integration config via Fernet (Phase 3 infrastructure). User generates token with required scopes, provides it during integration setup.
- **D-10:** Validate PAT on save — when creating/updating an integration config, make a lightweight API call (e.g., GET /user for GitHub, GET /api/v4/user for GitLab) to verify the token works before persisting. Fast feedback for users.

### Carried from Prior Phases
- BaseConnector ABC with authenticate/fetch_all/fetch_changes/get_kind (Phase 3)
- RateLimitedClient with 429 retry + exponential backoff (Phase 3)
- MappingEngine with JQ compile caching and blueprint validation (Phase 3)
- IntegrationService with CONNECTOR_REGISTRY and sync orchestration (Phase 3)
- CredentialEncryptor with Fernet for token storage (Phase 3)
- Timestamp-based incremental sync via updated_since (Phase 3, D-10)
- Partial failure tolerance with per-entity error collection (Phase 3, D-11)
- Domain module pattern: models/schemas/repository/service/router (Phase 1)

### Claude's Discretion
- Blueprint property type choices for each field (string vs url vs datetime etc.)
- JQ mapping expression design for each API response -> entity transformation
- Required PAT scopes per connector (read_api for GitLab, repo + read:org for GitHub, etc.)
- How to structure extension blueprint relations (one-to-one with main entity)
- Pagination strategy per API (GitLab uses keyset, GitHub uses cursor/Link headers)
- How many recent CI runs to store (e.g., last 5 or last 10)
- Team membership relation modeling

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Architecture Specification
- `idp-architecture.docx` — Sections 3.1 (Connector Architecture), 3.2 (JQ Mapping Engine) for connector interface and mapping patterns

### Integration Framework (Phase 3 output)
- `backend/src/context_lake/integrations/connector/base.py` — BaseConnector ABC that GitLab/GitHub connectors extend
- `backend/src/context_lake/integrations/connector/http_client.py` — RateLimitedClient for API calls
- `backend/src/context_lake/integrations/connector/mock.py` — Reference implementation showing connector pattern
- `backend/src/context_lake/integrations/mapping_engine.py` — MappingEngine for JQ transforms
- `backend/src/context_lake/integrations/service.py` — IntegrationService with CONNECTOR_REGISTRY
- `backend/src/context_lake/integrations/encryption.py` — CredentialEncryptor for PAT storage
- `backend/src/context_lake/integrations/models.py` — IntegrationConfig, MappingConfig, SyncRun models
- `backend/src/context_lake/integrations/schemas.py` — Pydantic schemas for integration CRUD

### Entity Layer (Phase 2 output)
- `backend/src/context_lake/entities/service.py` — EntityService with upsert for connector entity creation
- `backend/src/context_lake/blueprints/validator.py` — Blueprint schema validation for mapping output

### Research
- `.planning/research/STACK.md` — httpx 0.28.x for async HTTP, jq 1.11.x for mappings
- `.planning/research/PITFALLS.md` — Rate limiting considerations

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `BaseConnector`: ABC with authenticate/fetch_all/fetch_changes/get_kind + error recording
- `RateLimitedClient`: Async HTTP with 429 retry, base_url, headers, configurable timeout
- `MockConnector`: Reference implementation showing the full connector pattern
- `MappingEngine`: JQ compile, transform, validate against blueprint schema
- `IntegrationService.CONNECTOR_REGISTRY`: Dict mapping kind -> connector class, used for dynamic dispatch
- `CredentialEncryptor`: Fernet encrypt/decrypt for credentials field on IntegrationConfig

### Established Patterns
- Connector registration: `IntegrationService.CONNECTOR_REGISTRY["mock"] = MockConnector`
- Sync flow: authenticate() -> fetch_all()/fetch_changes() -> MappingEngine.transform() -> EntityService.upsert()
- Per-record error collection via BaseConnector.record_error()
- Integration config stores connector_type, credentials (encrypted), target_blueprint_id, schedule

### Integration Points
- New connector files: `backend/src/context_lake/integrations/connector/gitlab.py`, `github.py`
- Register in CONNECTOR_REGISTRY (service.py or __init__.py)
- Blueprint seed data or migration for git_repository, git_team, etc. blueprint definitions
- JQ mapping configs for each connector type
- Tests alongside existing test_integrations/ directory

</code_context>

<specifics>
## Specific Ideas

- Follow the MockConnector as a template — same lifecycle hooks, same error recording pattern
- Shared blueprints enable the knowledge graph (Phase 6) to traverse across platforms seamlessly
- Extension entities allow platform-specific queries without polluting the shared schema
- Language as a standalone entity type enables "what languages does our org use" graph queries

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-git-connectors*
*Context gathered: 2026-03-30*
