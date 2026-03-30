# Phase 4: Git Connectors - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-30
**Phase:** 04-git-connectors
**Areas discussed:** Entity blueprints, API data scope, Connector parity, Auth strategy

---

## Entity Blueprints

### Entity types

| Option | Description | Selected |
|--------|-------------|----------|
| Repos + Teams | Repository and Team entities only. Languages as property, CI as property. | |
| Repos + Teams + CI | Repository, Team, and separate CI Pipeline entities. | |
| Full hierarchy | Repository, Team, CI Pipeline, Language (as entity), Organization/Group. | ✓ |

**User's choice:** Full hierarchy
**Notes:** Maximum graph coverage for dependency and ownership analysis.

### Repository properties

| Option | Description | Selected |
|--------|-------------|----------|
| Core metadata | name, url, default_branch, visibility, language, created_at, last_activity, description, topics | |
| Core + stats | Above plus star count, fork count, open issues, contributors, size | |
| Core + stats + CI | Above plus last pipeline status, coverage %, build frequency | ✓ |

**User's choice:** Core + stats + CI
**Notes:** Richest repository representation.

### CI Pipeline depth

| Option | Description | Selected |
|--------|-------------|----------|
| Definition only | Pipeline entity with name, status, trigger, branch filter. No run history. | |
| Definition + recent runs | Pipeline entity plus last N runs as nested properties. | ✓ |
| You decide | Claude picks best approach. | |

**User's choice:** Definition + recent runs
**Notes:** Stores recent run history as nested properties on pipeline entities.

---

## API Data Scope

### Fetch scope

| Option | Description | Selected |
|--------|-------------|----------|
| Organization/Group | All repos under a configured org/group. One config per org. | |
| User-owned repos | Repos accessible to authenticated user. | |
| Configurable | Config specifies: org, group, user, or list of repos. | ✓ |

**User's choice:** Configurable
**Notes:** Most flexible for different organizational structures.

### Pagination strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Fetch all pages | Paginate through all results. May take minutes for large orgs. | ✓ |
| Configurable page limit | Max pages/items in integration config. | |
| You decide | Claude picks. | |

**User's choice:** Fetch all pages
**Notes:** Complete data, runs in background via Celery.

---

## Connector Parity

### Blueprint schema approach

| Option | Description | Selected |
|--------|-------------|----------|
| Shared blueprints | Both map to same blueprints. Source-specific in JSONB. | |
| Separate blueprints | gitlab_repository vs github_repository. Platform-specific first-class. | |
| Shared + platform extensions | Common blueprint with extension entity for platform-specific data. | ✓ |

**User's choice:** Shared + platform extensions
**Notes:** Enables cross-platform queries while preserving platform-specific data.

### CI parity

| Option | Description | Selected |
|--------|-------------|----------|
| Unified ci_pipeline | Both map to shared ci_pipeline. Platform-specific in extension. | ✓ |
| Separate CI entities | github_workflow and gitlab_pipeline as distinct types. | |
| You decide | Claude picks based on shared + extension pattern. | |

**User's choice:** Unified ci_pipeline
**Notes:** Consistent with shared + extension pattern.

---

## Auth Strategy

### Authentication method

| Option | Description | Selected |
|--------|-------------|----------|
| PAT only | Personal Access Token, encrypted via Fernet. | ✓ |
| PAT + OAuth app | PAT for automation, OAuth for user-initiated setup. | |
| PAT + GitHub App | PAT for GitLab, GitHub App for GitHub. Higher rate limits. | |

**User's choice:** PAT only
**Notes:** Simplest, works for both platforms. OAuth/GitHub App deferred.

### Token validation

| Option | Description | Selected |
|--------|-------------|----------|
| Validate on save | Lightweight API call on create/update. Fast feedback. | ✓ |
| Validate on first sync | Let sync discover auth failures. | |
| You decide | Claude picks. | |

**User's choice:** Validate on save
**Notes:** Better UX — immediate feedback on invalid tokens.

---

## Claude's Discretion

- Blueprint property type choices per field
- JQ mapping expression design
- Required PAT scopes per connector
- Extension blueprint relation structure
- Pagination implementation per API
- Number of recent CI runs to store
- Team membership relation modeling

## Deferred Ideas

None — discussion stayed within phase scope
