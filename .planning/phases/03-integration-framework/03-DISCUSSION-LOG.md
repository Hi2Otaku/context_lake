# Phase 3: Integration Framework - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-30
**Phase:** 03-integration-framework
**Areas discussed:** Connector execution model, Mapping config & storage, Sync state & incremental tracking, Error handling & resilience

---

## Connector Execution Model

### Q1: How should connector syncs be executed?

| Option | Description | Selected |
|--------|-------------|----------|
| Celery workers | Full Celery + Redis — background workers, celery-beat scheduling, retry/DLQ built-in. Run workers in Docker to avoid Windows issues. | :heavy_check_mark: |
| In-process async tasks | asyncio background tasks within FastAPI process. Simpler setup, works on Windows natively. No persistence on restart. | |
| In-process now, Celery later | Clean interface that works in-process for dev/testing, swap to Celery for production. | |

**User's choice:** Celery workers (Recommended)

### Q2: How should users trigger a sync?

| Option | Description | Selected |
|--------|-------------|----------|
| REST API endpoints | POST /api/v1/integrations/{id}/sync to trigger. Returns sync run ID for status polling. | :heavy_check_mark: |
| REST API + scheduled (celery-beat) | API triggers plus configurable cron schedules per connector. Requires Celery. | |
| CLI commands only | Management commands. Simpler but no UI/API integration. | |

**User's choice:** REST API endpoints (Recommended)

### Q3: Full Celery setup or abstract task interface?

| Option | Description | Selected |
|--------|-------------|----------|
| Full Celery setup in Phase 3 | Docker Compose adds Redis, Celery worker config, task definitions. Everything wired from start. | :heavy_check_mark: |
| Abstract task interface | Define TaskRunner protocol, ship with in-process runner, add Celery later. | |

**User's choice:** Full Celery setup in Phase 3 (Recommended)

### Q4: How should connector instances be configured?

| Option | Description | Selected |
|--------|-------------|----------|
| Database-stored config | Integration configs in PostgreSQL table — connector type, credentials, target blueprint, schedule. Manageable via API. | :heavy_check_mark: |
| Config files (.yaml/.json) | Files in repo or config directory. Version-controlled but requires redeployment. | |
| Environment variables | Settings via env vars. Minimal, doesn't scale to multiple instances. | |

**User's choice:** Database-stored config (Recommended)

### Q5: Credential storage approach?

| Option | Description | Selected |
|--------|-------------|----------|
| Encrypted at rest | Application-level encryption (Fernet/AES) for credential fields. Decrypted only when running sync. | :heavy_check_mark: |
| Plain JSONB | Store as-is, rely on DB access control. Simpler but less secure. | |

**User's choice:** Encrypted at rest (Recommended)

### Q6: Mock connector for end-to-end validation?

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, mock connector | Demo connector generating fake entities. Validates full pipeline. Useful for integration tests. | :heavy_check_mark: |
| No, unit tests only | Test components in isolation. E2E testing waits for Phase 4. | |

**User's choice:** Yes, mock connector (Recommended)

---

## Mapping Config & Storage

### Q1: Where should JQ mapping definitions live?

| Option | Description | Selected |
|--------|-------------|----------|
| Database-stored | Mappings in PostgreSQL alongside integration configs. Editable via API at runtime. | :heavy_check_mark: |
| Config files in repo | YAML/JSON files. Version-controlled but requires redeployment. | |
| Hybrid | Default mappings in files, overrides in DB. More complex but flexible. | |

**User's choice:** Database-stored (Recommended)

### Q2: Mapping scope — per-instance or per-type?

| Option | Description | Selected |
|--------|-------------|----------|
| Per-connector-type with instance overrides | Default mappings per connector type, instances can override specific fields. | :heavy_check_mark: |
| Per-connector-instance | Each instance has full mapping set. Maximum flexibility. | |
| Per-connector-type only | All instances share same mapping. Simplest. | |

**User's choice:** Per-connector-type with instance overrides (Recommended)

### Q3: Mapping output validation?

| Option | Description | Selected |
|--------|-------------|----------|
| Validate on save | Run mapping against sample data and validate output against blueprint schema before persisting. | :heavy_check_mark: |
| Validate at sync time only | Mappings stored as-is, validation at entity upsert time. | |
| You decide | Claude picks best approach. | |

**User's choice:** Validate on save (Recommended)

---

## Sync State & Incremental Tracking

### Q1: Where should sync state be stored?

| Option | Description | Selected |
|--------|-------------|----------|
| PostgreSQL table | Dedicated sync_runs table, connector state in integration config row. Durable, queryable. | :heavy_check_mark: |
| Redis | Fast but volatile without persistence config. | |
| Connector-managed | Each connector stores own state. Inconsistent. | |

**User's choice:** PostgreSQL table (Recommended)

### Q2: Incremental sync cursor strategy?

| Option | Description | Selected |
|--------|-------------|----------|
| Timestamp-based | Track 'updated_since' per source kind. Works with most APIs. | :heavy_check_mark: |
| Opaque cursor/token | Store whatever token the source API returns. More flexible. | |
| Both | Framework supports either strategy per connector. | |

**User's choice:** Timestamp-based (Recommended)

---

## Error Handling & Resilience

### Q1: Partial failure handling?

| Option | Description | Selected |
|--------|-------------|----------|
| Continue + collect errors | Process all entities, collect errors, commit successes. Run marked 'completed_with_errors'. | :heavy_check_mark: |
| Fail entire sync on first error | Atomic — all or nothing. | |
| Continue + retry failed items | Like option 1 but auto-retry failed entities. | |

**User's choice:** Continue + collect errors (Recommended)

### Q2: Rate limiting strategy?

| Option | Description | Selected |
|--------|-------------|----------|
| Respect headers + exponential backoff | Read rate limit headers, exponential backoff with jitter on 429. | :heavy_check_mark: |
| Fixed delay between requests | Simple configurable delay. | |
| You decide | Claude picks based on httpx capabilities. | |

**User's choice:** Respect headers + exponential backoff (Recommended)

### Q3: Sync observability approach?

| Option | Description | Selected |
|--------|-------------|----------|
| REST polling sufficient | GET sync-runs/{run_id} for status/progress/errors. Simple, stateless. | :heavy_check_mark: |
| SSE real-time updates | Server-Sent Events for live progress. Richer UX but more infrastructure. | |
| You decide | Claude picks based on implementation complexity. | |

**User's choice:** REST polling sufficient (Recommended)

---

## Claude's Discretion

- Celery task routing and queue naming
- Fernet key management approach
- Mock connector data generation strategy
- JQ mapping table schema details
- Sync run cleanup/retention policy

## Deferred Ideas

None — discussion stayed within phase scope
