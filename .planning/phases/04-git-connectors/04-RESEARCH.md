# Phase 4: Git Connectors - Research

**Researched:** 2026-03-30
**Domain:** GitLab and GitHub REST API integration connectors
**Confidence:** MEDIUM-HIGH

## Summary

Phase 4 implements GitLab and GitHub connectors extending the BaseConnector ABC from Phase 3. Both connectors sync repositories, teams, languages, CI pipelines, and organizations/groups into the catalog as live entities. The core challenge is that the current `execute_sync` flow in IntegrationService targets a single `target_blueprint_id`, but each Git connector must produce entities across 5 blueprint types (git_repository, git_team, git_language, ci_pipeline, git_org) plus platform-specific extension entities. This requires either refactoring execute_sync to support multi-blueprint connectors, or having each connector internally manage multi-entity-type creation.

The API surfaces are well-documented: GitHub uses Link header pagination (some endpoints migrating to cursor-based), 5,000 req/hr rate limit for PATs. GitLab uses keyset pagination with `order_by`+`sort` parameters, configurable rate limits (typically 2,000 req/hr on gitlab.com for authenticated users). Both platforms expose the required data through REST endpoints -- no GraphQL is needed for the data we need.

**Primary recommendation:** Implement connectors as multi-resource fetchers that override `fetch_all()` to return categorized records (by source_kind), then use multiple MappingConfig entries (one per source_kind/target_blueprint pair) to route records to the correct blueprint. Extend `execute_sync` minimally to handle multiple mappings, each with its own target blueprint.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Full entity hierarchy -- Repository, Team, CI Pipeline, Language (as entity), and Organization/Group
- **D-02:** Repository entities include core metadata + stats + CI fields (name, url, default_branch, visibility, primary language, created_at, last_activity, description, topics/tags, star count, fork count, open issues count, contributor count, size, last pipeline/workflow status, coverage %, build frequency)
- **D-03:** CI Pipeline entities track definition + recent runs: name, status, trigger type, branch filter, plus last N runs as nested properties
- **D-04:** Language entities are standalone to enable graph queries like "all repos using Python"
- **D-05:** Configurable scope -- integration config specifies org, group, user, or list of specific repos
- **D-06:** Fetch all pages during sync -- paginate through all results completely
- **D-07:** Shared blueprints + platform extensions. Common blueprints (git_repository, git_team, ci_pipeline, git_language, git_org) with platform-specific extension entities (github_repository_ext, gitlab_repository_ext)
- **D-08:** Unified ci_pipeline blueprint -- GitHub Actions workflows and GitLab pipelines map to shared ci_pipeline type
- **D-09:** PAT (Personal Access Token) only for both connectors. Token stored encrypted via Fernet.
- **D-10:** Validate PAT on save via lightweight API call (GET /user for GitHub, GET /api/v4/user for GitLab)

### Claude's Discretion
- Blueprint property type choices for each field
- JQ mapping expression design
- Required PAT scopes per connector
- How to structure extension blueprint relations (one-to-one with main entity)
- Pagination strategy per API
- How many recent CI runs to store (e.g., last 5 or last 10)
- Team membership relation modeling

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INTG-02 | GitLab connector syncs repositories, teams, languages, and CI status as catalog entities | GitLab REST API v4 endpoints documented; keyset pagination pattern researched; PAT scope `read_api` covers all needed endpoints |
| INTG-03 | GitHub connector syncs repositories, teams, languages, and CI workflow status as catalog entities | GitHub REST API endpoints documented; Link header pagination pattern researched; PAT scopes `repo` + `read:org` cover all needed endpoints |
</phase_requirements>

## Standard Stack

### Core (already installed from Phase 3)
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| httpx | 0.28.x | Async HTTP client | Used via RateLimitedClient for all API calls. Already integrated. |
| jq | 1.11.x | JQ expression engine | Used via MappingEngine for data transformation. Already integrated. |

### Supporting (no new dependencies needed)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| RateLimitedClient | Phase 3 | HTTP with 429 retry | All GitHub/GitLab API calls go through this |
| MappingEngine | Phase 3 | JQ transforms | Transform raw API responses to entity shapes |
| CredentialEncryptor | Phase 3 | PAT encryption | Store/retrieve PAT tokens |
| EntityService.upsert | Phase 2 | Entity creation | Create/update entities during sync |

**No new pip packages are required.** All needed libraries are already installed from prior phases.

## Architecture Patterns

### Recommended Project Structure
```
backend/src/context_lake/integrations/
  connector/
    base.py              # (existing) BaseConnector ABC
    http_client.py       # (existing) RateLimitedClient
    mock.py              # (existing) MockConnector
    github.py            # NEW: GitHubConnector
    gitlab.py            # NEW: GitLabConnector
    pagination.py        # NEW: Shared pagination helpers (Link header parser, keyset cursor follower)
  blueprints/            # NEW: Blueprint seed definitions
    git_repository.py    # Blueprint definition dict for git_repository
    git_team.py          # Blueprint definition dict for git_team
    ci_pipeline.py       # Blueprint definition dict for ci_pipeline
    git_language.py      # Blueprint definition dict for git_language
    git_org.py           # Blueprint definition dict for git_org
    github_ext.py        # Platform extension blueprint definitions
    gitlab_ext.py        # Platform extension blueprint definitions
    __init__.py          # ALL_BLUEPRINTS list + seed_blueprints() function
  mappings/              # NEW: Default JQ mapping definitions
    github_mappings.py   # Default JQ expressions for GitHub API -> entity
    gitlab_mappings.py   # Default JQ expressions for GitLab API -> entity
    __init__.py          # seed_mappings() function
  service.py             # (modify) Multi-blueprint sync support
  ...
```

### Pattern 1: Multi-Resource Connector
**What:** Each connector fetches multiple resource types (repos, teams, languages, pipelines, orgs) and returns them categorized by `source_kind`.
**When to use:** Always -- Git connectors produce 5+ entity types per sync.
**Example:**
```python
class GitHubConnector(BaseConnector):
    """GitHub connector producing multi-kind records."""

    async def fetch_all(self) -> list[dict[str, Any]]:
        """Fetch all resources, each tagged with __source_kind."""
        records = []
        records.extend(await self._fetch_repos())
        records.extend(await self._fetch_teams())
        records.extend(await self._fetch_org())
        # Languages and CI pipelines are fetched per-repo
        return records

    async def _fetch_repos(self) -> list[dict]:
        repos = await self._paginate_all("/orgs/{org}/repos")
        for repo in repos:
            repo["__source_kind"] = "repository"
            # Fetch languages for this repo
            langs = await self.http.get(f"/repos/{repo['full_name']}/languages")
            repo["__languages"] = langs.json()
            # Fetch workflow runs
            workflows = await self.http.get(
                f"/repos/{repo['full_name']}/actions/workflows"
            )
            repo["__workflows"] = workflows.json()
        return repos
```

### Pattern 2: Multi-Blueprint Mapping Dispatch
**What:** `execute_sync` uses `source_kind` on each record to select the correct MappingConfig, which in turn determines the target blueprint.
**When to use:** When a single connector produces records for multiple blueprints.
**Key change:** MappingConfig already has `source_kind` field. The current `execute_sync` only uses the first mapping. Extend it to dispatch by `source_kind`:
```python
# In execute_sync, build a mapping lookup:
mapping_by_kind = {m.source_kind: m for m in mappings}

for raw in raw_records:
    kind = raw.get("__source_kind", "default")
    mapping = mapping_by_kind.get(kind)
    if not mapping:
        connector.record_error(raw, f"No mapping for source_kind={kind}")
        continue
    # Use mapping.jq_expression and resolve target blueprint from mapping
```

### Pattern 3: Pagination Helpers
**What:** Reusable async generators for platform-specific pagination.
**When to use:** Every API call that returns lists.
```python
# GitHub: Link header pagination
async def paginate_github(client: RateLimitedClient, path: str, per_page: int = 100) -> list[dict]:
    """Follow GitHub Link header rel='next' pagination."""
    results = []
    params = {"per_page": per_page}
    while path:
        response = await client.get(path, params=params)
        results.extend(response.json())
        path = _parse_next_link(response.headers.get("Link", ""))
        params = {}  # params are in the URL after first request
    return results

# GitLab: keyset pagination
async def paginate_gitlab(client: RateLimitedClient, path: str, per_page: int = 100) -> list[dict]:
    """Follow GitLab keyset pagination via Link header."""
    results = []
    params = {"per_page": per_page, "pagination": "keyset", "order_by": "id", "sort": "asc"}
    while path:
        response = await client.get(path, params=params)
        results.extend(response.json())
        path = _parse_next_link(response.headers.get("Link", ""))
        params = {}
    return results
```

### Pattern 4: Blueprint Seeding
**What:** Programmatic creation of all required blueprints on startup or via management command.
**When to use:** Blueprints must exist before sync runs create entities against them.
```python
GIT_REPOSITORY_BLUEPRINT = BlueprintCreate(
    identifier="git-repository",
    title="Git Repository",
    schema_=SchemaDefinition(
        properties={
            "url": PropertyDefinition(type="string", format="url", title="Repository URL"),
            "default_branch": PropertyDefinition(type="string", title="Default Branch"),
            "visibility": PropertyDefinition(type="string", title="Visibility", enum=["public", "internal", "private"]),
            "primary_language": PropertyDefinition(type="string", title="Primary Language"),
            # ... more properties per D-02
        },
        required=["url"],
    ),
    relations={
        "owner_team": RelationDefinition(target="git-team", title="Owner Team", on_delete="SET_NULL"),
        "languages": RelationDefinition(target="git-language", many=True, title="Languages", on_delete="DETACH"),
        "pipelines": RelationDefinition(target="ci-pipeline", many=True, title="CI Pipelines", on_delete="CASCADE"),
        "organization": RelationDefinition(target="git-org", title="Organization", on_delete="SET_NULL"),
    },
)
```

### Pattern 5: Extension Entity One-to-One
**What:** Platform-specific extension entities linked via a required one-to-one relation to the shared entity.
**When to use:** Per D-07, to store GitHub-specific (github_repository_ext) or GitLab-specific (gitlab_repository_ext) fields.
```python
GITHUB_REPOSITORY_EXT_BLUEPRINT = BlueprintCreate(
    identifier="github-repository-ext",
    title="GitHub Repository Extension",
    schema_=SchemaDefinition(
        properties={
            "has_wiki": PropertyDefinition(type="boolean", title="Has Wiki"),
            "has_projects": PropertyDefinition(type="boolean", title="Has Projects"),
            "archived": PropertyDefinition(type="boolean", title="Archived"),
            "security_advisories_url": PropertyDefinition(type="string", format="url", title="Security Advisories"),
        },
    ),
    relations={
        "repository": RelationDefinition(
            target="git-repository", title="Repository",
            required=True, on_delete="CASCADE",
        ),
    },
)
```

### Anti-Patterns to Avoid
- **One integration per entity type:** Do NOT create 5 separate IntegrationConfig entries for one GitHub org. One integration = one PAT = one connector instance that fetches all resource types.
- **Hardcoded API URLs:** Always use `base_url` from RateLimitedClient. GitLab instances have custom domains; GitHub has github.com vs GHE.
- **Synchronous pagination:** Never collect all pages in memory before processing. However, per D-06, we do paginate completely -- just use streaming/chunked processing within fetch methods.
- **Ignoring 403 responses:** A 403 can mean insufficient scopes, not just rate limiting. Distinguish from 429.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| HTTP pagination | Custom loop per endpoint | Shared pagination helpers (paginate_github, paginate_gitlab) | Each platform has different pagination; centralize the logic |
| Rate limit handling | Per-connector retry logic | RateLimitedClient (Phase 3) | Already handles 429 + exponential backoff + jitter |
| Credential storage | Custom encryption | CredentialEncryptor (Phase 3) | Fernet already implemented and tested |
| Data transformation | Python dict manipulation | MappingEngine + JQ expressions | JQ is configurable, cacheable, and handles nested transforms |
| Blueprint validation | Manual property checking | MappingEngine.validate_output() | Builds Pydantic model from blueprint schema dynamically |
| Link header parsing | Regex on raw header | Dedicated parser function | Link headers have edge cases (quoted URLs, multiple rels) |

**Key insight:** The Phase 3 infrastructure (BaseConnector, RateLimitedClient, MappingEngine, CredentialEncryptor) handles 80% of the complexity. Git connectors are primarily about API-specific data fetching and JQ mapping design.

## Common Pitfalls

### Pitfall 1: Single-Blueprint execute_sync
**What goes wrong:** Current `execute_sync` assumes one `target_blueprint_id` per integration. Git connectors need to write to 5+ blueprints.
**Why it happens:** MockConnector only produces one entity type, so the initial design was single-blueprint.
**How to avoid:** Extend execute_sync to use `source_kind` from MappingConfig to dispatch records to different blueprints. Each MappingConfig can have its own target blueprint (add this as a column to MappingConfig or resolve from the mapping's source_kind).
**Warning signs:** All entities landing in one blueprint, or needing to create multiple IntegrationConfig entries per Git org.

### Pitfall 2: GitHub Secondary Rate Limits
**What goes wrong:** GitHub has undocumented secondary rate limits (anti-abuse) that trigger on concurrent requests or rapid sequential requests to the same endpoint, returning 403 with `Retry-After` header.
**Why it happens:** Even within the 5,000/hr primary limit, making too many requests too quickly triggers abuse detection.
**How to avoid:** Add a small delay (100-200ms) between requests when fetching per-repo data (languages, workflows). The RateLimitedClient handles 429 but NOT 403. Add 403 handling with Retry-After.
**Warning signs:** Sporadic 403 errors that resolve after waiting.

### Pitfall 3: GitLab Keyset Pagination Requires order_by + sort
**What goes wrong:** GitLab keyset pagination silently falls back to offset pagination if `order_by` and `sort` are not provided, causing poor performance on large datasets.
**Why it happens:** Keyset pagination is opt-in per request, not the default.
**How to avoid:** Always include `pagination=keyset&order_by=id&sort=asc` in paginated requests. Not all GitLab endpoints support keyset -- verify per endpoint.
**Warning signs:** Missing `x-next-cursor` header in response, or getting `x-total-pages` instead.

### Pitfall 4: Contributor Count Requires Separate API Call
**What goes wrong:** GitHub's list-repos endpoint does not include contributor count. It requires a separate `GET /repos/{owner}/{repo}/contributors` call per repo (paginated).
**Why it happens:** Contributor data is expensive to compute; GitHub doesn't include it in list responses.
**How to avoid:** Either fetch contributors per repo (adds N API calls per sync) or defer contributor count to a follow-up enrichment pass. Consider using the `anon` parameter to include anonymous contributors.
**Warning signs:** `contributor_count` always null after sync.

### Pitfall 5: GitLab Languages Endpoint Returns Percentages, Not Counts
**What goes wrong:** GitLab's `GET /projects/:id/languages` returns `{"Python": 75.5, "Shell": 24.5}` -- percentages, not bytes. GitHub returns byte counts: `{"Python": 12345, "Shell": 6789}`.
**Why it happens:** Different platform APIs model language data differently.
**How to avoid:** Normalize in JQ mapping. For Language entities, store the language name as identifier and the repo-specific percentage/bytes as a property on the relation, or just create the language entity without the percentage.
**Warning signs:** Language data looks inconsistent across platforms.

### Pitfall 6: GitHub Actions Workflows vs Runs Distinction
**What goes wrong:** Confusing workflow definitions (`.github/workflows/*.yml`) with workflow runs. The `GET /repos/{owner}/{repo}/actions/workflows` endpoint lists workflow definitions. `GET /repos/{owner}/{repo}/actions/runs` lists actual execution runs.
**Why it happens:** The naming is confusing; per D-03, we need both definition and recent runs.
**How to avoid:** Fetch workflow definitions first, then fetch recent runs filtered by workflow_id. Map workflow definitions to ci_pipeline entities, store last N runs as nested properties.
**Warning signs:** CI pipeline entities missing run history, or having one entity per run instead of per workflow.

### Pitfall 7: Incremental Sync Date Filtering
**What goes wrong:** GitHub uses `since` parameter (ISO 8601) only on some endpoints (not on list-repos). GitLab uses `updated_after` on projects.
**Why it happens:** Not all endpoints support time-based filtering uniformly.
**How to avoid:** For `fetch_changes`, use the `updated_after`/`since` parameter where supported. For endpoints without time filters (like GitHub org repos), fetch all and compare `updated_at`/`pushed_at` client-side against the `since` timestamp.
**Warning signs:** Incremental sync fetching everything, identical to full sync.

## Code Examples

### GitHub Connector Authentication
```python
# Source: GitHub REST API docs - https://docs.github.com/en/rest/authentication
async def authenticate(self) -> None:
    """Validate PAT by calling GET /user (D-10)."""
    credentials = self._decrypt_credentials()
    token = credentials.get("token", "")
    base_url = credentials.get("base_url", "https://api.github.com")

    self.http = RateLimitedClient(
        base_url=base_url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    # Validate token (D-10)
    response = await self.http.get("/user")
    # If 401/403, raise_for_status already called by RateLimitedClient
    self._authenticated_user = response.json()
```

### GitLab Connector Authentication
```python
# Source: GitLab REST API docs - https://docs.gitlab.com/api/rest/
async def authenticate(self) -> None:
    """Validate PAT by calling GET /api/v4/user (D-10)."""
    credentials = self._decrypt_credentials()
    token = credentials.get("token", "")
    base_url = credentials.get("base_url", "https://gitlab.com")

    self.http = RateLimitedClient(
        base_url=f"{base_url}/api/v4",
        headers={"PRIVATE-TOKEN": token},
    )
    response = await self.http.get("/user")
    self._authenticated_user = response.json()
```

### GitHub Link Header Parsing
```python
import re

_LINK_RE = re.compile(r'<([^>]+)>;\s*rel="([^"]+)"')

def parse_link_header(header: str) -> dict[str, str]:
    """Parse GitHub Link header into {rel: url} dict."""
    return {rel: url for url, rel in _LINK_RE.findall(header)}
```

### JQ Mapping Example: GitHub Repository -> git-repository
```python
# Transform GitHub API repo object to git-repository entity
GITHUB_REPO_JQ = """{
    identifier: ("github-" + (.full_name | gsub("/"; "-"))),
    title: .full_name,
    owner: [(.owner.login // "system")],
    __source_kind: "repository",
    properties: {
        url: .html_url,
        default_branch: .default_branch,
        visibility: .visibility,
        primary_language: .language,
        created_at: .created_at,
        last_activity: (.pushed_at // .updated_at),
        description: (.description // ""),
        topics: (.topics // []),
        star_count: .stargazers_count,
        fork_count: .forks_count,
        open_issues_count: .open_issues_count,
        size_kb: .size
    }
}"""
```

### JQ Mapping Example: GitLab Project -> git-repository
```python
GITLAB_REPO_JQ = """{
    identifier: ("gitlab-" + (.path_with_namespace | gsub("/"; "-"))),
    title: .path_with_namespace,
    owner: [(.namespace.name // "system")],
    __source_kind: "repository",
    properties: {
        url: .web_url,
        default_branch: .default_branch,
        visibility: .visibility,
        primary_language: null,
        created_at: .created_at,
        last_activity: .last_activity_at,
        description: (.description // ""),
        topics: (.topics // []),
        star_count: .star_count,
        fork_count: .forks_count,
        open_issues_count: (.open_issues_count // 0),
        size_kb: null
    }
}"""
```

## GitHub API Endpoints Reference

| Resource | Endpoint | Pagination | Notes |
|----------|----------|------------|-------|
| Org repos | `GET /orgs/{org}/repos` | Link header, `per_page=100` | No `since` filter; use `sort=pushed` for recent-first |
| User repos | `GET /user/repos` | Link header | For personal scope (D-05) |
| Repo languages | `GET /repos/{owner}/{repo}/languages` | None (single object) | Returns `{lang: bytes}` |
| Org teams | `GET /orgs/{org}/teams` | Link header | Requires `read:org` scope |
| Team repos | `GET /orgs/{org}/teams/{team}/repos` | Link header | Maps team-to-repo relations |
| Org info | `GET /orgs/{org}` | None (single) | Org metadata |
| Workflows | `GET /repos/{owner}/{repo}/actions/workflows` | Link header | Workflow definitions |
| Workflow runs | `GET /repos/{owner}/{repo}/actions/runs` | Link header | Use `per_page=5` for last N runs |
| Validate PAT | `GET /user` | None | D-10 validation |

## GitLab API Endpoints Reference

| Resource | Endpoint | Pagination | Notes |
|----------|----------|------------|-------|
| Group projects | `GET /groups/{id}/projects` | Keyset (id, asc) | `include_subgroups=true` for nested groups |
| User projects | `GET /users/{id}/projects` | Keyset | For personal scope |
| Project languages | `GET /projects/{id}/languages` | None (single object) | Returns `{lang: percent}` |
| Group members | `GET /groups/{id}/members` | Keyset | Team/member data |
| Group info | `GET /groups/{id}` | None (single) | Group metadata |
| Pipelines | `GET /projects/{id}/pipelines` | Keyset | `per_page=5` for recent runs |
| Pipeline details | `GET /projects/{id}/pipelines/{pipeline_id}` | None | Individual run details |
| Validate PAT | `GET /user` | None | D-10 validation |

## PAT Scope Requirements

### GitHub (Classic PAT)
| Scope | Required For | Notes |
|-------|-------------|-------|
| `repo` | Repository data, CI workflows, languages | Includes private repos |
| `read:org` | Teams, org info | Read-only org access |

Minimum scopes: `repo` + `read:org`

### GitLab
| Scope | Required For | Notes |
|-------|-------------|-------|
| `read_api` | All REST API read operations | Covers projects, groups, members, pipelines, languages |

Minimum scope: `read_api`

## Blueprint Property Design

### git-repository Properties
| Property | Type | Format | Required | Source (GH/GL) |
|----------|------|--------|----------|----------------|
| url | string | url | yes | html_url / web_url |
| default_branch | string | - | no | default_branch |
| visibility | string (enum) | - | yes | visibility (public/private/internal) |
| primary_language | string | - | no | language / first key from languages endpoint |
| created_at | string | datetime | no | created_at |
| last_activity | string | datetime | no | pushed_at / last_activity_at |
| description | string | - | no | description |
| topics | array | - | no | topics |
| star_count | number | - | no | stargazers_count / star_count |
| fork_count | number | - | no | forks_count / forks_count |
| open_issues_count | number | - | no | open_issues_count |
| size_kb | number | - | no | size (GH only, KB) |
| last_pipeline_status | string | - | no | from latest pipeline/workflow run |
| platform | string (enum) | - | yes | "github" / "gitlab" (set by connector) |

### ci-pipeline Properties
| Property | Type | Format | Required | Source |
|----------|------|--------|----------|--------|
| name | string | - | yes | workflow name / pipeline ref |
| status | string (enum) | - | no | last run status (success/failure/pending/running) |
| trigger_type | string | - | no | event / source |
| branch_filter | string | - | no | from workflow YAML / ref |
| recent_runs | array | - | no | last 5 runs [{status, duration_seconds, timestamp}] |
| platform | string (enum) | - | yes | "github" / "gitlab" |

### git-team Properties
| Property | Type | Format | Required |
|----------|------|--------|----------|
| name | string | - | yes |
| description | string | - | no |
| member_count | number | - | no |
| platform | string (enum) | - | yes |

### git-language Properties
| Property | Type | Format | Required |
|----------|------|--------|----------|
| name | string | - | yes |
| color | string | - | no |

### git-org Properties
| Property | Type | Format | Required |
|----------|------|--------|----------|
| name | string | - | yes |
| url | string | url | yes |
| description | string | - | no |
| platform | string (enum) | - | yes |

## Architecture: Multi-Blueprint Sync Extension

The current `execute_sync` in `IntegrationService` has a single `target_blueprint_id` on `IntegrationConfig`. To support multi-entity-type connectors:

**Option (recommended):** Add a `target_blueprint_id` field to `MappingConfig`. Each MappingConfig already has `source_kind` (e.g., "repository", "team", "pipeline"). Add a `target_blueprint_id` column so each mapping knows which blueprint its output targets. Then `execute_sync` dispatches by `source_kind` and uses the mapping's target blueprint for validation and upsert.

**Required changes to execute_sync:**
1. Build `mapping_by_kind: dict[str, MappingConfig]` from all mappings
2. For each raw record, read `__source_kind` to select the mapping
3. Resolve target blueprint from the mapping (not from IntegrationConfig)
4. Validate and upsert against the mapping's target blueprint

**Required schema migration:**
- Add `target_blueprint_id` column (nullable FK to blueprints.identifier) to `mapping_configs` table
- IntegrationConfig's `target_blueprint_id` becomes a fallback/default

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| GitHub page-number pagination | Link header with cursor URLs | 2022+ | Follow `rel="next"` URLs, don't construct page numbers |
| GitLab offset pagination | Keyset pagination preferred | 2023+ | Must pass `pagination=keyset&order_by=id&sort=asc` |
| GitHub API no version header | `X-GitHub-Api-Version` header recommended | 2022-11-28 | Ensures consistent behavior across API updates |
| GitLab v3 API | v4 API exclusively | 2018 | v3 fully removed |

## Open Questions

1. **How to handle relation creation between entities during sync?**
   - What we know: EntityService.upsert creates entities but the current flow doesn't create relations between them (e.g., repo-to-team, repo-to-language).
   - What's unclear: Should relations be created in a second pass after all entities exist, or inline during entity creation?
   - Recommendation: Two-pass approach -- first pass creates all entities, second pass creates relations using EntityRelation junction table. This avoids ordering dependencies.

2. **MappingConfig schema migration for target_blueprint_id**
   - What we know: Adding a column to mapping_configs is straightforward with Alembic.
   - What's unclear: Whether to make IntegrationConfig.target_blueprint_id nullable (it's currently used for single-blueprint connectors like MockConnector).
   - Recommendation: Keep IntegrationConfig.target_blueprint_id as a default/fallback. MappingConfig.target_blueprint_id takes precedence when present. Backward compatible.

3. **Contributor count for GitHub**
   - What we know: Requires N additional API calls (one per repo). For an org with 100 repos, that's 100 extra calls.
   - What's unclear: Whether the rate limit budget (5,000/hr) accommodates this for large orgs.
   - Recommendation: Make contributor_count optional, fetched in an enrichment pass, or computed as `len(contributors_page_1)` with a single page fetch.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x + pytest-asyncio 0.24.x |
| Config file | backend/pyproject.toml (existing) |
| Quick run command | `cd backend && python -m pytest tests/test_integrations/ -x -q` |
| Full suite command | `cd backend && python -m pytest tests/ -x -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INTG-02a | GitLab connector authenticates with PAT | unit | `pytest tests/test_integrations/test_gitlab_connector.py::TestAuthenticate -x` | Wave 0 |
| INTG-02b | GitLab connector fetches repos via paginated API | unit (mocked httpx) | `pytest tests/test_integrations/test_gitlab_connector.py::TestFetchRepos -x` | Wave 0 |
| INTG-02c | GitLab connector handles auth failure gracefully | unit | `pytest tests/test_integrations/test_gitlab_connector.py::TestAuthFailure -x` | Wave 0 |
| INTG-02d | GitLab JQ mappings produce valid entity shapes | unit | `pytest tests/test_integrations/test_gitlab_mappings.py -x` | Wave 0 |
| INTG-03a | GitHub connector authenticates with PAT | unit | `pytest tests/test_integrations/test_github_connector.py::TestAuthenticate -x` | Wave 0 |
| INTG-03b | GitHub connector fetches repos via paginated API | unit (mocked httpx) | `pytest tests/test_integrations/test_github_connector.py::TestFetchRepos -x` | Wave 0 |
| INTG-03c | GitHub connector handles auth failure gracefully | unit | `pytest tests/test_integrations/test_github_connector.py::TestAuthFailure -x` | Wave 0 |
| INTG-03d | GitHub JQ mappings produce valid entity shapes | unit | `pytest tests/test_integrations/test_github_mappings.py -x` | Wave 0 |
| INTG-02/03e | Multi-blueprint sync dispatches by source_kind | unit | `pytest tests/test_integrations/test_sync.py::TestMultiBlueprintSync -x` | Wave 0 |
| INTG-02/03f | Blueprint seed creates all 5+ blueprints | unit | `pytest tests/test_integrations/test_blueprint_seed.py -x` | Wave 0 |
| INTG-02/03g | PAT validation on save rejects invalid tokens | unit | `pytest tests/test_integrations/test_pat_validation.py -x` | Wave 0 |
| INTG-02/03h | Rate limit/network errors captured without crash | unit | `pytest tests/test_integrations/test_error_handling.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `cd backend && python -m pytest tests/test_integrations/ -x -q`
- **Per wave merge:** `cd backend && python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_integrations/test_github_connector.py` -- covers INTG-03a/b/c
- [ ] `tests/test_integrations/test_gitlab_connector.py` -- covers INTG-02a/b/c
- [ ] `tests/test_integrations/test_github_mappings.py` -- covers INTG-03d
- [ ] `tests/test_integrations/test_gitlab_mappings.py` -- covers INTG-02d
- [ ] `tests/test_integrations/test_blueprint_seed.py` -- covers INTG-02/03f
- [ ] `tests/test_integrations/test_pat_validation.py` -- covers INTG-02/03g
- [ ] `tests/test_integrations/test_error_handling.py` -- covers INTG-02/03h

### Testing Strategy for External APIs
All connector tests MUST mock external HTTP calls. Use `httpx.MockTransport` or `unittest.mock.AsyncMock` to simulate GitHub/GitLab API responses. Store sample API responses as JSON fixtures in `tests/test_integrations/fixtures/`.

```python
# Example: mocking GitHub API for tests
import httpx

def github_mock_transport(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/user":
        return httpx.Response(200, json={"login": "testuser", "id": 1})
    if request.url.path == "/orgs/testorg/repos":
        return httpx.Response(200, json=SAMPLE_REPOS, headers={"Link": ""})
    return httpx.Response(404)

# Inject into RateLimitedClient via its httpx.AsyncClient
```

## Project Constraints (from CLAUDE.md)

- **Database:** PostgreSQL + JSONB for entity/blueprint storage (Alembic for migrations)
- **Connector pattern:** Plugin architecture with base class -- each connector handles auth, fetch, error handling, normalization, state tracking independently
- **httpx 0.28.x** for async HTTP client (used by RateLimitedClient)
- **jq 1.11.x** for mapping engine
- **Pydantic 2.12.x** for all schemas
- **SQLAlchemy 2.0.48** with async sessions
- **pytest 8.x + pytest-asyncio** for testing
- **ruff** for linting/formatting
- **Domain module pattern:** models/schemas/repository/service/router

## Sources

### Primary (HIGH confidence)
- Existing codebase: BaseConnector, RateLimitedClient, MappingEngine, IntegrationService (read directly)
- [GitHub REST API Pagination Docs](https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api)
- [GitHub REST API Rate Limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
- [GitLab REST API Docs](https://docs.gitlab.com/api/rest/)
- [GitLab Keyset Pagination](https://docs.gitlab.com/development/database/keyset_pagination/)
- [GitLab Projects API](https://docs.gitlab.com/api/projects/)
- [GitLab Pipelines API](https://docs.gitlab.com/api/pipelines/)
- [GitHub Repositories API](https://docs.github.com/en/rest/repos)

### Secondary (MEDIUM confidence)
- [GitHub PAT Scopes](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/scopes-for-oauth-apps) - `repo` + `read:org` for classic PATs
- [GitLab PAT Scopes](https://docs.gitlab.com/user/profile/personal_access_tokens/) - `read_api` scope
- [GitLab Rate Limits](https://docs.gitlab.com/security/rate_limits/) - configurable per instance

### Tertiary (LOW confidence)
- GitHub secondary rate limits (anti-abuse) -- behavior not fully documented, based on community reports
- GitLab default authenticated user rate limit (commonly cited as 2,000/hr for gitlab.com, but admin-configurable)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all libraries already installed and tested in Phase 3
- Architecture: MEDIUM-HIGH - multi-blueprint sync extension is a new pattern but the dispatch mechanism is straightforward
- API endpoints: HIGH - official documentation consulted for both platforms
- Pitfalls: MEDIUM - secondary rate limits and incremental sync edge cases need runtime validation
- JQ mappings: MEDIUM - expressions designed from API docs but need testing against real responses

**Research date:** 2026-03-30
**Valid until:** 2026-04-30 (stable APIs, unlikely to change)
