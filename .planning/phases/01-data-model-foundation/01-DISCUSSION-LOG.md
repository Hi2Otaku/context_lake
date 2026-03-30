# Phase 1: Data Model Foundation - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-30
**Phase:** 01-data-model-foundation
**Areas discussed:** Schema Design, Relation Modeling, API Conventions, Project Structure

---

## Schema Design

| Option | Description | Selected |
|--------|-------------|----------|
| Port.io style | Custom JSON format matching the architecture doc — properties with types/titles/enums, relations as separate section | ✓ |
| Standard JSON Schema | Use official JSON Schema (draft 2020-12) for property definitions — more tooling support but more verbose | |

**User's choice:** Port.io style (Recommended)
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Strict on write | Validate every property on create/update — reject invalid data immediately | |
| Strict + coerce | Validate and attempt type coercion (e.g., string "42" to number 42) before rejecting | ✓ |
| You decide | Claude picks the best approach during implementation | |

**User's choice:** Strict + coerce
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Allow + flag | Allow the change, mark non-compliant entities — matches Port.io approach | ✓ |
| Reject if violations | Block schema changes that would invalidate existing entities | |
| Allow + default value | Allow changes, auto-set default values for new required properties | |

**User's choice:** Allow + flag (Recommended)
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Immutable | Identifier set at creation, never changes — simpler, no cascading renames | ✓ |
| Renameable | Allow identifier changes with cascading updates to all references | |

**User's choice:** Immutable (Recommended)
**Notes:** None

---

## Relation Modeling

| Option | Description | Selected |
|--------|-------------|----------|
| Blueprint definition | Cascade/required/many config on the Blueprint — relation rows are just links | ✓ |
| Junction table | Each relation row carries its own cascade/required metadata | |
| You decide | Claude picks based on what works best technically | |

**User's choice:** Blueprint definition
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Auto-generate name | System generates reverse name automatically | |
| User specifies | User provides a custom reverse relation name | |
| Both options | User can optionally specify, system auto-generates if not provided | ✓ |

**User's choice:** Both options
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| RESTRICT | Block deletion if entities depend on it — safest default | ✓ |
| SET NULL | Nullify the relation but allow deletion | |
| DETACH | Remove the link but keep both entities | |

**User's choice:** RESTRICT (Recommended)
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, block at define time | Validate and reject circular mandatory relations | |
| Allow but warn | Allow circular relations but flag a warning | ✓ |
| You decide | Claude picks based on complexity vs safety tradeoff | |

**User's choice:** Allow but warn
**Notes:** None

---

## API Conventions

| Option | Description | Selected |
|--------|-------------|----------|
| Cursor-based | Opaque cursor token — stable under concurrent writes | ✓ |
| Offset/limit | Traditional skip/take — simpler but can miss/duplicate items | |
| You decide | Claude picks the best approach | |

**User's choice:** Cursor-based (Recommended)
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| RFC 7807 Problem Details | Standard format: {type, title, status, detail, instance} | ✓ |
| Custom format | Custom {error, message, details} — simpler but non-standard | |
| You decide | Claude picks during implementation | |

**User's choice:** RFC 7807 Problem Details
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Include in Phase 1 | Build upsert now — connectors will need it | ✓ |
| Defer to Phase 3 | Basic CRUD only in Phase 1 | |
| You decide | Claude picks based on effort vs value | |

**User's choice:** Include in Phase 1
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Yes, auto-generated | FastAPI generates OpenAPI spec automatically | ✓ |
| No, manual later | Skip docs for now | |

**User's choice:** Yes, auto-generated
**Notes:** None

---

## Project Structure

| Option | Description | Selected |
|--------|-------------|----------|
| Monorepo, layered | Single package with modules per layer | |
| Monorepo, domain | Organized by domain — each with its own models/api/service | ✓ |

**User's choice:** Monorepo, domain
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Poetry | Mature, lockfile, virtual env management | |
| uv | Newer, very fast, Rust-based | ✓ |
| pip + requirements.txt | Simple, no extra tooling | |

**User's choice:** uv
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Same repo | Monorepo: backend/ and frontend/ directories | ✓ |
| Separate repo | Independent repos | |
| You decide | Claude picks | |

**User's choice:** Same repo
**Notes:** None

---

| Option | Description | Selected |
|--------|-------------|----------|
| Docker Compose | docker-compose.yml with PG, Neo4j, Redis | ✓ |
| Local install | Install PG and Neo4j natively | |
| You decide | Claude picks | |

**User's choice:** Docker Compose
**Notes:** None

---

## Claude's Discretion

- Exact Pydantic model structure for Blueprint validation
- Database migration tool choice (Alembic or alternatives)
- Blueprint schema caching strategy
- Auto-generated reverse relation naming convention

## Deferred Ideas

None — discussion stayed within phase scope
